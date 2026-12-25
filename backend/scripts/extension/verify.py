"""Read-only audit of catalog, role views and application media links. From backend/."""
import json
from collections import Counter
import subprocess
import sys
from pathlib import Path

from catalog import HERE, plan, engine, player_seconds
from app.core.database import q_one, q_all
from app.routers import courses, lessons, chapters
from app.services.student_tracks import lesson_skill
from app.core.media import protected_path


def unpack(response):
    return json.loads(response.body)["data"]


def inventory(db):
    catalog = unpack(courses.index(id=None, user=None, db=db))
    rows = plan()
    published = {c["slug"]:c for c in catalog}
    assert set(published) == {r["slug"] for r in rows}
    items = q_all(db,"""SELECT l.id,l.title,l.duration,l.document_url,l.video_url,h.order_index chapter_order,
        l.order_index lesson_order,c.slug,d.file_path,d.pages,d.chunk_count,d.status FROM lessons l
        JOIN chapters h ON h.id=l.chapter_id JOIN courses c ON c.id=h.course_id
        LEFT JOIN documents d ON d.lesson_id=l.id WHERE c.status='published' AND l.status='published'""")
    assert len(items)==len(rows)==254
    expected = {r["key"]:r for r in rows}
    for item in items:
        key = Path(item["video_url"]).stem
        row = expected.pop(key)
        assert (item["title"],item["slug"],item["chapter_order"],item["lesson_order"]) == (
            row["title"],row["slug"],row["chapter_no"],row["seq"])
        assert item["duration"] > row.get("duration",0) and item["id"]==row.get("id",item["id"])
        assert item["status"]=="indexed" and item["pages"]>=2 and item["chunk_count"]>0 and lesson_skill(item)
        assert Path(item["file_path"]).samefile(protected_path(item["document_url"]))
        assert player_seconds(Path(protected_path(item["video_url"]))) == item["duration"]
    assert not expected
    broken = q_all(db,"""SELECT d.id FROM documents d JOIN courses c ON c.id=d.course_id
        LEFT JOIN document_chunks k ON k.document_id=d.id WHERE c.status='published'
        GROUP BY d.id,d.chunk_count,d.status HAVING d.status<>'indexed' OR d.chunk_count<>COUNT(k.id)
        OR COUNT(DISTINCT k.chunk_index)<>COUNT(k.id)""")
    assert not broken, broken
    for c in catalog:
        group = [item for item in items if item["slug"]==c["slug"]]
        assert c["chapter_count"] == len(set(r["chapter_order"] for r in group))
        assert c["lesson_count"] == c["document_count"] == len(group)
        assert int(c["video_duration"]) == sum(r["duration"] for r in group)
    questions = q_all(db,"""SELECT q.*,z.chapter_id,l.title,l.video_url FROM questions q
        JOIN quizzes z ON z.id=q.quiz_id JOIN lessons l ON l.id=q.knowledge_lesson_id
        JOIN chapters h ON h.id=l.chapter_id WHERE h.id=z.chapter_id AND q.knowledge_chapter_id=h.id
        AND h.course_id=z.course_id""")
    new = {r["key"]:r for r in rows if "id" not in r}
    count = Counter()
    for q in questions:
        key = Path(q["video_url"]).stem
        if key in new:
            r = new[key]
            answer = q["option_"+q["correct_answer"].lower()]
            assert answer == (r["term"] if "______" in q["content"] else r["options"][0])
            assert len({q["option_"+letter] for letter in "abcd"}) == 4
            count[key] += 1
    assert count==Counter({k:2 for k in new})
    print("Verified",len(catalog),"courses,",len(items),"lessons,",sum(count.values()),"new questions")
    return catalog


def preview(db, catalog):
    # Use real route functions with test role contexts. No session tokens or profile data are saved.
    student = q_one(db,"""SELECT u.id,u.role,u.token_version,c.id course FROM users u
        JOIN enrollments e ON u.id=e.user_id JOIN courses c ON c.id=e.course_id
        WHERE u.role='student' AND u.is_active=1 AND c.status='published' AND c.price=0 LIMIT 1""")
    cid = student.pop("course")
    owner = next(c for c in catalog if c["id"]==cid)["teacher_id"]
    people = [student, q_one(db,"SELECT id,role,token_version FROM users WHERE id=:uid AND is_active=1",uid=owner),
              q_one(db,"SELECT id,role,token_version FROM users WHERE role='admin' AND is_active=1 LIMIT 1")]
    fixtures = []
    for user in people:
        course = unpack(courses.index(id=cid,user=user,db=db))
        assert course["can_access"]
        chapters_list = unpack(chapters.index(id=None,course_id=cid,db=db))
        responses = {"/api/courses":unpack(courses.index(id=None,user=user,db=db)),
                     f"/api/courses?id={cid}":course, f"/api/chapters?course_id={cid}":chapters_list,
                     f"/api/courses/materials?course_id={cid}":unpack(courses.materials(cid,user,db)),
                     "/api/enrollments?ids_only=1":[cid]}
        for ch in chapters_list:
            items = unpack(lessons.index(id=None,chapter_id=ch["id"],user=user,db=db))
            assert all(x["video_src"] and x["document_src"] for x in items)
            responses[f"/api/lessons?chapter_id={ch['id']}"] = items
        lesson = items[-1]
        responses[f"/api/chapters?id={ch['id']}"]=ch
        responses[f"/api/lessons?id={lesson['id']}"]=lesson
        fixtures.append(dict(role=user["role"],id=user["id"],responses=responses,cid=cid,lesson=lesson))
    assert len({f["lesson"]["id"] for f in fixtures})==1
    locked = unpack(lessons.index(id=None,chapter_id=ch["id"],user=None,db=db))
    assert all(l["locked"] and not l["video_src"] and not l["document_src"] for l in locked)
    # Read each chapter as its assigned instructor and keep the signed links in memory only.
    files = []
    for c in catalog:
        owner = q_one(db,"SELECT id,role,token_version FROM users WHERE id=:id AND is_active=1",id=c["teacher_id"])
        for ch in unpack(chapters.index(id=None,course_id=c["id"],db=db)):
            for item in unpack(lessons.index(id=None,chapter_id=ch["id"],user=owner,db=db)):
                files.append({k:item[k] for k in ("id","video_src","document_src","duration")})
    assert len(files)==254
    subprocess.run(["node",str(HERE/"browser.cjs")],input=json.dumps(dict(fixtures=fixtures,files=files)),text=True,check=True)


if __name__ == "__main__":
    with engine.connect() as db:
        courses_list = inventory(db)
        if "--browser" in sys.argv:
            preview(db,courses_list)
