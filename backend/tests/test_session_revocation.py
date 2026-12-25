"""Session revocation against an isolated SQLite database, never production users."""
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine,event,text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.main import app
from app.core.database import get_db
from app.core.security import hash_password,verify_password
from app.routers import auth

@pytest.fixture
def client():
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    # SQLite has no row locks. MySQL uses FOR UPDATE unchanged in production.
    @event.listens_for(engine,'before_cursor_execute',retval=True)
    def sqlite_lock_syntax(conn,cursor,statement,parameters,context,executemany):
        return statement.replace(' FOR UPDATE',''),parameters
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE users (id INTEGER PRIMARY KEY, fullname TEXT, email TEXT UNIQUE, role TEXT, is_active INTEGER DEFAULT 1, password TEXT, token_version INTEGER DEFAULT 0)'))
        connection.execute(text('CREATE TABLE learner_profiles (user_id INTEGER PRIMARY KEY, goal TEXT, level TEXT, skipped INTEGER NOT NULL DEFAULT 0)'))
        for i,role in enumerate(['student','teacher','admin'],1):
            connection.execute(text('INSERT INTO users VALUES (:id,:name,:email,:role,1,:password,0)'),{'id':i,'name':'Test User','email':role+'@test.invalid','role':role,'password':hash_password('OldPass123!')})
    def db():
        with Session(engine) as session:yield session
    previous=dict(app.dependency_overrides)
    app.dependency_overrides[get_db]=db
    try:yield TestClient(app,raise_server_exceptions=False),engine
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(previous);engine.dispose()

def login(client,role='student',password='OldPass123!'):
    return client.post('/api/auth/login',json={'email':role+'@test.invalid','password':password})
def headers(token):return {'Authorization':'Bearer '+token}

@pytest.mark.parametrize('role',['student','teacher','admin'])
def test_password_change_revokes_old_tokens_and_keeps_new_session(client,role):
    api,engine=client;old=login(api,role).json()['token']
    response=api.post('/api/auth/change-password',headers=headers(old),json={'old_password':'OldPass123!','new_password':'NewPass456!'})
    assert response.status_code==200
    fresh=response.json()['token'];assert fresh!=old
    assert api.get('/api/auth/me',headers=headers(old)).status_code==401
    assert api.get('/api/auth/me',headers=headers(fresh)).status_code==200
    assert login(api,role).status_code==401
    assert login(api,role,'NewPass456!').status_code==200
    with engine.connect() as connection:
        row=connection.execute(text('SELECT token_version,password,role,is_active FROM users WHERE email=:email'),{'email':role+'@test.invalid'}).mappings().one()
        assert row['token_version']==1 and verify_password('NewPass456!',row['password'])
        assert row['role']==role and row['is_active']==1

@pytest.mark.parametrize('role',['student','teacher','admin'])
def test_logout_revokes_all_old_tokens_and_allows_new_login(client,role):
    api,engine=client;old=login(api,role).json()['token']
    assert api.post('/api/auth/logout',headers=headers(old)).status_code==200
    assert api.get('/api/auth/me',headers=headers(old)).status_code==401
    assert api.post('/api/auth/logout',headers=headers(old)).status_code==401
    fresh=login(api,role).json()['token']
    assert fresh!=old and api.get('/api/auth/me',headers=headers(fresh)).status_code==200

@pytest.mark.parametrize('body',[{'old_password':'Wrong','new_password':'NewPass456!'},{'old_password':'OldPass123!','new_password':'x'}])
def test_invalid_change_does_not_revoke_or_change_password(client,body):
    api,engine=client;old=login(api).json()['token']
    assert api.post('/api/auth/change-password',headers=headers(old),json=body).status_code==400
    assert api.get('/api/auth/me',headers=headers(old)).status_code==200
    assert login(api).status_code==200

