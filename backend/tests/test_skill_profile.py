from fastapi import BackgroundTasks
from app.services import skill_profile as sp, placement as p


def answer(i, correct, **changes):
    row = dict(submit_time="2026-12-19",course_id=71,slug="xu-ly-khung-hoang",
               question_id=i,is_correct=correct,chapter_order=1,lesson_order=1,
               lesson="Call",question_fingerprint=str(i),topic=None)
    return {**row, **changes}


def test_profile_counts_other_course_once_per_question_and_preserves_entry():
    parts = dict.fromkeys(p.SKILLS, 20)
    rows = [answer(1,False),answer(2,True,question_fingerprint="1",submit_time="2026-12-20"),
            answer(3,False,slug="other",topic="Grammar",submit_time="2026-12-20"),
            answer(4,False,slug="unknown",submit_time="2026-12-20")]
    profile = sp.summarize(parts,rows,0)
    assert profile["initial"]["listening"] == 80
    assert profile["timeline"][1]["scores"]["listening"] == 72.7
    assert profile["current"]["listening"] == 81.8
    assert profile["current"]["grammar"] == 72.7
    assert profile["current"]["reading"] == 80
    assert profile["counts"]["listening"] == 1 and profile["ignored"] == 1
    assert parts["listening"] == 20


def test_finals_and_pre_placement():
    fingerprint = next(iter(sp.FINAL_KEYS))
    rows = [answer(1, False, submit_time="2020-01-01"),
            answer(2,True,slug="other",question_fingerprint=fingerprint)]
    profile = sp.summarize(dict.fromkeys(p.SKILLS, 0),rows,1700000000)
    assert sum(profile["counts"].values()) == 1
    assert profile["current"][sp.SKILL_CODES[sp.FINAL_KEYS[fingerprint]]] == 9.1


def test_suggest_lower_level_and_constrain_ai(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"PATH",tmp_path/"plan.db")
    monkeypatch.setattr(p.model_manager,"active_provider",lambda:"fake")
    profile = sp.summarize(dict.fromkeys(p.SKILLS,20), [answer(i,False) for i in range(5)],0)
    lesson = dict(id=17,course_id=42,level="intermediate",slug="email-hop-truc-tuyen",
                  chapter_order=1,lesson_order=2,title="Call",course="Meeting",price=0,enrolled=True,done=False)
    pool = sp.choose_candidates([lesson],"career","advanced",profile["current"],False)
    assert pool[0]["skill"]=="listening"
    monkeypatch.setattr(p,"generate",lambda *a:dict(summary="Luyện nghe", lessons=[9999,17,17],score=100))
    tasks=BackgroundTasks()
    assert sp.recommend(profile,pool,"career",15,tasks)["pending"]
    task=tasks.tasks[0]
    task.func(*task.args)
    plan=sp.recommend(profile,pool,"career",15,tasks)
    assert plan["ai"] and [l["id"] for l in plan["lessons"]]==[17]
    assert len(tasks.tasks)==1 and "score" not in plan
    monkeypatch.setattr(p.model_manager,"active_provider",lambda:"stub")
    assert not sp.recommend(profile,pool,"career",15,tasks)["ai"]
