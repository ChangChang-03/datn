"""Publish the December 2026 English study material supplements from backend/."""
from __future__ import annotations

import html
import json
import os
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.annotations import Link
from sqlalchemy import text

from app.ai.rag import document_loader, embeddings, text_splitter
from app.core.config import settings
from app.core.database import SessionLocal, q_all
from app.core.media import protected_path
from training.lesson_docs.build_pdfs import find_chrome

HERE = Path(__file__).resolve().parent
REVISION = "tu-hoc-20261213"
SLUG = "kham-pha-tieng-anh-cung-be"
# Two existing handbooks for the same course have distinct scopes.
KIDS_HANDBOOK_LESSONS = {
    493: {602, 603, 609, 535, 597, 610, 611, 534, 596, 612},
    498: {536, 598, 604, 605, 606, 537, 599, 607, 608},
}
REFERENCES = {
    "luyen-ielts": [
        ("IELTS · Dạng bài Academic và General Training", "https://ielts.org/take-a-test/test-types"),
        ("IELTS · Cấu trúc bài Academic", "https://ielts.org/take-a-test/test-types/ielts-academic-test"),
    ],
    "luyen-toeic": [
        ("ETS · TOEIC Listening and Reading", "https://www.ets.org/toeic/about/listening-reading.html"),
        ("ETS · TOEIC Speaking and Writing", "https://www.ets.org/toeic/about/speaking-writing.html"),
    ],
}
STYLE = """
@page { size:A4; margin:17mm 19mm; }
@page tab { size:A4; margin:0; }
* { box-sizing:border-box; }
body { margin:0; color:#12212e; font:12pt/1.5 "Segoe UI", Arial, sans-serif;
       -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.sheet { min-height:247mm; break-after:page; display:flex; flex-direction:column; }
.top { display:flex; justify-content:space-between; gap:18pt; margin-bottom:18pt;
       padding-top:8pt; border-top:4pt solid #174c5b; color:#355f6b; font-size:9pt; font-weight:700; }
h1 { font-size:26pt; line-height:1.13; margin:0 0 6pt; letter-spacing:-.35pt; }
.subtitle { color:#455a65; margin:0 0 15pt; font-size:10.5pt; }
h2 { color:#174c5b; font-size:14pt; margin:12pt 0 4pt; line-height:1.3; break-after:avoid; }
p { margin:0 0 7pt; white-space:pre-line; }
.example,.answer,.objective { padding:9pt 12pt; margin:8pt 0 4pt; border-radius:3pt;
                             border-left:3pt solid #2a6f77; background:#eef5f5; break-inside:avoid; }
.answer { border-color:#538265; background:#eff6ef; }
.objective { border-color:#ad7436; background:#faf3e9; }
.example h2,.answer h2,.objective h2 { margin-top:0; }
.example p,.answer p,.objective p { margin-bottom:0; }
.lines { margin:13pt 0 11pt; }
.line { height:20pt; border-bottom:1pt solid #ccd8db; }
.chapter { margin:0 0 6pt; font-size:10.5pt; line-height:1.35; }
.chapter strong { color:#174c5b; }
a { color:#145765; }
.foot { margin-top:auto; display:flex; justify-content:space-between; gap:8pt; padding-top:8pt;
        border-top:1pt solid #b6cbce; color:#45646d; font-size:8.5pt; }
.tab-page { page:tab; position:relative; height:295mm; }
.tab { position:absolute; top:3mm; right:12mm; padding:1mm 3mm; background:#eaf3f3;
       border:1pt solid #45858d; color:#174c5b; font-size:9pt; font-weight:700; border-radius:3pt; }
"""


def read_cards(filename, fields):
    rows = {}
    for line in (HERE / filename).read_text(encoding="utf-8").splitlines():
        key, *values = line.split("|")
        if key in rows or len(values) != len(fields) or not all(values):
            raise ValueError(f"Invalid editorial card in {filename}: {key}")
        rows[key] = dict(zip(fields, values, strict=True))
    return rows


