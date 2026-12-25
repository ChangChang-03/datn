r"""PHASE 11 — pytest cho FastAPI backend (chạy in-process, dùng DB studyonline_db).

    cd backend
    .\.venv\Scripts\python.exe -m pytest tests/test_api.py -q

Các test có ghi dữ liệu đều tự dọn. AI dùng chế độ offline (stub/heuristic) nên kết
quả tất định — không cần LLM_API_KEY.
"""
import os
import sys
import time
import uuid

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app  # noqa: E402

client = TestClient(app)

ADMIN = ("admin@gmail.com", "123456")
TEACHER = ("an.nguyen@studyonline.vn", "123456")
STUDENT = ("em.hoang@gmail.com", "123456")


def _token(email, pw):
    r = client.post("/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def _h(tok):
    return {"Authorization": f"Bearer {tok}"}


def _letter(view, text):
    """Chữ cái đang hiển thị của đáp án có nội dung `text` (đề của học viên được đảo đáp án theo từng lượt làm)."""
    for key in "ABCD":
        if view.get(f"option_{key.lower()}") == text:
            return key
    raise AssertionError(f"Không thấy đáp án {text!r} trong câu hỏi {view}")


def _take(headers, quiz_id, picks):
    """Mở đề như học viên rồi nộp bài kèm attempt_token.
    picks: {nội dung câu hỏi: nội dung đáp án chọn}. Trả về (đề đã mở, kết quả nộp bài)."""
    opened = client.get(f"/api/quizzes/questions?quiz_id={quiz_id}", headers=headers).json()
    answers = {str(q["id"]): _letter(q, picks[q["content"]]) for q in opened["data"]}
    sub = client.post("/api/quizzes/submit", headers=headers, json={
        "quiz_id": quiz_id, "answers": answers, "attempt_token": opened["attempt_token"]}).json()
    return opened, sub


@pytest.fixture(scope="module")
def tokens():
    return {
        "admin": _token(*ADMIN),
        "teacher": _token(*TEACHER),
        "student": _token(*STUDENT),
    }


# ── Auth ───────────────────────────────────────────────────────────────────

def test_health():
    assert client.get("/api/health").json() == {"success": True, "status": "ok"}


def test_login_ok_and_envelope():
    r = client.post("/api/auth/login", json=dict(zip(("email", "password"), STUDENT)))
    b = r.json()
    assert r.status_code == 200 and b["success"] is True
    assert "token" in b and b["user"]["role"] == "student"


def test_login_bad_password():
    r = client.post("/api/auth/login", json={"email": STUDENT[0], "password": "sai"})
    assert r.status_code == 401
    assert r.json() == {"success": False, "message": "Email hoặc mật khẩu không chính xác."}


def test_me_requires_token():
    assert client.get("/api/auth/me").status_code == 401


def test_me_ok(tokens):
    b = client.get("/api/auth/me", headers=_h(tokens["teacher"])).json()
    assert b["success"] and b["user"]["email"] == TEACHER[0]


def test_register_and_change_password_and_cleanup(tokens):
    email = f"pytest_{int(time.time())}@t.local"
    r = client.post("/api/auth/register", json={
        "fullname": "Pytest User", "email": email,
        "password": "123456", "confirm_password": "123456",
    })
    assert r.json()["success"]
    tok = _token(email, "123456")
    uid = client.get("/api/auth/me", headers=_h(tok)).json()["user"]["id"]

    changed = client.post("/api/auth/change-password", headers=_h(tok),
                          json={"old_password": "123456", "new_password": "1234567"}).json()
    assert changed["success"]
    assert client.get("/api/auth/me", headers=_h(tok)).status_code == 401
    tok = changed["token"]
    assert client.post("/api/auth/change-password", headers=_h(tok),
                       json={"old_password": "wrong", "new_password": "xxxxxx"}).status_code == 400

    client.request("DELETE", f"/api/users?id={uid}", headers=_h(tokens["admin"]))


# ── RBAC ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("requested_role", ["teacher", "admin"])
def test_public_register_cannot_create_privileged_account(tokens, requested_role):
    email = f"provision_student_{uuid.uuid4().hex}@test.local"
    A = _h(tokens["admin"])
    uid = None
    try:
        r = client.post("/api/auth/register", json={
            "fullname": "Provision Student", "email": email,
            "password": "Initial123", "confirm_password": "Initial123",
            "role": requested_role,
        })
        assert r.status_code == 200
        tok = _token(email, "Initial123")
        me = client.get("/api/auth/me", headers=_h(tok)).json()["user"]
        uid = me["id"]
        assert me["role"] == "student"
        assert client.put("/api/users", headers=_h(tok), json={
            "id": uid, "fullname": me["fullname"], "email": email,
            "role": requested_role,
        }).status_code == 403
        assert client.get("/api/auth/me", headers=_h(tok)).json()["user"]["role"] == "student"
    finally:
        if uid is not None:
            assert client.delete(f"/api/users?id={uid}", headers=A).status_code == 200


def test_admin_provisions_teacher_who_can_change_initial_password(tokens):
    email = f"provision_teacher_{uuid.uuid4().hex}@test.local"
    body = {"fullname": "Provision Teacher", "email": email,
            "password": "Initial123", "role": "teacher"}
    A = _h(tokens["admin"])
    try:
        assert client.post("/api/users", json=body).status_code == 401
        for role in ("student", "teacher"):
            assert client.post("/api/users", headers=_h(tokens[role]), json=body).status_code == 403
        assert client.post("/api/users", headers=A, json=body).status_code == 200
        tok = _token(email, "Initial123")
        T = _h(tok)
        assert client.get("/api/auth/me", headers=T).json()["user"]["role"] == "teacher"
        assert client.post("/api/auth/change-password", headers=T, json={
            "old_password": "wrong-password", "new_password": "Personal456",
        }).status_code == 400
        assert client.post("/api/auth/change-password", headers=T, json={
            "old_password": "Initial123", "new_password": "Personal456",
        }).status_code == 200
        assert client.post("/api/auth/login", json={"email": email, "password": "Initial123"}).status_code == 401
        tok = _token(email, "Personal456")
        assert client.get("/api/auth/me", headers=_h(tok)).json()["user"]["role"] == "teacher"
    finally:
        # Account is intentionally empty; use its unique test email to clean even on an intermediate failure.
        users = client.get("/api/users", headers=A).json()["data"]
        for user in users:
            if user["email"] == email:
                assert client.delete(f"/api/users?id={user['id']}", headers=A).status_code == 200

def test_student_cannot_list_users(tokens):
    assert client.get("/api/users", headers=_h(tokens["student"])).status_code == 403


def test_student_cannot_create_course(tokens):
    r = client.post("/api/courses", headers=_h(tokens["student"]), json={"title": "x"})
    assert r.status_code == 403


# ── LMS CRUD (một luồng đầy đủ, tự dọn) ────────────────────────────────────

@pytest.fixture()
def course(tokens):
    r = client.post("/api/courses", headers=_h(tokens["teacher"]),
                    json={"title": "PYTEST Course", "description": "d", "thumbnail": ""})
    cid = int(r.json()["id"])
    from app.core.database import SessionLocal, execute

    # Các ca kiểm thử học tập cũ dùng dữ liệu khóa miễn phí đã xuất bản trước khi có chính sách giá.
    with SessionLocal() as db:
        execute(db, "UPDATE courses SET status='published' WHERE id=:id", id=cid)
    yield cid
    client.request("DELETE", f"/api/courses?id={cid}", headers=_h(tokens["teacher"]))
    # API từ chối xóa khóa còn học viên ghi danh (quy tắc an toàn dữ liệu) -> dọn thẳng trong DB để test
    # không để lại khóa "PYTEST Course" cùng kết quả làm bài trong lịch sử của học viên mẫu
    from sqlalchemy import text

    with SessionLocal() as db:
        db.execute(text("DELETE FROM courses WHERE id = :id AND title LIKE 'PYTEST%'"), {"id": cid})
        db.commit()


def test_course_crud(tokens, course):
    got = client.get(f"/api/courses?id={course}").json()
    assert got["data"]["title"] == "PYTEST Course"
    client.put("/api/courses", headers=_h(tokens["teacher"]),
               json={"id": course, "title": "PYTEST v2", "description": "d2"})
    assert client.get(f"/api/courses?id={course}").json()["data"]["title"] == "PYTEST v2"


def test_full_learning_flow(tokens, course):
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    ch = int(client.post("/api/chapters", headers=T,
                         json={"course_id": course, "chapter_name": "C1"}).json()["id"])
    ls = int(client.post("/api/lessons", headers=T,
                         json={"chapter_id": ch, "title": "L1", "description": "",
                               "video_url": "", "document_url": ""}).json()["id"])
    qz = int(client.post("/api/quizzes", headers=T,
                         json={"course_id": course, "title": "Q1", "description": ""}).json()["id"])
    client.post("/api/quizzes/questions", headers=T, json={
        "quiz_id": qz, "content": "2+2=?", "option_a": "3", "option_b": "4",
        "option_c": "5", "option_d": "6", "correct_answer": "B", "order_index": 0,
    })
    # Chưa ghi danh thì không xem được câu hỏi; chủ khóa xem được cả đáp án.
    assert client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).status_code == 403
    teacher_view = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=T).json()["data"][0]
    assert teacher_view["correct_answer"] == "B"
    qid = teacher_view["id"]

    assert client.post("/api/enrollments", headers=S, json={"course_id": course}).json()["success"]
    assert client.post("/api/enrollments", headers=S, json={"course_id": course}).status_code == 409
    ids = client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]
    assert course in ids

    student_view = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()["data"][0]
    assert "correct_answer" not in student_view

    client.post("/api/progress", headers=S,
                json={"lesson_id": ls, "watched_sec": 60, "is_completed": 1})
    assert ls in client.get(f"/api/progress?course_id={course}", headers=S).json()["data"]

    # Đáp án bị đảo theo lượt làm: chọn theo nội dung "4", không chọn cứng chữ B
    _, sub = _take(S, qz, {"2+2=?": "4"})
    assert sub["score"] == 1 and sub["total"] == 1 and sub["percent"] == 100

    # Đã có lượt làm bài -> không xóa được quiz / câu hỏi (giữ điểm & dữ liệu phân tích).
    assert client.request("DELETE", f"/api/quizzes?id={qz}", headers=T).status_code == 409
    assert client.request("DELETE", f"/api/quizzes/questions?id={qid}", headers=T).status_code == 409

    # Học viên thấy quiz của khóa đã ghi danh khi không truyền course_id.
    assert qz in [q["id"] for q in client.get("/api/quizzes", headers=S).json()["data"]]

    client.request("DELETE", f"/api/enrollments?course_id={course}", headers=S)


