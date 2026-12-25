"""Atomic catalog expansion. Run in backend/ after render, notes, prepare_docs and check_media."""
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
import argparse
import gzip
import json

from catalog import PDFS, VIDEOS, FOLDER, WORK, engine, plan
from prepare_docs import INDEX
from seed_course_tracks import add_quiz, q_one, q_scalar, run, store_document, text_splitter
from student_catalog import backup
from app.services.student_tracks import lesson_skill


def check_files(rows):
    if len(rows) != 254 or len({r["key"] for r in rows}) != len(rows):
        raise ValueError("Incomplete plan")
    if rows != json.loads((WORK/"plan.json").read_text(encoding="utf8")):
        raise ValueError("Plan changed since PDF generation")
    media = json.loads((WORK/"checked.json").read_text())
    with gzip.open(INDEX, "rt", encoding="utf8") as stream:
        docs = json.load(stream)
    for r in rows:
        key = r["key"]
        file = (VIDEOS/(key+".mp4")).stat()
        item = media[key]
        if (file.st_mtime_ns, file.st_size) != (item["mtime"], item["size"]):
            raise ValueError("Recheck changed video "+key)
        r.update(seconds=item["duration"], video=f"/uploads/videos/{FOLDER}/{key}.mp4",
                 pdf=f"/uploads/documents/{FOLDER}/{key}.pdf")
    for key in {*media, *(r["slug"] for r in rows)}:
        path = PDFS/(key+".pdf")
        if sha256(path.read_bytes()).hexdigest() != docs[key]["digest"]:
            raise ValueError("Changed PDF "+key)
        docs[key]["path"] = path
    return docs


def add_document(db, c, lid, title, doc):
    store_document(db, c["id"], c["teacher_id"], lid, title, (doc["path"],doc["pages"],doc["chunks"]))


def update_lesson(db, c, r, doc):
    old = q_one(db, """SELECT l.*,d.id doc,d.chunk_count FROM lessons l
           JOIN chapters ch ON ch.id=l.chapter_id JOIN documents d ON d.lesson_id=l.id
           WHERE l.id=:lid AND ch.course_id=:cid AND d.course_id=:cid FOR UPDATE""", lid=r["id"], cid=c["id"])
    if not old or old["doc"] != doc["doc"] or old["chunk_count"] != doc["start"] or old["document_url"] != doc["old"]:
        raise ValueError("Changed document "+r["key"])
    if any(old[k] != r[k] for k in ("title","description","video_url","duration")) or old["status"] != "published":
        raise ValueError("Changed lesson "+r["key"])
    description = old["description"] + "\n\nLuyện thêm trong video\n" + r["question"] + "\n" + r["task"]
    run(db, """UPDATE lessons SET video_url=:video,duration=:seconds,document_url=:pdf,
           description=:description WHERE id=:lid""", video=r["video"],seconds=r["seconds"],pdf=r["pdf"],
           description=description,lid=r["id"])
    run(db, """UPDATE documents SET file_path=:path,filename=:name,pages=:pages,
           chunk_count=chunk_count+:added WHERE id=:doc""", path=str(doc["path"]), name=doc["path"].name,
           pages=doc["pages"], added=len(doc["chunks"]), doc=doc["doc"])
    for part in doc["chunks"]:
        run(db, """INSERT INTO document_chunks
            (document_id,course_id,lesson_id,chunk_index,page,content,embedding,token_count)
            VALUES (:doc,:cid,:lid,:idx,:page,:content,:embedding,:tokens)""",
            doc=doc["doc"],cid=c["id"],lid=r["id"],idx=doc["start"]+part["index"],
            page=part["page"], content=part["text"], embedding=json.dumps(part["vector"]),
            tokens=text_splitter.approx_tokens(part["text"]))


