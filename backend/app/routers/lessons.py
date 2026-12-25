"""/api/lessons — port của app/Controllers/LessonController.php."""
import os
from urllib.parse import urlsplit

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import execute, get_db, q_all, q_one, q_scalar
from app.core.dependencies import get_viewer, require_roles
from app.core.media import protected_path, signed_src, verify
from app.core.responses import ApiError, ok
from app.services.catalog_revision import edit_revision, require_current_revision
from app.services.english_youtube import (
    commit_lesson_videos, lesson_video_file, lesson_video_selection, youtube_selection_from_urls,
)
from app.services.kids_english import ACTIVITIES, SLUG as KIDS_ENGLISH_SLUG
from app.services.material_names import lesson_document_name
from app.services.original_lectures import original_lecture

from ._common import assert_owns_course, can_access_course, course_id_of, course_visibility, iv, owns_course, sv

router = APIRouter(prefix="/api/lessons", tags=["lessons"])


# Ẩn link video/tài liệu của bài học bị khóa (người xem chưa ghi danh)
def _hide_content(lesson: dict) -> dict:
    return {
        "id": lesson["id"], "chapter_id": lesson["chapter_id"], "title": lesson["title"],
        "duration": lesson["duration"], "order_index": lesson["order_index"],
        "description": None, "video_url": None, "document_url": None,
        "video_src": None, "document_src": None, "locked": True,
    }


def _lesson_extras(body: dict) -> dict:
    """Chỉ lấy các trường có trong body để client cũ (không gửi) không ghi đè giá trị hiện có."""
    out = {}
    if "order_index" in body:
        out["order_index"] = max(0, iv(body, "order_index"))
    if "duration" in body:
        out["duration"] = max(0, iv(body, "duration"))
    if "status" in body:
        status = sv(body, "status")
        if status not in ("draft", "published"):
            raise ApiError("Trạng thái bài học không hợp lệ.")
        out["status"] = status
    return out


# Gắn thêm link phát/tải (video_src, document_src) cho bài học
def _with_src(user: dict | None, lesson: dict) -> dict:
    slug = lesson.pop("course_slug", None)
    lesson["youtube_videos"] = lesson_video_selection(lesson["id"], slug, lesson["title"])
    lesson["edit_revision"] = edit_revision("lesson", lesson)
    if not lesson["youtube_videos"]:
        lesson.pop("youtube_videos")
    # *_url giữ giá trị gốc để sửa; *_src là link để trình duyệt phát/tải.
    lecture = original_lecture(lesson["id"]) if user else None
    if lecture:
        src = signed_src(user, {"id": lesson["id"], "lecture_url": lecture["url"]}, "lecture")
        if src:
            lesson = {**lesson, "lecture": {"src": src, "duration": lecture["duration"], "version": os.path.basename(lecture["url"])}}
    return {**lesson, "document_name": _document_name(lesson) if lesson.get("document_url") else None,
            "video_src": signed_src(user, lesson, "video"),
            "document_src": signed_src(user, lesson, "document")}


def _document_name(lesson: dict) -> str:
    extension = os.path.splitext(urlsplit(lesson.get("document_url") or "").path)[1] or ".pdf"
    return lesson_document_name(
        lesson.get("chapter_name"), lesson.get("title"),
        lesson.get("chapter_number") or 1, lesson.get("lesson_number") or 1, extension,
    )


# Cột chung khi đọc bài học: kèm id bộ ôn tập của bài (nếu có) và số câu hỏi ôn tập
_LESSON_SELECT = (
    "SELECT l.*, ch.chapter_name, c.slug AS course_slug, ch.course_id, "
    "(SELECT COUNT(*) FROM chapters prev_ch WHERE prev_ch.course_id = ch.course_id "
    "AND (prev_ch.order_index < ch.order_index OR "
    "(prev_ch.order_index = ch.order_index AND prev_ch.id <= ch.id))) AS chapter_number, "
    "(SELECT COUNT(*) FROM lessons prev_l WHERE prev_l.chapter_id = l.chapter_id "
    "AND (prev_l.order_index < l.order_index OR "
    "(prev_l.order_index = l.order_index AND prev_l.id <= l.id))) AS lesson_number, "
    "rq.id AS review_quiz_id, "
    "(SELECT COUNT(*) FROM questions WHERE quiz_id = rq.id) AS review_question_count "
    "FROM lessons l JOIN chapters ch ON ch.id = l.chapter_id JOIN courses c ON c.id = ch.course_id "
    "LEFT JOIN quizzes rq ON rq.review_lesson_id = l.id "
)