def test_chapter_review_questions(tokens, course):
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    ch = int(client.post("/api/chapters", headers=T,
                         json={"course_id": course, "chapter_name": "Chương ôn"}).json()["id"])
    client.post("/api/lessons", headers=T,
                json={"chapter_id": ch, "title": "Biến trong Python",
                      "description": "Biến là tên gọi dùng để lưu trữ giá trị trong bộ nhớ.",
                      "video_url": "", "document_url": ""})
    # Chưa có bộ ôn tập; học viên không được tạo
    row = client.get(f"/api/chapters?id={ch}").json()["data"]
    assert row["review_quiz_id"] is None and row["review_question_count"] == 0
    assert client.post("/api/chapters/review", headers=S, json={"chapter_id": ch}).status_code == 403

    # Mở 2 lần vẫn ra cùng 1 bộ ôn tập
    rq = client.post("/api/chapters/review", headers=T, json={"chapter_id": ch}).json()["data"]["quiz_id"]
    assert client.post("/api/chapters/review", headers=T, json={"chapter_id": ch}).json()["data"]["quiz_id"] == rq
    quiz = client.get(f"/api/quizzes?id={rq}").json()["data"]
    assert quiz["chapter_id"] == ch and quiz["chapter_name"] == "Chương ôn"

    # Thêm câu thủ công + câu AI duyệt vào cùng bộ, thứ tự nối tiếp
    client.post("/api/quizzes/questions", headers=T, json={
        "quiz_id": rq, "content": "1+1=?", "option_a": "1", "option_b": "2",
        "option_c": "3", "option_d": "4", "correct_answer": "B"})
    r = client.post("/api/ai/quiz/approve", headers=T, json={
        "course_id": course, "chapter_id": ch, "questions": [{
            "question": "2+2=?", "options": {"A": "3", "B": "4", "C": "5", "D": "6"},
            "correct_answer": "B"}]}).json()
    assert r["data"]["quiz_id"] == rq
    qs = client.get(f"/api/quizzes/questions?quiz_id={rq}", headers=T).json()["data"]
    assert [q["content"] for q in qs] == ["1+1=?", "2+2=?"]
    assert client.get(f"/api/chapters?course_id={course}").json()["data"][0]["review_question_count"] == 2

    # Sinh bằng AI theo chương (offline heuristic dùng mô tả bài học làm ngữ liệu)
    g = client.post("/api/ai/generate-quiz", headers=T,
                    json={"course_id": course, "chapter_id": ch, "number_of_questions": 3})
    assert g.status_code in (200, 422)
    if g.status_code == 200:
        assert g.json()["data"]["meta"]["topic"] == "Chương ôn"

    # Bộ ôn tập không chuyển được sang khóa khác
    assert client.put("/api/quizzes", headers=T, json={
        "id": rq, "course_id": 1, "title": "x"}).status_code in (400, 403)

    # Xóa chương chưa có lượt làm -> bộ ôn tập bị xóa theo
    client.request("DELETE", f"/api/chapters?id={ch}", headers=T)
    assert client.get(f"/api/quizzes?id={rq}").status_code == 404


def test_lesson_review_and_quiz_settings(tokens, course):
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    ch = int(client.post("/api/chapters", headers=T,
                         json={"course_id": course, "chapter_name": "C"}).json()["id"])
    ls = int(client.post("/api/lessons", headers=T,
                         json={"chapter_id": ch, "title": "Vòng lặp for",
                               "description": "Vòng lặp for dùng để lặp qua các phần tử của một dãy.",
                               "video_url": "", "document_url": ""}).json()["id"])
    # Chưa có bộ ôn tập; học viên không được tạo; mở 2 lần ra cùng 1 bộ
    assert client.get(f"/api/lessons?chapter_id={ch}", headers=T).json()["data"][0]["review_quiz_id"] is None
    assert client.post("/api/lessons/review", headers=S, json={"lesson_id": ls}).status_code == 403
    rq = client.post("/api/lessons/review", headers=T, json={"lesson_id": ls}).json()["data"]["quiz_id"]
    assert client.post("/api/lessons/review", headers=T, json={"lesson_id": ls}).json()["data"]["quiz_id"] == rq
    quiz = client.get(f"/api/quizzes?id={rq}").json()["data"]
    assert quiz["review_lesson_id"] == ls and quiz["review_lesson_title"] == "Vòng lặp for"

    # Câu thủ công + câu AI duyệt vào cùng bộ ôn tập của bài
    client.post("/api/quizzes/questions", headers=T, json={
        "quiz_id": rq, "content": "for dùng để?", "option_a": "rẽ nhánh", "option_b": "lặp",
        "option_c": "", "option_d": "", "correct_answer": "B"})
    r = client.post("/api/ai/quiz/approve", headers=T, json={
        "course_id": course, "review_lesson_id": ls, "questions": [{
            "question": "range(3) sinh mấy số?", "options": {"A": "2", "B": "3", "C": "4", "D": "5"},
            "correct_answer": "B"}]}).json()
    assert r["data"]["quiz_id"] == rq
    assert client.get(f"/api/lessons?id={ls}", headers=T).json()["data"]["review_question_count"] == 2
    # Duyệt thành quiz mới kèm cài đặt làm bài; cài đặt sai phạm vi bị từ chối
    one = [{"question": "1+1?", "options": {"A": "1", "B": "2", "C": "3", "D": "4"}, "correct_answer": "B",
            "verify": {"answer": "B", "reason": "x"}, "plan_key": "single"}]
    assert client.post("/api/ai/quiz/approve", headers=T, json={
        "course_id": course, "title": "AI", "questions": one, "passing_score": 101}).status_code == 400
    nq = client.post("/api/ai/quiz/approve", headers=T, json={
        "course_id": course, "title": "AI cuối khóa", "questions": one,
        "duration": 45, "passing_score": 70, "max_attempts": 1}).json()["data"]["quiz_id"]
    got = client.get(f"/api/quizzes?id={nq}").json()["data"]
    assert (got["duration"], got["passing_score"], got["max_attempts"], got["source"]) == (45, 70, 1, "ai")
    # Sinh bằng AI theo bài (offline heuristic dùng mô tả bài học làm ngữ liệu)
    g = client.post("/api/ai/generate-quiz", headers=T,
                    json={"course_id": course, "lesson_id": ls, "number_of_questions": 2})
    assert g.status_code in (200, 422)
    # Phân bổ độ khó: sai phạm vi bị từ chối; hợp lệ thì mỗi câu gắn đúng mức của lô sinh ra nó
    bad = {"course_id": course, "lesson_id": ls, "difficulty_mix": {"easy": 25}}
    assert client.post("/api/ai/generate-quiz", headers=T, json=bad).status_code == 400
    empty = {"course_id": course, "lesson_id": ls, "difficulty_mix": {"easy": 0, "medium": 0, "hard": 0}}
    assert client.post("/api/ai/generate-quiz", headers=T, json=empty).status_code == 422
    g = client.post("/api/ai/generate-quiz", headers=T, json={
        "course_id": course, "lesson_id": ls, "difficulty_mix": {"easy": 1, "medium": 0, "hard": 1}})
    if g.status_code == 200:
        meta = g.json()["data"]["meta"]
        assert meta["distribution_requested"] == {"easy": 1, "hard": 1}
        levels = [q["difficulty"] for q in g.json()["data"]["questions"]]
        assert set(levels) <= {"easy", "hard"} and len(levels) == meta["returned"]

    # Cài đặt làm bài: sai phạm vi bị từ chối; giới hạn 10 phút, đạt 50%, 1 lượt
    base = {"id": rq, "course_id": course, "title": "Ôn tập bài"}
    assert client.put("/api/quizzes", headers=T, json={**base, "passing_score": 150}).status_code == 400
    client.put("/api/quizzes", headers=T, json={**base, "duration": 10, "passing_score": 50, "max_attempts": 1})

    client.post("/api/enrollments", headers=S, json={"course_id": course})
    got = client.get(f"/api/quizzes/questions?quiz_id={rq}", headers=S).json()
    assert got["time_limit_sec"] == 600 and got["attempt_token"]
    right = {"for dùng để?": "lặp", "range(3) sinh mấy số?": "3"}
    answers = {str(q["id"]): _letter(q, right[q["content"]]) for q in got["data"]}
    # Không có / sửa token -> từ chối; token hợp lệ -> chấm, đạt
    assert client.post("/api/quizzes/submit", headers=S, json={"quiz_id": rq, "answers": answers}).status_code == 400
    aid, sig = got["attempt_token"].split(".")
    forged = f"{int(aid) + 1}.{sig}"
    assert client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": rq, "answers": answers, "attempt_token": forged}).status_code == 400
    sub = client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": rq, "answers": answers, "attempt_token": got["attempt_token"]}).json()
    assert sub["percent"] == 100 and sub["passed"] is True
    # Hết lượt: không mở lại đề, không nộp tiếp; chủ khóa vẫn xem đủ đề
    assert client.get(f"/api/quizzes/questions?quiz_id={rq}", headers=S).status_code == 403
    assert client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": rq, "answers": answers, "attempt_token": got["attempt_token"]}).status_code == 403
    assert len(client.get(f"/api/quizzes/questions?quiz_id={rq}", headers=T).json()["data"]) == 2
    client.request("DELETE", f"/api/enrollments?course_id={course}", headers=S)

    # Xóa bài: bộ ôn tập đã có lượt làm được giữ lại (thành quiz thường)
    client.request("DELETE", f"/api/lessons?id={ls}", headers=T)
    assert client.get(f"/api/quizzes?id={rq}").json()["data"]["review_lesson_id"] is None


