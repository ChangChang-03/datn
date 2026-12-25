"""/api/recommendations — PHASE 5 Rule-based Personalized Recommendation."""
from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.ai import course_recommender
from app.ai import recommendation as rec
from app.ai import study_advisor
from app.core.database import execute, get_db, q_all, q_one
from app.core.dependencies import get_current_user
from app.core.responses import ok, ApiError
from ._common import ACTIVE_ENROLLMENT, can_access_course
from app.services import study_progress

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post('/study')
def start_study(body:dict=Body(...),user=Depends(get_current_user),db=Depends(get_db)):
    if body.get('knowledge_kind'):
        try:
            course_id, unit_id = int(body.get('course_id') or 0), int(body.get('unit_id') or 0)
        except (ValueError, TypeError):
            raise ApiError('Phần kiến thức không hợp lệ.')
        return ok('Đã ghi nhận mốc trước khi ôn.', data=study_progress.start_knowledge(db, user['id'], course_id, body['knowledge_kind'], unit_id))
    try:
        topic_id=int(body.get('topic_id') or 0)
    except (ValueError,TypeError):
        raise ApiError('Chủ đề không hợp lệ.')
    return ok('Đã ghi nhận mốc trước khi ôn.',data=study_progress.start(db,user['id'],topic_id))


@router.get('/progress')
def progress(course_id: int | None = Query(default=None), user=Depends(get_current_user),db=Depends(get_db)):
    if course_id and not can_access_course(db, user, course_id):
        raise ApiError('Bạn cần đăng ký khóa học để xem lịch sử ôn tập của khóa này.', 403)
    return ok(data=study_progress.history(db,user['id'],course_id))