def add_chapter(db, c, pair, terms, docs, previous):
    first = pair[0]
    name = first["chapter_name"]
    cid = c["id"]
    chapter = run(db, """INSERT INTO chapters(course_id,chapter_name,order_index)
                      VALUES(:cid,:name,:idx)""",cid=cid,name=name,idx=first["chapter_no"]).lastrowid
    entries = []
    for r in pair:
        lesson = dict(slug=c["slug"], chapter_order=r["chapter_no"], lesson_order=r["seq"])
        if lesson_skill(lesson) != dict(V="vocabulary",R="reading",L="listening",G="grammar")[r["skill"]]:
            raise ValueError("Skill map mismatch "+r["key"])
        description = (r["rule"] + "\n\nNối tiếp bài “" + previous + "”\n"
                       "Nghe lần đầu và trả lời câu hỏi trước khi xem bản chép lời.\n" + r["question"] +
                       "\n\nThực hành\n" + r["task"] + "\n\nĐối chiếu lời giải và câu trả lời mẫu ở trang 2 của phiếu học.")
        lid = run(db, """INSERT INTO lessons(chapter_id,title,description,video_url,document_url,
                   duration,order_index,is_free,status) VALUES(:ch,:title,:description,:video,:pdf,
                   :seconds,:seq,:free,'published')""",ch=chapter,title=r["title"],description=description,
                   video=r["video"],pdf=r["pdf"],seconds=r["seconds"],seq=r["seq"],free=int(not c["price"])).lastrowid
        add_document(db,c,lid,"Phiếu học · "+r["title"],docs[r["key"]])
        entries.append(([r["passage"]+"\n\n"+r["question"],*r["options"],r["why"]],lid))
        others = [t for t in terms if t.casefold() != r["term"].casefold()][:3]
        entries.append((["Điền đúng cụm từ trong đoạn luyện của bài “"+r["title"]+"”.\n"+r["gap"],
                         r["term"],*others,r["rule"]+" "+r["passage"]],lid))
        previous = r["title"]
    add_quiz(db,cid,"Ôn tập chương · "+name,entries,
             "Đọc tình huống, chọn đáp án và khôi phục lời thoại đã học.",
             "advanced" if c["slug"]=="tieng-anh-thuc-hanh" else c["level"],chapter)


def install(db, rows, docs):
    groups = defaultdict(list)
    for r in rows:
        groups[r["slug"]].append(r)
    if len(groups) != 23:
        raise ValueError("Unexpected courses")
    for slug, group in groups.items():
        c = q_one(db, "SELECT * FROM courses WHERE slug=:slug AND status='published' FOR UPDATE",slug=slug)
        original = [r for r in group if "id" in r]
        new = [r for r in group if "id" not in r]
        if not c or len(new)!=6 or c["title"]!=group[0]["course"]:
            raise ValueError(slug)
        cid = c["id"]
        start = original[-1]["chapter_no"]
        if q_scalar(db, "SELECT MAX(order_index) FROM chapters WHERE course_id=:id",id=cid) != start:
            raise ValueError("Changed chapter order "+slug)
        for r in original:
            update_lesson(db,c,r,docs[r["key"]])
        terms = [r["term"] for r in new]
        if len(set(terms)) != 6:
            raise ValueError(slug)
        previous = original[-1]["title"]
        for pos, (chapter, items) in enumerate(groupby(new, lambda r:r["chapter_no"]),1):
            pair = list(items)
            if chapter != start+pos or [r["seq"] for r in pair] != [1,2]:
                raise ValueError(slug)
            add_chapter(db,c,pair,terms,docs,previous)
            previous = pair[-1]["title"]
        add_document(db,c,None,"Dự án tổng hợp · "+c["title"],docs[slug])
        intro = c["description"].replace(" Hai bài luyện chương và một bài kiểm tra tổng hợp.", "")
        run(db,"UPDATE courses SET description=:intro WHERE id=:id",id=cid,
            intro=intro+"\n\nBài thực hành tổng hợp · "+new[0]["project"])
        stats = q_one(db, """SELECT COUNT(DISTINCT ch.id) chapters, COUNT(l.id) lessons,
            SUM(l.duration) seconds FROM chapters ch JOIN lessons l ON ch.id=l.chapter_id
            WHERE ch.course_id=:id AND l.status='published'""",id=cid)
        if (stats["chapters"],stats["lessons"],stats["seconds"]) != (start+3,len(group),sum(r["seconds"] for r in group)):
            raise ValueError((slug,stats))
        print(slug,stats,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply",action="store_true")
    args = parser.parse_args()
    rows = plan()
    with engine.begin() as db:
        urls = set(db.exec_driver_sql("SELECT video_url FROM lessons WHERE video_url IS NOT NULL").scalars())
        expected = {f"/uploads/videos/{FOLDER}/{r['key']}.mp4" for r in rows}
        if expected <= urls:
            print("Already installed")
        else:
            if urls & expected:
                raise ValueError("Partially installed. Check current catalog.")
            docs = check_files(rows)
            if args.apply:
                backup(db)
            install(db,rows,docs)
            if not args.apply:
                db.rollback()
                print("Dry run rolled back")