# GET /api/lessons — ?id=X: chi tiết 1 bài học; ?chapter_id=X: danh sách bài học của chương
@router.get("")
def index(
    id: int | None = Query(default=None),
    chapter_id: int | None = Query(default=None),
    user: dict | None = Depends(get_viewer),
    db: Session = Depends(get_db),
):
    if id:
        lesson = q_one(db, _LESSON_SELECT + "WHERE l.id = :id", id=id)
        if not lesson:
            raise ApiError("Không tìm thấy bài học.", 404)
        slug = lesson["course_slug"]
        course_id = lesson.pop("course_id")
        if not can_access_course(db, user, course_id):
            raise ApiError("Bạn cần mua khóa học để xem bài học này.", 403)
        if lesson["status"] != "published" and not owns_course(db, user, course_id):
            raise ApiError("Không tìm thấy bài học.", 404)
        if slug == KIDS_ENGLISH_SLUG and lesson["title"] in ACTIVITIES:
            lesson["activity"] = ACTIVITIES[lesson["title"]]
        return ok(data=_with_src(user, lesson))
    # Danh sách bài đã xuất bản có thể dùng làm đề cương giới thiệu.
    if chapter_id:
        lessons = q_all(
            db,
            _LESSON_SELECT + "WHERE l.chapter_id = :cid ORDER BY l.order_index ASC, l.id ASC",
            cid=chapter_id,
        )
        visible, params = course_visibility(user)
        chapter = q_one(db, "SELECT c.id FROM chapters ch JOIN courses c ON c.id=ch.course_id "
                                  f"WHERE ch.id=:id AND ({visible})", id=chapter_id, **params)
        if not chapter:
            return ok(data=[])
        allowed = can_access_course(db, user, chapter["id"])
        if not owns_course(db, user, chapter["id"]):
            lessons = [lesson for lesson in lessons if lesson["status"] == "published"]
        for lesson in lessons:
            lesson.pop("course_id")
        lessons = [_with_src(user, lesson) if allowed else _hide_content(lesson) for lesson in lessons]
        return ok(data=lessons)
    raise ApiError("Cần truyền chapter_id hoặc id.")


# Lấy (hoặc tạo mới nếu chưa có) bộ câu hỏi ôn tập của bài học; trả về id quiz.
# INSERT IGNORE + UNIQUE(review_lesson_id) -> 2 request đồng thời cũng chỉ tạo ra 1 bộ.
def ensure_lesson_review_quiz(db: Session, lesson_id: int) -> int:
    lesson = q_one(
        db,
        "SELECT l.id, l.title, ch.course_id FROM lessons l JOIN chapters ch ON ch.id = l.chapter_id "
        "WHERE l.id = :id",
        id=lesson_id,
    )
    if not lesson:
        raise ApiError("Không tìm thấy bài học.", 404)
    quiz_id = q_scalar(db, "SELECT id FROM quizzes WHERE review_lesson_id = :l", l=lesson_id)
    if quiz_id:
        return int(quiz_id)
    execute(
        db,
        "INSERT IGNORE INTO quizzes (course_id, review_lesson_id, title, description) "
        "VALUES (:cid, :l, :title, :descr)",
        cid=lesson["course_id"],
        l=lesson_id,
        title=f"Ôn tập bài: {lesson['title']}"[:255],
        descr="Câu hỏi ôn tập kiến thức của bài học.",
    )
    return int(q_scalar(db, "SELECT id FROM quizzes WHERE review_lesson_id = :l", l=lesson_id))