def test_logout_requires_authentication(client):
    api,engine=client
    assert api.post('/api/auth/logout').status_code==401
    assert api.post('/api/auth/logout',headers=headers('invalid')).status_code==401
    with engine.connect() as connection:assert connection.execute(text('SELECT SUM(token_version) FROM users')).scalar()==0

def test_failed_write_leaves_old_password_and_token_valid(client,monkeypatch):
    api,engine=client;old=login(api).json()['token']
    def fail(*a,**kw):raise RuntimeError('simulated database failure')
    monkeypatch.setattr(auth,'execute',fail)
    assert api.post('/api/auth/change-password',headers=headers(old),json={'old_password':'OldPass123!','new_password':'NewPass456!'}).status_code==500
    assert api.get('/api/auth/me',headers=headers(old)).status_code==200
    assert login(api).status_code==200

def test_registered_student_must_complete_placement(client, tmp_path, monkeypatch):
    api, engine = client
    credentials = {"email": "new-student@test.invalid", "password": "NewStudent123!"}
    registered = api.post("/api/auth/register", json={
        **credentials, "fullname": "Placement Student", "confirm_password": credentials["password"],
    })
    assert registered.status_code == 200
    assert "token" not in registered.json()
    assert api.get("/api/placement").status_code == 401

    later_session = api.post("/api/auth/login", json=credentials)
    assert later_session.status_code == 200
    assert later_session.json()["user"]["onboarding_required"] is True
    auth_headers = headers(later_session.json()["token"])
    assert api.get("/api/enrollments?ids_only=1", headers=auth_headers).status_code == 403
    from app.services import placement as p
    import json
    from collections import Counter
    monkeypatch.setattr(p, "PATH", tmp_path / "test.db")
    monkeypatch.setattr(p, "process", lambda key: None)
    def post(url, **body):
        return api.post("/api/placement/"+url, headers=auth_headers, json=body)
    assert post("start", goal="career").status_code == 400
    assert api.get("/api/placement/bank", headers=auth_headers).status_code == 403
    body = dict(goal="career", minutes=30)
    paper = post("start", **body).json()["data"]
    assert post("start", **body).json()["data"]["id"] == paper["id"]
    overview_url = "/api/placement/dashboard?include_active=true"
    assert api.get(overview_url, headers=auth_headers).json()["data"] == {"in_progress": True}
    assert len(paper["questions"]) == 40
    assert all("answer" not in q and "explanation" not in q for q in paper["questions"])
    url = "attempts/"+str(paper["id"])
    assert api.get("/api/placement/results/1", headers=auth_headers).status_code == 409
    assert api.post("/api/placement/"+url, headers=headers(login(api).json()["token"]), json={}).status_code == 404
    assert post(url, answers={"999": 2}).status_code == 400
    with p.store() as con:
        full = json.loads(con.execute("SELECT paper FROM attempts").fetchone()[0])
    for s in p.SKILLS:
        assert Counter(q["difficulty"] for q in full if q["skill"]==s) == p.QUOTA
    for n, level in [(0,"beginner"),(15,"beginner"),(16,"intermediate"),(27,"intermediate"),(28,"advanced"),(40,"advanced")]:
        answers = {str(q["id"]): q["answer"] for q in full[:n]}
        graded = p.grade(full, answers)
        assert graded["score"] == n*2.5 and graded["level"] == level
    assert post(url, answers=answers).status_code == 200
    assert api.get("/api/placement", headers=auth_headers).json()["data"]["active"]["answers"] == answers
    result = post(url, submit=True, score=0)
    assert result.json()["data"]["score"] == 100
    monkeypatch.setattr(p, "track_lessons", lambda *args: [])
    overview = api.get("/api/placement/dashboard", headers=auth_headers).json()["data"]
    assert api.get(overview_url, headers=auth_headers).json()["data"] == overview
    assert overview["score"] == 100 and overview["goal"] == "career"
    assert set(overview) == {"score", "level", "goal", "parts", "courses", "stage"}
    other = headers(login(api).json()["token"])
    assert api.get("/api/placement/dashboard", headers=other).json()["data"] is None
    courses = "/api/placement/results/1/courses"
    assert api.get(courses, headers=auth_headers).json()["data"] == []
    assert api.get(courses, headers=headers(login(api).json()["token"])).status_code == 404
    assert post(url, submit=True, answers={"1":1}).json()["data"]["score"] == 100
    assert post("start", **body).status_code == 409
    assert api.post("/api/auth/login", json=credentials).json()["user"]["onboarding_required"] is False
    with engine.connect() as connection:
        assert tuple(connection.execute(text("SELECT goal, level FROM learner_profiles")).one()) == ("career", "advanced")
    with p.store() as con:
        con.execute("UPDATE attempts SET finished=finished-?", (365*86400,))
    assert post("start", goal="exam", minutes=15).status_code == 409
    state = api.get("/api/placement", headers=auth_headers).json()["data"]
    assert len(state["history"]) == 1 and state["latest"]["score"] == 100


