"""Purchase and access regression tests using rolled-back MySQL transactions."""
import json
from urllib.parse import parse_qsl, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import engine, execute, get_db, q_all, q_scalar
from app.core.security import create_token
from app.main import app
from app.services import vnpay
from app.services.original_lectures import lecture_directory


@pytest.fixture()
def purchase_context():
    with engine.connect() as connection, connection.begin() as transaction:
        sessions = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")

        def database():
            with sessions() as db:
                yield db

        def headers(user):
            return {"Authorization": f"Bearer {create_token(user)}"}

        with sessions() as db:
            users = q_all(db, "SELECT id, fullname, email, role, token_version FROM users WHERE is_active = 1 ORDER BY id")
        student = next(user for user in users if user["role"] == "student")
        teacher, other_teacher = [user for user in users if user["role"] == "teacher"][:2]
        admin = next(user for user in users if user["role"] == "admin")
        app.dependency_overrides[get_db] = database
        client = TestClient(app)
        try:
            course = client.post("/api/courses", headers=headers(admin), json={
                "title": "Paid course regression", "price": 149000,
                "status": "published", "teacher_id": teacher["id"],
            })
            assert course.status_code == 200, course.text
            course_id = course.json()["id"]
            with sessions() as db:
                chapter_id = execute(db, "INSERT INTO chapters (course_id, chapter_name) VALUES (:c, 'Chapter')",
                                     c=course_id).lastrowid
                lesson_id = execute(db, """INSERT INTO lessons
                    (chapter_id, title, description, video_url, document_url, is_free, status)
                    VALUES (:ch, 'Lesson', 'Protected description', 'https://example.test/video',
                            'https://example.test/document', 1, 'published')""", ch=chapter_id).lastrowid
                execute(db, "INSERT INTO enrollments (user_id, course_id) VALUES (:u, :c)",
                        u=student["id"], c=course_id)
            yield client, sessions, course_id, chapter_id, lesson_id, {
                "student": headers(student), "teacher": headers(teacher),
                "other": headers(other_teacher), "admin": headers(admin),
            }
        finally:
            app.dependency_overrides.pop(get_db, None)
            client.close()
            transaction.rollback()


def test_catalog_duration_tracks_published_video_for_all_roles(purchase_context):
    client, sessions, course_id, chapter_id, lesson_id, roles = purchase_context
    with sessions() as db:
        execute(db, "UPDATE lessons SET duration=179 WHERE id=:id", id=lesson_id)
        second = execute(db, """INSERT INTO chapters (course_id, chapter_name, order_index)
                              VALUES (:c, 'Next chapter', 2)""", c=course_id).lastrowid
        execute(db, """INSERT INTO lessons (chapter_id,title,video_url,duration,status) VALUES
            (:ch, 'Draft', 'https://example.test/draft', 300, 'draft'),
            (:ch, 'Reading', '', 90, 'published'),
            (:ch, 'Listening', 'https://example.test/listen', 182, 'published')""", ch=second)
    for headers in ({}, roles["student"], roles["teacher"], roles["admin"]):
        detail = client.get(f"/api/courses?id={course_id}", headers=headers).json()["data"]
        listing = client.get("/api/courses", headers=headers).json()["data"]
        for result in (detail, next(c for c in listing if c["id"] == course_id)):
            assert (result["chapter_count"], result["lesson_count"], result["video_duration"]) == (2, 3, 361)
    assert client.put("/api/lessons", headers=roles["teacher"], json={
        "id": lesson_id, "title":"Edited", "video_url":"https://example.test/video", "duration":181,
    }).status_code == 200
    assert client.get(f"/api/courses?id={course_id}").json()["data"]["video_duration"] == 363


def test_legacy_enrollment_and_preview_flag_do_not_unlock_paid_content(purchase_context):
    client, sessions, course_id, chapter_id, lesson_id, roles = purchase_context
    assert client.get(f"/api/courses?id={course_id}").json()["data"]["price"] == "149000.00"
    assert client.get(f"/api/lessons?id={lesson_id}").status_code == 403
    outline = client.get(f"/api/lessons?chapter_id={chapter_id}", headers=roles["student"]).json()["data"]
    assert outline == [{
        "id": lesson_id, "chapter_id": chapter_id, "title": "Lesson",
        "duration": 0, "order_index": 0, "locked": True,
        "description": None, "video_url": None, "document_url": None,
        "video_src": None, "document_src": None,
    }]
    assert course_id not in client.get("/api/enrollments?ids_only=1", headers=roles["student"]).json()["data"]
    assert client.post("/api/enrollments", headers=roles["student"], json={"course_id": course_id}).status_code == 402
    assert client.post("/api/progress", headers=roles["student"], json={"lesson_id": lesson_id}).status_code == 403
    assert client.get(f"/api/courses/materials?course_id={course_id}", headers=roles["student"]).status_code == 403
    assert client.get(f"/api/lessons?id={lesson_id}", headers=roles["teacher"]).status_code == 200
    assert client.get(f"/api/lessons?id={lesson_id}", headers=roles["other"]).status_code == 403

    data = {"id": course_id, "title": "Edited"}
    assert client.put("/api/courses", headers=roles["teacher"], json={**data, "price": 99000}).status_code == 403
    assert client.put("/api/courses", headers=roles["teacher"], json=data).status_code == 200
    assert client.get("/api/payments/manage", headers=roles["teacher"]).status_code == 403
    assert client.put("/api/courses", headers=roles["admin"], json={**data, "price": 179000}).status_code == 200
    with sessions() as db:
        assert q_scalar(db, "SELECT price FROM courses WHERE id=:id", id=course_id) == 179000


