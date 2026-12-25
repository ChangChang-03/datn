"""Prepare and install revised English course PDFs. Run from backend/."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import gzip
import json
import os
import re
import sys

from pypdf import PdfReader, PdfWriter
from sqlalchemy import text

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "extension"))
from catalog import plan
from seed_course_tracks import UPLOADS, engine, q_all, q_one, embeddings, text_splitter

FOLDER = "tieng-anh-giao-trinh-202612"
WORK = Path("data") / "pdf-revision"
OUTPUT = UPLOADS / "documents" / FOLDER
INDEX = WORK / "index.json.gz"


def read_blocks(pattern):
    for source in sorted(HERE.glob(pattern)):
        for line in source.read_text(encoding="utf8").strip().splitlines():
            if line.startswith("@"):
                slug = line[1:]
            elif line.strip():
                yield slug, line.split("|")


def catalog():
    examples = {}
    for slug, (number, objective, example, analysis) in read_blocks("examples-*.txt"):
        key = slug, *map(int, number.split("."))
        if key in examples:
            raise ValueError(key)
        examples[key] = dict(objective=objective, example=example, analysis=analysis)
    projects = {}
    for slug, (situation, evidence, steps, model, scoring) in read_blocks("projects.txt"):
        if slug in projects:
            raise ValueError(slug)
        projects[slug] = dict(situation=situation, evidence=evidence.split(" / "), steps=steps.split(" / "),
                              solution=model.split(" / "), scoring=scoring.split(" / "))
    rows = defaultdict(list)
    for lesson in plan():
        slug = lesson["slug"]
        key = slug, lesson["chapter_no"], lesson["seq"]
        rows[slug].append(dict(lesson, **examples.pop(key)))
    if examples or rows.keys() != projects.keys():
        raise ValueError(("Content mismatch", list(examples), rows.keys() ^ projects.keys()))
    return rows, projects


def make_plan():
    authored, projects = catalog()
    with engine.connect() as db:
        courses = q_all(db, """SELECT id,slug,title,description,audience FROM courses
                             WHERE status='published' ORDER BY id""")
        lessons = q_all(db, """SELECT c.id course_id,ch.order_index chapter_no,ch.chapter_name,
                    l.id,l.order_index seq,l.title,l.document_url
                    FROM courses c JOIN chapters ch ON ch.course_id=c.id JOIN lessons l ON l.chapter_id=ch.id
                    WHERE c.status='published' AND l.status='published' ORDER BY c.id,ch.order_index,l.order_index,l.id""")
        documents = q_all(db, """SELECT d.id,d.course_id,d.lesson_id,d.title,d.filename,d.file_path,d.pages,
                       d.status,d.chunk_count,d.file_type FROM documents d JOIN courses c ON c.id=d.course_id
                       WHERE c.status='published' ORDER BY d.id""")
        question_rows = q_all(db, """SELECT q.knowledge_lesson_id lesson_id,q.content,q.option_a,q.option_b,
                     q.option_c,q.option_d,q.correct_answer,q.explanation, z.chapter_id
                     FROM questions q JOIN quizzes z ON z.id=q.quiz_id JOIN courses c ON c.id=z.course_id
                     WHERE c.status='published' AND q.knowledge_lesson_id IS NOT NULL
                     ORDER BY z.chapter_id IS NULL,q.id DESC""")
    questions = defaultdict(list)
    for item in question_rows:
        if item["explanation"] and item["content"] not in {q["content"] for q in questions[item["lesson_id"]]}:
            questions[item["lesson_id"]].append(item)
    by_id = {}
    for c in courses:
        group = [l for l in lessons if l["course_id"] == c["id"]]
        matches = {(l["chapter_no"], l["seq"]):l for l in authored.pop(c["slug"])}
        for l in group:
            original = matches.pop((l["chapter_no"], l["seq"]))
            if original["title"] != l["title"] or l["chapter_name"] != original["chapter_name"]:
                raise ValueError(("Renamed lesson", l["title"]))
            candidates = questions[l["id"]]
            # Avoid an item needing another transcript. Prefer the cue from the video
            # included in the new booklet, or an item whose question supplies context.
            usable = [q for q in candidates if "______" not in q["content"] and
                      not re.search(r"theo đoạn nghe|in the (audio|recording)",q["content"],re.I)]
            if not usable:
                raise ValueError(l)
            item = usable[0]
            l.update({k:original[k] for k in ("key","rule","passage","term","gap","question","answer","task",
                                            "model","objective","example","analysis")})
            l["quiz"] = dict(prompt=item["content"],
                             choices=[item["option_"+letter] for letter in "abcd"],
                             correct=item["correct_answer"], why=item["explanation"])
            by_id[l["id"]] = l
        if matches:
            raise ValueError(matches.keys())
        c["chapters"] = [dict(no=no, name=items[0]["chapter_name"], lessons=items)
                         for no, group in groupby(group, key=lambda l:l["chapter_no"])
                         if (items := list(group))]
        c["project"] = dict(projects.pop(c["slug"]), objective=original["project"])
        c["intro"] = c["description"].split("\n\nBài thực hành tổng hợp")[0]
    if authored or projects:
        raise ValueError("Missing courses")
    for d in documents:
        d["kind"] = ("lesson" if d["lesson_id"] else
                     "project" if d["title"].startswith("Dự án tổng hợp") else
                     "workbook" if d["title"].startswith("Sổ luyện tập") else "handbook")
        if d["status"] != "indexed" or d["file_type"] != "pdf":
            raise ValueError(d)
        if Path(d["file_path"]).parent == OUTPUT:
            raise ValueError("Already revised. Retain the original plan to verify the release.")
        if d["lesson_id"]:
            d["old_url"] = by_id[d["lesson_id"]]["document_url"]
    if len(by_id) != 254 or len(documents) != 304 or sorted(d["lesson_id"] for d in documents if d["lesson_id"]) != sorted(by_id):
        raise ValueError("The inventory changed")
    WORK.mkdir(exist_ok=True,parents=True)
    (WORK/"plan.json").write_text(json.dumps(dict(courses=courses,documents=documents),ensure_ascii=False),encoding="utf8")
    print("Plan",len(courses),len(lessons),len(documents),flush=True)


def normalize(s):
    import unicodedata
    return re.sub(r"[\W_]+","",unicodedata.normalize("NFC", s).casefold())


def merge():
    data = json.loads((WORK/"plan.json").read_text(encoding="utf8"))
    outline = json.loads((WORK/"outlines.json").read_text(encoding="utf8"))
    courses = {c["id"]:c for c in data["courses"]}
    items = {l["id"]:l for c in courses.values() for ch in c["chapters"] for l in ch["lessons"]}
    OUTPUT.mkdir(exist_ok=True,parents=True)
    result = []
    for d in data["documents"]:
        course = courses[d["course_id"]]
        old = PdfReader(d["file_path"])
        section = outline[str(d["id"])]
        content = PdfReader(WORK/"rendered"/f"{d['id']}.pdf")
        count = len(content.pages)
        if count != len(section) or len(old.pages) != d["pages"]:
            raise ValueError(("Page count", d["id"], count, len(section), len(old.pages)))
        extracted = [p.extract_text() for p in content.pages]
        if any(len(normalize(t)) < 160 or "\ufffd" in t for t in extracted):
            raise ValueError(("Unreadable page",d["id"]))
        lesson = items.get(d["lesson_id"])
        if lesson:
            for field in ("title","objective","example","passage","model","analysis"):
                if normalize(lesson[field]) not in normalize(" ".join(extracted)):
                    raise ValueError((d["id"],field))
        if d["kind"] in ("handbook","workbook"):
            for ch in course["chapters"]:
                for item in ch["lessons"]:
                    if not any(normalize(item["title"]) in normalize(t) for t in extracted):
                        raise ValueError(("Missing lesson",d["id"],item["id"]))
        target = OUTPUT / (Path(d["filename"]).stem + ".pdf")
        if any(doc["target"] == target.name for doc in result):
            raise ValueError(("File name collision",target.name))
        writer = PdfWriter()
        writer.append(content, import_outline=False)
        writer.append(old, import_outline=False)
        for n, title in enumerate(section):
            writer.add_outline_item(title,n)
        writer.add_outline_item("Phụ lục · Tài liệu đã phát hành",count)
        label = (lesson or d)["title"]
        writer.add_metadata({"/Title":label,"/Author":"StudyOnline","/Subject":course["title"],
                             "/Keywords":"tiếng Anh, bài giảng, luyện tập, StudyOnline"})
        with target.open("wb") as out:
            writer.write(out)
        if len(PdfReader(target).pages) != d["pages"] + count:
            raise ValueError(target)
        # Index authoritative teaching and model answers. Worksheets without answers
        # and directions on how to use the booklet stay out of retrieval.
        pages = ([(1,extracted[0]),(3,extracted[2])]
                 if lesson else [(n+1,t) for n,t in enumerate(extracted) if n>0])
        chunks = text_splitter.split_pages(pages)
        if not chunks:
            raise ValueError(target)
        result.append(dict(d, target=target.name, title=label if lesson else d["title"],
                           added=count,chunks=chunks,digest=sha256(target.read_bytes()).hexdigest()))
    parts = [c for d in result for c in d["chunks"]]
    print("Rendered",len(result),"PDF files, new pages",sum(d["added"] for d in result),
          "chunks to index",len(parts),flush=True)
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    for start in range(0,len(parts),256):
        batch = parts[start:start+256]
        for chunk, vector in zip(batch,embeddings.embed_texts([c["text"] for c in batch]),strict=True):
            chunk["vector"] = vector
    with gzip.open(INDEX,"wt",encoding="utf8") as stream:
        json.dump(result,stream,ensure_ascii=False,allow_nan=False)
    print("Index ready",flush=True)


def move_saved_sources(db, offsets):
    changed = 0
    for m in q_all(db,"SELECT id,sources FROM ai_messages WHERE sources IS NOT NULL FOR UPDATE"):
        payload = json.loads(m["sources"]) if isinstance(m["sources"],str) else m["sources"]
        sources = payload.get("sources", []) if isinstance(payload, dict) else payload
        touched = False
        if not isinstance(sources,list):
            raise ValueError(("Invalid source list",m["id"]))
        for source in sources:
            offset = offsets.get(source.get("document_id"))
            page = source.get("page")
            if offset and isinstance(page,int) and 1 <= page <= offset[0]:
                source["page"] += offset[1]
                touched = True
        if touched:
            db.execute(text("UPDATE ai_messages SET sources=:sources WHERE id=:id"),
                       dict(sources=json.dumps(payload,ensure_ascii=False),id=m["id"]))
            changed += 1
    return changed


def install(commit):
    with gzip.open(INDEX,"rt",encoding="utf8") as stream:
        docs = json.load(stream)
    with engine.begin() as db:
        backup = {"documents":[],"lessons":[],"chunks":[]}
        offsets = {}
        for d in docs:
            dest = OUTPUT / d["target"]
            if sha256(dest.read_bytes()).hexdigest() != d["digest"]:
                raise ValueError(dest)
            current = q_one(db,"SELECT * FROM documents WHERE id=:id FOR UPDATE",id=d["id"])
            for k in ("file_path","pages","chunk_count","status","course_id","lesson_id"):
                if d[k] != current[k]:
                    raise ValueError(("Document changed",d["id"],k))
            backup["documents"].append(current)
            rows = q_all(db,"SELECT id,chunk_index,page FROM document_chunks WHERE document_id=:id ORDER BY chunk_index",
                         id=d["id"])
            if len(rows) != d["chunk_count"] or [c["chunk_index"] for c in rows] != list(range(len(rows))):
                raise ValueError(("Document index changed",d["id"]))
            backup["chunks"].extend(rows)
            # Existing chunk ids and ordering are stable. Their page references
            # point to the identical text in the appendix.
            db.execute(text("""UPDATE document_chunks SET chunk_index=chunk_index+:extra,page=page+:add
                         WHERE document_id=:id ORDER BY chunk_index DESC"""),
                       dict(add=d["added"],extra=len(d["chunks"]),id=d["id"]))
            db.execute(text("""INSERT INTO document_chunks(document_id,course_id,lesson_id,chunk_index,page,content,
                         embedding,token_count) VALUES (:doc,:course,:lesson,:idx,:page,:content,:vector,:tokens)"""),
                       [dict(doc=d["id"],course=d["course_id"],lesson=d["lesson_id"],idx=c["index"],
                             page=c["page"],content=c["text"],vector=json.dumps(c["vector"]),
                             tokens=text_splitter.approx_tokens(c["text"])) for c in d["chunks"]])
            dest_url = f"/uploads/documents/{FOLDER}/{dest.name}"
            db.execute(text("""UPDATE documents SET file_path=:path,filename=:file,pages=:pages,
                         chunk_count=:count WHERE id=:id"""),
                       dict(path=str(dest),file=dest.name,pages=d["pages"]+d["added"],
                            count=len(rows)+len(d["chunks"]),id=d["id"]))
            offsets[d["id"]] = d["pages"],d["added"]
            if d["lesson_id"]:
                current = q_one(db,"SELECT id,document_url FROM lessons WHERE id=:id FOR UPDATE",id=d["lesson_id"])
                if current["document_url"] != d["old_url"]:
                    raise ValueError(("Lesson changed",d["lesson_id"]))
                backup["lessons"].append(current)
                db.execute(text("UPDATE lessons SET document_url=:pdf WHERE id=:id"),
                           dict(pdf=dest_url,id=d["lesson_id"]))
        backup["sources"] = q_all(db,"SELECT id,sources FROM ai_messages WHERE sources IS NOT NULL FOR UPDATE")
        changed = move_saved_sources(db,offsets)
        if commit:
            path = WORK/"previous-release.json.gz"
            with gzip.open(path,"xt",encoding="utf8") as stream:
                json.dump(backup,stream,ensure_ascii=False,default=str)
        else:
            db.rollback()
        print("Installed" if commit else "Dry run",len(docs),"PDFs, updated citations",changed,flush=True)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("action", choices=("plan","merge","check","apply"))
    args = p.parse_args()
    if args.action == "plan":
        make_plan()
    elif args.action == "merge":
        merge()
    else:
        install(args.action=="apply")
