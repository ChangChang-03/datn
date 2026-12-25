"""/api/courses — port của app/Controllers/CourseController.php."""
from decimal import Decimal, InvalidOperation
import logging

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import execute, get_db, q_all, q_one
from app.core.dependencies import get_current_user, get_viewer, require_roles
from app.core.responses import ApiError, ok
from app.services.catalog_revision import edit_revision, require_current_revision, revision_of
from app.services.english_youtube import lesson_video_file, lesson_video_selection
from app.services.original_lectures import original_lecture
from app.services.student_tracks import classify

from ._common import ACTIVE_ENROLLMENT, assert_owns_course, can_access_course, course_visibility, iv, sv

router = APIRouter(prefix="/api/courses", tags=["courses"])
logger = logging.getLogger(__name__)

# Câu SELECT gốc: lấy khóa học kèm tên giảng viên phụ trách, số bài đã xuất bản,
# số bài có tài liệu và số học viên đã đăng ký (trang chủ dùng số này để chọn khóa nổi bật)
_SELECT = (
    "SELECT c.*, u.fullname AS teacher_name, cat.name AS category_name, cat.slug AS category_slug, "
    "(SELECT COUNT(*) FROM chapters ch WHERE ch.course_id=c.id) AS chapter_count, "
    "(SELECT CAST(COALESCE(SUM(l.duration),0) AS SIGNED) FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id "
    "WHERE ch.course_id=c.id AND l.status='published' AND NULLIF(TRIM(l.video_url),'') IS NOT NULL) "
    "AS video_duration, "
    "(SELECT COUNT(*) FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id "
    "WHERE ch.course_id=c.id AND l.status='published') AS lesson_count, "
    "(SELECT COUNT(*) FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id "
    "WHERE ch.course_id=c.id AND l.status='published' "
    "AND l.document_url IS NOT NULL AND l.document_url<>'') AS document_count, "
    f"(SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id AND {ACTIVE_ENROLLMENT}) AS enrollment_count, "
    "CASE WHEN :manage_courses THEN "
    "NOT EXISTS (SELECT 1 FROM enrollments e_all WHERE e_all.course_id=c.id) "
    "AND NOT EXISTS (SELECT 1 FROM payments p_all WHERE p_all.course_id=c.id) END AS can_delete "
    "FROM courses c LEFT JOIN users u ON c.teacher_id = u.id "
    "LEFT JOIN course_categories cat ON cat.id = c.category_id"
)

# Trạng thái khóa học: bản nháp / đã xuất bản / lưu trữ
STATUSES = ("draft", "published", "archived")
LEVELS = ("beginner", "intermediate", "advanced")


