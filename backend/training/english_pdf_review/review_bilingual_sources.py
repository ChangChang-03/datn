"""Replace the video resources in the English course catalog and PDF guides.

Run from backend with the reviewed catalog JSON as the positional argument.
The catalog has the same format as app/services/english_youtube.json.
"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
from tempfile import TemporaryDirectory, NamedTemporaryFile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from sqlalchemy import text

from app.core.config import settings
from app.core.database import SessionLocal, q_all
from app.core.media import protected_path
from app.services import english_youtube as youtube
from training.english_pdf_review import publish_video_notes as guides

EDITION = "on-theo-video-viet-20261223"
CATALOG_FILE = Path(youtube.__file__).with_suffix(".json")


def selection(catalog, row):
    entries = catalog["courses"][row["slug"]][row["title"]]
    return [{**catalog["videos"][entry["id"]], **entry} for entry in entries]


def resolve_pdf(row):
    path = Path(row["file_path"]).resolve(strict=True)
    if Path(protected_path(row["document_url"])).resolve(strict=True) != path:
        raise ValueError(f'PDF link mismatch in lesson {row["id"]}')
    return path


def validate(path, row, videos):
    guides.validate_pdf(path, row, videos)
    reader = PdfReader(path)
    links = {
        url for page in reader.pages for url in guides.page_links(page)
        if "youtube.com/" in url or "youtu.be/" in url
    }
    expected = {guides.watch_url(video) for video in videos}
    if links != expected:
        raise ValueError(f'Unexpected YouTube links in {path.name}: {links - expected}')


def replace_guide(record, guide_page, output):
    path = record["source"]
    row = record["row"]
    reader = PdfReader(path)
    if len(reader.pages) != row["pages"]:
        raise ValueError(f"Unexpected page count in {path.name}")
    writer = PdfWriter(clone_from=str(path))
    page = writer.pages[-2]
    parent = page.raw_get("/Parent")
    page.clear()
    page[NameObject("/Parent")] = parent
    for key, value in guide_page.items():
        if key != "/Parent":
            page[key] = value.clone(writer)
    writer.write(output)
    validate(output, row, record["videos"])
    expected = [page.extract_text() for page in reader.pages]
    actual = [page.extract_text() for page in PdfReader(output).pages]
    if expected[:-2] != actual[:-2] or expected[-1] != actual[-1]:
        raise ValueError(f"Original material changed in {path.name}")


def install_catalog(catalog):
    with NamedTemporaryFile("w", encoding="utf-8", dir=CATALOG_FILE.parent, delete=False) as file:
        stage = Path(file.name)
        json.dump(catalog, file, ensure_ascii=False, indent=2)
        file.write("\n")
    try:
        stage.replace(CATALOG_FILE)
        youtube._catalog.cache_clear()
    finally:
        stage.unlink(missing_ok=True)


def restore_selection(path, previous):
    if previous is None:
        path.unlink(missing_ok=True)
    else:
        youtube.write_lesson_video_file(path, previous)


def previous_selection(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def update_search(db, record):
    chunks = record["chunks"]
    if not chunks:
        return
    row = record["row"]
    document_id = row["document_id"]
    page = row["pages"] - 1
    next_index = db.execute(text("""SELECT COALESCE(MAX(chunk_index), -1) + 1
        FROM document_chunks WHERE document_id=:id"""), {"id": document_id}).scalar_one()
    removed = db.execute(text("DELETE FROM document_chunks WHERE document_id=:id AND page=:page"),
                         {"id": document_id, "page": page}).rowcount
    db.execute(text("""INSERT INTO document_chunks
        (document_id, course_id, lesson_id, chunk_index, page, content, embedding, token_count)
        VALUES (:d, :c, :l, :i, :p, :t, :e, :n)"""), [
            dict(d=document_id, c=row["course_id"], l=row["id"], i=next_index + chunk["index"],
                 p=page, t=chunk["text"], e=chunk["embedding"],
                 n=guides.text_splitter.approx_tokens(chunk["text"])) for chunk in chunks
        ])
    db.execute(text("UPDATE documents SET chunk_count=chunk_count+:delta WHERE id=:id"),
               dict(id=document_id, delta=len(chunks) - removed))


def publish(rows, records, catalog, staged, destination):
    before = youtube._catalog()
    with ExitStack() as recovery:
        with SessionLocal.begin() as db:
            if guides.inventory(db, lock=True) != rows:
                raise RuntimeError("Courses or documents changed during preparation.")
            for record in records:
                if previous_selection(record["sidecar"]) != record["previous"]:
                    raise RuntimeError(f'Videos changed for lesson {record["row"]["id"]}.')
            if destination.exists():
                for record in records:
                    name = record["filename"]
                    if (destination / name).read_bytes() != (staged / name).read_bytes():
                        raise RuntimeError(f"Resolve the existing release file before retrying: {name}")
            else:
                staged.rename(destination)
                recovery.callback(destination.rename, staged)
            for record in records:
                row = record["row"]
                filename = record["filename"]
                update_search(db, record)
                db.execute(text("UPDATE documents SET file_path=:path WHERE id=:id"),
                           dict(id=row["document_id"], path=str(destination / filename)))
                db.execute(text("UPDATE lessons SET document_url=:url WHERE id=:id"),
                           dict(id=row["id"], url=f"/uploads/documents/{EDITION}/{filename}"))
                youtube.write_lesson_video_file(record["sidecar"], record["videos"])
                recovery.callback(restore_selection, record["sidecar"], record["previous"])
            install_catalog(catalog)
            recovery.callback(install_catalog, before)
        recovery.pop_all()


def verify(catalog, destination):
    with SessionLocal() as db:
        rows = guides.inventory(db)
        for row in rows:
            videos = selection(catalog, row)
            if youtube.lesson_video_selection(row["id"], row["slug"], row["title"]) != videos:
                raise ValueError(f'Video mismatch for lesson {row["id"]}')
            path = resolve_pdf(row)
            if path.parent != destination:
                raise ValueError(f'Updated PDF missing for lesson {row["id"]}')
            validate(path, row, videos)
    counts = {}
    for row in rows:
        key = row["course_status"]
        counts.setdefault(key, [0, 0])
        counts[key][0] += 1
        counts[key][1] += bool(selection(catalog, row))
    print(f"Verified {len(rows)} live selections and PDFs. [total, curated] by status: {counts}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", nargs="?", type=Path, default=CATALOG_FILE)
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    destination = Path(settings.upload_dir, "documents", EDITION).resolve()
    if args.verify:
        verify(catalog, destination)
        return
    if destination.exists():
        raise RuntimeError(f"Release folder already exists. Use --verify for an installed release: {destination}")
    with SessionLocal() as db:
        rows = guides.inventory(db)
        dims = {r["dim"] for r in q_all(db, "SELECT DISTINCT JSON_LENGTH(embedding) AS dim FROM document_chunks")}
    keys = {(slug, title) for slug, lessons in catalog["courses"].items() for title in lessons}
    if keys != {(row["slug"], row["title"]) for row in rows} or len(keys) != len(rows):
        raise ValueError("The reviewed catalog must cover the current English lesson inventory.")
    notes = guides.authored_notes()
    overrides = json.loads(args.notes.read_text(encoding="utf-8")) if args.notes else {}
    adults, children = guides.curriculum()
    records = []
    for row in rows:
        key = row["slug"], row["title"]
        videos = selection(catalog, row)
        if any(not video.get("bilingual") or video["language"] != "vi" for video in videos):
            raise ValueError(f'Unreviewed source in lesson {row["id"]}')
        kid = row["slug"] == "kham-pha-tieng-anh-cung-be"
        card = children[str(row["id"])] if kid else adults[key]
        focus = overrides.get(str(row["id"]), notes[key])
        if not videos and str(row["id"]) not in overrides:
            focus = ("Xem bài luyện StudyOnline và dùng phần ví dụ bên dưới để ghi lại "
                     "mẫu câu tiếng Anh cần nhớ. Sau đó đối chiếu với phần lời giải.")
        pages, for_search, _ = guides.worksheet(row, focus, card, kid, sources=videos)
        sidecar = youtube.lesson_video_file(row["id"])
        chunks = []
        if focus != notes[key]:
            chunks = guides.text_splitter.split_pages([(row["pages"] - 1, for_search[0])])
        pdf = resolve_pdf(row)
        records.append(dict(row=row, source=pdf, filename=pdf.name, html=pages, videos=videos,
                            chunks=chunks, sidecar=sidecar, previous=previous_selection(sidecar)))
    with TemporaryDirectory(prefix=".review-video-sources-", dir=destination.parent) as tmp:
        work = Path(tmp)
        staged = work / "pdf"
        staged.mkdir()
        for offset in range(0, len(records), 24):
            batch = records[offset:offset + 24]
            sheets = guides.print_sheets(batch, work)
            for i, record in enumerate(batch):
                replace_guide(record, sheets.pages[i * 2], staged / record["filename"])
            print(f"Rendered and checked {offset + len(batch)}/{len(records)} PDFs", flush=True)
        chunks = guides.encode(records, dims)
        print(f"Prepared {chunks} updated search sections", flush=True)
        publish(rows, records, catalog, staged, destination)
    verify(catalog, destination)


if __name__ == "__main__":
    main()