def test_answers_hidden_until_last_attempt_and_fair_analytics(tokens, course):
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    q = {"option_a": "sai", "option_b": "đúng", "option_c": "x", "option_d": "y", "correct_answer": "B"}
    # Bài chính thức cho làm 2 lần
    qz = int(client.post("/api/quizzes", headers=T, json={
        "course_id": course, "title": "Chính thức", "max_attempts": 2}).json()["id"])
    client.post("/api/quizzes/questions", headers=T, json={"quiz_id": qz, "content": "Câu CT", "topic": "Chủ đề CT", **q})
    # Bộ ôn tập của chương (làm lại không giới hạn)
    ch = int(client.post("/api/chapters", headers=T, json={"course_id": course, "chapter_name": "C"}).json()["id"])
    rq = client.post("/api/chapters/review", headers=T, json={"chapter_id": ch}).json()["data"]["quiz_id"]
    client.post("/api/quizzes/questions", headers=T, json={"quiz_id": rq, "content": "Câu ÔT", "topic": "Chủ đề ÔT", **q})
    client.post("/api/enrollments", headers=S, json={"course_id": course})
    open1 = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    qid = open1["data"][0]["id"]

    # Đáp án bị đảo theo từng lượt: chọn theo nội dung ("sai" / "đúng"), kết quả cũng trả về chữ cái đang hiển thị
    wrong1 = _letter(open1["data"][0], "sai")
    # Lượt 1/2: có đúng/sai nhưng KHÔNG có đáp án đúng; lượt 2/2 (cuối): có đáp án
    s1 = client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": qz, "answers": {str(qid): wrong1}, "attempt_token": open1["attempt_token"]}).json()
    assert s1["answers_revealed"] is False and s1["attempts_left"] == 1
    assert s1["details"][0]["correct_answer"] is None and s1["details"][0]["is_right"] is False
    open2 = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    s2 = client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": qz, "answers": {str(qid): _letter(open2["data"][0], "đúng")}, "attempt_token": open2["attempt_token"]}).json()
    assert s2["answers_revealed"] is True and s2["attempts_left"] == 0
    assert s2["details"][0]["correct_answer"] == _letter(open2["data"][0], "đúng")
    # Chủ khóa làm thử luôn thấy đáp án
    assert client.post("/api/quizzes/submit", headers=T, json={
        "quiz_id": qz, "answers": {}}).json()["details"][0]["correct_answer"] == "B"
    # Ôn tập không giới hạn lượt: luôn thấy đáp án. Làm sai 2 lần rồi đúng 1 lần
    for pick in ("sai", "sai", "đúng"):
        opened, r = _take(S, rq, {"Câu ÔT": pick})
        assert r["answers_revealed"] is True and r["details"][0]["correct_answer"] == _letter(opened["data"][0], "đúng")

    # Điểm TB / số lượt chỉ tính bài chính thức: (0% + 100%) / 2 = 50%, 2 lượt (không tính 3 lượt ôn tập)
    # Điểm được tính theo cách tính của quiz (mặc định lượt cao nhất); 2 lượt 0% và 100%
    ov = client.get(f"/api/analytics/overview?course_id={course}", headers=S).json()["data"]
    assert ov["avg_quiz_score"] == 100.0 and ov["quiz_attempts"] == 2
    for method, expect in (("average", 50.0), ("first", 0.0), ("latest", 100.0)):
        client.put("/api/quizzes", headers=T, json={
            "id": qz, "course_id": course, "title": "Chính thức", "max_attempts": 2, "grading_method": method})
        ov = client.get(f"/api/analytics/overview?course_id={course}", headers=S).json()["data"]
        assert ov["avg_quiz_score"] == expect, method
    assert client.put("/api/quizzes", headers=T, json={
        "id": qz, "course_id": course, "title": "Chính thức", "grading_method": "tệ nhất"}).status_code == 400
    # Lịch sử: 2 lượt, mới nhất trước, lượt cuối được tính (latest); xem lại lượt 1 thấy đáp án (đã hết lượt)
    hist = client.get(f"/api/quizzes/results?quiz_id={qz}", headers=S).json()["data"]
    assert [h["attempt_no"] for h in hist] == [2, 1] and [h["counted"] for h in hist] == [True, False]
    first = client.get(f"/api/quizzes/results?id={hist[1]['id']}", headers=S).json()
    assert first["percent"] == 0 and first["answers_revealed"] and first["details"][0]["chosen"] == wrong1
    # Người khác không xem được bài làm của học viên; chủ khóa thì xem được
    other = _h(_token("binh.tran@studyonline.vn", "123456"))
    assert client.get(f"/api/quizzes/results?id={hist[1]['id']}", headers=other).status_code == 403
    assert client.get(f"/api/quizzes/results?id={hist[1]['id']}", headers=T).json()["score"] == 0
    # Danh sách quiz của học viên kèm tình trạng làm bài
    st = [q for q in client.get("/api/quizzes", headers=S).json()["data"] if q["id"] == qz][0]["my_status"]
    assert st["submitted"] == 2 and st["graded_percent"] == 100 and st["attempts_left"] == 0
    # Chủ đề: thống kê kiến thức luôn dùng lượt NỘP GẦN NHẤT của mỗi quiz (2 lượt: sai rồi đúng -> đúng),
    # độc lập với cách tính điểm chính thức của quiz (xem docs/recommendation.md); ôn tập cũng chỉ tính lượt gần nhất
    for method in ("latest", "first", "average", "highest"):
        client.put("/api/quizzes", headers=T, json={
            "id": qz, "course_id": course, "title": "Chính thức", "max_attempts": 2, "grading_method": method})
        tp = {t["topic"]: t for t in client.get(f"/api/analytics/topics?course_id={course}", headers=S).json()["data"]}
        assert (tp["Chủ đề CT"]["answered"], tp["Chủ đề CT"]["correct"]) == (1, 1), method
        assert (tp["Chủ đề ÔT"]["answered"], tp["Chủ đề ÔT"]["correct"]) == (1, 1)
    client.request("DELETE", f"/api/enrollments?course_id={course}", headers=S)


def test_paid_course_cannot_be_bypassed(tokens, course):
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    client.put("/api/courses", headers=_h(tokens["admin"]), json={"id": course, "title": "PYTEST Paid", "description": "d",
                                                  "price": 499000, "status": "published"})
    ch = int(client.post("/api/chapters", headers=T,
                         json={"course_id": course, "chapter_name": "C1"}).json()["id"])
    ls = int(client.post("/api/lessons", headers=T,
                         json={"chapter_id": ch, "title": "L1", "description": "",
                               "video_url": "v.mp4", "document_url": ""}).json()["id"])

    assert client.post("/api/enrollments", headers=S, json={"course_id": course}).status_code == 402
    # Trước đây gửi tiến độ sẽ tự ghi danh vào khóa trả phí.
    assert client.post("/api/progress", headers=S, json={"lesson_id": ls, "is_completed": 1}).status_code == 403
    assert course not in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]
    assert client.get(f"/api/lessons?id={ls}", headers=S).status_code == 403
    locked = client.get(f"/api/lessons?chapter_id={ch}", headers=S).json()["data"][0]
    assert locked["locked"] and locked["video_url"] is None


