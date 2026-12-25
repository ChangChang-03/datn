"""Lưu mục tiêu nghề cho gợi ý khóa học.

DB đã chạy migration 0026 (có cột career_goal) -> mục tiêu nghề lưu vào hồ sơ người học.
DB chưa chạy migration này -> chỉ lưu trình độ; mục tiêu nghề do trình duyệt ghi nhớ và gửi lên qua tham số career.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.database import SessionLocal
from app.main import app
from app.routers import recommendations as rr
from test_api import STUDENT, _h, _token

client = TestClient(app)


# Tài khoản học viên mẫu; hồ sơ người học được chụp lại trước test và trả về như cũ sau test
@pytest.fixture
def student():
    with SessionLocal() as db:
        uid = db.execute(text('SELECT id FROM users WHERE email=:e'), {'e': STUDENT[0]}).scalar()
        before = db.execute(text('SELECT * FROM learner_profiles WHERE user_id=:u'), {'u': uid}).mappings().first()
        before = dict(before) if before else None
    try:
        yield {'id': uid, 'headers': _h(_token(*STUDENT))}
    finally:
        with SessionLocal() as db:
            db.execute(text('DELETE FROM learner_profiles WHERE user_id=:u'), {'u': uid})
            if before:
                columns = ', '.join(before)
                values = ', '.join(f':{name}' for name in before)
                db.execute(text(f'INSERT INTO learner_profiles ({columns}) VALUES ({values})'), before)
            db.commit()


# DB chưa có cột career_goal: lưu được trình độ, không lỗi; gợi ý vẫn tính theo tham số career
def test_without_career_column_saves_level_and_uses_career_param(student, monkeypatch):
    monkeypatch.setattr(rr, '_career_column_ready', lambda db: False)
    headers = student['headers']

    saved = client.put('/api/recommendations/profile', headers=headers,
                       json={'career_goal': 'tester', 'level': 'beginner'})
    assert saved.status_code == 200, saved.text
    assert saved.json()['data'] == {'career_goal': None, 'level': 'beginner'}

    plain = client.get('/api/recommendations/courses', headers=headers)
    assert plain.status_code == 200, plain.text
    assert plain.json()['data']['profile'] == {'career_goal': None, 'level': 'beginner'}
    assert plain.json()['data']['items'] == []

    res = client.get('/api/recommendations/courses', params={'career': 'tester'}, headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()['data']
    assert data['method'] in ('embedding', 'keyword')
    assert data['items'], 'phải có ít nhất 1 khóa được gợi ý cho mục tiêu tester'


# DB đã có cột career_goal: mục tiêu nghề được lưu vào hồ sơ và tự dùng khi không truyền tham số
def test_with_career_column_stores_goal_in_profile(student):
    with SessionLocal() as db:
        if not rr._career_column_ready(db):
            pytest.skip('DB chưa chạy migration 0026_learner_career_goal')
    headers = student['headers']

    saved = client.put('/api/recommendations/profile', headers=headers,
                       json={'career_goal': 'tester', 'level': 'intermediate'})
    assert saved.status_code == 200, saved.text
    assert saved.json()['data'] == {'career_goal': 'tester', 'level': 'intermediate'}

    res = client.get('/api/recommendations/courses', headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()['data']
    assert data['profile'] == {'career_goal': 'tester', 'level': 'intermediate'}
    assert data['method'] in ('embedding', 'keyword') and data['items']
