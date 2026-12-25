"""Validate all material, then publish the selected pathways in one MySQL transaction."""
from pathlib import Path
from pypdf import PdfReader, PdfWriter
import json
import shutil
from audit_student_media import inspect_video, norm
from seed_course_tracks import (engine,UPLOADS,FOLDER,document_loader,text_splitter,embeddings,
    run,q_one,store_document,seed_content)
from pathway_data import ROOT, tracks
from student_catalog import backup

def publish_file(src,kind):
    dst=UPLOADS/kind/FOLDER/src.name
    dst.parent.mkdir(exist_ok=True,parents=True)
    if dst.exists():
        if dst.read_bytes()!=src.read_bytes():
            raise FileExistsError(dst)
    else:
        shutil.copy2(src,dst)
    return dst


def prepare(data):
    docs={}
    durations=json.loads((ROOT/"durations.json").read_text())
    for t in data:
        slug=t["slug"]
        pdf=ROOT/(slug+"-workbook.pdf")
        book=PdfReader(pdf)
        assert len(book.pages)==25 and all(len(p.extract_text().strip())>250 for p in book.pages)
        path=publish_file(pdf,"documents")
        pages,n=document_loader.extract(str(path),"pdf")
        docs[slug]=(path,n,text_splitter.split_pages(pages))
        lessons=[l for ch in t["chapters"] for l in ch["lessons"]]
        for i,l in enumerate(lessons):
            start=1+i*6
            assert norm(l["title"]) in norm(book.pages[start].extract_text()),l["title"]
            if "owner" not in t:
                continue
            key=l["key"]
            video=ROOT/"narration"/(key+".mp4")
            if inspect_video((key,video,durations[key]))!="ok":
                raise ValueError(video)
            publish_file(video,"videos")
            writer=PdfWriter()
            for j in range(start,start+6):
                writer.add_page(book.pages[j])
            doc=ROOT/(key+".pdf")
            writer.write(doc)
            path=publish_file(doc,"documents")
            pages,n=document_loader.extract(str(path),"pdf")
            docs[key]=(path,n,text_splitter.split_pages(pages))
    parts=[p for path,n,chunks in docs.values() for p in chunks]
    print(len(docs),"documents",len(parts),"chunks",flush=True)
    assert len(docs)==sum(5 if "owner" in t else 1 for t in data) and all(n and chunks for _,n,chunks in docs.values())
    for chunk,v in zip(parts,embeddings.embed_texts([x["text"] for x in parts]),strict=True):
        chunk["vector"]=v
    return docs,durations


def install(db,data,docs,durations):
    for t in data:
        slug=t["slug"]
        existing=q_one(db,"SELECT id,teacher_id FROM courses WHERE slug=:s FOR UPDATE",s=slug)
        if existing:
            if q_one(db,"SELECT id FROM documents WHERE course_id=:c AND filename=:f",
                     c=existing["id"],f=docs[slug][0].name):
                continue
            if "owner" in t:
                raise ValueError("Course slug in use: "+slug)
            store_document(db,existing["id"],existing["teacher_id"],None,"Sổ luyện tập · "+t["title"],docs[slug])
            continue
        if "owner" not in t:
            raise ValueError("Unknown course: "+slug)
        base=q_one(db,"""SELECT c.teacher_id, c.thumbnail FROM courses c JOIN users u ON u.id=c.teacher_id
                WHERE c.slug=:s AND u.role='teacher' AND u.is_active=1""",s=t["owner"])
        category=q_one(db,"SELECT id FROM course_categories WHERE slug=:s",s=t["group"])
        cid=run(db,"""INSERT INTO courses(teacher_id,category_id,slug,title,audience,description,price,level,status,thumbnail)
            VALUES(:teacher_id,:cat,:slug,:title,:audience,:description,0,:level,'published',:thumbnail)""",
            **base,cat=category["id"],**{k:t[k] for k in ("slug","title","audience","description","level")}).lastrowid
        seed_content(db,cid,base["teacher_id"],dict(t,group="practice"),docs,durations)
        run(db,"UPDATE lessons l JOIN chapters h ON h.id=l.chapter_id SET l.is_free=1 WHERE h.course_id=:cid",cid=cid)
        counts=q_one(db,"""SELECT count(distinct q.id) quizzes,count(a.id) questions FROM quizzes q
            JOIN questions a ON a.quiz_id=q.id WHERE q.course_id=:id""",id=cid)
        assert counts["quizzes"]==3 and counts["questions"]==16,counts
        print("Added",cid,slug,flush=True)


if __name__=="__main__":
    data=list(tracks())
    if ROOT.name!="specialist":
        data+=json.loads((ROOT.parent/"content.json").read_text(encoding="utf8"))
    docs,durations=prepare(data)
    with engine.begin() as db:
        backup(db)
        install(db,data,docs,durations)