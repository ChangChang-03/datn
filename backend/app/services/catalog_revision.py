"""Shared edit and read revisions for course content."""
from hashlib import sha256
import json

from app.core.responses import ApiError

EDIT_FIELDS = {
    "course": ("id", "title", "description", "thumbnail", "price", "status", "teacher_id",
               "category_id", "audience", "level"),
    "chapter": ("id", "chapter_name", "order_index"),
    "lesson": ("id", "title", "description", "video_url", "document_url", "youtube_videos",
               "duration", "order_index", "is_free", "status"),
}


def revision_of(value) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def edit_revision(kind: str, row: dict) -> str:
    return revision_of([row.get(key) for key in EDIT_FIELDS[kind]])


def require_current_revision(body: dict, kind: str, row: dict) -> None:
    if "edit_revision" in body and body["edit_revision"] != edit_revision(kind, row):
        raise ApiError("Dữ liệu vừa được cập nhật ở phiên khác. Hãy mở lại biểu mẫu rồi lưu thay đổi.", 409)
