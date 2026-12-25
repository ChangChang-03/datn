"""Validate, store and replace the authenticated user's profile picture."""
from io import BytesIO
import logging
from pathlib import Path
import re
from uuid import uuid4

from PIL import Image, ImageOps
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import q_one
from app.core.responses import ApiError

MAX_AVATAR_BYTES = 2 * 1024 * 1024
MAX_AVATAR_PIXELS = 16_777_216
AVATAR_PREFIX = "/uploads/images/avatars/"
logger = logging.getLogger(__name__)


def prepare_avatar(data: bytes) -> bytes:
    if len(data) > MAX_AVATAR_BYTES:
        raise ApiError("Ảnh đại diện phải có dung lượng tối đa 2 MB.", 413)
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG", "GIF")) as source:
            if source.width * source.height > MAX_AVATAR_PIXELS:
                raise ApiError("Độ phân giải ảnh quá lớn. Vui lòng chọn ảnh nhỏ hơn.")
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except Image.DecompressionBombError as exc:
        raise ApiError("Độ phân giải ảnh quá lớn. Vui lòng chọn ảnh nhỏ hơn.") from exc
    except (OSError, SyntaxError, ValueError) as exc:
        raise ApiError("Vui lòng chọn ảnh JPG, PNG hoặc GIF hợp lệ.") from exc

    image.thumbnail((512, 512))
    image.info.clear()
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _remove_avatar(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning("Could not remove stored avatar %s", path.name, exc_info=True)


def replace_avatar(db: Session, user: dict, image: bytes | None) -> str | None:
    uid = user["id"]
    row = q_one(db, "SELECT avatar, is_active, token_version FROM users WHERE id=:id FOR UPDATE", id=uid)
    if not row or not row["is_active"] or row["token_version"] != user.get("token_version", 0):
        raise ApiError("Phiên đăng nhập đã hết hiệu lực. Vui lòng đăng nhập lại.", 401)

    directory = Path(settings.upload_dir, "images", "avatars")
    url = None
    new_file = None
    if image is not None:
        directory.mkdir(parents=True, exist_ok=True)
        name = f"{uid}-{uuid4().hex}.png"
        new_file = directory / name
        try:
            new_file.write_bytes(image)
        except OSError:
            _remove_avatar(new_file)
            raise
        url = AVATAR_PREFIX + name

    try:
        db.execute(text("UPDATE users SET avatar=:avatar WHERE id=:id"), {"avatar": url, "id": uid})
    except SQLAlchemyError:
        db.rollback()
        if new_file is not None:
            _remove_avatar(new_file)
        raise
    db.commit()

    previous = row["avatar"] or ""
    match = re.fullmatch(rf"{AVATAR_PREFIX}({uid}-[0-9a-f]{{32}}\.png)", previous)
    if match:
        _remove_avatar(directory / match[1])
    return url
