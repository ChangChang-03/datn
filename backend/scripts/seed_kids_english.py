"""Install the children's curriculum and consolidate its two earlier courses."""

from sqlalchemy import text

from app.core.database import q_all, q_one
from app.services.analytics_service import normalize_topic
from app.services.kids_english import AUDIENCE, CHAPTERS, DESCRIPTION, SLUG, TITLE

LEGACY_SLUGS = ("lam-quen-tieng-anh", "tu-vung-phat-am-tre-em")
COURSE_LINKS = (
    "ai_conversations", "chapters", "course_topics", "document_chunks", "documents",
    "enrollments", "knowledge_study_checkpoints", "payments", "quizzes", "recommendations",
)


def run(db, sql, **params):
    return db.execute(text(sql), params)


def move_course(db, source, target):
    ids = dict(source=source, target=target)

    # Preserve the earliest enrollment when a learner joined both courses.
    run(db, """UPDATE enrollments keep_row JOIN enrollments old_row ON old_row.user_id=keep_row.user_id
        SET keep_row.enroll_date=LEAST(keep_row.enroll_date,old_row.enroll_date)
        WHERE keep_row.course_id=:target AND old_row.course_id=:source""", **ids)
    run(db, """DELETE old_row FROM enrollments old_row JOIN enrollments keep_row
        ON keep_row.user_id=old_row.user_id AND keep_row.course_id=:target
        WHERE old_row.course_id=:source""", **ids)

    # Keep both topic IDs so question and checkpoint references keep working.
    topics = q_all(db, """SELECT old_topic.id,old_topic.name FROM course_topics old_topic
        JOIN course_topics keep_topic ON keep_topic.normalized_name=old_topic.normalized_name
        WHERE old_topic.course_id=:source AND keep_topic.course_id=:target""", **ids)
    for topic in topics:
        suffix = f" ({topic['id']})"
        name = topic["name"][:100 - len(suffix)] + suffix
        run(db, "UPDATE course_topics SET name=:name,normalized_name=:key WHERE id=:id",
            name=name, key=normalize_topic(name), id=topic["id"])

    for table in COURSE_LINKS:
        run(db, f"UPDATE {table} SET course_id=:target WHERE course_id=:source", **ids)

    # Analytics is a cache of lesson progress and quiz results, which keep their IDs.
    run(db, "DELETE FROM learning_analytics WHERE course_id IN (:source,:target)", **ids)
    run(db, "DELETE FROM courses WHERE id=:source", **ids)


PICTURE_QUIZ_CHAPTER = "Trò chơi ôn tập"
PICTURE_QUESTIONS = (
    ("cat", ("cat", "dog", "rabbit")),
    ("duck", ("rabbit", "duck", "dog")),
    ("apple", ("milk", "bread", "apple")),
    ("banana", ("banana", "apple", "bread")),
    ("milk", ("bread", "milk", "banana")),
    ("bus", ("bike", "train", "bus")),
    ("train", ("train", "boat", "bike")),
    ("boat", ("bus", "boat", "train")),
)


def install_picture_quiz(db, course_id):
    """Create the picture quiz once, guarding the chapter's existing review."""
    chapter_id = q_one(db, """SELECT id FROM chapters
        WHERE course_id=:course AND chapter_name=:name ORDER BY id LIMIT 1 FOR UPDATE""",
        course=course_id, name=PICTURE_QUIZ_CHAPTER)
    if not chapter_id:
        return None
    chapter_id = chapter_id["id"]
    quiz = q_one(db, "SELECT id FROM quizzes WHERE chapter_id=:id", id=chapter_id)
    if quiz:
        return quiz["id"]

    quiz_id = run(db, """INSERT INTO quizzes (course_id,chapter_id,title,description)
        VALUES (:course,:chapter,:title,:description)""",
        course=course_id, chapter=chapter_id, title="Nghe và chọn hình",
        description="Quiz hình ảnh cho bé 3–5 tuổi. Nghe tên tiếng Anh và chọn một trong ba hình.").lastrowid
    for position, (word, choices) in enumerate(PICTURE_QUESTIONS, 1):
        run(db, """INSERT INTO questions
            (quiz_id,content,option_a,option_b,option_c,option_d,correct_answer,order_index)
            VALUES (:quiz,:word,:a,:b,:c,'',:correct,:position)""",
            quiz=quiz_id, word=word, a=choices[0], b=choices[1], c=choices[2],
            correct="ABC"[choices.index(word)], position=position)
    return quiz_id


def install_kids_course(db, *, category_id, teacher_id, thumbnail):
    # Lock the category before looking up course rows so concurrent seed runs serialize.
    q_one(db, "SELECT id FROM course_categories WHERE id=:id FOR UPDATE", id=category_id)
    courses = {
        row["slug"]: row["id"] for row in q_all(db, """SELECT id,slug FROM courses
            WHERE slug IN (:new,:first,:second) FOR UPDATE""",
            new=SLUG, first=LEGACY_SLUGS[0], second=LEGACY_SLUGS[1])
    }
    course_id = courses.get(SLUG) or next((courses[s] for s in LEGACY_SLUGS if s in courses), None)
    created = course_id is None
    details = dict(title=TITLE, slug=SLUG, description=DESCRIPTION, audience=AUDIENCE, category=category_id)
    if created:
        course_id = run(db, """INSERT INTO courses
            (teacher_id,category_id,title,slug,audience,description,thumbnail,price,level,status)
            VALUES (:teacher,:category,:title,:slug,:audience,:description,:thumbnail,0,'beginner','published')""",
            teacher=teacher_id, thumbnail=thumbnail, **details).lastrowid
    elif SLUG not in courses:
        run(db, """UPDATE courses SET title=:title,slug=:slug,description=:description,
            audience=:audience,category_id=:category WHERE id=:id""", id=course_id, **details)

    for slug in LEGACY_SLUGS:
        if slug in courses and courses[slug] != course_id:
            move_course(db, courses[slug], course_id)

    for chapter_order, (chapter, old_name, lessons) in enumerate(CHAPTERS, 1):
        row = q_one(db, """SELECT id FROM chapters WHERE course_id=:course
            AND chapter_name IN (:name,:old) ORDER BY chapter_name=:name DESC,id LIMIT 1""",
            course=course_id, name=chapter, old=old_name)
        if row:
            chapter_id = row["id"]
            run(db, "UPDATE chapters SET chapter_name=:name,order_index=:idx WHERE id=:id",
                name=chapter, idx=chapter_order, id=chapter_id)
        else:
            chapter_id = run(db, """INSERT INTO chapters (course_id,chapter_name,order_index)
                VALUES (:course,:name,:idx)""", course=course_id, name=chapter, idx=chapter_order).lastrowid

        for lesson_order, (title, description, _, _) in enumerate(lessons, 1):
            row = q_one(db, "SELECT id FROM lessons WHERE chapter_id=:chapter AND title=:title ORDER BY id LIMIT 1",
                        chapter=chapter_id, title=title)
            if row:
                run(db, "UPDATE lessons SET order_index=:idx WHERE id=:id",
                    idx=lesson_order, id=row["id"])
            else:
                run(db, """INSERT INTO lessons (chapter_id,title,description,order_index,is_free,status)
                    VALUES (:chapter,:title,:description,:idx,:preview,'published')""",
                    chapter=chapter_id, title=title, description=description, idx=lesson_order,
                    preview=int(chapter_order == 1 and lesson_order == 1))
    install_picture_quiz(db, course_id)
    return course_id, created
