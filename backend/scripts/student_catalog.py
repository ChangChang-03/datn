"""Run from backend after rendering PDFs. Default mode validates and rolls back."""
import argparse
import gzip
import json
import shutil
from datetime import datetime
from pathlib import Path
from seed_course_tracks import (run, q_one, q_scalar, engine, UPLOADS, FOLDER, seed_content,
                                load_tracks, document_loader, embeddings, text_splitter)

NEW = {"on-thi-nhap-mon":"luyen-toeic", "ung-tuyen-thuc-tap":"tieng-anh-cong-so",
       "viet-hoc-thuat":"luyen-ielts", "dam-phan-du-an":"tieng-anh-chuyen-nganh"}
REMOVE = ("tieng-anh-tieu-hoc","tieng-anh-thcs","tieng-anh-thpt","giao-tiep-co-ban-tre-em")
TABLES = ("course_categories","courses","chapters","lessons","quizzes","course_topics","questions",
          "documents","document_chunks")


def backup(db):
    folder = Path("data/backups") / datetime.now().strftime("catalog-%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    for table in TABLES:
        rows = [dict(r) for r in db.exec_driver_sql("SELECT * FROM "+table).mappings()]
        path = folder / (table+".json.gz")
        with gzip.open(path,"wt",encoding="utf8") as f:
            json.dump(rows,f,ensure_ascii=False,default=str)
        with gzip.open(path,"rt",encoding="utf8") as f:
            if len(json.load(f)) != len(rows):
                raise RuntimeError(table)
    print("Backup",folder.resolve())


def prepare(tracks):
    media, parts = {}, []
    for track in tracks:
        for chapter in track["chapters"]:
            for lesson in chapter["lessons"]:
                key = lesson["key"]
                source = Path("data/student-catalog")/(key+".pdf")
                target = UPLOADS/"documents"/FOLDER/source.name
                pages,count = document_loader.extract(str(source),"pdf")
                chunks = text_splitter.split_pages(pages)
                if not chunks or count != 1:
                    raise ValueError(source)
                parts.extend(chunks)
                target.parent.mkdir(exist_ok=True,parents=True)
                if target.exists() and target.read_bytes()!=source.read_bytes():
                    raise FileExistsError(target)
                if not target.exists():
                    shutil.copy2(source,target)
                media[key] = target,count,chunks
    if parts:
        for chunk,vector in zip(parts,embeddings.embed_texts([x["text"] for x in parts]),strict=True):
            chunk["vector"]=vector
    return media


def install(db, tracks, media):
    categories = dict(db.exec_driver_sql("SELECT slug,id FROM course_categories").all())
    if "hoc-thuat" not in categories:
        categories["hoc-thuat"]=run(db,"""INSERT INTO course_categories(name,slug,description)
            VALUES ('Tiếng Anh học thuật','hoc-thuat','Đọc tài liệu, tổng hợp nguồn và viết báo cáo đại học.')""").lastrowid
    for slug in REMOVE+("kham-pha-tieng-anh-cung-be",):
        course=q_one(db,"SELECT id FROM courses WHERE slug=:s FOR UPDATE",s=slug)
        if not course:
            continue
        cid=course["id"]
        linked=any(q_scalar(db,"SELECT COUNT(*) FROM "+t+" WHERE course_id=:cid",cid=cid)
                   for t in ("payments","enrollments","ai_conversations","recommendations","learning_analytics","knowledge_study_checkpoints"))
        for sql in ("SELECT 1 FROM lesson_progress p JOIN lessons l ON l.id=p.lesson_id JOIN chapters h ON h.id=l.chapter_id WHERE h.course_id=:cid",
                    "SELECT 1 FROM quiz_attempts a JOIN quizzes q ON q.id=a.quiz_id WHERE q.course_id=:cid",
                    "SELECT 1 FROM results a JOIN quizzes q ON q.id=a.quiz_id WHERE q.course_id=:cid",
                    "SELECT 1 FROM study_checkpoints s JOIN course_topics t ON t.id=s.topic_id WHERE t.course_id=:cid"):
            linked = linked or bool(q_scalar(db,sql+" LIMIT 1",cid=cid))
        if linked:
            run(db,"UPDATE courses SET status='archived' WHERE id=:cid",cid=cid)
            print("Archived",slug)
        else:
            run(db,"DELETE FROM courses WHERE id=:cid",cid=cid)
            print("Removed",slug)
    run(db,"""DELETE FROM course_categories WHERE slug='hoc-sinh'
              AND NOT EXISTS (SELECT 1 FROM courses WHERE category_id=course_categories.id)""")
    run(db,"""UPDATE courses SET audience='Sinh viên từ cơ bản đến nâng cao, học theo từng chặng',
        description='Bắt đầu với chào hỏi và sinh hoạt hằng ngày (chương 1–2), luyện trao đổi độc lập (chương 3–4), rồi đọc và viết lập luận học thuật (chương 5–6).'
        WHERE slug='tieng-anh-thuc-hanh'""")
    for track in tracks:
        slug=track["slug"]
        if q_one(db,"SELECT id FROM courses WHERE slug=:slug FOR UPDATE",slug=slug):
            raise RuntimeError("Duplicate "+slug)
        owner=q_one(db,"""SELECT c.teacher_id,c.thumbnail FROM courses c JOIN users u ON u.id=c.teacher_id
             WHERE c.slug=:slug AND u.role='teacher' AND u.is_active=1""",slug=NEW[slug])
        if not owner:
            raise RuntimeError("No teacher for "+slug)
        cid=run(db,"""INSERT INTO courses(teacher_id,category_id,title,slug,description,audience,thumbnail,price,level,status)
            VALUES(:teacher_id,:category_id,:title,:slug,:description,:audience,:thumbnail,0,:level,'published')""",
            **owner,category_id=categories[track["group"]],**{k:track[k] for k in ("title","slug","description","audience","level")}).lastrowid
        seed_content(db,cid,owner["teacher_id"],dict(track,group="reading"),media,{})
        run(db,"""UPDATE lessons l JOIN chapters h ON h.id=l.chapter_id SET l.is_free=1 WHERE h.course_id=:id""",id=cid)
        print("Created",slug,cid)


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--apply",action="store_true")
    apply=args.parse_args().apply
    with engine.connect() as db:
        existing=set(db.exec_driver_sql("SELECT slug FROM courses").scalars())
    tracks=list(load_tracks([slug for slug in NEW if slug not in existing]))
    media=prepare(tracks)
    with engine.begin() as db:
        if apply:
            backup(db)
        payments=db.exec_driver_sql("SELECT id,course_id,status FROM payments ORDER BY id").all()
        install(db,tracks,media)
        if payments!=db.exec_driver_sql("SELECT id,course_id,status FROM payments ORDER BY id").all():
            raise RuntimeError("Payments changed")
        if not apply:
            db.rollback()
            print("Dry run rolled back")
