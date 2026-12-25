"""Publish lesson PDF supplements aligned to the curated videos.

Run from backend with python -m training.english_pdf_review.publish_video_notes.
"""
import argparse
import html
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlencode

from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.annotations import Link
from sqlalchemy import text

from app.ai.rag import embeddings, text_splitter
from app.core.config import settings
from app.core.database import SessionLocal, q_all, q_one
from app.core.media import protected_path
from app.services.english_youtube import _catalog, lesson_youtube_videos
from scripts.pdf_revision.revise import catalog as lesson_content
from training.english_pdf_review.publish import read_cards
from training.lesson_docs.build_pdfs import find_chrome

HERE = Path(__file__).resolve().parent
EDITION = "on-theo-video-20261223"
BOOKMARK = "Ôn theo video"
EXAM_LINKS = {
    "luyen-ielts": (
        ("IELTS Academic · Cấu trúc bài thi", "https://ielts.org/take-a-test/test-types/ielts-academic-test"),
    ),
    "luyen-toeic": (
        ("ETS · Listening & Reading", "https://www.ets.org/toeic/about/listening-reading.html"),
        ("ETS · Speaking & Writing", "https://www.ets.org/toeic/about/speaking-writing.html"),
    ),
}
STYLE = """
@page { size:A4; margin:16mm 18mm; }
@page tab { size:A4; margin:0; }
* { box-sizing:border-box; }
body { margin:0; font:11.5pt/1.42 'Segoe UI', Arial, sans-serif; color:#17232a;
       -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.sheet { min-height:252mm; display:flex; flex-direction:column; break-after:page; }
.top { border-top:3pt solid #195754; padding-top:6pt; margin-bottom:12pt;
       display:flex; justify-content:space-between; font-size:9pt; font-weight:700; color:#195754; }
h1 { color:#132c32; font-size:25pt; line-height:1.13; margin:0 0 5pt; }
.subtitle { color:#536771; margin-bottom:12pt; }
h2 { font-size:13pt; line-height:1.22; color:#195754; margin:10pt 0 4pt; break-after:avoid; }
p { margin:0 0 5pt; }
.panel { break-inside:avoid; }
.box { padding:8pt 11pt; background:#ebf5f4; border-left:3pt solid #28736a; border-radius:3pt; margin-top:8pt; }
.answer { background:#f1f6ef; border-color:#4b704a; }
.box h2 { margin-top:0; }
.box p:last-child { margin-bottom:0; }
.sources { padding-left:16pt; margin:2pt 0 6pt; }
.sources li { margin-bottom:4pt; break-inside:avoid; }
.source-meta { color:#475d64; font-size:10pt; }
a { color:#155c63; text-underline-offset:2pt; overflow-wrap:anywhere; }
.refs { margin-top:10pt; font-size:9.5pt; }
.lines { margin:5pt 0 8pt; }
.lines div { height:16pt; border-bottom:1px solid #c3d3d5; }
footer { margin-top:auto; border-top:1pt solid #b7c9cc; padding-top:6pt; color:#536771;
         font-size:9pt; display:flex; justify-content:space-between; }
.tab-page { page:tab; position:relative; height:296mm; }
.tab { position:absolute; bottom:2mm; right:13mm; padding:.8mm 3mm; border-radius:3pt;
       border:1pt solid #28736a; background:#e9f5f3; color:#174744; font-size:9pt; font-weight:700; }
"""


def inventory(db, lock=False):
    rows = q_all(db, """
        SELECT l.id, l.title, l.document_url, c.id AS course_id, c.slug, c.status AS course_status,
            c.title AS course, h.chapter_name, d.id AS document_id, d.file_path, d.pages,
            d.chunk_count, d.status AS index_status
        FROM lessons l JOIN chapters h ON h.id=l.chapter_id JOIN courses c ON c.id=h.course_id
        JOIN documents d ON d.lesson_id=l.id AND d.course_id=c.id AND d.file_type='pdf'
        WHERE l.status='published' ORDER BY l.id
    """ + (" FOR UPDATE" if lock else ""))
    curated = _catalog()["courses"]
    return [row for row in rows if row["title"] in curated.get(row["slug"], {})]


