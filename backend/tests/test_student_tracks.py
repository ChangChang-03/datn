"""Catalog and placement must agree on all nine student pathways."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.student_tracks import LEVELS, TRACKS, SKILLS, classify, ranked_lessons


@pytest.mark.parametrize("goal", TRACKS)
@pytest.mark.parametrize("level", LEVELS)
def test_student_paths(goal, level):
    catalog = []
    for name, stages in TRACKS.items():
        for i, slugs in enumerate(stages):
            for slug in slugs:
                if slug == "tieng-anh-thuc-hanh" and i != 0:
                    continue
                course = classify(dict(slug=slug, level=LEVELS[i]))
                assert course["learning_goals"] == [name]
                for chapter, codes in enumerate(SKILLS[slug], 1):
                    for position in range(1, len(codes)+1):
                        catalog.append(dict(course, chapter_order=chapter, lesson_order=position))
    order = ["listening", "grammar", "reading", "vocabulary"]
    choices = ranked_lessons(catalog, goal, level, order)
    assert {r["slug"] for r in choices} == set(TRACKS[goal][LEVELS.index(level)])
    assert len(TRACKS[goal][LEVELS.index(level)]) >= 2
    assert {r["skill"] for r in choices} == set(order)
    assert all(level in r["learning_levels"] and goal in r["learning_goals"] for r in choices)
    assert all(r["level"] == level for r in choices)
    ranks = [order.index(r["skill"]) for r in choices]
    assert ranks == sorted(ranks)
    for r in choices:
        if r["slug"] == "tieng-anh-thuc-hanh":
            assert r["chapter_order"] in {
                "beginner": {1, 2}, "intermediate": {3, 4}, "advanced": {5, 6, 7, 8, 9},
            }[level]
    if goal == "foundation" and level == "advanced":
        assert {r["chapter_order"] for r in choices if r["slug"] == "tieng-anh-thuc-hanh"} == {5,6,7,8,9}


def test_unmapped_child_course_is_not_a_fallback():
    row = dict(slug="kids", level="beginner", category_slug="tre-em")
    assert classify(row)["learning_goals"] == []
    for goal in TRACKS:
        assert ranked_lessons([row],goal,"beginner",[]) == []


def test_course_choices_prioritize_skill_and_keep_lesson_access():
    from app.services.placement import course_choices
    parts = dict(listening=5, grammar=10, reading=20, vocabulary=25)
    def lesson(course_id, skill, key):
        return dict(course_id=course_id, id=key, skill=skill, title="Sample lesson",
                    course="Sample course", level="intermediate", price=50000, enrolled=course_id == 2,
                    chapter_order=1, lesson_order=1)
    rows = [lesson(1,"reading",10), lesson(2,"listening",20), lesson(2,"grammar",21),
            lesson(3,"grammar",30), lesson(4,"vocabulary",40)]
    choices = course_choices(rows, parts)
    assert [c["id"] for c in choices] == [2,3,1]
    assert choices[0]["enrolled"] and choices[0]["lesson_id"] == 20
    assert choices[0]["skills"] == ["listening","grammar"]
    assert course_choices([], parts) == []
