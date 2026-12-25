"""Shared English course categories, with administrator-only writes."""
import re
import unicodedata

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import execute, get_db, q_all, q_one
from app.core.dependencies import require_roles
from app.core.responses import ApiError, ok

from ._common import sv

router = APIRouter(prefix="/api/course-categories", tags=["course categories"])


@router.get("")
def index(db: Session = Depends(get_db)):
    return ok(data=q_all(db, "SELECT id, name, slug, description FROM course_categories ORDER BY id"))


def _fields(body):
    name = sv(body, "name").strip()
    description = sv(body, "description").strip()
    if not name or len(name) > 120:
        raise ApiError("Tên danh mục cần từ 1 đến 120 ký tự.")
    if len(description) > 2000:
        raise ApiError("Mô tả danh mục tối đa 2.000 ký tự.")
    return name, description


@router.post("")
def create(body: dict = Body(...), _=Depends(require_roles("admin")), db: Session = Depends(get_db)):
    name, description = _fields(body)
    latin = unicodedata.normalize("NFKD", name.casefold().replace("đ", "d")).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", latin).strip("-")[:120]
    if not slug:
        raise ApiError("Tên danh mục cần chứa chữ cái hoặc số.")
    try:
        result = execute(db, "INSERT INTO course_categories (name, slug, description) VALUES (:n,:s,:d)",
                         n=name, s=slug, d=description)
    except IntegrityError:
        db.rollback()
        raise ApiError("Danh mục có tên hoặc đường dẫn tương đương đã tồn tại.", 409)
    return ok("Đã thêm danh mục.", id=result.lastrowid)


@router.put("")
def update(id: int = Query(gt=0), body: dict = Body(...),
           _=Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if not q_one(db, "SELECT id FROM course_categories WHERE id=:id", id=id):
        raise ApiError("Không tìm thấy danh mục.", 404)
    name, description = _fields(body)
    try:
        execute(db, "UPDATE course_categories SET name=:n, description=:d WHERE id=:id",
                n=name, d=description, id=id)
    except IntegrityError:
        db.rollback()
        raise ApiError("Tên danh mục đã tồn tại.", 409)
    return ok("Đã cập nhật danh mục.")


@router.delete("")
def delete(id: int = Query(gt=0), _=Depends(require_roles("admin")), db: Session = Depends(get_db)):
    try:
        result = execute(db, "DELETE FROM course_categories WHERE id=:id", id=id)
    except IntegrityError:
        db.rollback()
        raise ApiError("Hãy chuyển các khóa học sang danh mục khác trước khi xóa.", 409)
    if not result.rowcount:
        raise ApiError("Không tìm thấy danh mục.", 404)
    return ok("Đã xóa danh mục.")
