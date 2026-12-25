"""Build the lesson plan from the published English catalog. Run from backend/."""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from seed_course_tracks import UPLOADS, engine

WORK = Path("data/english-extension")
FOLDER = "tieng-anh-ung-dung"
VIDEOS = UPLOADS / "videos" / FOLDER
PDFS = UPLOADS / "documents" / FOLDER


def player_seconds(path):
    """Whole elapsed seconds shown by HTML video. These MP4s use +faststart."""
    with path.open("rb") as stream:
        header = stream.read(4096)
    start = header.index(b"mvhd") + 4
    version = header[start]
    if version not in (0, 1):
        raise ValueError(path)
    offset = start + (12 if version == 0 else 20)
    scale = int.from_bytes(header[offset:offset+4], "big")
    ticks = int.from_bytes(header[offset+4:offset+(8 if version==0 else 12)], "big")
    return ticks // scale


def baseline():
    # Keep the source list after publication so rebuilding cannot append to an extended clip.
    path = WORK / "sources.json"
    if not path.exists():
        with engine.connect() as db:
            rows = db.exec_driver_sql("""SELECT c.slug,c.title course,c.level,h.order_index chapter_no,
                h.chapter_name,l.id,l.title,l.video_url,l.duration,l.description,l.order_index seq
                FROM courses c JOIN chapters h ON c.id=h.course_id JOIN lessons l ON h.id=l.chapter_id
                WHERE c.status='published' AND l.status='published'
                ORDER BY c.id,h.order_index,h.id,l.order_index,l.id""").mappings().all()
        if len(rows) != 116 or any(FOLDER in r.video_url for r in rows):
            raise ValueError("Expected the original 116 lessons. Restore sources.json from the release first.")
        WORK.mkdir(exist_ok=True, parents=True)
        path.write_text(json.dumps([dict(r) for r in rows], ensure_ascii=False, indent=2), encoding="utf8")
    return json.loads(path.read_text(encoding="utf8"))


def read(name):
    return (HERE / name).read_text(encoding="utf8").strip().splitlines()


def case(marked, question, answer, task, model):
    term, = re.findall(r"\[([^\[\]]+)\]", marked)
    return dict(passage=marked.replace("[", "").replace("]", ""), term=term,
                gap=marked.replace("[" + term + "]", "______"), question=question,
                answer=answer, task=task, model=model)


def original(rows):
    exercises = {}
    for file in ("review.txt", "exam-review.txt"):
        for line in read(file):
            ident, *parts = line.split("|")
            exercises[int(ident)] = case(*parts)
    # The last 15 courses also have a second, applied exercise in their workbooks.
    for prefix in ("pathway", "specialist"):
        for section in (HERE.parent / (prefix + "_practice.txt")).read_text(encoding="utf8").split("#"):
            if not section.strip():
                continue
            slug, *items = section.strip().splitlines()
            lessons = [r for r in rows if r["slug"] == slug]
            for row, line in zip(lessons, items, strict=True):
                word, meaning, example, task, model = line.split("|")
                row["extra"] = dict(word=word, meaning=meaning, example=example, task=task, model=model)
    by_id = {row["id"]:row for row in rows}
    for line in read("workbook-review.txt"):
        ident, marked, question, answer = line.split("|")
        extra = by_id[int(ident)]["extra"]
        exercises[int(ident)] = case(marked, question, answer, extra["task"], extra["model"])
    if exercises.keys() != by_id.keys():
        raise ValueError("The source catalog and authored reviews differ")
    for row in rows:
        rule = row["description"].split("\n\n")[0].removeprefix("Kiến thức trọng tâm\n")
        if len(rule) > 300:
            rule = rule.split(". ")[-2] + ". " + rule.split(". ")[-1]
        yield dict(row, key=f"{row['slug']}-{row['id']}", rule=rule, **exercises[row["id"]])


def extension(rows):
    for file in sorted(HERE.glob("unit-*.txt")):
        for line in read(file.name):
            if not line.strip():
                continue
            if line.startswith("@"):
                slug, project = line[1:].split("|")
                previous = [r for r in rows if r["slug"] == slug]
                chapter = max(r["chapter_no"] for r in previous)
                continue
            if line.startswith("#"):
                name, skills = line[1:].split("|")
                chapter += 1
                seq = 0
                continue
            seq += 1
            title, rule, marked, question, choices, why, task, model = line.split("|")
            options = choices.split("/")
            if len(set(options)) != 4 or len(options) != 4:
                raise ValueError(line)
            yield dict(slug=slug, course=previous[0]["course"], level=previous[0]["level"],
                       key=f"{slug}-c{chapter}-{seq}", title=title, rule=rule,
                       chapter_no=chapter, chapter_name=name, skill=skills[seq-1], seq=seq,
                       options=options, why=why, project=project,
                       **case(marked, question, options[0].rstrip(".") + ". " + why, task, model))


def plan():
    rows = baseline()
    return [*original(rows), *extension(rows)]
