"""Audit the installed course PDF release and exercise its normal API routes."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import gzip
import json
import os
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from pypdf import PdfReader

from revise import engine, q_all, q_one, WORK, OUTPUT, INDEX
from app.ai.rag import embeddings, vector_store
from app.core.dependencies import get_current_user, get_viewer
from app.main import app


def inspect_pdf(document):
    path = OUTPUT / document["target"]
    assert sha256(path.read_bytes()).hexdigest() == document["digest"], path
    pdf = PdfReader(path)
    source = PdfReader(document["file_path"])
    added = document["added"]
    assert len(pdf.pages) == added + document["pages"]
    outline = pdf.outline
    assert len(outline) == added+1 and pdf.get_destination_page_number(outline[-1]) == added
    for n, target in enumerate(outline):
        assert pdf.get_destination_page_number(target) == n
    for i, original in enumerate(source.pages):
        assert original.extract_text() == pdf.pages[added+i].extract_text(), (path,i)
    for i in range(added):
        page = pdf.pages[i]
        assert 590 < float(page.mediabox.width) < 600 and 837 < float(page.mediabox.height) < 846
        assert "\ufffd" not in page.extract_text()
    if document["kind"] in ("handbook","workbook"):
        links = [a.get_object() for a in pdf.pages[0].get("/Annots", [])]
        links = [a for a in links if a["/Subtype"] == "/Link"]
        assert len(links) == added-1, (path,len(links),added)
        destinations = pdf.named_destinations
        assert {pdf.get_destination_page_number(destinations[a["/Dest"]]) for a in links} == set(range(1,added)), path
    return document["kind"], added


def audit_database(db, docs):
    with gzip.open(WORK/"previous-release.json.gz","rt",encoding="utf8") as stream:
        backup = json.load(stream)
    previous_chunks = {c["id"]:c for c in backup["chunks"]}
    ids = {r["id"]:r for r in docs}
    rows = q_all(db,"""SELECT d.id,d.file_path,d.lesson_id,d.pages,d.chunk_count,d.status,l.document_url
         FROM documents d JOIN courses c ON c.id=d.course_id
         LEFT JOIN lessons l ON l.id=d.lesson_id WHERE c.status='published'""")
    chunks = q_all(db,"""SELECT k.id,k.document_id,k.chunk_index,k.page,JSON_LENGTH(k.embedding) dimensions,
         k.lesson_id,k.course_id FROM document_chunks k JOIN courses c ON c.id=k.course_id WHERE c.status='published'
         ORDER BY k.document_id,k.chunk_index""")
    assert set(ids) == {r["id"] for r in rows}
    counts = Counter()
    for item in chunks:
        d = ids[item["document_id"]]
        assert item["dimensions"]==384
        assert item["lesson_id"] == d["lesson_id"] and item["course_id"] == d["course_id"]
        assert counts[d["id"]] == item["chunk_index"]
        counts[d["id"]] += 1
        assert 1 <= item["page"] <= d["pages"]+d["added"]
        previous = previous_chunks.pop(item["id"],None)
        if previous:
            assert item["page"] == previous["page"] + d["added"]
            assert item["chunk_index"] == previous["chunk_index"] + len(d["chunks"])
        else:
            assert item["page"] <= d["added"]
    assert not previous_chunks
    for r in rows:
        d = ids[r["id"]]
        assert r["status"]=="indexed" and r["pages"]==d["pages"]+d["added"]
        assert counts[r["id"]]==r["chunk_count"]==d["chunk_count"]+len(d["chunks"])
        assert (OUTPUT/d["target"]).samefile(r["file_path"])
        if r["lesson_id"]:
            assert r["document_url"] == f"/uploads/documents/{OUTPUT.name}/{d['target']}"


def api_checks(db, docs):
    person = q_one(db, """SELECT u.id,u.role,u.token_version,c.id AS course_id,c.teacher_id
        FROM courses c JOIN enrollments e ON e.course_id=c.id JOIN users u ON u.id=e.user_id
        WHERE c.status='published' AND c.price=0 AND u.role='student' AND u.is_active=1 LIMIT 1""")
    cid = person["course_id"]
    teacher = q_one(db,"SELECT id,role,token_version FROM users WHERE id=:id",id=person["teacher_id"])
    admin = q_one(db,"SELECT id,role,token_version FROM users WHERE role='admin' AND is_active=1 LIMIT 1")
    group = [d for d in docs if d["course_id"]==cid]
    lesson = next(d for d in reversed(group) if d["lesson_id"])
    resources = [d for d in group if not d["lesson_id"]]
    client = TestClient(app)
    info = lambda d: f"/api/ai/documents/{d['id']}"
    try:
        for user in (person,teacher,admin):
            app.dependency_overrides[get_current_user] = lambda: user
            app.dependency_overrides[get_viewer] = lambda: user
            materials = client.get(f"/api/courses/materials?course_id={cid}").json()["data"]
            assert {x["id"] for x in materials} == {d["id"] for d in resources}
            for d in [lesson,*resources]:
                meta = client.get(info(d)+"/source").json()["data"]
                assert meta["pages"] == d["pages"]+d["added"]
                pdf = client.get(info(d)+"/content",headers={"Range":"bytes=0-15"})
                assert pdf.status_code==206 and pdf.content.startswith(b"%PDF")
            detail = client.get(f"/api/lessons?id={lesson['lesson_id']}").json()["data"]
            media = urlsplit(detail["document_src"])
            signed = client.get(media.path+"?"+media.query,headers={"Range":"bytes=0-15"})
            assert signed.status_code==206 and signed.content.startswith(b"%PDF")
            print(user["role"],"lesson PDF, textbook and project",flush=True)
        stranger_course = next(d for d in docs if d["course_id"]!=cid)
        app.dependency_overrides[get_current_user] = lambda: person
        assert client.get(info(stranger_course)+"/content").status_code == 403
    finally:
        app.dependency_overrides.pop(get_viewer,None)
        app.dependency_overrides.pop(get_current_user,None)
        client.close()


def retrieval_checks(db, docs):
    data = json.loads((WORK/"plan.json").read_text(encoding="utf8"))
    os.environ.setdefault("HF_HUB_OFFLINE","1")
    tests = []
    for slug in ("tieng-anh-thuc-hanh","luyen-ielts","viet-hoc-thuat","thuong-mai-quoc-te"):
        course = next(c for c in data["courses"] if c["slug"]==slug)
        lesson = course["chapters"][-1]["lessons"][-1]
        d = next(d for d in docs if d["lesson_id"]==lesson["id"])
        tests.append((lesson,d))
    vectors = embeddings.embed_texts([l["example"] for l,d in tests])
    for (l,d),vec in zip(tests,vectors,strict=True):
        result = vector_store.search(db,vec,course_id=d["course_id"],lesson_id=l["id"],lesson_only=True,k=5)
        assert any(x["document_id"]==d["id"] and x["page"]==1 for x in result[:3]),l["title"]


if __name__ == "__main__":
    with gzip.open(INDEX,"rt",encoding="utf8") as stream:
        docs=json.load(stream)
    counts, pages = Counter(),0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for kind, count in pool.map(inspect_pdf,docs):
            counts[kind] += 1
            pages += count
    with engine.connect() as db:
        audit_database(db,docs)
        api_checks(db,docs)
        retrieval_checks(db,docs)
    print("Verified",dict(counts),pages,"new pages, 4 retrieval checks",flush=True)