def inventory(db):
    lessons = q_all(db, """
        SELECT c.id AS course_id, c.slug, c.title AS course, ch.id AS chapter_id,
            ch.chapter_name, l.id, l.title, l.document_url
        FROM courses c JOIN chapters ch ON ch.course_id=c.id JOIN lessons l ON l.chapter_id=ch.id
        WHERE LOWER(l.document_url) LIKE '%.pdf%'
        ORDER BY c.id, ch.order_index, ch.id, l.order_index, l.id
    """)
    documents = q_all(db, """
        SELECT d.id,d.course_id,d.lesson_id,d.title,d.filename,d.file_path,d.pages,d.chunk_count,d.status,
            c.slug,c.title AS course
        FROM documents d JOIN courses c ON c.id=d.course_id
        WHERE d.file_type='pdf' ORDER BY d.course_id,d.id
    """)
    return lessons, documents


def title_block(key, label, title, context):
    return (
        f'<div class="top"><span>STUDYONLINE · {html.escape(label)}</span><span>{key}</span></div>'
        f'<h1>{html.escape(title)}</h1><p class="subtitle">{html.escape(context)}</p>'
    )


def block(title, body, kind=""):
    return f'<div class="{kind}"><h2>{title}</h2><p>{html.escape(body)}</p></div>'


def sheet(head, body, label, step):
    return (f'<section class="sheet">{head}{body}'
            f'<div class="foot"><span>{label}</span><span>{step}</span></div></section>')


def lesson_sheets(row, card):
    title = row["title"]
    context = f'{row["course"]} · {row["chapter_name"]}'
    key = f"L{row['id']}"
    page1 = (
        block("Mục tiêu", f'Tự làm được bài thực hành về {title[0].lower() + title[1:]}. '
                         f'Khi đối chiếu, kiểm tra các điểm sau. {card["checks"]}', "objective")
        + block("Kiến thức trọng tâm", card["concept"])
        + block("Ví dụ phân tích", card["example"], "example")
        + block("Tự kiểm tra", card["exercise"])
        + '<div class="lines"><div class="line"></div><div class="line"></div></div>'
        + '<p>Viết câu trả lời trước khi sang trang đối chiếu.</p>'
    )
    page2 = (
        block("Lời giải và lý do", card["answer"], "answer")
        + block("Nhiệm vụ thực tế", card["transfer"])
        + block("Tiêu chí tự đánh giá", card["checks"], "objective")
        + '<div class="lines"><div class="line"></div><div class="line"></div><div class="line"></div></div>'
        + '<h2>Ôn lại</h2><p>Sau một ngày, làm lại câu tự kiểm tra khi chưa nhìn lời giải. '
          'Sau một tuần, đổi bối cảnh hoặc dữ kiện trong nhiệm vụ thực tế và tự chấm theo cùng tiêu chí.</p>'
    )
    return [
        (key + "-1", sheet(title_block(key + "-1", "TỰ HỌC", title, context), page1, "Kiến thức và tự kiểm tra", "1 / 2")),
        (key + "-2", sheet(title_block(key + "-2", "TỰ HỌC", title, context), page2, "Lời giải và thực hành", "2 / 2")),
    ]


def handbook_sheets(doc, lessons, profile):
    chapters = defaultdict(list)
    for lesson in lessons:
        chapters[lesson["chapter_name"]].append(lesson["title"])
    roadmap = "".join(f'<p class="chapter"><strong>{html.escape(chapter)}</strong><br>'
                      f'{html.escape(" · ".join(titles))}</p>' for chapter, titles in chapters.items())
    links = "".join(f'<p><a href="{url}">{html.escape(label)}</a></p>'
                    for label, url in REFERENCES.get(doc["slug"], ()))
    page1 = (
        block("Cách sử dụng giáo trình", profile["plan"], "objective")
        + "<h2>Lộ trình các bài trong tập này</h2>" + roadmap
        + "<h2>Chu trình tự học</h2><p>Đọc ví dụ, che trang lời giải và tự trả lời. "
          "Sau đó kiểm tra lỗi, ghi cách sửa và làm bài thực tế. Đánh dấu một kỹ năng cần luyện lại vào tuần sau.</p>"
    )
    page2 = (
        block("Bài tổng hợp", profile["project"], "objective")
        + block("Một phần bài làm mẫu", profile["model"], "answer")
        + block("Tiêu chí hoàn thành", profile["rubric"])
        + '<h2>Ghi kế hoạch ôn tập cá nhân</h2><p>Ghi kỹ năng, lỗi cần sửa và ngày thử lại.</p>'
          '<div class="lines"><div class="line"></div><div class="line"></div></div>'
        + (f'<h2>Nguồn tham khảo về dạng bài thi</h2>{links}'
           '<p>Bài luyện trong tài liệu do StudyOnline biên soạn.</p>' if links else "")
    )
    key = f"D{doc['id']}"
    return [
        (key + "-1", sheet(title_block(key + "-1", "GIÁO TRÌNH", doc["title"], doc["course"]), page1, "Lộ trình tự học", "1 / 2")),
        (key + "-2", sheet(title_block(key + "-2", "GIÁO TRÌNH", doc["title"], doc["course"]), page2, "Thực hành tổng hợp", "2 / 2")),
    ]