def test_original_lecture_uses_same_access_as_lesson(purchase_context, monkeypatch, tmp_path):
    client, sessions, course_id, chapter_id, lesson_id, roles = purchase_context
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    folder = lecture_directory(lesson_id)
    folder.mkdir(parents=True)
    name = "a1b2c3d4e5f60718.mp4"
    (folder / name).write_bytes(b"lecture fixture")
    (folder / "lecture.json").write_text(json.dumps({"file": name, "duration": 724}), encoding="utf-8")

    with sessions() as db:
        execute(db, "UPDATE courses SET price=0 WHERE id=:id", id=course_id)
    for role in ("student", "teacher", "admin"):
        detail = client.get(f"/api/lessons?id={lesson_id}", headers=roles[role]).json()["data"]
        outline = client.get(f"/api/lessons?chapter_id={chapter_id}", headers=roles[role]).json()["data"]
        lecture = detail["lecture"]
        assert lecture["duration"] == outline[0]["lecture"]["duration"] == 724
        assert detail["video_url"] == "https://example.test/video"
        response = client.get(lecture["src"], headers={"Range": "bytes=0-6"})
        assert response.status_code == 206 and response.content == b"lecture"

    student = client.get(f"/api/lessons?id={lesson_id}", headers=roles["student"]).json()["data"]
    with sessions() as db:
        execute(db, "UPDATE courses SET price=149000 WHERE id=:id", id=course_id)
    locked = client.get(f"/api/lessons?chapter_id={chapter_id}", headers=roles["student"]).json()["data"]
    assert locked[0]["locked"] and "lecture" not in locked[0]
    assert client.get(student["lecture"]["src"]).status_code == 403


def test_vnpay_grants_access_only_once_after_confirmation(purchase_context, monkeypatch):
    client, sessions, course_id, _, lesson_id, roles = purchase_context
    student = roles["student"]
    monkeypatch.setattr(settings, "payment_simulator", False)
    monkeypatch.setattr(settings, "vnpay_tmn_code", "TESTCODE")
    monkeypatch.setattr(settings, "vnpay_hash_secret", "isolated-test-secret")

    def checkout(price=149000):
        return client.post("/api/payments/vnpay/create", headers=student, json={
            "course_id": course_id, "expected_price": price,
        })

    def callback(ref, response, transaction_status, amount=149000, valid_signature=True):
        params = {
            "vnp_TmnCode": "TESTCODE", "vnp_TxnRef": ref, "vnp_Amount": str(amount * 100),
            "vnp_ResponseCode": response, "vnp_TransactionStatus": transaction_status,
            "vnp_TransactionNo": "123456", "vnp_BankCode": "NCB",
        }
        params["vnp_SecureHash"] = vnpay._sign(vnpay._hash_data(params)) if valid_signature else "0" * 128
        return client.get("/api/payments/vnpay/ipn", params=params).json()["RspCode"]

    def check(ref, status, accessible=False):
        payload = client.get(f"/api/payments/status?ref={ref}", headers=student).json()["data"]
        assert payload["status"] == status
        assert payload["enrolled"] == accessible
        result = client.get(f"/api/lessons?id={lesson_id}", headers=student)
        assert result.status_code == (200 if accessible else 403)
        if accessible:
            assert result.json()["data"]["description"] == "Protected description"

    assert checkout(100000).status_code == 409
    order = checkout()
    assert order.status_code == 200, order.text
    ref = order.json()["transaction_ref"]
    sent = dict(parse_qsl(urlsplit(order.json()["payment_url"]).query))
    assert sent["vnp_Amount"] == "14900000" and vnpay.verify(sent)
    assert checkout().json()["transaction_ref"] == ref
    assert callback(ref, "00", "01") == "99"
    check(ref, "pending")
    assert callback(ref, "24", "02") == "00"
    check(ref, "failed")

    ref = checkout().json()["transaction_ref"]
    assert callback(ref, "00", "00", valid_signature=False) == "97"
    assert callback(ref, "00", "00", amount=150000) == "04"
    check(ref, "pending")
    assert callback(ref, "00", "00") == "00"
    assert callback(ref, "00", "00") == "02"
    check(ref, "completed", True)
    assert course_id in client.get("/api/enrollments?ids_only=1", headers=student).json()["data"]
    report = client.get(f"/api/payments/manage?course_id={course_id}&status=completed", headers=roles["admin"])
    assert [payment["transaction_ref"] for payment in report.json()["data"]] == [ref]
    with sessions() as db:
        assert q_scalar(db, "SELECT COUNT(*) FROM enrollments WHERE course_id=:c", c=course_id) == 1
        assert q_scalar(db, "SELECT COUNT(*) FROM payments WHERE course_id=:c", c=course_id) == 2
