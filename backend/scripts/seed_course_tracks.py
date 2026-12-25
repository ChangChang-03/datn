"""Install five English school and exam tracks in the existing course catalog."""
import argparse
import gzip
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.ai.rag import document_loader, embeddings, text_splitter
from app.core.config import settings
from app.core.database import engine, q_all, q_one, q_scalar

CONTENT = Path(__file__).with_name("course_tracks")
UPLOADS = Path(settings.upload_dir).resolve()
FOLDER = "chuong-trinh-tieng-anh"
OLD_TITLES = {
    "tieng-anh-tieu-hoc": "Tiếng Anh tiểu học (lớp 1–5)",
    "tieng-anh-thcs": "Tiếng Anh THCS (lớp 6–9)",
    "tieng-anh-thpt": "Tiếng Anh THPT (lớp 10–12)",
    "luyen-toeic": "Luyện TOEIC Nghe và Đọc",
    "luyen-ielts": "Luyện IELTS Viết và Nói",
}


def run(db, sql, **params):
    return db.execute(text(sql), params)


def load_tracks(slugs=None):
    for slug in OLD_TITLES if slugs is None else slugs:
        lines = (CONTENT / f"{slug}.txt").read_text(encoding="utf-8").splitlines()
        group, title, level, audience, description = lines[0].split(" | ")
        course = dict(slug=slug, group=group, title=title, level=level, audience=audience,
                      description=description, chapters=[], final=[])
        chapter = lesson = None
        for line in filter(str.strip, lines[1:]):
            if line.startswith("# "):
                title = line[2:]
                lesson = None
                chapter = None if title == "@final" else {"title": title, "lessons": []}
                if chapter:
                    course["chapters"].append(chapter)
            elif line.startswith("## "):
                title, rule, example, practice, answer = line[3:].split(" | ")
                key = f"{slug}-{len(course['chapters']):02d}-{len(chapter['lessons']) + 1:02d}"
                lesson = dict(key=key, title=title, rule=rule, example=example, practice=practice, answer=answer,
                              questions=[], transcript="")
                chapter["lessons"].append(lesson)
            elif line.startswith("~ "):
                lesson["transcript"] = line[2:]
            elif line.startswith("? "):
                item = line[2:].split(" | ")
                if len(item) != 6 or len(set(item[1:5])) != 4:
                    raise ValueError(f"Invalid assessment item in {slug}: {line}")
                (lesson["questions"] if lesson else course["final"]).append(item)
            else:
                raise ValueError(f"Unexpected curriculum line in {slug}: {line}")
        if len(course["final"]) < 5 or not all(
                len(ch["lessons"]) >= 2 and all(l["questions"] for l in ch["lessons"]) for ch in course["chapters"]):
            raise ValueError(f"Incomplete curriculum in {slug}")
        yield course


def copy_media(tracks, staging):
    """Stage only validated course resources; leave already attached source files intact."""
    manifest = json_manifest(staging)
    pdf_dir = UPLOADS / "documents" / FOLDER
    video_dir = UPLOADS / "videos" / FOLDER
    pdf_dir.mkdir(parents=True, exist_ok=True)
    video_dir.mkdir(parents=True, exist_ok=True)
    pending = []
    prepared = {}
    for track in tracks:
        lessons = [l for chapter in track["chapters"] for l in chapter["lessons"]]
        keys = [l["key"] for l in lessons] + [track["slug"]]
        for key in keys:
            source = staging / "documents" / f"{key}.pdf"
            target = pdf_dir / source.name
            pages, count = document_loader.extract(str(source), "pdf")
            if not pages or not count:
                raise ValueError(f"Missing readable document: {source.name}")
            chunks = text_splitter.split_pages(pages) if key != track["slug"] else []
            prepared[key] = (target, count, chunks)
            pending.extend(chunks)
            if not target.exists():
                shutil.copy2(source, target)
            elif source.read_bytes() != target.read_bytes():
                raise FileExistsError(target)
        for l in lessons:
            if l["transcript"]:
                source = staging / "videos" / f"{l['key']}.mp4"
                target = video_dir / source.name
                if source.stat().st_size < 10000 or not manifest.get(l["key"]):
                    raise ValueError(f"Missing listening track: {source.name}")
                if not target.exists():
                    shutil.copy2(source, target)
                elif source.read_bytes() != target.read_bytes():
                    raise FileExistsError(target)
    vectors = embeddings.embed_texts([chunk["text"] for chunk in pending])
    for item, vector in zip(pending, vectors, strict=True):
        item["vector"] = vector
    return prepared, manifest


def json_manifest(staging):
    return json.loads((staging / "video-durations.json").read_text(encoding="utf-8"))


