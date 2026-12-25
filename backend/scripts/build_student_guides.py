"""Render 720p listening and practice slides, validate before attaching to published lessons."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import wave
import math
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import text
from audit_student_media import inspect_video,engine

ROOT=Path("data/student-catalog")
WORK=ROOT/"narration"
TARGET=Path("uploads/videos/student-guides")
FONT=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
STEPS=["Cách dùng", "Nghe ví dụ", "Tự luyện", "Đối chiếu"]
COLORS=["#2462C6","#007969","#A55218","#6246BE"]

def font(size,bold=False):
    return ImageFont.truetype(str(FONT/("segoeuib.ttf" if bold else "segoeui.ttf")),size)

def fit(draw,s,width,height,max_size,bold=False):
    for size in range(max_size,18,-1):
        f=font(size,bold)
        lines=[]
        for word in s.split():
            if lines and draw.textlength(lines[-1]+" "+word,font=f)<=width:
                lines[-1]+=" "+word
            else:
                lines.append(word)
        if len(lines)*int(size*1.38)<=height and all(draw.textlength(line,font=f)<=width for line in lines):
            return f,lines,int(size*1.38)
    raise ValueError(s)

def frame(lesson,i,phrase,note):
    accent=COLORS[i]
    im=Image.new("RGB",(1280,720),"#F1F5FB")
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,1280,100),fill="#122544")
    d.text((52,50),"StudyOnline",font=font(32,True),fill="white",anchor="lm")
    d.line((278,28,278,72),fill="#637493",width=2)
    title=lesson["title"]
    f,_,_=fit(d,title,895,48,31,True)
    d.text((310,50),title,font=f,fill="white",anchor="lm")
    for j,step in enumerate(STEPS):
        x=52+300*j
        d.rounded_rectangle((x,127,x+274,184),radius=16,fill=accent if j==i else "#E0E8F4")
        d.text((x+137,155),f"0{j+1}   {step}",font=font(23,True),anchor="mm",fill="white" if i==j else "#425978")
    d.rounded_rectangle((52,210,1228,567),radius=24,fill="white",outline="#D6E0F0",width=2)
    d.rounded_rectangle((84,248,94,529),radius=5,fill=accent)
    phrase=phrase.replace("C V","CV")
    f,lines,dy=fit(d,phrase,1035,285,47,True)
    for n,line in enumerate(lines):
        d.text((126,386+(n-(len(lines)-1)/2)*dy),line,font=f,fill="#142B4C",anchor="lm")
    f,lines,dy=fit(d,note,1130,100,30)
    for n,line in enumerate(lines):
        d.text((62,633+(n-(len(lines)-1)/2)*dy),line,font=f,fill="#274568",anchor="lm")
    d.rectangle((0,709,1280,720),fill="#D6E0F0")
    d.rectangle((0,709,320*(i+1),720),fill=accent)
    im.save(WORK/f"{lesson['key']}-{i+1}.png")

def render(lesson,script):
    key=lesson["key"]
    out=WORK/(key+".mp4")
    manifest=[]
    notes=[script[-1],"Nghe lại và đọc theo. Chú ý các từ được nhấn trong câu.",
           "Tạm dừng để tự trả lời. Sau đó nghe đáp án mẫu.","Mở phiếu học PDF để luyện thêm và đối chiếu bài làm của bạn."]
    with wave.open(str(WORK/(key+".wav")),"wb") as audio:
        for i,phrase in enumerate(script[:4]):
            frame(lesson,i,phrase,notes[i])
            name=f"{key}-{i+1}"
            with wave.open(str(WORK/(name+".wav")),"rb") as source:
                if not i:
                    audio.setparams(source.getparams())
                assert audio.getparams()[:3]==source.getparams()[:3]
                hz=source.getframerate()
                silence=bytes(source.getsampwidth()*source.getnchannels())
                before=hz//2
                frames=source.getnframes()
                span=math.ceil((before+frames)/hz)+(5 if i==2 else 2)
                audio.writeframes(silence*before)
                audio.writeframes(source.readframes(frames))
                audio.writeframes(silence*(span*hz-before-frames))
                manifest.extend([f"file '{name}.png'",f"duration {span}"])
        duration=round(audio.getnframes()/hz)
    manifest.append(manifest[-2])
    spec=WORK/(key+".ffconcat")
    spec.write_text("\n".join(manifest)+"\n",encoding="ascii")
    subprocess.run([os.environ["FFMPEG"],"-loglevel","error","-y","-f","concat","-safe","0","-i",str(spec),
        "-i",str(WORK/(key+".wav")),"-vf","fps=10,format=yuv420p","-c:v","libx264","-tune","stillimage",
        "-threads","4","-preset","veryfast","-crf","17","-g","40","-af","loudnorm=I=-17:TP=-2:LRA=8",
        "-c:a","aac","-ar","44100","-b:a","96k","-t",str(duration),"-movflags","+faststart",str(out)],check=True)
    if inspect_video((key,out,duration))!="ok":
        raise RuntimeError(key)
    print(key,duration,flush=True)
    return duration

def attach(items):
    TARGET.mkdir(exist_ok=True,parents=True)
    with engine.begin() as db:
        changes=[]
        for key,duration in items.items():
            rows=db.execute(text("""SELECT l.id,l.video_url,l.duration,l.title FROM lessons l
              JOIN chapters h ON h.id=l.chapter_id JOIN courses c ON c.id=h.course_id
              WHERE c.slug=:slug AND l.document_url=:doc AND l.status='published' AND c.status='published'
              FOR UPDATE"""),dict(slug=key.rsplit("-",2)[0],doc="/uploads/documents/chuong-trinh-tieng-anh/"+key+".pdf")).mappings().all()
            if len(rows)!=1 or rows[0]["video_url"] or rows[0]["title"]!=lessons[key]["title"]:
                raise ValueError(key)
            src=WORK/(key+".mp4")
            target=TARGET/src.name
            if inspect_video((key,src,duration))!="ok":
                raise ValueError(src)
            if target.exists() and target.read_bytes()!=src.read_bytes():
                raise FileExistsError(target)
            if not target.exists():
                shutil.copy2(src,target)
            changes.append(dict(old=dict(rows[0]),duration=duration,url="/"+target.as_posix()))
        if set(items)!=set(lessons) or len(changes)!=16:
            raise ValueError("Incomplete set")
        backup=Path("data/backups")/datetime.now().strftime("videos-%Y%m%d-%H%M%S.json")
        backup.write_text(json.dumps(changes,ensure_ascii=False),encoding="utf8")
        for x in changes:
            if db.execute(text("UPDATE lessons SET video_url=:url,duration=:duration WHERE id=:id AND video_url IS NULL"),
                          dict(id=x["old"]["id"],url=x["url"],duration=x["duration"])).rowcount!=1:
                raise RuntimeError(x)
        print(backup)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--attach",action="store_true")
    args=parser.parse_args()
    tracks=json.loads((ROOT/"content.json").read_text(encoding="utf8"))
    lessons={l["key"]:l for t in tracks for ch in t["chapters"] for l in ch["lessons"]}
    scripts={k:v for k,*v in (s.split("|") for s in Path("scripts/student_voice.txt").read_text(encoding="utf8").splitlines())}
    index=WORK/"durations.json"
    if args.attach:
        attach(json.loads(index.read_text()))
    else:
        index.write_text(json.dumps({k:render(l,scripts[k]) for k,l in lessons.items()}))