def authored_notes():
    notes = {}
    for line in (HERE / "video_notes.tsv").read_text(encoding="utf-8").splitlines():
        slug, title, focus = line.split("\t")
        key = slug, title
        if key in notes or not focus:
            raise ValueError(f"Invalid viewing prompt for {key}")
        notes[key] = focus
    return notes


def curriculum():
    course_rows, _ = lesson_content()
    adults = {}
    for slug, rows in course_rows.items():
        for row in rows:
            adults[slug, row["title"]] = {
                key: row[key] for key in ("objective", "rule", "example", "analysis",
                                          "passage", "question", "answer", "task", "model")
            }
    fields = ("concept", "example", "exercise", "answer", "transfer", "checks")
    children = {}
    for part in range(1, 4):
        children.update(read_cards(f"lessons-{part}.txt", fields))
    return adults, children


def section(title, *paragraphs, kind=""):
    body = "".join(f"<p>{html.escape(p)}</p>" for p in paragraphs if p)
    return f'<section class="panel {kind}"><h2>{title}</h2>{body}</section>'


def timestamp(seconds):
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}"


def watch_url(video):
    params = {"v": video["id"]}
    if video.get("start"):
        params["t"] = f'{video["start"]}s'
    return "https://www.youtube.com/watch?" + urlencode(params)


def video_list(videos):
    if not videos:
        return section("Video đi kèm bài học", "Xem video luyện tập StudyOnline trong bài học.")
    parts = []
    for video in videos:
        channel = html.escape(video["channel"])
        start = f' · Mở tại {timestamp(video["start"])}' if video.get("start") else ""
        lang = "Tiếng Việt và tiếng Anh" if video.get("bilingual") else (
            "Giải thích bằng tiếng Việt" if video["language"] == "vi" else "Giảng bằng tiếng Anh"
        )
        parts.append(
            f'<li><a href="{html.escape(watch_url(video))}">{html.escape(video["title"])}</a>'
            f'<br><span class="source-meta">{channel} · {lang}{start}</span></li>'
        )
    return '<h2>Video đi kèm bài học</h2><ol class="sources">' + "".join(parts) + "</ol>"


def worksheet(row, focus, card, is_child, *, sources=None):
    number = row["id"]
    title = row["title"]
    if sources is None:
        sources = lesson_youtube_videos(row["slug"], title)
    context = html.escape(row["course"] + " · " + row["chapter_name"])
    label = html.escape(title)
    first = (
        video_list(sources)
        + section("Khi xem video", focus, kind="box")
        + section("Kiến thức và ví dụ",
                  card["concept"] if is_child else card["rule"], card["example"],
                  card.get("analysis"))
    )
    if is_child:
        practice = section("Tự làm", card["exercise"])
        applied = section("Hoạt động cùng người lớn", card["transfer"], card["checks"])
        model = ""
    else:
        practice = section("Tình huống luyện tập", card["passage"], card["question"])
        applied = section("Áp dụng vào tình huống mới", card["task"])
        model = section("Câu trả lời mẫu", card["model"], kind="box answer")
    refs = EXAM_LINKS.get(row["slug"], ())
    refs_html = (
        '<p class="refs">Cấu trúc bài thi chính thức · ' +
        " · ".join(f'<a href="{url}">{html.escape(name)}</a>' for name, url in refs) + "</p>"
    ) if refs else ""
    second = (
        practice + '<div class="lines"><div></div><div></div></div>'
        + section("Đối chiếu lời giải", card["answer"], kind="box answer")
        + applied + model + refs_html
    )
    pages = []
    for i, (part, body) in enumerate((("Kiến thức và cách xem", first), ("Bài luyện và lời giải", second)), 1):
        marker = f"V{number}-{i}"
        pages.append(
            f'<article class="sheet"><div class="top"><span>STUDYONLINE · ÔN THEO VIDEO</span>'
            f'<span>{marker}</span></div><h1>{label}</h1><p class="subtitle">{context}</p>'
            f'{body}<footer><span>{part}</span><span>{i} / 2</span></footer></article>'
        )
    theory = [title, focus, card.get("concept") or card["rule"], card["example"], card.get("analysis") or ""]
    answers = [title, card["answer"], card.get("model") or card["checks"]]
    return pages, [("\n\n".join(p for p in section if p)) for section in (theory, answers)], sources


