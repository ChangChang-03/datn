"""Append worksheets without changing any existing page numbers or AI citations."""
from hashlib import sha256
import gzip
import json
import os
import shutil

from pypdf import PdfReader, PdfWriter
from catalog import WORK, PDFS, Path, engine, plan
from audit_student_media import norm
from seed_course_tracks import document_loader, embeddings, text_splitter

NOTES = WORK / "notes"
INDEX = WORK / "index.json.gz"


def prepare():
    rows = plan()
    if rows != json.loads((WORK / "plan.json").read_text(encoding="utf8")):
        raise ValueError("Reprint notes after changing lesson content.")
    with engine.connect() as db:
        docs = {d.lesson_id: d for d in db.exec_driver_sql("""SELECT d.id,d.file_path,d.pages,
            d.chunk_count,d.lesson_id,l.document_url FROM documents d JOIN lessons l ON d.lesson_id=l.id""")}
    PDFS.mkdir(exist_ok=True, parents=True)
    result = {}
    for row in rows + [dict(key=s) for s in sorted({r["slug"] for r in rows})]:
        key = row["key"]
        source = NOTES / (key + ".pdf")
        pages, n = document_loader.extract(str(source), "pdf")
        # The loader removes repeated headers, including the lesson title.
        content = norm(" ".join(p.extract_text() for p in PdfReader(source).pages))
        if "title" in row:
            pages = [(i, row["title"] + "\n" + t) for i, t in pages]
        if len(pages) != n or n != (2 if "title" in row else 1):
            raise ValueError(source)
        for field in ("title", "passage", "model"):
            if field in row and norm(row[field]) not in content:
                raise ValueError((key, field))
        path = PDFS / source.name
        meta = {}
        if "id" in row:
            orig = docs[row["id"]]
            old = Path(orig.file_path)
            if old.parent == PDFS or old.resolve() != Path(orig.document_url.lstrip("/")).resolve():
                raise ValueError(old)
            if len(PdfReader(old).pages) != orig.pages:
                raise ValueError(key)
            writer = PdfWriter()
            writer.append(old)
            writer.append(source)
            writer.write(path)
            meta = dict(doc=orig.id, old=orig.document_url, start=orig.chunk_count)
            n += orig.pages
            pages = [(i + orig.pages, t) for i, t in pages]
        else:
            shutil.copyfile(source, path)
        chunks = text_splitter.split_pages(pages)
        if not chunks or len(PdfReader(path).pages) != n:
            raise ValueError(key)
        result[key] = dict(meta, pages=n, chunks=chunks, digest=sha256(path.read_bytes()).hexdigest())
    parts = [c for d in result.values() for c in d["chunks"]]
    print(len(result), "PDF files,", len(parts), "chunks", flush=True)
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    for chunk, vector in zip(parts, embeddings.embed_texts([p["text"] for p in parts]), strict=True):
        chunk["vector"] = vector
    with gzip.open(INDEX, "wt", encoding="utf8") as stream:
        json.dump(result, stream, ensure_ascii=False, allow_nan=False)
    print("Indexed", INDEX)


if __name__ == "__main__":
    prepare()