def test_lesson_media_signed_links(tokens, course):
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    up = client.post("/api/upload", headers=T, files={"file": ("d.pdf", b"%PDF-1.4 test", "application/pdf")},
                     data={"type": "document"}).json()
    ch = int(client.post("/api/chapters", headers=T, json={"course_id": course, "chapter_name": "C"}).json()["id"])
    ls = int(client.post("/api/lessons", headers=T, json={"chapter_id": ch, "title": "L", "description": "",
                                                          "video_url": "", "document_url": up["url"]}).json()["id"])
    try:
        assert client.get(up["url"].split("8080")[-1]).status_code == 404  # không còn phục vụ tĩnh
        src = client.get(f"/api/lessons?id={ls}", headers=T).json()["data"]["document_src"]
        path = src.split("8080")[-1]
        assert client.get(path).status_code == 200
        assert client.get(path[:-4] + "0000").status_code == 403
        # Học viên chưa ghi danh không lấy được link; link của người khác cũng không mở được bài khác.
        assert client.get(f"/api/lessons?id={ls}", headers=S).status_code == 403
    finally:
        from app.core.media import resolve_upload_path
        p = resolve_upload_path(up["url"])
        if p and os.path.exists(p):
            os.remove(p)


def test_admin_data_safety_rules(tokens, course):
    A, T, S = _h(tokens["admin"]), _h(tokens["teacher"]), _h(tokens["student"])
    # Khóa đã có học viên -> không xóa được (tránh mất đăng ký/thanh toán).
    assert client.post("/api/enrollments", headers=S, json={"course_id": course}).json()["success"]
    assert client.request("DELETE", f"/api/courses?id={course}", headers=T).status_code == 409
    client.request("DELETE", f"/api/enrollments?course_id={course}", headers=S)

    # Không hạ giảng viên đang phụ trách khóa học xuống học viên.
    me = client.get("/api/auth/me", headers=T).json()["user"]
    r = client.put("/api/users", headers=A, json={**me, "role": "student"})
    assert r.status_code == 409

    # Admin chuyển khóa học sang giảng viên khác; không được giao cho học viên.
    stu = client.get("/api/auth/me", headers=S).json()["user"]
    assert client.put("/api/courses", headers=A, json={"id": course, "title": "PYTEST", "teacher_id": stu["id"]}).status_code == 400

    # Tạo user: mật khẩu >= 6 ký tự, email hợp lệ.
    assert client.post("/api/users", headers=A, json={"fullname": "x", "email": "x@y.z", "password": "123",
                                                      "role": "student"}).status_code == 400
    assert client.post("/api/users", headers=A, json={"fullname": "x", "email": "not-an-email", "password": "123456",
                                                      "role": "student"}).status_code == 400


def test_question_validation_and_topic(tokens, course):
    T = _h(tokens["teacher"])
    qz = int(client.post("/api/quizzes", headers=T,
                         json={"course_id": course, "title": "Q", "description": ""}).json()["id"])
    base = {"quiz_id": qz, "content": "1+1=?", "option_a": "1", "option_b": "2", "option_c": "", "option_d": ""}
    assert client.post("/api/quizzes/questions", headers=T, json={**base, "correct_answer": "E"}).status_code == 400
    assert client.post("/api/quizzes/questions", headers=T, json={**base, "correct_answer": "C"}).status_code == 400
    r = client.post("/api/quizzes/questions", headers=T,
                    json={**base, "correct_answer": "B", "topic": "Số học", "difficulty": "easy"})
    assert r.status_code == 200
    q = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=T).json()["data"][0]
    assert q["topic"] == "Số học" and q["difficulty"] == "easy"
    # Sửa mà không gửi topic (client cũ) -> giữ nguyên chủ đề.
    client.put("/api/quizzes/questions", headers=T, json={**base, "id": q["id"], "correct_answer": "B"})
    assert client.get(f"/api/quizzes/questions?id={q['id']}", headers=T).json()["data"]["topic"] == "Số học"


def test_admin_can_reset_password(tokens):
    A = _h(tokens["admin"])
    email = f"pytest_reset_{int(time.time())}@example.com"
    client.post("/api/users", headers=A, json={"fullname": "Reset", "email": email, "password": "123456", "role": "student"})
    uid = next(u["id"] for u in client.get("/api/users", headers=A).json()["data"] if u["email"] == email)
    try:
        r = client.put("/api/users", headers=A, json={"id": uid, "fullname": "Reset", "email": email,
                                                      "role": "student", "password": "newpass1"})
        assert r.status_code == 200
        assert client.post("/api/auth/login", json={"email": email, "password": "newpass1"}).status_code == 200
        assert client.post("/api/auth/login", json={"email": email, "password": "123456"}).status_code == 401
    finally:
        client.request("DELETE", f"/api/users?id={uid}", headers=A)


def test_upload_and_user_list_restricted(tokens):
    files = {"file": ("x.png", b"\x89PNG....", "image/png")}
    assert client.post("/api/upload", headers=_h(tokens["student"]), files=files,
                       data={"type": "image"}).status_code == 403
    evil = {"file": ("evil.html", b"<script>alert(1)</script>", "image/png")}
    assert client.post("/api/upload", headers=_h(tokens["teacher"]), files=evil,
                       data={"type": "image"}).status_code == 400
    assert client.get("/api/users", headers=_h(tokens["teacher"])).status_code == 403


# ── Analytics / Recommendation ────────────────────────────────────────────

def test_analytics_shapes(tokens):
    S = _h(tokens["student"])
    ov = client.get("/api/analytics/overview", headers=S).json()["data"]
    assert {"avg_quiz_score", "level", "completion_pct", "quiz_attempts"} <= ov.keys()
    tp = client.get("/api/analytics/topics", headers=S).json()
    assert "data" in tp and "weak_topics" in tp
    qp = client.get("/api/analytics/quiz-progress?quiz_id=1", headers=S).json()["data"]
    assert "attempts" in qp and "attempt_count" in qp


def test_recommendation_flow(tokens):
    S = _h(tokens["student"])
    cur = client.get("/api/recommendations", headers=S).json()["data"]
    assert "current" in cur and "history" in cur
    # "Insufficient" = học viên chưa làm đủ số câu tối thiểu theo chủ đề nên chưa kết luận mức độ
    assert cur["current"]["level"] in {"Insufficient", "Weak", "Average", "Good", "Excellent"}
    assert isinstance(cur["current"]["items"], list) and cur["current"]["items"]
    ref = client.post("/api/recommendations/refresh", headers=S, json={}).json()
    assert ref["success"] and ref["data"]["id"]
    # dọn: xoá lịch sử vừa tạo qua DB
    from app.core.database import execute, SessionLocal
    db = SessionLocal()
    execute(db, "DELETE FROM recommendations WHERE id = :i", i=ref["data"]["id"])
    db.close()


# ── AI (offline: stub / heuristic) ───────────────────────────────────────

def test_ai_status(tokens):
    d = client.get("/api/ai/status", headers=_h(tokens["student"])).json()["data"]
    assert "llm" in d and "embedding" in d


def test_ai_chat_grounded_and_refusal(tokens):
    S = _h(tokens["student"])
    ok = client.post("/api/ai/chat", headers=S,
                     json={"course_id": 2, "message": "Promise có những trạng thái nào?"}).json()["data"]
    assert ok["answer"] and ("pending" in ok["answer"].lower() or ok["sources"])
    no = client.post("/api/ai/chat", headers=S,
                     json={"course_id": 2, "message": "Cách nấu phở bò gia truyền?"}).json()["data"]
    assert no["answer"] == "Tôi không tìm thấy thông tin phù hợp trong tài liệu khóa học."
    assert no["sources"] == []
    # dọn hội thoại
    from app.core.database import execute, SessionLocal
    db = SessionLocal()
    execute(db, "DELETE FROM ai_conversations WHERE user_id = (SELECT id FROM users WHERE email=:e)",
            e=STUDENT[0])
    db.close()


def test_ai_clarification_persists_and_continues(tokens, course, monkeypatch):
    from app.ai.rag import rag_pipeline
    from app.core.database import SessionLocal, execute

    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    client.post("/api/enrollments", headers=S, json={"course_id": course})
    monkeypatch.setattr(rag_pipeline.model_manager, "active_provider", lambda: "stub")
    retrieved = []
    chunk = {"document_id": 1, "document_title": "PYTEST Python", "page": 1, "score": .95,
             "cosine": .95, "content": "Python dùng print để hiển thị kết quả."}

    def retrieve(db, query, **scope):
        retrieved.append((query, scope))
        return [chunk]

    monkeypatch.setattr(rag_pipeline.retriever, "retrieve", retrieve)
    monkeypatch.setattr(rag_pipeline.extractive, "answer", lambda *a: "Ví dụ Python: print(1 + 1).")
    cid = None
    try:
        first = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "message": "Cho ví dụ đi"}).json()["data"]
        cid = first["conversation_id"]
        assert first["needs_clarification"] and first["sources"] == [] and retrieved == []
        saved = client.get(f"/api/ai/conversations/{cid}", headers=S).json()["data"]["messages"]
        assert len(saved) == 2 and saved[-1]["needs_clarification"]
        assert saved[-1]["clarification_kind"] == "topic" and saved[-1]["sources"] == []
        second = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "conversation_id": cid, "message": "Python"}).json()["data"]
        assert second["conversation_id"] == cid and not second["needs_clarification"]
        assert "Python" in second["answer"] and second["sources"][0]["document"] == "PYTEST Python"
        assert "Cho ví dụ" in retrieved[0][0] and "Python" in retrieved[0][0]
        assert retrieved[0][1]["course_id"] == course
        restored = client.get(f"/api/ai/conversations/{cid}", headers=S).json()["data"]["messages"]
        assert restored[1]["needs_clarification"] and not restored[-1]["needs_clarification"]
        assert restored[-1]["sources"] == second["sources"]
        # Đổi sang một câu mới rõ chủ đề không bị ép về câu hỏi trước.
        client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "conversation_id": cid, "message": "HTTP là gì?"})
        assert retrieved[-1][0] == "HTTP là gì?"
    finally:
        if cid:
            with SessionLocal() as db:
                execute(db, "DELETE FROM ai_conversations WHERE id=:id AND course_id=:c", id=cid, c=course)


