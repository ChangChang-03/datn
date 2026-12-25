"""Compute stage assessments without changing the original placement score."""
import hashlib
import json
import logging
import time
from statistics import mean

from sqlalchemy import text
from app.services import placement as p
from app.services.analytics_service import topic_scope
from app.services.student_tracks import LEVELS, SPECIALISTS, TRACKS, ranked_lessons


def snapshot(db, row, name=None, lessons=None):
    result = json.loads(row["result"])
    goal = row["goal"]
    name = name or ("specialist" if result.get("action") == "specialist" else result["level"])
    level = "advanced" if name == "specialist" else name
    names = SPECIALISTS[goal] if name == "specialist" else TRACKS[goal][LEVELS.index(level)]
    priority = sorted(p.SKILLS, key=result["parts"].get)
    if lessons is None:
        lessons = p.track_lessons(db, row["uid"])
    ranked = ranked_lessons(lessons, goal, level, priority, name == "specialist")
    groups = [[l for l in ranked if l["slug"] == slug] for slug in names]
    complete = all(group and all(l["done"] for l in group) for group in groups)
    return dict(name=name, level=level, groups=groups, complete=complete, ranked=ranked, result=result)


def scores(db, uid):
    # Keep unattempted assessments in the denominator. Chapter practice uses the
    # last submission, official results follow the grading method of each quiz.
    return p.q_all(db, f"""SELECT q.course_id,q.id,h.order_index AS chapter,
        AVG(100.0*r.score/NULLIF(r.total,0)) AS pct
        FROM quizzes q LEFT JOIN chapters h ON h.id=q.chapter_id
        LEFT JOIN results r ON r.quiz_id=q.id AND r.user_id=:uid AND r.total>0
            AND {topic_scope("q","r")}
        WHERE q.review_lesson_id IS NULL AND q.lesson_id IS NULL
        GROUP BY q.course_id,q.id,h.order_index ORDER BY q.id""", uid=uid)


def assess(stage, grades):
    quizzes, finals, progress = [], [], []
    for group in stage["groups"]:
        if not group:
            continue
        first = group[0]
        chapters = {l["chapter_order"] for l in group}
        # This course spans three stages. Only the last stage takes its final.
        needs_final = first["slug"] != "tieng-anh-thuc-hanh" or stage["level"] == "advanced"
        marks = []
        for grade in grades:
            chapter = grade["chapter"]
            if grade["course_id"] != first["course_id"] or not (
                    chapter in chapters or (chapter is None and needs_final)):
                continue
            pct = None if grade["pct"] is None else float(grade["pct"])
            marks.append(dict(chapter=chapter, pct=pct))
            (quizzes if chapter is not None else finals).append(pct)
        missing = [m["chapter"] for m in marks if m["pct"] is None]
        configured = {m["chapter"] for m in marks}
        unconfigured = not chapters.issubset(configured) or (needs_final and None not in configured)
        progress.append(dict(id=first["course_id"], title=first["course"], total=len(group),
                             done=sum(bool(l["done"]) for l in group), marks=marks,
                             missing=missing, unconfigured=unconfigured))
    def average(values):
        return mean(values) if values and None not in values else None

    quiz, final = average(quizzes), average(finals)
    completion = 100 * sum(i["done"] for i in progress) / max(1, sum(i["total"] for i in progress))
    score = None
    outcome = "learning"
    if stage["complete"]:
        outcome = "missing"
        if quiz is not None and final is not None and not any(i["unconfigured"] for i in progress):
            score = round(quiz * .30 + final * .50 + completion * .20, 2)
            outcome = ("supplement" if score < 50 else "practice" if score < 70 else
                       "excellent" if score >= 85 else "passed")
    return dict(quiz=round(quiz, 2) if quiz is not None else None,
                final=round(final, 2) if final is not None else None, completion=round(completion,2),
                score=score, outcome=outcome, progress=progress, name=stage["name"])


def next_stage(name, assessment):
    if assessment["outcome"] not in ("passed", "excellent") or name == "specialist":
        return None
    if name == "advanced":
        return "specialist" if assessment["outcome"] == "excellent" else None
    return LEVELS[LEVELS.index(name)+1]


def evaluate(db, row):
    uid = row["uid"]
    lessons = p.track_lessons(db, uid)
    grades = scores(db, uid) if lessons else []
    with p.store() as con:
        latest = con.execute("SELECT max(id) FROM attempts WHERE uid=? AND finished IS NOT NULL",
                             (uid,)).fetchone()[0] == row["id"]
        first = con.execute("SELECT result FROM attempts WHERE uid=? AND finished IS NOT NULL ORDER BY id LIMIT 1",
                            (uid,)).fetchone()
        history = [json.loads(r[0]) for r in con.execute(
            "SELECT assessment FROM stage_awards WHERE attempt_id=? ORDER BY rowid", (row["id"],))]
        # Serialize transitions across simultaneous submissions and dashboard reads.
        while True:
            name = history[-1]["next"] if history else None
            stage = snapshot(db, row, name, lessons)
            assessment = assess(stage, grades)
            target = next_stage(stage["name"], assessment)
            if not latest or not target:
                break
            assessment.update(next=target, earned=int(time.time()))
            con.execute("INSERT INTO stage_awards VALUES(?,?,?)",
                        (row["id"], stage["name"], p.dump(assessment)))
            history.append(assessment)
    if latest and history and db is not None:
        # Never overwrite a newer promotion with a stale concurrent read.
        db.execute(text("""UPDATE learner_profiles SET level=:level WHERE user_id=:uid
            AND (level IS NULL OR level='beginner' OR (level='intermediate' AND :level='advanced'))"""),
            dict(uid=uid, level=stage["level"]))
        db.commit()
    initial = json.loads(first[0]) if first else stage["result"]
    stage.update(lessons=lessons, history=history, assessment=assessment, initial=initial["level"], initial_score=initial["score"])
    return stage