def render(sheets, work):
    html_path = work / "study.html"
    pdf_path = work / "study.pdf"
    content = "".join(body for _, body in sheets)
    content += '<div class="tab-page"><span class="tab">Bài tự học bổ sung ›</span></div>'
    html_path.write_text(f'<!doctype html><html lang="vi"><meta charset="utf-8"><style>{STYLE}</style>'
                         f'<title>StudyOnline · Tài liệu tự học tiếng Anh</title><body>{content}</body></html>',
                         encoding="utf-8")
    result = subprocess.run([find_chrome(), "--headless", "--disable-gpu", "--no-first-run",
                             f"--user-data-dir={work / 'chrome'}", "--no-pdf-header-footer",
                             "--print-to-pdf-no-header", f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                            capture_output=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode or not pdf_path.is_file():
        raise RuntimeError("Chrome did not generate the PDF: " + result.stderr.decode(errors="replace")[-1000:])
    reader = PdfReader(pdf_path)
    if len(reader.pages) != len(sheets) + 1:
        raise RuntimeError(f"Printed {len(reader.pages)} pages instead of {len(sheets) + 1}.")
    page_numbers, page_text = {}, {}
    for idx, (key, _) in enumerate(sheets):
        content = reader.pages[idx].extract_text()
        if key not in content or len(content) < 300 or "\ufffd" in content:
            raise RuntimeError(f"Unexpected PDF content for {key} at page {idx + 1}: {content[:180]!r}")
        page_numbers[key] = idx
        page_text[key] = content
    return reader, page_numbers, page_text


def make_pdf(original, target, reader, page_numbers, sections):
    writer = PdfWriter(clone_from=str(original))
    old_pages = len(writer.pages)
    first = writer.pages[0]
    overlay = reader.pages[-1]
    scale_x = float(first.mediabox.width) / float(overlay.mediabox.width)
    scale_y = float(first.mediabox.height) / float(overlay.mediabox.height)
    first.merge_transformed_page(overlay, Transformation().scale(scale_x, scale_y))
    width, height = float(first.mediabox.width), float(first.mediabox.height)
    headings = []
    for heading, keys in sections:
        headings.append((heading, len(writer.pages)))
        for key in keys:
            writer.add_page(reader.pages[page_numbers[key]])
    appendix = writer.add_outline_item("Bài tự học bổ sung", old_pages)
    for heading, index in headings:
        writer.add_outline_item(heading, index, parent=appendix)
    link = writer.add_annotation(0, Link(rect=(width - 160 * scale_x, height - 32 * scale_y,
                                               width - 29 * scale_x, height - 4 * scale_y),
                                         target_page_index=old_pages))
    link["/Dest"][0] = writer.pages[old_pages].indirect_reference
    writer.page_mode = "/UseOutlines"
    writer.write(target)
    output = PdfReader(target)
    if len(output.pages) != old_pages + sum(len(keys) for _, keys in sections):
        raise RuntimeError(f"Unexpected final page count: {target.name}")
    if "Bài tự học bổ sung" not in output.pages[0].extract_text() or sections[-1][1][-1] not in output.pages[-1].extract_text():
        raise RuntimeError(f"Missing index entry or final worksheet: {target.name}")
    bookmark = next(item for item in output.outline
                    if isinstance(item, dict) and item.get("/Title") == "Bài tự học bổ sung")
    dest = output.pages[0].annotations[-1].get_object()["/Dest"][0]
    if (output.get_destination_page_number(bookmark) != old_pages
            or dest.idnum != output.pages[old_pages].indirect_reference.idnum):
        raise RuntimeError(f"Invalid supplement navigation: {target.name}")
    return old_pages, len(output.pages)


def prepare_chunks(record, page_text):
    if record["doc"] is None:
        pages, _ = document_loader.extract(str(record["original"]), "pdf")
    else:
        pages = []
    for relative, key in enumerate(record["keys"], 1):
        pages.append((record["old_pages"] + relative, page_text[key]))
    return text_splitter.split_pages(pages)


def verify_and_publish(original_inventory, records, vectors, upload):
    with SessionLocal.begin() as db:
        if inventory(db) != original_inventory:
            raise RuntimeError("The material catalog changed during the build. No links were updated.")
        for item in records:
            doc, lesson = item["doc"], item["lesson"]
            db_path = str(item["target"])
            if lesson:
                url = "/uploads/" + item["target"].relative_to(upload).as_posix()
                db.execute(text("UPDATE lessons SET document_url=:url WHERE id=:id"),
                           {"id": lesson["id"], "url": url})
            course_id = (doc or lesson)["course_id"]
            lesson_id = lesson["id"] if lesson else None
            if doc:
                actual = q_all(db, "SELECT COUNT(*) AS n, COALESCE(MAX(chunk_index), -1) AS max_idx "
                                   "FROM document_chunks WHERE document_id=:id", id=doc["id"])[0]
                if actual["n"] != doc["chunk_count"]:
                    raise RuntimeError(f"Index metadata changed for document {doc['id']}.")
                doc_id, index_offset = doc["id"], actual["max_idx"] + 1
            else:
                result = db.execute(text("""INSERT INTO documents
                    (course_id,lesson_id,title,filename,file_path,file_type,status)
                    VALUES (:course,:lesson,:title,:filename,:path,'pdf','pending')"""),
                    {"course": course_id, "lesson": lesson_id, "title": lesson["title"],
                     "filename": item["target"].name, "path": db_path})
                doc_id, index_offset = result.lastrowid, 0
            chunks = [{
                "d": doc_id, "c": course_id, "l": lesson_id, "i": index_offset + chunk["index"],
                "p": chunk["page"], "t": chunk["text"], "e": vectors[chunk["text"]],
                "n": text_splitter.approx_tokens(chunk["text"]),
            } for chunk in item["chunks"]]
            db.execute(text("""INSERT INTO document_chunks
                (document_id,course_id,lesson_id,chunk_index,page,content,embedding,token_count)
                VALUES (:d,:c,:l,:i,:p,:t,:e,:n)"""), chunks)
            db.execute(text("""UPDATE documents SET file_path=:path,pages=:pages,
                chunk_count=chunk_count+:size,status='indexed',error=NULL WHERE id=:id"""),
                {"path": db_path, "pages": item["pages"], "size": len(chunks), "id": doc_id})


def main():
    fields = ("concept", "example", "exercise", "answer", "transfer", "checks")
    cards = {key: value for part in range(1, 4)
             for key, value in read_cards(f"lessons-{part}.txt", fields).items()}
    profiles = read_cards("courses.txt", ("plan", "project", "model", "rubric"))
    with SessionLocal() as db:
        source = inventory(db)
        model_dim = q_all(db, "SELECT DISTINCT JSON_LENGTH(embedding) AS dim FROM document_chunks")
    lessons, documents = source
    if set(cards) != {str(row["id"]) for row in lessons} or set(profiles) != {row["slug"] for row in lessons}:
        raise RuntimeError("Editorial coverage does not match the live catalog.")
    upload = Path(settings.upload_dir).resolve()
    destination = upload / "documents" / REVISION
    old_paths = [row["document_url"] for row in lessons] + [row["file_path"] for row in documents]
    if any(REVISION in path for path in old_paths):
        raise RuntimeError("This edition is already linked to the catalog.")
    by_lesson = {doc["lesson_id"]: doc for doc in documents if doc["lesson_id"] is not None}
    if len(by_lesson) != sum(doc["lesson_id"] is not None for doc in documents):
        raise RuntimeError("Multiple indexed PDFs were found for one lesson.")
    by_course, sheets, revisions = defaultdict(list), [], []
    for lesson in lessons:
        original_url = protected_path(lesson["document_url"])
        if not original_url:
            raise RuntimeError(f"Outside protected document storage: lesson {lesson['id']}")
        original = Path(original_url).resolve(strict=True)
        doc = by_lesson.pop(lesson["id"], None)
        if doc and Path(doc["file_path"]).resolve(strict=True) != original:
            raise RuntimeError(f"Lesson and indexed document differ: lesson {lesson['id']}")
        by_course[lesson["course_id"]].append(lesson)
        current = lesson_sheets(lesson, cards[str(lesson["id"])])
        sheets.extend(current)
        keys = [key for key, _ in current]
        revisions.append({"original": original, "target": destination / original.name,
                          "doc": doc, "lesson": lesson, "sections": [(lesson["title"], keys)]})
    if by_lesson:
        raise RuntimeError(f"Indexed lesson documents outside the catalog selection: {list(by_lesson)}")

    for doc in (row for row in documents if row["lesson_id"] is None):
        subset = [row for row in by_course[doc["course_id"]]
                  if doc["slug"] != SLUG or row["id"] in KIDS_HANDBOOK_LESSONS[doc["id"]]]
        current = handbook_sheets(doc, subset, profiles[doc["slug"]])
        sheets.extend(current)
        sections = [("Lộ trình và bài tổng hợp", [key for key, _ in current])]
        sections += [(row["title"], [f"L{row['id']}-1", f"L{row['id']}-2"]) for row in subset]
        original = Path(doc["file_path"]).resolve(strict=True)
        revisions.append({"original": original, "target": destination / original.name,
                          "doc": doc, "lesson": None, "sections": sections})

    if len({r["target"] for r in revisions}) != len(revisions):
        raise RuntimeError("Duplicate destination filenames.")
    print(f"Preparing {len(revisions)} PDFs and {len(sheets)} authored pages.", flush=True)
    with tempfile.TemporaryDirectory(prefix="studyonline-pdf-") as scratch:
        work = Path(scratch)
        reader, numbers, page_text = render(sheets, work)
        print("Printed and checked the study sheets.", flush=True)
        for item in revisions:
            item["keys"] = [key for _, keys in item["sections"] for key in keys]
            item["stage"] = work / item["target"].name
            item["old_pages"], item["pages"] = make_pdf(item["original"], item["stage"], reader, numbers, item["sections"])
            if item["doc"] and item["doc"]["pages"] != item["old_pages"]:
                raise RuntimeError(f"Source page count differs for {item['original'].name}.")
            item["chunks"] = prepare_chunks(item, page_text)
        print("Built and extracted all course and lesson PDFs.", flush=True)
        distinct = list(dict.fromkeys(chunk["text"] for item in revisions for chunk in item["chunks"]))
        vectors = {}
        for start in range(0, len(distinct), 64):
            batch = distinct[start:start + 64]
            encoded = embeddings.embed_texts(batch)
            if not encoded or {len(vec) for vec in encoded} != {row["dim"] for row in model_dim}:
                raise RuntimeError("The local model dimension does not match the existing index.")
            vectors.update((part, json.dumps(vec, separators=(",", ":")))
                           for part, vec in zip(batch, encoded, strict=True))
        print(f"Encoded {len(vectors)} text sections for the search index.", flush=True)
        destination.mkdir(parents=True, exist_ok=True)
        for item in revisions:
            os.replace(item["stage"], item["target"])
        verify_and_publish(source, revisions, vectors, upload)
    print(f"Published {len(revisions)} PDFs for {len(profiles)} courses. "
          f"Pages: {sum(r['old_pages'] for r in revisions)} → {sum(r['pages'] for r in revisions)}. "
          f"Added {sum(len(r['chunks']) for r in revisions)} search sections.", flush=True)


if __name__ == "__main__":
    main()