def test_ai_clarification_does_not_mix_course_or_lesson_context(tokens, course, monkeypatch):
    from app.ai.rag import rag_pipeline
    from app.ai.rag import ingest
    from app.core.database import SessionLocal, execute

    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    client.post("/api/enrollments", headers=S, json={"course_id": course})
    ch = int(client.post("/api/chapters", headers=T, json={"course_id": course, "chapter_name": "PYTEST"}).json()["id"])
    lesson = int(client.post("/api/lessons", headers=T, json={"chapter_id": ch, "title": "PYTEST bài"}).json()["id"])
    def unexpected_ingest(*args):
        pytest.fail("Lời hỏi lại chưa cần nạp tài liệu bài học")
    monkeypatch.setattr(ingest, "ensure_lesson_document", unexpected_ingest)
    cid = None
    try:
        initial = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "lesson_id": lesson, "message": "Giải câu 2"}).json()["data"]
        cid = initial["conversation_id"]
        assert initial["needs_clarification"] and initial["clarification_kind"] == "exercise"
        wrong = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "conversation_id": cid, "message": "Nó là gì?"})
        assert wrong.status_code == 400
        wrong_lesson = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "lesson_id": 2147483647, "message": "Nó là gì?"})
        assert wrong_lesson.status_code == 400
        saved = client.get(f"/api/ai/conversations/{cid}", headers=S).json()["data"]["messages"]
        assert len(saved) == 2
        # Cùng ngữ cảnh bài học: lời hỏi lại vẫn dùng được và không lấy bài/câu khác để đoán.
        followup = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "lesson_id": lesson, "conversation_id": cid, "message": "Giải bài này"})
        assert followup.status_code == 200 and followup.json()["data"]["needs_clarification"]
    finally:
        if cid:
            with SessionLocal() as db:
                execute(db, "DELETE FROM ai_conversations WHERE id=:id AND course_id=:c", id=cid, c=course)


def test_ai_chat_service_error_can_be_retried_in_same_conversation(tokens, course, monkeypatch):
    from app.ai.rag import rag_pipeline
    from app.core.database import SessionLocal, execute

    S = _h(tokens["student"])
    client.post("/api/enrollments", headers=S, json={"course_id": course})
    chunk = {"document_id": 1, "document_title": "PYTEST HTTP", "page": 1, "score": .35,
             "cosine": .35, "content": "HTTP là giao thức trao đổi dữ liệu."}
    monkeypatch.setattr(rag_pipeline.model_manager, "active_provider", lambda: "gemini")
    monkeypatch.setattr(rag_pipeline.retriever, "retrieve", lambda *a, **kw: [chunk])
    monkeypatch.setattr(rag_pipeline.retriever, "expand_neighbors", lambda db, rows: rows)
    monkeypatch.setattr(rag_pipeline.model_manager, "generate", lambda *a, **kw: "[Lỗi gọi LLM: HTTP 429]")
    cid = None
    try:
        first = client.post("/api/ai/chat", headers=S, json={"course_id": course, "message": "HTTP là gì?"})
        assert first.status_code == 503 and first.json()["success"] is False
        failed = first.json()["data"]
        cid = failed["conversation_id"]
        assert failed["response_status"] == "error" and failed["retryable"]
        assert "429" not in failed["answer"] and failed["sources"] == []
        restored = client.get(f"/api/ai/conversations/{cid}", headers=S).json()["data"]["messages"]
        assert restored[-1]["response_status"] == "error" and restored[-1]["retryable"]
        assert restored[-1]["sources"] == []
        monkeypatch.setattr(rag_pipeline.model_manager, "generate", lambda *a, **kw: chunk["content"])
        retry = client.post("/api/ai/chat", headers=S, json={
            "course_id": course, "conversation_id": cid, "message": "HTTP là gì?"})
        assert retry.status_code == 200 and retry.json()["data"]["conversation_id"] == cid
        assert retry.json()["data"]["response_status"] == "ok" and retry.json()["data"]["sources"]
        # Lỗi cũ được nhận diện an toàn cả khi lịch sử chưa có metadata kiểu mới.
        with SessionLocal() as db:
            execute(db, "INSERT INTO ai_messages(conversation_id,role,content) VALUES(:c,'assistant',:m)",
                    c=cid, m="[Lỗi gọi LLM: ReadTimeout]")
        old = client.get(f"/api/ai/conversations/{cid}", headers=S).json()["data"]["messages"][-1]
        assert old["response_status"] == "error" and old["content"] == rag_pipeline.AI_UNAVAILABLE
    finally:
        if cid:
            with SessionLocal() as db:
                execute(db, "DELETE FROM ai_conversations WHERE id=:id AND course_id=:c", id=cid, c=course)


def test_ai_chat_requires_login():
    r = client.post("/api/ai/chat", json={"course_id": 2, "message": "map() là gì?"})
    assert r.status_code == 401


def test_ai_chat_blocks_unenrolled_course(tokens, course):
    # Khóa tạm vừa tạo -> học viên chắc chắn chưa ghi danh (dữ liệu mẫu thay đổi khi dùng app thật).
    S = _h(tokens["student"])
    r = client.post("/api/ai/chat", headers=S, json={"course_id": course, "message": "Bất cứ câu gì"})
    assert r.status_code == 403, r.text
    assert r.json()["success"] is False


def test_ai_chat_teacher_not_blocked_by_enrollment(tokens, course):
    # Giảng viên có thể hỏi AI về khóa học mình phụ trách.
    T = _h(tokens["teacher"])
    r = client.post("/api/ai/chat", headers=T, json={"course_id": course, "message": "Xin chào"})
    assert r.status_code == 200, r.text
    from app.core.database import execute, SessionLocal
    db = SessionLocal()
    execute(db, "DELETE FROM ai_conversations WHERE user_id = (SELECT id FROM users WHERE email=:e)",
            e=TEACHER[0])
    db.close()


def test_ai_chat_rejects_empty_and_too_long_question(tokens):
    S = _h(tokens["student"])
    empty = client.post("/api/ai/chat", headers=S, json={"course_id": 2, "message": "   "})
    assert empty.status_code == 400

    too_long = client.post("/api/ai/chat", headers=S, json={"course_id": 2, "message": "a" * 2001})
    assert too_long.status_code == 400


def test_ai_generate_and_approve_quiz(tokens):
    # course_id=7 (Nguyên Lí HDH) — khóa TEACHER (an.nguyen) thực sự sở hữu và có
    # tài liệu đã lập chỉ mục; generate-quiz/approve giờ đòi hỏi đúng quyền sở hữu.
    T = _h(tokens["teacher"])
    gen = client.post("/api/ai/generate-quiz", headers=T,
                      json={"course_id": 7, "number_of_questions": 3, "difficulty": "medium"}).json()
    assert gen["success"], gen
    qs = gen["data"]["questions"]
    assert 1 <= len(qs) <= 3
    for q in qs:
        assert set(q["options"]) == {"A", "B", "C", "D"}
        assert q["correct_answer"] in {"A", "B", "C", "D"}

    ap = client.post("/api/ai/quiz/approve", headers=T,
                     json={"course_id": 7, "title": "PYTEST AI Quiz", "questions": qs}).json()
    assert ap["success"]
    quiz_id = ap["data"]["quiz_id"]
    shown = client.get(f"/api/quizzes?id={quiz_id}").json()["data"]
    assert shown["source"] == "ai" and shown["question_count"] == len(qs)
    client.request("DELETE", f"/api/quizzes?id={quiz_id}", headers=T)


def test_ai_documents_list(tokens):
    d = client.get("/api/ai/documents?course_id=1", headers=_h(tokens["teacher"])).json()
    assert d["success"] and isinstance(d["data"], list)


# ── 404 / envelope lỗi ───────────────────────────────────────────────────

def test_unknown_route_envelope():
    r = client.get("/api/khong-co")
    assert r.status_code == 404 and r.json()["success"] is False


# ── Thanh toán VNPay Sandbox (giả lập phản hồi VNPay bằng chữ ký tự tạo) ─────

def _vnpay_callback(ref, amount, code, txn_no="14000001"):
    """Tạo bộ tham số giống VNPay gửi về (return URL / IPN), có chữ ký hợp lệ."""
    from app.services import vnpay
    params = {
        "vnp_TmnCode": "TESTCODE", "vnp_TxnRef": ref, "vnp_Amount": str(int(amount * 100)),
        "vnp_ResponseCode": code, "vnp_TransactionStatus": code, "vnp_TransactionNo": txn_no,
        "vnp_BankCode": "NCB", "vnp_OrderInfo": "Thanh toan khoa hoc", "vnp_PayDate": "20260928120000",
    }
    params["vnp_SecureHash"] = vnpay._sign(vnpay._hash_data(params))
    return params