def refresh(db, uid):
    """Called after committed lesson/quiz writes. Reads also reconcile interrupted updates."""
    try:
        with p.store() as con:
            row = con.execute("SELECT * FROM attempts WHERE uid=? AND finished IS NOT NULL ORDER BY id DESC LIMIT 1",
                              (uid,)).fetchone()
        if row:
            evaluate(db, row)
    except Exception:
        db.rollback()
        logging.getLogger(__name__).exception("Failed to refresh learning stage")


def feedback(key, evidence):
    try:
        out = p.generate("""Nhận xét bằng tiếng Việt về kỹ năng đã luyện, điểm mạnh và nội dung cần ôn
            theo kết quả từng chương. Không suy diễn khi thiếu điểm. Chỉ trả JSON {"summary":"..."}
            tối đa hai câu, không ghi điểm, mã bài hay đề xuất thay đổi trình độ.""", evidence)
        summary = str(out["summary"]).strip()[:480]
    except Exception:
        summary = ""
    with p.store() as con:
        con.execute("UPDATE stage_feedback SET summary=? WHERE fingerprint=?", (summary, key))


def cached_feedback(tasks, evidence):
    key = hashlib.sha256(p.dump(evidence).encode()).hexdigest()
    now = int(time.time())
    with p.store() as con:
        row = con.execute("SELECT * FROM stage_feedback WHERE fingerprint=?", (key,)).fetchone()
        if row and (row["summary"] or now-row["claimed"] < (3600 if row["summary"] == "" else 180)):
            return row["summary"]
        if tasks is None or p.model_manager.active_provider() == "stub":
            return ""
        con.execute("INSERT OR REPLACE INTO stage_feedback VALUES (?,NULL,?)", (key, now))
    tasks.add_task(feedback, key, evidence)
    return None


def suggestions(db, row, tasks):
    stage = evaluate(db, row)
    result, assessment = stage["result"], stage["assessment"]
    progress = assessment["progress"]
    weak = set()
    for group, item in zip(filter(bool, stage["groups"]), progress):
        marks = [m for m in item["marks"] if m["pct"] is not None]
        for mark in marks:
            if mark["pct"] < 70:
                weak.update(l["id"] for l in group if mark["chapter"] in (None, l["chapter_order"]))
        if item["done"] == len(group) and marks:
            evidence = dict(course=item["title"], goal=row["goal"], stage=stage["name"], marks=marks,
                            lessons=[(l["chapter_order"], l["title"], l["skill"]) for l in group])
            item["summary"] = cached_feedback(tasks, evidence)
    from app.services import skill_profile
    evidence = skill_profile.answers(db, row["uid"]) if db is not None and stage["lessons"] else []
    profile = skill_profile.summarize(result["parts"], evidence, row["finished"])
    parts = {s: round(value / 4, 3) for s, value in profile["current"].items()}
    priority = sorted(parts, key=parts.get)
    candidates = skill_profile.choose_candidates(stage["lessons"], row["goal"], stage["level"],
                                                  profile["current"], stage["name"] == "specialist")
    profile["plan"] = skill_profile.recommend(profile, candidates, row["goal"], row["minutes"], tasks)
    ranked = sorted(stage["ranked"], key=lambda l: priority.index(l["skill"]) if l["skill"] else 4)
    reviews = [l for l in ranked if l["done"] and l["id"] in weak]
    if stage["complete"] and not reviews and assessment["outcome"] in ("supplement", "practice"):
        reviews = [l for l in ranked if l["done"]]
    remaining = [l for l in ranked if not l["done"]]
    remaining.sort(key=lambda l: l["id"] not in weak)
    courses = [] if stage["complete"] else p.course_choices(remaining, parts)
    bonus = []
    if stage["name"] != "specialist" and any(a["score"] >= 85 for a in stage["history"]):
        bonus = p.course_choices(p.available_lessons(db, row["uid"], row["goal"], "advanced",
                                 priority, True), parts)
    detail = dict(**assessment, level=stage["level"], initial=stage["initial"], initial_score=stage["initial_score"],
                  history=stage["history"], complete=stage["complete"], total=len(stage["groups"]),
                  profile=profile, review=p.course_choices(reviews, parts), remaining=[l["id"] for l in remaining],
                  bonus=bonus)
    if stage["history"] and not stage["history"][-1].get("simulation"):
        last = stage["history"][-1]
        detail["summary"] = cached_feedback(tasks, dict(goal=row["goal"], stage=last["name"],
            courses=[dict(course=i["title"], marks=i["marks"]) for i in last["progress"]]))
    return dict(goal=row["goal"], level=stage["level"], score=result["score"],
                parts=result["parts"], courses=courses, stage=detail)
