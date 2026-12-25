"""Curated YouTube videos keyed by course slug and lesson title."""
import json
import re
from urllib.parse import parse_qs, urlsplit

from app.core.responses import ApiError
from functools import cache
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.core.config import settings


@cache
def _catalog():
    return json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))


def lesson_youtube_videos(course_slug: str, title: str) -> list[dict]:
    catalog = _catalog()
    entries = catalog["courses"].get(course_slug, {}).get(title, [])
    return [{**catalog["videos"][entry["id"]], **entry} for entry in entries]


def lesson_video_file(lesson_id: int) -> Path:
    return Path(settings.upload_dir, "videos", "lesson-youtube", f"{int(lesson_id)}.json")


def lesson_video_selection(lesson_id: int, course_slug: str | None, title: str) -> list[dict]:
    try:
        return json.loads(lesson_video_file(lesson_id).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return lesson_youtube_videos(course_slug, title)


def write_lesson_video_file(path: Path, selection: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        draft = Path(stream.name)
        try:
            json.dump(selection, stream, ensure_ascii=False)
        except BaseException:
            stream.close()
            draft.unlink(missing_ok=True)
            raise
    try:
        draft.replace(path)
    finally:
        draft.unlink(missing_ok=True)


def commit_lesson_videos(db, lesson_id: int, videos: list[dict]) -> None:
    """Replace a lesson's video file while its database write is still locked."""
    path = lesson_video_file(lesson_id)
    previous = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    write_lesson_video_file(path, videos)
    try:
        db.commit()
    except Exception:
        if previous is None:
            path.unlink(missing_ok=True)
        else:
            write_lesson_video_file(path, previous)
        raise


def youtube_selection_from_urls(urls, current=()):
    if not isinstance(urls, list) or len(urls) > 10:
        raise ApiError("Mỗi bài học có thể gắn tối đa 10 video YouTube.")
    metadata = {**_catalog()["videos"], **{item["id"]: item for item in current}}
    selection = {}
    for url in urls:
        if not isinstance(url, str) or len(url) > 500:
            raise ApiError("Đường dẫn YouTube không hợp lệ.")
        try:
            parsed = urlsplit(url.strip())
            host = parsed.hostname
        except ValueError as exc:
            raise ApiError("Đường dẫn YouTube không hợp lệ.") from exc
        parts = parsed.path.strip("/").split("/")
        params = parse_qs(parsed.query)
        vid = ""
        if parsed.scheme in ("https", "http"):
            if host == "youtu.be" and len(parts) == 1:
                vid = parts[0]
            elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "www.youtube-nocookie.com"):
                if parts == ["watch"]:
                    vid = params.get("v", [""])[0]
                elif len(parts) == 2 and parts[0] in ("embed", "shorts", "live"):
                    vid = parts[1]
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            raise ApiError("Chỉ chấp nhận liên kết tới một video YouTube.")
        if vid in selection:
            raise ApiError("Mỗi video YouTube chỉ được gắn một lần trong bài học.")
        value = params.get("start", params.get("t", []))
        item = {key: val for key, val in metadata.get(vid, {}).items() if key != "start"}
        if value:
            offset = value[0]
            if not re.fullmatch(r"\d{1,6}s?", offset):
                raise ApiError("Mốc bắt đầu của video phải được tính bằng giây, ví dụ t=90s.")
            seconds = int(offset.rstrip("s"))
            if item.get("duration") and seconds >= item["duration"]:
                raise ApiError("Mốc bắt đầu phải nhỏ hơn thời lượng video.")
            if seconds:
                item["start"] = seconds
        selection[vid] = {"id": vid, "title": f"Video YouTube ({vid})", **item}
    return list(selection.values())