def test_vnpay_payment_flow(tokens, course, monkeypatch):
    from urllib.parse import parse_qs, parse_qsl, urlparse

    from app.core.config import settings
    from app.core.database import SessionLocal, execute
    from app.services import vnpay

    monkeypatch.setattr(settings, "vnpay_tmn_code", "TESTCODE")
    monkeypatch.setattr(settings, "vnpay_hash_secret", "TESTSECRET")
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    client.put("/api/courses", headers=_h(tokens["admin"]), json={"id": course, "title": "PYTEST VNPay", "description": "d",
                                                  "price": 499000, "status": "published"})
    try:
        # Mọi phương thức gửi vào endpoint cũ đều không thể thanh toán khóa có phí.
        for method in ("vnpay", "card", "momo", "zalopay", "bank_transfer"):
            assert client.post("/api/payments", headers=S, json={"course_id": course, "method": method}).status_code == 400
        assert course not in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]

        # 1) Tạo đơn -> URL VNPay có chữ ký hợp lệ, số tiền x100
        r = client.post("/api/payments/vnpay/create", headers=S, json={"course_id": course}).json()
        assert r["success"] and r["payment_url"].startswith(settings.vnpay_payment_url)
        sent = dict(parse_qsl(urlparse(r["payment_url"]).query))
        assert sent["vnp_Amount"] == "49900000" and vnpay.verify(sent)
        ref1 = r["transaction_ref"]

        # 2) Học viên hủy thanh toán (mã 24) -> đơn failed, KHÔNG ghi danh
        resp = client.get("/api/payments/vnpay/return", params=_vnpay_callback(ref1, 499000, "24"),
                          follow_redirects=False)
        assert resp.status_code == 302
        loc = parse_qs(urlparse(resp.headers["location"]).query)
        assert loc["status"] == ["failed"] and loc["ref"] == [ref1]
        st = client.get(f"/api/payments/status?ref={ref1}", headers=S).json()["data"]
        assert st["status"] == "failed" and not st["enrolled"]
        assert course not in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]

        # 3) Chữ ký sai / số tiền sai bị từ chối
        bad = _vnpay_callback(ref1, 499000, "00")
        bad["vnp_SecureHash"] = "0" * 128
        assert client.get("/api/payments/vnpay/ipn", params=bad).json()["RspCode"] == "97"
        r2 = client.post("/api/payments/vnpay/create", headers=S, json={"course_id": course}).json()
        ref2 = r2["transaction_ref"]
        assert client.get("/api/payments/vnpay/ipn",
                          params=_vnpay_callback(ref2, 1000, "00")).json()["RspCode"] == "04"

        # 4) Thanh toán thành công -> completed + ghi danh; gọi lại IPN -> "đã xác nhận"
        resp = client.get("/api/payments/vnpay/return", params=_vnpay_callback(ref2, 499000, "00"),
                          follow_redirects=False)
        assert parse_qs(urlparse(resp.headers["location"]).query)["status"] == ["success"]
        st = client.get(f"/api/payments/status?ref={ref2}", headers=S).json()["data"]
        assert st["status"] == "completed" and st["enrolled"] and st["gateway_txn_no"] == "14000001"
        assert course in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]
        assert client.get("/api/payments/vnpay/ipn",
                          params=_vnpay_callback(ref2, 499000, "00")).json()["RspCode"] == "02"

        # Người khác không xem được đơn của học viên
        assert client.get(f"/api/payments/status?ref={ref2}", headers=T).status_code == 404
    finally:
        db = SessionLocal()
        execute(db, "DELETE FROM payments WHERE course_id = :c", c=course)
        execute(db, "DELETE FROM enrollments WHERE course_id = :c", c=course)
        db.close()


def test_admin_manage_payments(tokens):
    A, S = _h(tokens["admin"]), _h(tokens["student"])
    assert client.get("/api/payments/manage", headers=S).status_code == 403
    r = client.get("/api/payments/manage?page_size=5", headers=A).json()
    assert r["success"] and len(r["data"]) <= 5
    assert r["pagination"]["total"] == sum(r["counts"].values())
    # Lọc theo trạng thái
    done = client.get("/api/payments/manage?status=completed&page_size=100", headers=A).json()
    assert done["pagination"]["total"] == r["counts"]["completed"]
    assert all(p["status"] == "completed" for p in done["data"])
    # Tìm theo mã đơn
    ref = done["data"][0]["transaction_ref"]
    if ref:
        hit = client.get(f"/api/payments/manage?q={ref}", headers=A).json()["data"]
        assert [p["transaction_ref"] for p in hit] == [ref]
    # Tham số sai -> 400
    assert client.get("/api/payments/manage?status=abc", headers=A).status_code == 400
    assert client.get("/api/payments/manage?date_from=2026-13-01", headers=A).status_code == 400


def test_admin_manage_only_vnpay_including_totals(tokens, course):
    """Legacy payment rows must not affect VNPay rows, counts or revenue."""
    from app.core.database import SessionLocal, execute, q_one
    A = _h(tokens["admin"])
    prefix = "VN-ONLY-" + uuid.uuid4().hex
    with SessionLocal() as db:
        sid = q_one(db, "SELECT id FROM users WHERE email=:email", email=STUDENT[0])["id"]
        try:
            for index, (method, status, amount) in enumerate([
                ("vnpay", "completed", 100000), ("vnpay", "pending", 200000),
                ("card", "completed", 300000), ("bank_transfer", "completed", 400000),
                ("momo", "completed", 500000), ("zalopay", "completed", 600000),
            ]):
                execute(db, "INSERT INTO payments (user_id,course_id,amount,method,status,transaction_ref) "
                        "VALUES (:u,:c,:amount,:method,:status,:ref)", u=sid, c=course,
                        amount=amount, method=method, status=status, ref=f"{prefix}-{index}")
            for extra in ({}, {"method": ""}, {"method": "vnpay"}):
                response = client.get("/api/payments/manage", headers=A, params={"course_id": course, **extra})
                assert response.status_code == 200
                data = response.json()
                assert data["pagination"]["total"] == 2
                assert len(data["data"]) == 2 and all(row["method"] == "vnpay" for row in data["data"])
                assert data["counts"] == {"completed": 1, "pending": 1, "failed": 0, "refunded": 0}
                assert data["revenue"] == 100000
            completed = client.get("/api/payments/manage", headers=A, params={"course_id": course, "status": "completed"}).json()
            assert completed["pagination"]["total"] == 1 and completed["revenue"] == 100000
            legacy_search = client.get("/api/payments/manage", headers=A, params={"course_id": course, "q": prefix + "-2"}).json()
            assert legacy_search["data"] == [] and legacy_search["pagination"]["total"] == 0
            assert sum(legacy_search["counts"].values()) == 0 and legacy_search["revenue"] == 0
        finally:
            execute(db, "DELETE FROM payments WHERE course_id=:c", c=course)


def test_admin_reports_only_vnpay_across_summary_series_and_csv(tokens, course):
    import csv
    import io
    from app.core.database import SessionLocal, execute, q_one
    A = _h(tokens["admin"])
    assert client.get("/api/reports/summary", headers=_h(tokens["student"])).status_code == 403
    ranges = ("today", "7d", "30d", "1y")
    baseline = {r: client.get("/api/reports/summary", headers=A, params={"range": r}).json()["data"] for r in ranges}
    prefix = "REPORT-VNPAY-" + uuid.uuid4().hex
    ids = {"legacy": [], "vnpay": []}
    with SessionLocal() as db:
        sid = q_one(db, "SELECT id FROM users WHERE email=:email", email=STUDENT[0])["id"]
        def insert(method, status, amount, index):
            result = execute(db, "INSERT INTO payments (user_id,course_id,amount,method,status,transaction_ref,paid_at) "
                             "VALUES (:u,:c,:amount,:method,:status,:ref,NOW())", u=sid, c=course,
                             amount=amount, method=method, status=status, ref=f"{prefix}-{index}")
            ids["vnpay" if method == "vnpay" else "legacy"].append(int(result.lastrowid))
        try:
            for index, method in enumerate(("card", "bank_transfer", "momo", "zalopay")):
                insert(method, "completed", 900000, index)
            for r in ranges:
                data = client.get("/api/reports/summary", headers=A, params={"range": r}).json()["data"]
                for key in ("total_revenue", "total_orders", "pending_orders", "failed_orders", "refunded_orders", "refunded_amount"):
                    assert data["overview"][key] == baseline[r]["overview"][key]
                assert data["revenue_weekly"] == baseline[r]["revenue_weekly"]
                assert all(row["method"] in ("vnpay",) for row in data["recent_payments"])
                fixture_courses = [row for row in data["top_courses"] if row["id"] == course]
                assert all(float(row["revenue"]) == 0 for row in fixture_courses)
            for index, (status, amount) in enumerate((("completed", 111000), ("pending", 222000), ("failed", 333000), ("refunded", 444000)), 4):
                insert("vnpay", status, amount, index)
            increments = {"total_revenue": 111000, "total_orders": 1, "pending_orders": 1, "failed_orders": 1, "refunded_orders": 1, "refunded_amount": 444000}
            for r in ranges:
                data = client.get("/api/reports/summary", headers=A, params={"range": r}).json()["data"]
                for key, amount in increments.items():
                    assert data["overview"][key] == baseline[r]["overview"][key] + amount
                assert sum(row["revenue"] for row in data["revenue_weekly"]) == sum(row["revenue"] for row in baseline[r]["revenue_weekly"]) + 111000
                assert all(row["method"] in ("vnpay",) for row in data["recent_payments"])
                assert all(row["method"] in ("vnpay",) for row in data["revenue_by_method"])
            response = client.get("/api/reports/export", headers=A, params={"type": "payments"})
            assert response.status_code == 200
            rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))[1:]
            exported_ids = {int(row[0]) for row in rows}
            assert not (exported_ids & set(ids["legacy"]))
            assert set(ids["vnpay"]) <= exported_ids
            assert all(row[4] in ("vnpay",) for row in rows)
            courses_csv = client.get("/api/reports/export", headers=A, params={"type": "courses"})
            course_rows = list(csv.reader(io.StringIO(courses_csv.content.decode("utf-8-sig"))))[1:]
            assert float(next(row for row in course_rows if int(row[0]) == course)[-1]) == 111000
        finally:
            execute(db, "DELETE FROM payments WHERE course_id=:c", c=course)


