"""First-party lecture files finalized by the recording and export workflow."""
import json
import re
from pathlib import Path

from app.core.config import settings


def lecture_directory(lesson_id: int) -> Path:
    return Path(settings.upload_dir) / "videos" / "original-lectures" / str(lesson_id)


def original_lecture(lesson_id: int) -> dict | None:
    folder = lecture_directory(lesson_id)
    try:
        record = json.loads((folder / "lecture.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if not isinstance(record, dict):
        return None
    name, duration = record.get("file"), record.get("duration")
    if not isinstance(name, str) or not re.fullmatch(r"[a-f0-9]{16}\.mp4", name):
        return None
    if type(duration) is not int or duration <= 0 or not (folder / name).is_file():
        return None
    return {"url": f"/uploads/videos/original-lectures/{lesson_id}/{name}", "duration": duration}