def store_document(db, course, teacher, lesson, title, document):
    path, pages, chunks = document
    doc = run(db, """INSERT INTO documents
        (course_id, lesson_id, uploaded_by, title, filename, file_path, file_type, status, pages, chunk_count)
        VALUES (:course,:lesson,:teacher,:title,:filename,:path,'pdf','indexed',:pages,:count)""",
        course=course, lesson=lesson, teacher=teacher, title=title, filename=path.name, path=str(path),
        pages=pages, count=len(chunks)).lastrowid
    if chunks:
        db.execute(text("""INSERT INTO document_chunks
            (document_id, course_id, lesson_id, chunk_index, page, content, embedding, token_count)
            VALUES (:doc,:course,:lesson,:idx,:page,:content,:vector,:tokens)"""),
            [dict(doc=doc,course=course,lesson=lesson,idx=c["index"],page=c["page"],content=c["text"],
                  vector=json.dumps(c["vector"]),tokens=text_splitter.approx_tokens(c["text"])) for c in chunks])


def add_quiz(db, course, title, entries, explanation, level, chapter=None):
    quiz = run(db, """INSERT INTO quizzes (course_id,chapter_id,title,description,passing_score)
        VALUES (:course,:chapter,:title,:description,70)""",
        course=course, chapter=chapter, title=title, description=explanation).lastrowid
    difficulty = dict(beginner="easy", intermediate="medium", advanced="hard")[level]
    for index,(item,lesson) in enumerate(entries):
        prompt,correct,a,b,c,reason=item
        options=[a,b,c]
        position=(quiz+index)%4
        options.insert(position,correct)
        run(db, """INSERT INTO questions
            (quiz_id,content,option_a,option_b,option_c,option_d,correct_answer,explanation,
             difficulty,knowledge_chapter_id,knowledge_lesson_id,order_index)
            VALUES (:quiz,:prompt,:a,:b,:c,:d,:answer,:reason,:difficulty,:chapter,:lesson,:ord)""",
            quiz=quiz,prompt=prompt,a=options[0],b=options[1],c=options[2],d=options[3],
            answer="ABCD"[position],reason=reason,difficulty=difficulty,chapter=chapter,lesson=lesson,ord=index+1)


def seed_content(db, course, teacher, track, media, durations, moved_lessons=None):
    moved_lessons = moved_lessons or {}
    exam = track["group"] == "luyen-thi"
    for order, item in enumerate(track["chapters"], 1):
        title=item["title"]
        chapter=run(db, """INSERT INTO chapters (course_id,chapter_name,order_index)
            VALUES (:course,:title,:idx)""",course=course,title=title,idx=order).lastrowid
        entries=[]
        for index, lesson in enumerate(item["lessons"], 1):
            key=lesson["key"]
            description=(f"{lesson['rule']}\n\nVí dụ: {lesson['example']}\n\n"
                         f"Thực hành: {lesson['practice']}")
            if key in media:
                description += "\n\nXem mẫu và đáp án trong PDF."
            else:
                description += f"\n\nĐáp án mẫu: {lesson['answer']}"
                if lesson["transcript"]:
                    description += f"\n\nBản chép lời: {lesson['transcript']}"
            values = dict(
                chapter=chapter, title=lesson["title"], description=description,
                document=f"/uploads/documents/{FOLDER}/{key}.pdf" if key in media else None,
                video=f"/uploads/videos/{FOLDER}/{key}.mp4" if key in durations else None,
                duration=durations.get(key,0), idx=index, preview=int(order==1 and index==1),
            )
            lesson_id = moved_lessons.get(lesson["title"])
            if lesson_id is None:
                lesson_id=run(db, """INSERT INTO lessons (chapter_id,title,description,document_url,
                    video_url,duration,order_index,is_free,status)
                    VALUES (:chapter,:title,:description,:document,:video,:duration,:idx,:preview,'published')""",
                    **values).lastrowid
            else:
                run(db, """UPDATE lessons SET chapter_id=:chapter,title=:title,description=:description,
                    document_url=:document,video_url=:video,duration=:duration,order_index=:idx,
                    is_free=:preview,status='published' WHERE id=:id""", id=lesson_id, **values)
            if key in media:
                store_document(db,course,teacher,lesson_id,f"Phiếu học · {lesson['title']}",media[key])
            entries.extend((question,lesson_id) for question in lesson["questions"])
        hint="Chọn đáp án phù hợp và kiểm tra phần giải thích."
        if exam and order==1:
            hint="Nghe hai bài trong chương trước khi trả lời. Bạn có thể mở bài nghe ở một thẻ khác."
        elif exam and order>=3:
            hint="Câu hỏi kiểm tra cách làm bài. Thực hành nói hoặc viết và tự đối chiếu tiêu chí trong PDF."
        add_quiz(db,course,f"Luyện chương · {title}",entries,hint,track["level"],chapter)
    add_quiz(db,course,f"Kiểm tra cuối khóa · {track['title']}",
             [(q,None) for q in track["final"]],"Chọn đáp án phù hợp nhất cho từng tình huống mới.",track["level"])
    if track["slug"] in media:
        store_document(db,course,teacher,None,f"Tài liệu toàn khóa · {track['title']}",media[track["slug"]])


