import json
import time
import pytest

from app.services import placement as p, stage_progress as stages
from app.services.student_tracks import TRACKS
from app.routers.placement import start
from app.core.responses import ApiError


@pytest.mark.parametrize("score,action", [
    (20,"supplement"), (49,"supplement"), (50,"practice"), (69,"practice"),
    (70,"passed"), (84,"passed"), (85,"excellent"), (100,"excellent"),
])
def test_actions(score, action):
    lesson = dict(course_id=1, course="A", slug="a", done=True, chapter_order=1)
    stage = dict(groups=[[lesson]], level="beginner", name="beginner", complete=True)
    grades = [dict(course_id=1, chapter=chapter, pct=(score-20)/.8) for chapter in (1,None)]
    result = stages.assess(stage,grades)
    assert result["outcome"] == action and result["score"] == score
    assert stages.next_stage("beginner", result) == ("intermediate" if score >= 70 else None)
    assert stages.next_stage("advanced", result) == ("specialist" if score >= 85 else None)
    assert stages.next_stage("specialist", result) is None


@pytest.fixture
def stage(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "PATH", tmp_path / "test.db")
    rows = [dict(id=i, course_id=i, title="Lesson", course=slug, slug=slug,
                 level="intermediate", price=0, enrolled=True, done=True,
                 chapter_order=1,lesson_order=1)
            for i,slug in enumerate(TRACKS["career"][1],1)]
    monkeypatch.setattr(p, "track_lessons", lambda *args: rows)
    monkeypatch.setattr(stages, "scores", lambda *args: [])
    start(dict(goal="career", minutes=15), 9, None)
    return rows, submit(24)


def submit(count):
    with p.store() as con:
        query = "SELECT * FROM attempts WHERE uid=9 ORDER BY id DESC LIMIT 1"
        row = con.execute(query).fetchone()
        answers = {str(q["id"]):q["answer"] for q in json.loads(row["paper"])[:count]}
        con.execute("UPDATE attempts SET answers=? WHERE id=?", (p.dump(answers), row["id"]))
        p.finish(con, con.execute(query).fetchone(), int(time.time()))
        return con.execute(query).fetchone()


def test_stage_gate(stage):
    rows, row = stage
    body = dict(goal="career",minutes=15)
    last = rows.pop()
    assert not stages.snapshot(None,row)["complete"]
    last["done"] = False
    rows.append(last)
    assert [c["id"] for c in stages.suggestions(None,row,None)["courses"]] == [3]
    with pytest.raises(ApiError):
        start(body,9,None)
    last["done"] = True
    with pytest.raises(ApiError):
        start(dict(body,goal="exam"),9,None)
    assert stages.suggestions(None,row,None)["stage"]["outcome"] == "missing"
    with pytest.raises(ApiError):
        start(body,9,None)
    with p.store() as con:
        assert con.execute("SELECT count(*) FROM attempts").fetchone()[0] == 1


def test_promotion(stage,monkeypatch):
    rows,row = stage
    for i, slug in enumerate(TRACKS["career"][2],4):
        rows.append(dict(rows[0], slug=slug, course_id=i, id=i, level="advanced", done=False))
    rows.append(dict(rows[0], slug="phong-van-quoc-te", course_id=6, id=6, level="advanced", done=False))
    grades = [dict(course_id=i,chapter=chapter,pct=80 if chapter else 90)
              for i in range(1,4) for chapter in (1,None)]
    monkeypatch.setattr(stages,"scores",lambda *args:grades)
    grades[-1]["pct"] = None
    assert stages.suggestions(None,row,None)["stage"]["outcome"] == "missing"
    grades[-1]["pct"] = 90
    rows[1]["done"] = False
    assert stages.suggestions(None,row,None)["level"] == "intermediate"
    rows[1]["done"] = True
    data = stages.suggestions(None,row,None)
    assert data["stage"]["history"][0]["score"] == 89
    assert data["stage"]["initial"] == "intermediate" and data["score"] == 60
    assert data["level"] == "advanced" and len(data["courses"]) == 2
    assert data["stage"]["bonus"][0]["id"] == 6
    grades.clear()
    data = stages.suggestions(None,row,None)
    assert len(data["stage"]["history"]) == 1 and data["level"] == "advanced"
    with pytest.raises(ApiError):
        start(dict(goal="career",minutes=15),9,None)


def test_quiz_review_and_cache(stage, monkeypatch):
    from fastapi import BackgroundTasks
    rows,row = stage
    monkeypatch.setattr(stages,"scores",lambda *args:[
        dict(course_id=2,chapter=1,pct=55), dict(course_id=2,chapter=None,pct=90)])
    monkeypatch.setattr(p.model_manager,"active_provider",lambda:"fake")
    monkeypatch.setattr(p,"generate",lambda *args:dict(summary="Review",score=99))
    tasks = BackgroundTasks()
    data = stages.suggestions(None,row,tasks)
    assert [x["id"] for x in data["stage"]["review"]] == [2]
    assert len(tasks.tasks)==1
    task = tasks.tasks[0]
    task.func(*task.args)
    data = stages.suggestions(None,row,tasks)
    assert len(tasks.tasks)==1 and data["score"]==60
    assert data["stage"]["progress"][1]["summary"]=="Review"

def test_refresh_keeps_earned_level(stage, monkeypatch):
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.routers import recommendations
    rows, row = stage
    scores = [dict(course_id=i, chapter=chapter, pct=80 if chapter else 90)
              for i in range(1,4) for chapter in (1,None)]
    monkeypatch.setattr(stages, "scores", lambda *args: scores)
    monkeypatch.setattr(recommendations, "_career_column_ready", lambda db: False)
    with Session(create_engine("sqlite://")) as db:
        db.execute(text("CREATE TABLE learner_profiles (user_id INTEGER,level TEXT)"))
        db.execute(text("INSERT INTO learner_profiles VALUES(9,'intermediate')"))
        db.commit()
        stages.refresh(db, 9)
        recommendations.save_career_profile({"level":"beginner"}, {"id":9}, db)
        assert db.execute(text("SELECT level FROM learner_profiles")).scalar_one() == "advanced"
        assert json.loads(row["result"])["score"] == 60


def test_deadline_does_not_reset_placement(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"PATH",tmp_path/"deadline.db")
    body = dict(goal="career",minutes=15)
    start(body,9,None)
    with p.store() as con:
        con.execute("UPDATE attempts SET deadline=1")
        p.finish(con,con.execute("SELECT * FROM attempts").fetchone(),int(time.time()))
    with pytest.raises(ApiError):
        start(body,9,None)

