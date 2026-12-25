"""New learning paths and their course materials. Run from backend."""
import json
from pathlib import Path

ROOT=Path("data/student-catalog/pathways")
SOURCE=Path(__file__).parent
# Category, level, existing instructor course, primary skills in lesson order.
PATHS={
    "nen-tang-sinh-vien":("giao-tiep","beginner","giao-tiep-co-ban","VGLR"),
    "lam-viec-nhom":("giao-tiep","intermediate","giao-tiep-hang-ngay","LGRV"),
    "phan-bien-hoi-thao":("giao-tiep","advanced","giao-tiep-nang-cao","LRGV"),
    "nghe-de-co-ban":("luyen-thi","beginner","on-thi-nhap-mon","LRGV"),
    "doc-nghe-nghien-cuu":("hoc-thuat","advanced","luyen-ielts","RLVG"),
    "ngay-dau-di-lam":("nguoi-di-lam","beginner","ung-tuyen-thuc-tap","LRGV"),
    "email-hop-truc-tuyen":("nguoi-di-lam","intermediate","tieng-anh-cong-so","RLGV"),
    "xu-ly-khung-hoang":("nguoi-di-lam","advanced","dam-phan-du-an","LRGV"),
}
import os
PREFIX="pathway"
if os.getenv("SPECIALIST")=="1":
    PREFIX="specialist"
    ROOT=ROOT.parent/PREFIX
    PATHS={
        "phong-van-quoc-te":("nguoi-di-lam","advanced","dam-phan-du-an","LRGV"),
        "thuyet-trinh-chuyen-nghiep":("giao-tiep","advanced","phan-bien-hoi-thao","LRGV"),
        "thuong-mai-quoc-te":("chuyen-nganh","advanced","tieng-anh-chuyen-nganh","LRGV"),
    }

AUDIENCES={"beginner":"Sinh viên đang xây dựng nền tảng", "intermediate":"Sinh viên đã giao tiếp được bằng câu đơn",
           "advanced":"Sinh viên và người đi làm đã có nền tảng vững"}


def tracks():
    for block in (SOURCE/f"{PREFIX}_lessons.txt").read_text(encoding="utf8").split("#"):
        if not block.strip():
            continue
        head,*rows=block.strip().splitlines()
        slug,title,description,ch1,ch2,project=head.split("|")
        group,level,owner,skills=PATHS[slug]
        chapters=[dict(title=name,lessons=[]) for name in [ch1,ch2]]
        items=[line.split("|") for line in rows]
        terms=[r[9] for r in items]
        meanings=[r[10] for r in items]
        assert len(items)==len(set(terms))==len(set(meanings))==4
        final=[]
        for n,row in enumerate(items):
            name,rule,example,prompt,correct,a,b,c,why,term,meaning,gap=row
            assert len(set([correct,a,b,c]))==4 and gap.count("___")==1
            key=f"{slug}-{n//2+1:02}-{n%2+1:02}"
            answer=f"{correct}. {why}"
            others=[t for t in terms if t!=term]
            questions=[[example+" "+prompt,correct,a,b,c,why],
                       [gap,term,*others,f"{term} nghĩa là {meaning}. {gap.replace('___',term)}"]]
            final.append([f"Trong ngữ cảnh bài học, cụm nào mang nghĩa “{meaning}”?",term,*others,
                          f"{term} — {gap.replace('___',term)}"])
            speaking=[f"Listen for the key details. Today's expression is: {term}.",
                      example,prompt+" Pause here and give your answer in a complete sentence.",answer,
                      f"{term} · {meaning}"]
            chapters[n//2]["lessons"].append(dict(key=key,title=name,rule=rule,example=example,
                practice=prompt,answer=answer,term=term,meaning=meaning,gap=gap,voice=speaking,skill=skills[n],
                questions=questions,transcript=""))
        final.extend([line.split("|") for line in FINALS[slug]])
        assert len(final)==8 and all(len(item)==6 and len(set(item[1:5]))==4 for item in final)
        yield dict(slug=slug,group=group,title=title,level=level,audience=AUDIENCES[level],
                   description=description,project=project,chapters=chapters,final=final,owner=owner)


FINALS={}
for section in (SOURCE/f"{PREFIX}_finals.txt").read_text(encoding="utf8").split("#"):
    if section.strip():
        name,*questions=section.strip().splitlines()
        FINALS[name]=questions

if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    data=list(tracks())
    assert {t["slug"] for t in data}==set(PATHS)
    (ROOT/"content.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
    lines=["|".join([l["key"],*l["voice"]]) for t in data for c in t["chapters"] for l in c["lessons"]]
    (ROOT/"voice.txt").write_text("\n".join(lines),encoding="utf8")