def test_placement_editor(client, tmp_path, monkeypatch):
    from app.services import placement as p
    monkeypatch.setattr(p, "PATH", tmp_path / "bank.db")
    api,_ = client
    h = headers(login(api, "teacher").json()["token"])
    item = next(p.seed())
    monkeypatch.setattr(p, "generate", lambda *a: item)
    url = "/api/placement/bank"
    draft = api.post("/api/placement/generate", json=item, headers=h).json()["data"]
    assert draft["state"]=="draft"
    with p.store() as con:
        assert len(p.bank(con, True)) == 40
    assert api.post(url, json=dict(draft, state="approved",prompt="Updated?"), headers=h).status_code==200
    assert len(api.get(url, headers=h).json()["data"])==41
    assert api.post(url,json=dict(draft,state="deleted"),headers=h).status_code==200
    assert api.post(url,json={"id":1,"state":"deleted"},headers=h).status_code==409


def test_placement_ai_constraints(monkeypatch, tmp_path):
    from app.services import placement as p
    monkeypatch.setattr(p, "PATH", tmp_path / "ai.db")
    with p.store() as con:
        row = dict(minutes=30, goal="career", result=p.dump(p.grade(p.draw(con), {})))
    monkeypatch.setattr(p, "q_all", lambda *a, **kw:[dict(id=7,title="Listening",course="English",level="beginner",slug="ung-tuyen-thuc-tap")])
    def fake(system, payload):
        assert len(payload["responses"])==40
        return dict(summary="Ôn thêm",score=100,priority=list(p.SKILLS),lessons=[9999,7])
    monkeypatch.setattr(p,"generate",fake)
    plan = p.advice(None,row)
    assert plan["ai"] and [x["id"] for x in plan["lessons"]]==[7] and "score" not in plan
    monkeypatch.setattr(p,"generate",lambda *args: {})
    assert not p.advice(None,row)["ai"]


def test_media_signature_bound_to_session_version():
    import time
    from app.core.media import signed_src,verify
    from urllib.parse import urlsplit,parse_qs
    link=signed_src({'id':1,'token_version':3},{'id':7,'document_url':'/uploads/documents/test.pdf'},'document')
    query=parse_qs(urlsplit(link).query)
    assert verify(1,7,'document',int(query['exp'][0]),query['sig'][0],3)
    assert not verify(1,7,'document',int(query['exp'][0]),query['sig'][0],4)
    assert not verify(1,7,'document',int(time.time())-1,query['sig'][0],3)


def test_concurrent_stale_password_request_cannot_overwrite_new_password(client):
    from app.core.responses import ApiError
    api,engine=client
    # Represents a request authenticated before another request commits a change.
    with Session(engine) as db:
        db.execute(text('UPDATE users SET token_version=1 WHERE id=1'));db.commit()
        with pytest.raises(ApiError) as error:
            auth.change_password({'old_password':'OldPass123!','new_password':'StalePass456!'}, {'id':1,'token_version':0},db)
        assert error.value.status==401
    assert login(api).status_code==200