def backup_starter(db, existing, path):
    course=existing["id"]
    # Preserve any learner work created after the starter catalog was first published.
    checks={
        "tiến độ": """SELECT COUNT(*) FROM lesson_progress lp JOIN lessons l ON l.id=lp.lesson_id
            JOIN chapters ch ON ch.id=l.chapter_id WHERE ch.course_id=:id""",
        "bài kiểm tra": "SELECT COUNT(*) FROM quizzes WHERE course_id=:id",
        "tài liệu": "SELECT COUNT(*) FROM documents WHERE course_id=:id",
        "hội thoại": "SELECT COUNT(*) FROM ai_conversations WHERE course_id=:id",
        "chủ đề": "SELECT COUNT(*) FROM course_topics WHERE course_id=:id",
    }
    for kind, query in checks.items():
        if q_scalar(db,query,id=course):
            raise RuntimeError(f"Khóa {course} đã có {kind}. Dữ liệu cần được kiểm tra trước khi thay chương.")
    chapters=q_all(db,"SELECT * FROM chapters WHERE course_id=:id ORDER BY order_index,id",id=course)
    lessons=q_all(db, """SELECT l.* FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id
        WHERE ch.course_id=:id ORDER BY ch.order_index,l.order_index,l.id""",id=course)
    with gzip.open(path/f"{existing['slug']}.json.gz","wt",encoding="utf-8") as stream:
        json.dump(dict(course=existing,chapters=chapters,lessons=lessons),stream,ensure_ascii=False,default=str)


def install_tracks(db, categories, teacher, *, replace=False, media=None, durations=None,
                   archive=None, tracks=None, moved_lessons=None):
    base=settings.public_base_url.rstrip("/")
    count=0
    for track in load_tracks() if tracks is None else tracks:
        existing=q_one(db,"SELECT * FROM courses WHERE slug=:slug FOR UPDATE",slug=track["slug"])
        if existing and existing["title"]==track["title"]:
            continue
        if existing and not replace:
            continue
        metadata={key:track[key] for key in ("title","slug","audience","description","level")}
        metadata["category"]=categories[track["group"]]
        if existing:
            if existing["title"]!=OLD_TITLES[track["slug"]]:
                raise RuntimeError(f"Course {existing['id']} is not the published starter edition.")
            backup_starter(db,existing,archive)
            course=existing["id"]
            owner=existing["teacher_id"]
            run(db,"DELETE FROM chapters WHERE course_id=:id",id=course)
            run(db, """UPDATE courses SET title=:title, category_id=:category, audience=:audience,
                   description=:description, level=:level WHERE id=:id""",id=course,**metadata)
        else:
            owner=teacher
            thumbnail=f"{base}/uploads/images/english-{track['group']}.png"
            course=run(db, """INSERT INTO courses
                (teacher_id,category_id,title,slug,audience,description,thumbnail,price,level,status)
                VALUES (:teacher,:category,:title,:slug,:audience,:description,:thumbnail,0,:level,'published')""",
                teacher=owner,thumbnail=thumbnail,**metadata).lastrowid
        seed_content(db,course,owner,track,media or {},durations or {},moved_lessons=moved_lessons)
        count+=1
    return count


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replace-current",action="store_true")
    parser.add_argument("--media-dir",type=Path)
    args=parser.parse_args()
    tracks=list(load_tracks())
    media,durations=copy_media(tracks,args.media_dir.resolve()) if args.media_dir else ({},{})
    archive=None
    if args.replace_current:
        archive=Path(os.environ["LOCALAPPDATA"])/"StudyOnline/replaced-course-tracks"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        archive.mkdir(parents=True,exist_ok=False)
    with engine.begin() as db:
        categories={c["slug"]:c["id"] for c in q_all(db,"SELECT id,slug FROM course_categories")}
        teacher=q_one(db,"SELECT teacher_id FROM courses WHERE slug='tieng-anh-thuc-hanh'")
        if not teacher or not all(c["group"] in categories for c in tracks):
            raise RuntimeError("Seed the main English catalog first.")
        count=install_tracks(db,categories,teacher["teacher_id"],replace=args.replace_current,media=media,durations=durations,archive=archive)
    print(f"Installed {count} school and exam tracks. Backup: {archive}")


if __name__=="__main__":
    main()