def test_vnpay_reconcile_pending(tokens, course, monkeypatch):
    """Đối soát đơn 'đang chờ': VNPay (giả lập) báo đã trả tiền / chưa trả / lỗi kết nối."""
    from app.core.config import settings
    from app.core.database import SessionLocal, execute, q_one
    from app.services import vnpay

    monkeypatch.setattr(settings, "vnpay_tmn_code", "TESTCODE")
    monkeypatch.setattr(settings, "vnpay_hash_secret", "TESTSECRET")
    A, T, S = _h(tokens["admin"]), _h(tokens["teacher"]), _h(tokens["student"])
    client.put("/api/courses", headers=_h(tokens["admin"]), json={"id": course, "title": "PYTEST Reconcile", "description": "d",
                                                  "price": 300000, "status": "published"})
    answers = {}  # txn_ref -> phản hồi querydr giả lập (hoặc Exception)

    def fake_query(*, txn_ref, transaction_date, ip_addr="127.0.0.1"):
        a = answers[txn_ref]
        if isinstance(a, Exception):
            raise a
        return {"vnp_ResponseCode": "00", "vnp_Amount": "30000000", "vnp_TransactionNo": "999", "vnp_BankCode": "NCB", **a}

    monkeypatch.setattr(vnpay, "query_transaction", fake_query)
    db = SessionLocal()
    sid = q_one(db, "SELECT id FROM users WHERE email = :e", e=STUDENT[0])["id"]

    def new_order(ref, minutes_ago=0):
        execute(db, "INSERT INTO payments (user_id, course_id, amount, method, status, transaction_ref, created_at) "
                    "VALUES (:u, :c, 300000, 'vnpay', 'pending', :r, NOW() - INTERVAL :m MINUTE)",
                u=sid, c=course, r=ref, m=minutes_ago)
        return q_one(db, "SELECT id FROM payments WHERE transaction_ref = :r", r=ref)["id"]

    def status_of(ref):
        db.commit()  # kết thúc transaction cũ để đọc dữ liệu mới nhất
        return q_one(db, "SELECT status FROM payments WHERE transaction_ref = :r", r=ref)["status"]

    try:
        # Chỉ admin được đối soát
        pid = new_order("PYT-WAIT", minutes_ago=2)
        assert client.post("/api/payments/reconcile", headers=S, json={"id": pid}).status_code == 403
        # Chưa trả tiền nhưng còn hạn -> giữ nguyên
        answers["PYT-WAIT"] = {"vnp_TransactionStatus": "01"}
        r = client.post("/api/payments/reconcile", headers=A, json={"id": pid}).json()
        assert r["outcome"] == "waiting" and status_of("PYT-WAIT") == "pending"
        # Lỗi kết nối VNPay -> giữ nguyên đơn
        answers["PYT-WAIT"] = vnpay.VnpayQueryError("timeout")
        assert client.post("/api/payments/reconcile", headers=A, json={"id": pid}).json()["outcome"] == "error"
        assert status_of("PYT-WAIT") == "pending"

        # Quá hạn và chưa trả tiền -> thất bại.
        # (Không gọi /reconcile-pending ở đây vì nó đối soát cả đơn thật trong DB — chỉ kiểm tra quyền.)
        assert client.post("/api/payments/reconcile-pending", headers=S).status_code == 403
        pid = new_order("PYT-EXP", minutes_ago=60)
        answers["PYT-EXP"] = {"vnp_TransactionStatus": "01"}
        assert client.post("/api/payments/reconcile", headers=A, json={"id": pid}).json()["outcome"] == "expired"
        assert status_of("PYT-EXP") == "failed"
        assert course not in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]

        # Học viên đã trả tiền nhưng đóng tab -> đối soát hoàn tất + ghi danh
        pid = new_order("PYT-PAID", minutes_ago=3)
        answers["PYT-PAID"] = {"vnp_TransactionStatus": "00"}
        r = client.post("/api/payments/reconcile", headers=A, json={"id": pid}).json()
        assert r["outcome"] == "paid" and r["data"]["status"] == "completed" and r["data"]["enrolled"]
        assert course in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]
        # Đơn đã xử lý thì không đối soát lại
        assert client.post("/api/payments/reconcile", headers=A, json={"id": pid}).json()["outcome"] == "not_pending"

        # Đơn cũ chưa được xác minh không tạo thêm lượt thanh toán.
        client.request("DELETE", f"/api/enrollments?course_id={course}", headers=S)
        execute(db, "DELETE FROM payments WHERE course_id = :c", c=course)
        old_id = new_order("PYT-OLD", minutes_ago=5)
        answers["PYT-OLD"] = {"vnp_TransactionStatus": "00"}
        r = client.post("/api/payments/vnpay/create", headers=S, json={"course_id": course})
        assert r.status_code == 409 and status_of("PYT-OLD") == "pending"
        assert client.post("/api/payments/reconcile", headers=A, json={"id": old_id}).json()["outcome"] == "paid"
        assert status_of("PYT-OLD") == "completed"

        # Đơn đã hoàn tiền không bao giờ bị lật lại thành công
        execute(db, "UPDATE payments SET status='refunded' WHERE transaction_ref='PYT-OLD'")
        from app.routers.payments import _mark_paid
        _mark_paid(db, q_one(db, "SELECT * FROM payments WHERE transaction_ref='PYT-OLD'"))
        assert status_of("PYT-OLD") == "refunded"
    finally:
        execute(db, "DELETE FROM payments WHERE course_id = :c", c=course)
        execute(db, "DELETE FROM enrollments WHERE course_id = :c", c=course)
        db.close()


def test_vnpay_refund(tokens, course, monkeypatch):
    """Hoàn tiền: VNPay đồng ý -> refunded (+ thu hồi quyền học tùy chọn); VNPay từ chối -> giữ nguyên."""
    from app.core.config import settings
    from app.core.database import SessionLocal, execute, q_one
    from app.services import vnpay

    monkeypatch.setattr(settings, "vnpay_tmn_code", "TESTCODE")
    monkeypatch.setattr(settings, "vnpay_hash_secret", "TESTSECRET")
    A, T, S = _h(tokens["admin"]), _h(tokens["teacher"]), _h(tokens["student"])
    client.put("/api/courses", headers=_h(tokens["admin"]), json={"id": course, "title": "PYTEST Refund", "description": "d",
                                                  "price": 300000, "status": "published"})
    reply = {"code": "00"}
    sent = []

    def fake_refund(**kw):
        sent.append(kw)
        return {"vnp_ResponseCode": reply["code"], "vnp_Message": "x", "vnp_TransactionNo": "777",
                "vnp_TransactionType": "02", "vnp_TransactionStatus": "00", "vnp_TxnRef": kw["txn_ref"], "vnp_Amount": str(int(kw["amount"] * 100))}

    monkeypatch.setattr(vnpay, "refund_transaction", fake_refund)
    db = SessionLocal()
    sid = q_one(db, "SELECT id FROM users WHERE email = :e", e=STUDENT[0])["id"]

    def paid_order(ref, method="vnpay"):
        execute(db, "INSERT INTO payments (user_id, course_id, amount, method, status, transaction_ref, "
                    "gateway_txn_no, paid_at) VALUES (:u, :c, 300000, :m, 'completed', :r, '555', NOW())",
                u=sid, c=course, r=ref, m=method)
        execute(db, "INSERT IGNORE INTO enrollments (user_id, course_id) VALUES (:u, :c)", u=sid, c=course)
        return q_one(db, "SELECT id FROM payments WHERE transaction_ref = :r", r=ref)["id"]

    def enrolled():
        return course in client.get("/api/enrollments?ids_only=1", headers=S).json()["data"]

    try:
        pid = paid_order("PYT-RF1")
        body = {"id": pid, "reason": "Học viên yêu cầu hoàn tiền", "revoke_access": True}
        # Quyền + kiểm tra dữ liệu
        assert client.post("/api/payments/refund", headers=S, json=body).status_code == 403
        assert client.post("/api/payments/refund", headers=A, json={**body, "reason": "x"}).status_code == 400
        # VNPay từ chối -> đơn giữ nguyên, vẫn học được
        reply["code"] = "95"
        r = client.post("/api/payments/refund", headers=A, json=body)
        assert r.status_code == 409 and "95" in r.json()["message"]
        db.commit()
        assert q_one(db, "SELECT status FROM payments WHERE id=:i", i=pid)["status"] == "completed" and enrolled()
        # VNPay đồng ý -> refunded + thu hồi quyền học; gửi đúng số tiền / mã GD gốc
        reply["code"] = "00"
        r = client.post("/api/payments/refund", headers=A, json=body).json()
        assert r["success"] and r["revoked"] and r["data"]["status"] == "refunded"
        assert r["data"]["refund_txn_no"] == "777" and r["data"]["refund_reason"] == body["reason"]
        assert sent[-1]["amount"] == 300000 and sent[-1]["transaction_no"] == "555"
        assert not enrolled()
        # Không hoàn tiền 2 lần
        assert client.post("/api/payments/refund", headers=A, json=body).status_code == 409

        # Đơn cũ thiếu giao dịch VNPay hợp lệ: không ghi nhận giả là đã hoàn tiền.
        n_calls = len(sent)
        pid2 = paid_order("PYT-RF2", method="card")
        r = client.post("/api/payments/refund", headers=A,
                        json={"id": pid2, "reason": "Hoàn tiền thủ công", "revoke_access": False})
        assert r.status_code == 409 and len(sent) == n_calls and enrolled()
    finally:
        execute(db, "DELETE FROM payments WHERE course_id = :c", c=course)
        execute(db, "DELETE FROM enrollments WHERE course_id = :c", c=course)
        db.close()


