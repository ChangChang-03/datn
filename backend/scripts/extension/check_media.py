"""Decode both streams and verify their actual run times before releasing a batch."""
from concurrent.futures import ThreadPoolExecutor
import json
from catalog import VIDEOS, WORK, plan, player_seconds
from audit_student_media import inspect_video


def validate(row):
    key = row["key"]
    path = VIDEOS / (key + ".mp4")
    record = json.loads((WORK / "rendered" / (key + ".json")).read_text())
    duration = player_seconds(path)
    if record["size"] != path.stat().st_size or duration < row.get("duration", 0) + 85:
        raise ValueError(key)
    result = inspect_video((key, path, duration))
    if result != "ok":
        raise ValueError((key, result))
    return key, dict(duration=duration, size=path.stat().st_size, mtime=path.stat().st_mtime_ns)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = dict(pool.map(validate, plan()))
    (WORK / "checked.json").write_text(json.dumps(records, indent=2))
    print("Decoded", len(records), "seconds", sum(r["duration"] for r in records.values()))