# GET /api/recommendations — gợi ý học tập hiện tại + 10 lần gợi ý đã lưu gần nhất
@router.get("")
def get_recommendations(
    course_id: int | None = Query(default=None),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Gợi ý hiện tại (tính trực tiếp từ dữ liệu mới nhất) + lịch sử đã lưu."""
    if course_id and not can_access_course(db, user, course_id):
        raise ApiError('Bạn cần đăng ký khóa học để xem gợi ý của khóa này.', 403)
    current = rec.build(db, user["id"], course_id)
    history = rec.history(db, user["id"], 10)
    # Gắn lại lời giải AI đã lưu (chỉ khi dữ liệu còn khớp); phần nào mới/đổi điểm -> tự sinh 1 lần rồi lưu
    # để các lần tải trang sau dùng lại, không cần bấm nút thủ công. Dữ liệu không đổi -> không gọi LLM.
    study_advisor.apply_cached_reasons(current, history)
    if study_advisor.annotate(db, current):
        rec.save(db, user["id"], course_id, current)
    return ok(data={"current": current, "history": history})


# POST /api/recommendations/refresh — người học bấm "Cập nhật gợi ý"
@router.post("/refresh")
def refresh(
    body: dict = Body(default={}),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Tính lại từ dữ liệu học tập mới nhất và LƯU lại (1 dòng lịch sử mới)."""
    course_id = body.get("course_id")
    # Tính lại gợi ý từ dữ liệu mới nhất rồi lưu vào lịch sử
    try:
        course_id = int(course_id) if course_id else None
    except (ValueError, TypeError):
        raise ApiError('Khóa học không hợp lệ.')
    if course_id and not can_access_course(db, user, course_id):
        raise ApiError('Bạn cần đăng ký khóa học để xem gợi ý của khóa này.', 403)
    current = rec.build(db, user["id"], course_id)
    # Lớp AI diễn giải TỪNG gợi ý (có RAG trỏ tài liệu): chỉ sinh khi bấm "Cập nhật"; offline/lỗi -> giữ phần rule-based
    study_advisor.annotate(db, current)
    saved = rec.save(db, user["id"], course_id, current)
    return ok("Đã cập nhật gợi ý học tập.", data=saved)


# Cột career_goal do migration 0026 thêm vào (cần quyền root để chạy). DB chưa có cột này thì
# không đọc/ghi nó: mục tiêu nghề khi đó do trình duyệt ghi nhớ và gửi lên qua tham số career.
# Chỉ ghi nhớ khi đã thấy cột, để chạy migration xong là tự dùng DB mà không cần khởi động lại.
_career_column_seen = False


def _career_column_ready(db) -> bool:
    global _career_column_seen
    if not _career_column_seen:
        _career_column_seen = bool(q_one(
            db, "SELECT 1 AS found FROM information_schema.columns WHERE table_schema = DATABASE() "
                "AND table_name = 'learner_profiles' AND column_name = 'career_goal'"))
    return _career_column_seen


# Hồ sơ mục tiêu nghề + trình độ đã lưu của học viên (chưa có -> giá trị rỗng)
def _career_profile(db, user_id):
    columns = 'career_goal, level' if _career_column_ready(db) else 'level'
    row = q_one(db, f'SELECT {columns} FROM learner_profiles WHERE user_id=:u', u=user_id)
    return {'career_goal': (row or {}).get('career_goal'), 'level': (row or {}).get('level')}


# GET /api/recommendations/courses — gợi ý khóa CHƯA đăng ký theo mục tiêu nghề (embedding ngữ nghĩa).
# career/level trên query dùng để xem thử; không truyền thì lấy từ hồ sơ đã lưu.
@router.get('/courses')
def course_recommendations(career: str | None = Query(default=None, max_length=160),
                           level: str | None = Query(default=None),
                           user=Depends(get_current_user), db=Depends(get_db)):
    profile = _career_profile(db, user['id'])
    goal = (career or profile['career_goal'] or '').strip()
    learner_level = level if level in course_recommender.LEVELS else profile['level']
    careers = [{'key': c['key'], 'label': c['label']} for c in course_recommender.CAREERS]
    if not goal:
        return ok(data={'careers': careers, 'profile': profile, 'method': None, 'items': []})
    enrolled = [row["course_id"] for row in q_all(
        db, "SELECT e.course_id FROM enrollments e JOIN courses c ON c.id = e.course_id "
        f"WHERE e.user_id = :u AND {ACTIVE_ENROLLMENT}", u=user["id"],
    )]
    result = course_recommender.recommend(course_recommender.load_catalog(db), goal, learner_level, enrolled)
    return ok(data={'careers': careers, 'profile': profile, **result})


# PUT /api/recommendations/profile — lưu mục tiêu nghề và trình độ tự đánh giá
@router.put('/profile')
def save_career_profile(body: dict = Body(default={}), user=Depends(get_current_user), db=Depends(get_db)):
    career = body.get('career_goal')
    level = body.get('level') or None
    if career is not None and not isinstance(career, str):
        raise ApiError('Mục tiêu nghề nghiệp không hợp lệ.')
    career = (career or '').strip() or None
    if career and len(career) > 160:
        raise ApiError('Mục tiêu nghề nghiệp tối đa 160 ký tự.')
    if level is not None and level not in course_recommender.LEVELS:
        raise ApiError('Trình độ không hợp lệ.')
    # After placement, only the assessment service may change the recorded level.
    from app.services import placement
    with placement.store() as con:
        assessed = con.execute("SELECT 1 FROM attempts WHERE uid=? AND finished IS NOT NULL LIMIT 1",
                               (user["id"],)).fetchone()
    if assessed:
        if _career_column_ready(db):
            execute(db, "UPDATE learner_profiles SET career_goal=:c WHERE user_id=:u",
                    c=career, u=user["id"])
        return ok('Đã giữ trình độ theo kết quả học tập.', data=_career_profile(db, user['id']))
    # Mỗi học viên một hồ sơ: có rồi thì chỉ cập nhật các trường này, giữ nguyên các câu trả lời khác.
    # DB chưa có cột career_goal thì chỉ lưu trình độ; mục tiêu nghề do trình duyệt ghi nhớ.
    if _career_column_ready(db):
        execute(db, '''INSERT INTO learner_profiles (user_id, career_goal, level, skipped) VALUES (:u, :c, :l, 0)
            ON DUPLICATE KEY UPDATE career_goal=VALUES(career_goal), level=VALUES(level), skipped=0''',
                u=user['id'], c=career, l=level)
    else:
        execute(db, '''INSERT INTO learner_profiles (user_id, level, skipped) VALUES (:u, :l, 0)
            ON DUPLICATE KEY UPDATE level=VALUES(level), skipped=0''',
                u=user['id'], l=level)
    return ok('Đã lưu mục tiêu học tập.', data=_career_profile(db, user['id']))