@pytest.mark.parametrize("duration,max_attempts", [(None, None), (5, 2)])
def test_quiz_intro_does_not_start_attempt(tokens, course, duration, max_attempts):
    """Xem giới thiệu không tốn lượt; tiếp tục lượt hết hạn/đã nộp không tạo lượt mới."""
    from app.core.database import SessionLocal, execute, q_scalar

    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    qz = int(client.post("/api/quizzes", headers=T, json={
        "course_id": course, "title": "PYTEST Giới thiệu", "duration": duration,
        "max_attempts": max_attempts, "passing_score": 70}).json()["id"])
    assert client.get(f"/api/quizzes?id={qz}", headers=S).json()["data"]["can_attempt"] is False
    own = client.get(f"/api/quizzes?id={qz}", headers=T).json()["data"]
    assert own["can_attempt"] is True and own["is_preview"] is True
    client.post("/api/enrollments", headers=S, json={"course_id": course})
    # Đề rỗng không tạo lượt ngay cả khi gọi lấy câu hỏi.
    empty = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    assert empty["data"] == [] and "attempt_token" not in empty
    client.post("/api/quizzes/questions", headers=T, json={
        "quiz_id": qz, "content": "1+1?", "option_a": "2", "option_b": "3", "correct_answer": "A"})
    for _ in range(2):
        intro = client.get(f"/api/quizzes?id={qz}", headers=S).json()["data"]
        assert intro["question_count"] == 1 and intro["my_attempts"] == 0
        assert intro["can_attempt"] is True and intro["is_preview"] is False
        assert intro["my_status"]["in_progress"] is False
        assert intro["my_status"]["attempts_used"] == 0
        assert intro["my_status"]["attempts_left"] == max_attempts
        assert "attempt_token" not in intro and "questions" not in intro
    assert client.get(f"/api/quizzes/questions?quiz_id={qz}&resume_only=1", headers=S).status_code == 403
    start = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    info = client.get(f"/api/quizzes?id={qz}", headers=S).json()["data"]
    assert info["my_attempts"] == 1 and info["my_status"]["in_progress"] is True
    assert info["my_status"]["attempts_used"] == 1
    resumed = client.get(f"/api/quizzes/questions?quiz_id={qz}&resume_only=1", headers=S).json()
    assert resumed["attempt_token"] == start["attempt_token"] and resumed["attempts_used"] == 1
    aid = int(start["attempt_token"].split(".")[0])
    if duration:
        with SessionLocal() as db:
            execute(db, "UPDATE quiz_attempts SET started_ts=:t WHERE id=:id",
                    t=int(time.time()) - duration * 60 - 61, id=aid)
    else:
        submitted = client.post("/api/quizzes/submit", headers=S, json={
            "quiz_id": qz, "answers": {str(start["data"][0]["id"]): "A"},
            "attempt_token": start["attempt_token"]})
        assert submitted.status_code == 200
    # Nút Tiếp tục giữ nguyên ý định, không ngầm mở lượt kế tiếp.
    assert client.get(f"/api/quizzes/questions?quiz_id={qz}&resume_only=1", headers=S).status_code == 403
    ended = client.get(f"/api/quizzes?id={qz}", headers=S).json()["data"]
    assert ended["my_attempts"] == 1 and ended["my_status"]["in_progress"] is False
    assert ended["my_status"]["attempts_used"] == 1
    assert ended["my_status"]["submitted"] == (0 if duration else 1)
    listed = client.get(f"/api/quizzes?course_id={course}", headers=S).json()["data"]
    listed_status = next(q["my_status"] for q in listed if q["id"] == qz)
    assert listed_status == ended["my_status"]
    with SessionLocal() as db:
        assert q_scalar(db, "SELECT COUNT(*) FROM quiz_attempts WHERE quiz_id=:q", q=qz) == 1
    fresh = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    assert fresh["attempts_used"] == 2 and fresh["attempt_token"] != start["attempt_token"]


def test_quiz_attempt_rules(tokens, course):
    """Chỉ lấy đề sau xác nhận mới bắt đầu lượt; chủ khóa làm thử không lưu."""
    T, S = _h(tokens["teacher"]), _h(tokens["student"])
    other = _h(_token("binh.tran@studyonline.vn", "123456"))
    qz = int(client.post("/api/quizzes", headers=T, json={
        "course_id": course, "title": "Có giờ", "duration": 10, "max_attempts": 2}).json()["id"])
    client.post("/api/quizzes/questions", headers=T, json={
        "quiz_id": qz, "content": "1+1?", "option_a": "1", "option_b": "2", "option_c": "3", "option_d": "4",
        "correct_answer": "B", "explanation": "Vì 1+1=2"})
    client.post("/api/enrollments", headers=S, json={"course_id": course})

    # Mở lại đề: tiếp tục đúng lượt cũ (cùng token), không được cấp thêm giờ, không tốn thêm lượt
    a = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    b = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    assert a["attempt_token"] == b["attempt_token"] and b["attempts_used"] == 1
    assert b["remaining_sec"] <= a["remaining_sec"] <= 600
    qid = a["data"][0]["id"]
    # Không có token -> từ chối; nộp đúng lượt -> được chấm; nộp lại lượt đã xong -> từ chối
    assert client.post("/api/quizzes/submit", headers=S, json={"quiz_id": qz, "answers": {}}).status_code == 400
    r1 = client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": qz, "answers": {str(qid): "A"}, "attempt_token": a["attempt_token"]}).json()
    assert r1["attempts_left"] == 1 and r1["details"][0]["explanation"] is None
    assert client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": qz, "answers": {str(qid): "B"}, "attempt_token": a["attempt_token"]}).status_code == 403
    # Mở lượt 2 rồi bỏ dở -> vẫn tính là đã dùng: hết lượt, không mở được nữa
    c = client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).json()
    assert c["attempt_token"] != a["attempt_token"] and c["attempts_used"] == 2
    assert client.get(f"/api/quizzes?id={qz}", headers=S).json()["data"]["my_attempts"] == 2
    # Lượt cuối đang làm dở: xem lại lượt 1 không được lộ đáp án; danh sách báo đang làm dở
    old = client.get(f"/api/quizzes/results?id={r1['result_id']}", headers=S).json()
    assert old["answers_revealed"] is False and old["details"][0]["correct_answer"] is None
    st = [q for q in client.get("/api/quizzes", headers=S).json()["data"] if q["id"] == qz][0]["my_status"]
    assert st["in_progress"] is True and 0 < st["remaining_sec"] <= 600
    # Lượt cuối: có đáp án đúng + giải thích
    r2 = client.post("/api/quizzes/submit", headers=S, json={
        "quiz_id": qz, "answers": {str(qid): "B"}, "attempt_token": c["attempt_token"]}).json()
    assert r2["answers_revealed"] is True and r2["details"][0]["explanation"] == "Vì 1+1=2"
    assert client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=S).status_code == 403

    # Giảng viên khác: không mở đề, không nộp bài quiz của khóa không phải của mình
    assert client.get(f"/api/quizzes/questions?quiz_id={qz}", headers=other).status_code == 403
    assert client.post("/api/quizzes/submit", headers=other, json={"quiz_id": qz, "answers": {}}).status_code == 403

    # Chủ khóa làm thử: có kết quả + giải thích nhưng không lưu -> quiz không có lượt làm mới
    before = [q for q in client.get("/api/quizzes", headers=T).json()["data"] if q["id"] == qz][0]["attempt_count"]
    own = client.post("/api/quizzes/submit", headers=T, json={"quiz_id": qz, "answers": {str(qid): "B"}}).json()
    assert own["score"] == 1 and own["details"][0]["explanation"] == "Vì 1+1=2"
    after = [q for q in client.get("/api/quizzes", headers=T).json()["data"] if q["id"] == qz][0]["attempt_count"]
    assert before == after == 2
    client.request("DELETE", f"/api/enrollments?course_id={course}", headers=S)