@router.get("/materials")
def materials(
    course_id: int = Query(..., gt=0),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Course-wide reading, handbooks and project guides for authorized learners."""
    if not q_one(db, "SELECT id FROM courses WHERE id=:id", id=course_id):
        raise ApiError("Không tìm thấy khóa học.", 404)
    if user["role"] == "teacher":
        assert_owns_course(db, user, course_id)
    if not can_access_course(db, user, course_id):
        raise ApiError("Bạn cần đăng ký khóa học để xem tài liệu toàn khóa.", 403)
    return ok(data=q_all(db,
        "SELECT id,title,filename,file_type,pages,status FROM documents "
        "WHERE course_id=:c AND lesson_id IS NULL ORDER BY id DESC", c=course_id))


@router.get("/revisions")
def revisions(user: dict | None = Depends(get_viewer), db: Session = Depends(get_db)):
    """Return small change tokens based on committed content, including maintenance writes."""
    visible, params = course_visibility(user)
    editor = bool(user and user["role"] in ("admin", "teacher"))
    courses = q_all(db, f"{_SELECT} WHERE {visible} ORDER BY c.id", **params, manage_courses=editor)
    categories = q_all(db, "SELECT id,name,slug,description FROM course_categories ORDER BY id")
    accessible = {row["id"] for row in courses} if editor else set()
    if user and not editor:
        accessible = {row["course_id"] for row in q_all(db,
            "SELECT e.course_id FROM enrollments e JOIN courses c ON c.id=e.course_id "
            f"WHERE e.user_id=:uid AND {ACTIVE_ENROLLMENT}", uid=user["id"])}
    snapshots = {row["id"]: [row, row["id"] in accessible] for row in courses}
    slugs = {row["id"]: row["slug"] for row in courses}
    chapters = q_all(db, f"""
        SELECT ch.course_id,ch.id,ch.chapter_name,ch.order_index,q.id AS review_quiz_id,
            (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id) AS review_question_count
        FROM chapters ch JOIN courses c ON c.id=ch.course_id LEFT JOIN quizzes q ON q.chapter_id=ch.id
        WHERE {visible} ORDER BY ch.id
    """, **params)
    lessons = q_all(db, f"""
        SELECT ch.course_id,l.id,l.chapter_id,l.title,l.order_index,l.duration,l.status,l.is_free,
            l.description,l.video_url,l.document_url,q.id AS review_quiz_id,
            (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id) AS review_question_count
        FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id JOIN courses c ON c.id=ch.course_id
        LEFT JOIN quizzes q ON q.review_lesson_id=l.id
        WHERE ({visible}) AND (:editor OR l.status='published') ORDER BY l.id
    """, **params, editor=editor)
    for chapter in chapters:
        snapshots[chapter["course_id"]].append(chapter)
    for lesson in lessons:
        if lesson["course_id"] in accessible:
            lesson["lecture"] = original_lecture(lesson["id"])
            lesson["youtube_videos"] = lesson_video_selection(lesson["id"], slugs[lesson["course_id"]], lesson["title"])
        else:
            for key in ("description", "video_url", "document_url", "youtube_videos",
                        "review_quiz_id", "review_question_count"):
                lesson.pop(key, None)
        snapshots[lesson["course_id"]].append(lesson)
    if accessible:
        documents = q_all(db, f"""
            SELECT d.course_id,d.id,d.lesson_id,d.title,d.filename,d.file_type,d.pages,d.status,d.chunk_count
            FROM documents d JOIN courses c ON c.id=d.course_id
            WHERE {visible} ORDER BY d.id
        """, **params)
        for document in documents:
            if document["course_id"] in accessible:
                snapshots[document["course_id"]].append(document)
    response = ok(data={
        "catalog": revision_of([courses, categories, sorted(accessible)]),
        "courses": {cid: revision_of(snapshot) for cid, snapshot in snapshots.items()},
    })
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _price_status(user: dict, body: dict) -> dict:
    """Chỉ trả về các trường có trong body, để form không gửi price/status (vd form Admin) không ghi đè."""
    out = {}
    if "price" in body:
        if user["role"] != "admin":
            raise ApiError("Chỉ quản trị viên được thay đổi giá khóa học.", 403)
        try:
            price = Decimal(str(body["price"]))
        except InvalidOperation:
            raise ApiError("Giá khóa học không hợp lệ.")
        if not price.is_finite() or not 10_000 <= price <= 99_999_999 or price != price.to_integral_value():
            raise ApiError("Giá phải là số nguyên từ 10.000 đến 99.999.999 ₫.")
        out["price"] = price
    # Trạng thái: giá trị cũ "active" của frontend được hiểu là "published"
    if "status" in body:
        status = sv(body, "status")
        status = "published" if status == "active" else status
        if status not in STATUSES:
            raise ApiError("Trạng thái không hợp lệ.")
        out["status"] = status
    return out


def _classification(db: Session, body: dict) -> dict:
    fields = {}
    if "category_id" in body:
        value = body["category_id"]
        if value in (None, ""):
            fields["category_id"] = None
        else:
            category_id = iv(body, "category_id")
            if not category_id or not q_one(db, "SELECT id FROM course_categories WHERE id=:id", id=category_id):
                raise ApiError("Danh mục khóa học không hợp lệ.")
            fields["category_id"] = category_id
    if "level" in body:
        level = sv(body, "level")
        if level not in LEVELS:
            raise ApiError("Trình độ khóa học không hợp lệ.")
        fields["level"] = level
    if "audience" in body:
        audience = sv(body, "audience").strip()
        if len(audience) > 200:
            raise ApiError("Đối tượng phù hợp tối đa 200 ký tự.")
        fields["audience"] = audience or None
    return fields


def _teacher_id(db: Session, user: dict, body: dict) -> int | None:
    """Chỉ admin được chỉ định giảng viên phụ trách; người được chọn phải là giảng viên đang hoạt động."""
    if user["role"] != "admin" or not body.get("teacher_id"):
        return None
    tid = iv(body, "teacher_id")
    target = q_one(db, "SELECT role, is_active FROM users WHERE id = :id", id=tid)
    if not target or target["role"] not in ("teacher", "admin") or not target["is_active"]:
        raise ApiError("Giảng viên phụ trách không hợp lệ.")
    return tid


def _course_data(course: dict) -> dict:
    delete_status = course.pop("can_delete")
    result = {**classify(course), "edit_revision": edit_revision("course", course)}
    if delete_status is not None:
        result["can_delete"] = bool(delete_status)
    return result


# GET /api/courses — danh sách khóa học (lọc theo quyền xem); ?id=X — chi tiết 1 khóa
@router.get("")
def index(
    id: int | None = Query(default=None),
    category_id: int | None = None,
    level: str | None = None,
    q: str | None = None,
    user: dict | None = Depends(get_viewer),
    db: Session = Depends(get_db),
):
    # Điều kiện hiển thị theo vai trò người xem (khách chỉ thấy khóa đã xuất bản)
    cond, params = course_visibility(user)
    params["manage_courses"] = bool(user and user["role"] in ("admin", "teacher"))
    if id:
        course = q_one(db, f"{_SELECT} WHERE c.id = :id AND {cond}", id=id, **params)
        if not course:
            raise ApiError("Không tìm thấy khóa học.", 404)
        return ok(data={**_course_data(course), "can_access": can_access_course(db, user, id)})
    filters = [cond]
    if category_id is not None:
        filters.append("c.category_id = :category_id")
        params["category_id"] = category_id
    if level:
        if level not in LEVELS:
            raise ApiError("Trình độ khóa học không hợp lệ.")
        filters.append("(c.level = :level OR c.slug = 'tieng-anh-thuc-hanh')")
        params["level"] = level
    if q and q.strip():
        keyword = q.strip()[:120].replace("!", "!!").replace("%", "!%").replace("_", "!_")
        filters.append(
            "(c.title LIKE :keyword ESCAPE '!' OR c.description LIKE :keyword ESCAPE '!' "
            "OR c.audience LIKE :keyword ESCAPE '!' OR cat.name LIKE :keyword ESCAPE '!')"
        )
        params["keyword"] = f"%{keyword}%"
    where = " AND ".join(f"({clause})" for clause in filters)
    rows = q_all(db, f"{_SELECT} WHERE {where} ORDER BY c.id DESC", **params)
    return ok(data=[_course_data(row) for row in rows])


# POST /api/courses — giảng viên/admin tạo khóa học mới
@router.post("")
def create(
    body: dict = Body(default={}),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    title = sv(body, "title")
    description = sv(body, "description")
    thumbnail = sv(body, "thumbnail")
    if not title:
        raise ApiError("Tiêu đề không được trống.")
    extra = {
        "price": 0, "status": "draft", "level": "beginner", "category_id": None, "audience": None,
        **_price_status(user, body), **_classification(db, body),
    }
    if extra["status"] == "published" and not extra["price"]:
        raise ApiError("Quản trị viên cần đặt giá trước khi xuất bản khóa học.")
    # Người phụ trách: admin có thể chọn giảng viên khác, còn lại là người tạo
    teacher_id = _teacher_id(db, user, body) or user["id"]

    res = execute(
        db,
        "INSERT INTO courses (teacher_id, title, description, thumbnail, price, status, level, category_id, audience) "
        "VALUES (:tid, :title, :description, :thumbnail, :price, :status, :level, :category_id, :audience)",
        tid=teacher_id,
        title=title,
        description=description,
        thumbnail=thumbnail,
        **extra,
    )
    # Trả id khóa vừa tạo để frontend dùng tiếp
    return ok("Tạo thành công", id=res.lastrowid)


# PUT /api/courses — sửa khóa học (giảng viên chỉ sửa khóa của mình)
@router.put("")
def update(
    body: dict = Body(default={}),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    cid = iv(body, "id")
    title = sv(body, "title")
    description = sv(body, "description")
    thumbnail = sv(body, "thumbnail")
    if not cid or not title:
        raise ApiError("Dữ liệu không hợp lệ.")
    course = q_one(db, "SELECT * FROM courses WHERE id=:id FOR UPDATE", id=cid)
    if not course:
        raise ApiError("Không tìm thấy khóa học.", 404)
    if user["role"] != "admin" and course["teacher_id"] != user["id"]:
        raise ApiError("Bạn không có quyền thao tác trên khóa học này.", 403)
    require_current_revision(body, "course", course)

    fields = {"title": title, **_price_status(user, body), **_classification(db, body)}
    if "description" in body:
        fields["description"] = description
    if fields.get("status") == "published" and "price" not in fields and not course["price"]:
        raise ApiError("Quản trị viên cần đặt giá trước khi xuất bản khóa học.")
    if thumbnail:
        fields["thumbnail"] = thumbnail
    teacher_id = _teacher_id(db, user, body)
    if teacher_id:
        fields["teacher_id"] = teacher_id
    sets = ", ".join(f"{k} = :{k}" for k in fields)
    execute(db, f"UPDATE courses SET {sets} WHERE id = :id", id=cid, **fields)
    return ok("Cập nhật thành công")


# DELETE /api/courses?id=X — xóa khóa học chưa có học viên / giao dịch
@router.delete("")
def delete(
    id: int = Query(default=0),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    if not id:
        raise ApiError("Thiếu ID.")
    course = q_one(db, "SELECT teacher_id FROM courses WHERE id=:id FOR UPDATE", id=id)
    if not course:
        raise ApiError("Không tìm thấy khóa học.", 404)
    if user["role"] != "admin" and course["teacher_id"] != user["id"]:
        raise ApiError("Bạn không có quyền thao tác trên khóa học này.", 403)

    # Lock the parent and read current dependent rows before a cascading delete.
    enrollments = q_one(db, "SELECT COUNT(*) AS n FROM enrollments WHERE course_id=:id FOR UPDATE", id=id)["n"]
    payments = q_one(db, "SELECT COUNT(*) AS n FROM payments WHERE course_id=:id FOR UPDATE", id=id)["n"]
    if enrollments or payments:
        raise ApiError(
            f"Khóa học có {enrollments} lượt ghi danh và {payments} giao dịch. "
            "Hãy lưu trữ khóa học để giữ dữ liệu học viên và thanh toán.",
            409,
        )

    lessons = q_all(db, "SELECT l.id FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id "
                        "WHERE ch.course_id=:id FOR UPDATE", id=id)
    execute(db, "DELETE FROM courses WHERE id = :id", id=id)
    for lesson in lessons:
        try:
            lesson_video_file(lesson["id"]).unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove video selection for lesson %s", lesson["id"], exc_info=True)
    return ok("Xóa khóa học thành công.")