def print_sheets(batch, work):
    path = work / "worksheets.html"
    target = work / "worksheets.pdf"
    contents = "".join(body for record in batch for body in record["html"])
    contents += f'<div class="tab-page"><span class="tab">{BOOKMARK} ›</span></div>'
    path.write_text(f'<!doctype html><html lang="vi"><meta charset="utf-8"><style>{STYLE}</style>'
                    f'<body>{contents}</body></html>', encoding="utf-8")
    if target.exists():
        target.unlink()
    result = subprocess.run([find_chrome(), "--headless", "--disable-gpu", "--no-first-run",
                             f"--user-data-dir={work / 'chrome'}", "--no-pdf-header-footer",
                             f"--print-to-pdf={target}", path.as_uri()], timeout=120,
                            capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode or not target.exists():
        raise RuntimeError(result.stderr.decode(errors="replace")[-1200:])
    pdf = PdfReader(target)
    if len(pdf.pages) != 2 * len(batch) + 1:
        raise RuntimeError(f"Worksheet page overflow: printed {len(pdf.pages)} for {len(batch)} pairs")
    return pdf


def page_links(page):
    out = set()
    for reference in page.annotations or []:
        action = reference.get_object().get("/A")
        if action and action.get("/URI"):
            out.add(str(action["/URI"]))
    return out


def validate_pdf(path, row, sources, old=None):
    output = PdfReader(path)
    count = len(output.pages)
    expected = row["pages"] + 2 if old else row["pages"]
    if count != expected:
        raise ValueError((path.name, count, expected))
    for offset in (1, 2):
        p = output.pages[count - 3 + offset]
        value = p.extract_text()
        if f'V{row["id"]}-{offset}' not in value or len(value) < 220 or "\ufffd" in value:
            raise ValueError(f"Missing or unreadable worksheet in {path.name}, page {count - 2 + offset}")
    if not {watch_url(video) for video in sources}.issubset(page_links(output.pages[-2])):
        raise ValueError(f"Missing video reference in {path.name}")
    mark = next(item for item in output.outline if isinstance(item, dict) and item.get("/Title") == BOOKMARK)
    if output.get_destination_page_number(mark) != count - 2:
        raise ValueError(f"Invalid bookmark in {path.name}")
    original_first = output.pages[0]
    dest = original_first.annotations[-1].get_object()["/Dest"][0]
    if dest.idnum != output.pages[-2].indirect_reference.idnum or BOOKMARK not in original_first.extract_text():
        raise ValueError(f"Invalid first-page link in {path.name}")
    if old:
        # All existing citations keep their page numbers and the original text.
        original_text = [page.extract_text().strip() for page in old.pages]
        new_text = [page.extract_text().strip() for page in output.pages[:len(old.pages)]]
        if not new_text[0].startswith(original_text[0]) or new_text[1:] != original_text[1:]:
            raise ValueError(f"Original pages changed in {path.name}")


def merge(record, sheets, first_index, destination):
    row = record["row"]
    original = record["original"]
    writer = PdfWriter(clone_from=str(original))
    first = writer.pages[0]
    icon = sheets.pages[-1]
    width = float(first.mediabox.width)
    sx, sy = width / float(icon.mediabox.width), float(first.mediabox.height) / float(icon.mediabox.height)
    first.merge_transformed_page(icon, Transformation().scale(sx, sy))
    first_added = len(writer.pages)
    for page in sheets.pages[first_index:first_index + 2]:
        writer.add_page(page)
    parent = writer.add_outline_item(BOOKMARK, first_added)
    writer.add_outline_item("Bài luyện và lời giải", first_added + 1, parent=parent)
    link = writer.add_annotation(0, Link(
        rect=(width - 146 * sx, 4 * sy, width - 33 * sx, 26 * sy),
        target_page_index=first_added,
    ))
    link["/Dest"][0] = writer.pages[first_added].indirect_reference
    writer.page_mode = "/UseOutlines"
    path = destination / record["filename"]
    writer.write(path)
    validate_pdf(path, row, record["videos"], PdfReader(original))


def prepare(rows, notes):
    adults, children = curriculum()
    records = []
    for row in rows:
        key = row["slug"], row["title"]
        kid = row["slug"] == "kham-pha-tieng-anh-cung-be"
        card = children[str(row["id"])] if kid else adults[key]
        if row["index_status"] != "indexed":
            raise ValueError(f'Unindexed document {row["document_id"]}')
        protected = protected_path(row["document_url"])
        original = Path(protected).resolve(strict=True) if protected else None
        if original != Path(row["file_path"]).resolve(strict=True):
            raise ValueError(f'PDF link mismatch for {row["id"]}')
        if len(PdfReader(original).pages) != row["pages"]:
            raise ValueError(f'PDF page count mismatch for {row["id"]}')
        pages, for_search, videos = worksheet(row, notes[key], card, kid)
        chunks = text_splitter.split_pages([(row["pages"] + i, value) for i, value in enumerate(for_search, 1)])
        if not chunks:
            raise ValueError(f'No searchable material for {row["id"]}')
        records.append(dict(row=row, original=original, filename=f'{row["slug"]}-{row["id"]}.pdf',
                            html=pages, chunks=chunks, videos=videos))
    return records


def encode(records, dims):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    chunks = [chunk for record in records for chunk in record["chunks"]]
    for offset in range(0, len(chunks), 64):
        batch = chunks[offset:offset + 64]
        vectors = embeddings.embed_texts([chunk["text"] for chunk in batch])
        if {len(vec) for vec in vectors} != dims:
            raise ValueError(f"Expected existing embedding dimensions {dims}")
        for chunk, vec in zip(batch, vectors, strict=True):
            chunk["embedding"] = json.dumps(vec, allow_nan=False, separators=(",", ":"))
    return len(chunks)


def publish(rows, records, staged, destination):
    with SessionLocal.begin() as db:
        if inventory(db, lock=True) != rows:
            raise RuntimeError("Lesson documents changed while the worksheets were being built.")
        if destination.exists():
            # Resume after a previous process installed the files but did not finish the DB transaction.
            for record in records:
                found = destination / record["filename"]
                validate_pdf(found, record["row"], record["videos"], PdfReader(record["original"]))
                new_text = [p.extract_text() for p in PdfReader(staged / record["filename"]).pages[-2:]]
                if new_text != [p.extract_text() for p in PdfReader(found).pages[-2:]]:
                    raise ValueError(f"Existing release differs: {found.name}")
        else:
            staged.rename(destination)
        for record in records:
            row = record["row"]
            path = destination / record["filename"]
            count = q_one(db, """SELECT COUNT(*) AS n, COALESCE(MAX(chunk_index), -1) AS last_idx
                FROM document_chunks WHERE document_id=:id""", id=row["document_id"])
            if count["n"] != row["chunk_count"]:
                raise ValueError(f'Search index changed for document {row["document_id"]}')
            chunks = [dict(d=row["document_id"], c=row["course_id"], l=row["id"],
                           i=count["last_idx"] + 1 + chunk["index"], p=chunk["page"], t=chunk["text"],
                           e=chunk["embedding"], n=text_splitter.approx_tokens(chunk["text"]))
                      for chunk in record["chunks"]]
            db.execute(text("""INSERT INTO document_chunks
                (document_id,course_id,lesson_id,chunk_index,page,content,embedding,token_count)
                VALUES (:d,:c,:l,:i,:p,:t,:e,:n)"""), chunks)
            db.execute(text("""UPDATE documents SET file_path=:path,pages=pages+2,chunk_count=chunk_count+:n
                WHERE id=:id"""), dict(id=row["document_id"], path=str(path), n=len(chunks)))
            db.execute(text("UPDATE lessons SET document_url=:url WHERE id=:id"),
                       dict(id=row["id"], url=f"/uploads/documents/{EDITION}/{path.name}"))


def validate_release(rows, destination=None):
    with SessionLocal() as db:
        for row in rows:
            path = Path(row["file_path"]).resolve(strict=True)
            if (destination is not None and path.parent != destination) or (
                Path(protected_path(row["document_url"])).resolve(strict=True) != path
            ):
                raise ValueError(f'Edition not published for lesson {row["id"]}')
            validate_pdf(path, row, lesson_youtube_videos(row["slug"], row["title"]))
            count = q_one(db, """SELECT COUNT(*) AS n,
                COUNT(DISTINCT CASE WHEN page IN (:theory,:practice) THEN page END) AS worksheet_pages
                FROM document_chunks WHERE document_id=:id""",
                id=row["document_id"], theory=row["pages"] - 1, practice=row["pages"])
            if count["n"] != row["chunk_count"] or count["worksheet_pages"] != 2:
                raise ValueError(f'Worksheet indexing mismatch in document {row["document_id"]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Check the existing release without publishing.")
    args = parser.parse_args()
    notes = authored_notes()
    with SessionLocal() as db:
        rows = inventory(db)
        dims = {r["dim"] for r in q_all(db, "SELECT DISTINCT JSON_LENGTH(embedding) AS dim FROM document_chunks")}
    if len(rows) != len(notes) or {(row["slug"], row["title"]) for row in rows} != set(notes):
        raise RuntimeError("The worksheet coverage does not match the curated lesson catalog.")
    root = (Path(settings.upload_dir).resolve() / "documents").resolve(strict=True)
    destination = root / EDITION
    published = [
        Path(row["document_url"]).parent.name.startswith("on-theo-video-") for row in rows
    ]
    if args.verify or all(published):
        validate_release(rows)
        print(f"Verified {len(rows)} lesson PDFs and their worksheet search entries.")
        return
    if any(published):
        raise RuntimeError("Only part of the edition is linked. Resolve the catalog before rebuilding.")
    records = prepare(rows, notes)
    print(f"Prepared {len(records)} lesson worksheets.", flush=True)
    with tempfile.TemporaryDirectory(prefix=".build-video-notes-", dir=root) as temporary:
        work = Path(temporary).resolve()
        assert work.parent == root
        staged = work / "pdf"
        staged.mkdir()
        for offset in range(0, len(records), 24):
            batch = records[offset:offset + 24]
            sheets = print_sheets(batch, work)
            for i, record in enumerate(batch):
                merge(record, sheets, i * 2, staged)
            print(f"Checked {offset + len(batch)}/{len(records)} PDFs.", flush=True)
        chunks = encode(records, dims)
        print(f"Prepared {chunks} search sections.", flush=True)
        publish(rows, records, staged, destination)
    with SessionLocal() as db:
        updated = inventory(db)
    validate_release(updated, destination)
    print(f"Published {len(updated)} lesson PDFs, {2 * len(updated)} new pages and {chunks} indexed sections.")


if __name__ == "__main__":
    main()
