"""Bundle paired listening notes and lesson worksheets; index for course-level tutoring."""
from pypdf import PdfReader, PdfWriter
from seed_course_tracks import (engine, UPLOADS, FOLDER, document_loader, text_splitter,
                                embeddings, q_one, store_document, Path, json)

root = Path("data/student-catalog")
books = []
for track in json.loads((root/"content.json").read_text(encoding="utf8")):
    slug = track["slug"]
    notes = PdfReader(root/(slug+"-notes.pdf"))
    assert len(notes.pages)==5
    writer = PdfWriter()
    writer.add_metadata({"/Title":track["title"],"/Author":"StudyOnline"})
    lessons = [l for chapter in track["chapters"] for l in chapter["lessons"]]
    for i,lesson in enumerate(lessons):
        writer.add_page(notes.pages[i])
        writer.add_outline_item(lesson["title"],2*i)
        writer.add_page(PdfReader(root/(lesson["key"]+".pdf")).pages[0])
    writer.add_page(notes.pages[4])
    writer.add_outline_item("Bài tập tổng hợp",8)
    path=UPLOADS/"documents"/FOLDER/(slug+"-handbook.pdf")
    if not path.exists():
        writer.write(path)
    pages,n=document_loader.extract(str(path),"pdf")
    chunks=text_splitter.split_pages(pages)
    assert n==9 and chunks
    books.append((slug,path,n,chunks))
parts=[chunk for _,_,_,chunks in books for chunk in chunks]
for part,vector in zip(parts,embeddings.embed_texts([p["text"] for p in parts]),strict=True):
    part["vector"]=vector
with engine.begin() as db:
    for slug,path,n,chunks in books:
        course=q_one(db,"SELECT id,teacher_id,title FROM courses WHERE slug=:slug FOR UPDATE",slug=slug)
        if not q_one(db,"SELECT id FROM documents WHERE course_id=:c AND lesson_id IS NULL",c=course["id"]):
            store_document(db,course["id"],course["teacher_id"],None,"Giáo trình · "+course["title"],(path,n,chunks))
            print(slug,n,len(chunks))