# POST /api/lessons/review — giảng viên mở bộ câu hỏi ôn tập của bài học (chưa có thì tạo)
@router.post("/review")
def open_review(
    body: dict = Body(default={}),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    lesson_id = iv(body, "lesson_id")
    if not lesson_id:
        raise ApiError("Thiếu lesson_id.")
    assert_owns_course(db, user, course_id_of(db, "lessons", lesson_id))
    return ok(data={"quiz_id": ensure_lesson_review_quiz(db, lesson_id)})


# GET /api/lessons/media — phát file video/tài liệu qua link có chữ ký (thẻ <video> không gửi được JWT)
@router.get("/media")
def media(
    lesson_id: int = Query(...),
    kind: str = Query(...),
    uid: int = Query(...),
    exp: int = Query(...),
    sig: str = Query(...),
    db: Session = Depends(get_db),
):
    # Bind media links to the current account session version as well.
    user = q_one(db, "SELECT id, role, is_active, token_version FROM users WHERE id = :id", id=uid)
    if not user or kind not in ("video", "document", "lecture") or not verify(uid, lesson_id, kind, exp, sig, user["token_version"]):
        raise ApiError("Link đã hết hạn hoặc không hợp lệ. Vui lòng tải lại trang bài học.", 403)

    # User trong link phải còn tồn tại và đang hoạt động (chưa bị khóa)
    lesson = q_one(db, _LESSON_SELECT + "WHERE l.id = :id", id=lesson_id)
    if not user or not user["is_active"] or not lesson:
        raise ApiError("Không có quyền truy cập tệp này.", 403)
    # Kiểm tra lại quyền ở mỗi lần tải: link đã phát ra vẫn mất hiệu lực khi bị hoàn tiền / hủy ghi danh.
    course_id = lesson["course_id"]
    if not can_access_course(db, user, course_id) or (
        lesson["status"] != "published" and not owns_course(db, user, course_id)
    ):
        raise ApiError("Bạn cần quyền truy cập bài học để mở tệp này.", 403)

    # Ánh xạ URL sang file thật trên đĩa rồi trả file (inline để trình duyệt phát trực tiếp, cache riêng 1 giờ)
    url = lesson.get(f"{kind}_url")
    if kind == "lecture":
        lecture = original_lecture(lesson_id)
        url = lecture["url"] if lecture else None
    path = protected_path(url)
    if not path or not os.path.isfile(path):
        raise ApiError("Không tìm thấy tệp.", 404)
    return FileResponse(
        path,
        filename=_document_name(lesson) if kind == "document" else os.path.basename(path),
        content_disposition_type="inline",
        headers={"Cache-Control": "private, no-store"},
    )


# POST /api/lessons — thêm bài học vào chương
@router.post("")
def create(
    body: dict = Body(default={}),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    chapter_id = iv(body, "chapter_id")
    title = sv(body, "title")
    description = sv(body, "description")
    video_url = sv(body, "video_url")
    document_url = sv(body, "document_url")
    if not chapter_id or not title:
        raise ApiError("Dữ liệu không hợp lệ.")
    # Chỉ chủ khóa học (hoặc admin) được thêm; giá trị mặc định: không miễn phí, thứ tự 0, thời lượng 0
    assert_owns_course(db, user, course_id_of(db, "chapters", chapter_id))
    extra = {"is_free": 0, "order_index": 0, "duration": 0, "status": "draft", **_lesson_extras(body)}
    videos = youtube_selection_from_urls(body["youtube_urls"]) if "youtube_urls" in body else []
    res = db.execute(text(
        "INSERT INTO lessons (chapter_id,title,description,video_url,document_url,is_free,order_index,duration,status) "
        "VALUES (:cid,:title,:description,:video,:doc,:is_free,:order_index,:duration,:status)"
    ), dict(cid=chapter_id, title=title, description=description, video=video_url, doc=document_url, **extra))
    if "youtube_urls" in body:
        commit_lesson_videos(db, res.lastrowid, videos)
    else:
        db.commit()
    return ok("Tạo thành công", id=res.lastrowid)


# PUT /api/lessons — sửa bài học
@router.put("")
def update(
    body: dict = Body(default={}),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    lid = iv(body, "id")
    title = sv(body, "title")
    if not lid or not title:
        raise ApiError("Dữ liệu không hợp lệ.")
    lesson = q_one(db, "SELECT l.*,ch.course_id,c.slug,c.teacher_id FROM lessons l "
                       "JOIN chapters ch ON ch.id=l.chapter_id JOIN courses c ON c.id=ch.course_id "
                       "WHERE l.id=:id FOR UPDATE", id=lid)
    if not lesson:
        raise ApiError("Không tìm thấy bài học.", 404)
    if user["role"] != "admin" and lesson["teacher_id"] != user["id"]:
        raise ApiError("Bạn không có quyền thao tác trên khóa học này.", 403)
    current_videos = lesson_video_selection(lid, lesson["slug"], lesson["title"])
    lesson["youtube_videos"] = current_videos
    require_current_revision(body, "lesson", lesson)
    fields = {"title": title, **_lesson_extras(body)}
    for key in ("description", "video_url", "document_url"):
        if key in body:
            fields[key] = sv(body, key)
    videos = youtube_selection_from_urls(body["youtube_urls"], current_videos) if "youtube_urls" in body else current_videos
    sets = ", ".join(f"{k} = :{k}" for k in fields)
    db.execute(text(f"UPDATE lessons SET {sets} WHERE id=:id"), {"id": lid, **fields})
    if videos != current_videos or (title != lesson["title"] and not lesson_video_file(lid).exists()):
        commit_lesson_videos(db, lid, videos)
    else:
        db.commit()
    return ok("Cập nhật thành công")


# DELETE /api/lessons?id=X — chủ khóa học xóa bài học
@router.delete("")
def delete(
    id: int = Query(default=0),
    user=Depends(require_roles("admin", "teacher")),
    db: Session = Depends(get_db),
):
    if not id:
        raise ApiError("Thiếu ID.")
    assert_owns_course(db, user, course_id_of(db, "lessons", id))
    # Bộ ôn tập chưa ai làm thì xóa theo bài; đã có lượt làm thì FK SET NULL giữ lại thành quiz thường
    db.execute(text(
        "DELETE FROM quizzes WHERE review_lesson_id = :id "
        "AND NOT EXISTS (SELECT 1 FROM results r WHERE r.quiz_id = quizzes.id)"
    ), {"id": id})
    execute(db, "DELETE FROM lessons WHERE id = :id", id=id)
    lesson_video_file(id).unlink(missing_ok=True)
    return ok("Xóa thành công")
