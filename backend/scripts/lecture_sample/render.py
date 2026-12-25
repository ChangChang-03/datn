"""Build the standalone 482 lecture sample with a progressive board and timed practice."""
from dataclasses import dataclass
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont
from lesson_482 import SCENES, SECTIONS

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
OUT = PROJECT / "docs" / "ghi-hinh-bai-giang"
VIDEO = OUT / "482-bai-giang-mau.mp4"
SEEK_TABLE = OUT / "482-moc-bai-giang.txt"
SUBTITLES = OUT / "482-phu-de-en.vtt"
RATE = 22050

W, H = 1280, 720
NAVY = "#142638"
BOARD = "#142B35"
PAPER = "#F4F3E9"
TEXT = "#10283A"
GREEN = "#09604B"
MINT = "#ADEFD7"
EMPHASIS = "#FBE5A8"
SYNTH = HERE.parent / "extension" / "speak.ps1"


@dataclass(frozen=True)
class Stop:
    ms: int
    label: str


@lru_cache(maxsize=64)
def font(size, bold=False):
    filename = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(filename, size)


def wrapped(s, limit, size, bold=False):
    face = font(size,bold)
    lines = [""]
    for word in s.split():
        merge = " ".join(filter(None,(lines[-1],word)))
        if lines[-1] and face.getlength(merge) > limit:
            lines.append(word)
        else:
            lines[-1] = merge
    return lines


def draw_paragraph(draw, pos, message, limit, size, color, bold=False, gap=5):
    x, y = pos
    for i,line in enumerate(wrapped(message,limit,size,bold)):
        draw.text((x, y+i*(size+gap)),line,font=font(size,bold),fill=color)
    return y + (len(wrapped(message,limit,size,bold)))*(size+gap)


def frame(scene, step, total, caption="", remaining=None):
    image = Image.new("RGB",(W,H),PAPER)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0,0,W,76),fill=NAVY)
    draw.text((42,24),"STUDYONLINE",font=font(22,True),fill=MINT)
    draw.text((1237,26),"TIẾNG ANH THỰC HÀNH  /  A1",font=font(17,True),fill=PAPER,anchor="ra")
    draw.rectangle((0,76,226,H),fill="#E7EBE4")
    draw.text((30,109),"BÀI 1",font=font(14,True),fill=GREEN)
    for i, name in enumerate(SECTIONS):
        y = 146 + i*57
        selected = i == scene.section
        if selected:
            draw.rounded_rectangle((18,y-7,212,y+35),radius=7,fill="#CEF0E1")
        ink = GREEN if selected else "#506274"
        draw.text((30,y+4),str(i+1).zfill(2),font=font(14,True),fill=ink)
        draw.text((60,y+1),name,font=font(18,selected),fill=ink)
    draw.line((30,536,196,536),fill="#C5D0C7",width=1)
    draw_paragraph(draw,(30,556),"Bài giảng mẫu",150,16,GREEN,True)
    draw_paragraph(draw,(30,586),"Giọng đọc tổng hợp",170,15,"#506274")

    draw.text((263,106),scene.heading,font=font(42,True),fill=TEXT)
    draw.rounded_rectangle((257,184,1241,535),radius=18,fill=BOARD)
    revealed = len(scene.board) if not scene.captions or remaining is not None else min(len(scene.board),1 + step*len(scene.board)//max(1,total))
    rows = []
    for n, line in enumerate(scene.board[:revealed]):
        size = 52 if len(scene.board) <= 3 else 43
        pieces = wrapped(line,865,size,True)
        rows.append((n,pieces,size))
    line_height = sum((size+10)*len(pieces)+8 for _,pieces,size in rows)
    if line_height > 315:
        raise ValueError(f"Board lesson exceeds available space: {scene.heading}")
    y = 350 - line_height//2
    if remaining:
        draw.rounded_rectangle((1093,201,1218,239),radius=17,fill=EMPHASIS)
        draw.text((1155,207),f"{remaining:02d} s",font=font(21,True),fill=TEXT,anchor="ma")
    for n, pieces, size in rows:
        highlight = n == revealed-1 or remaining is not None
        color = PAPER if highlight else "#C3DAD7"
        draw.rounded_rectangle((289,y+12,296,y+size-1),radius=2,fill=MINT if highlight else "#48736F")
        for line in pieces:
            draw.text((314,y),line,font=font(size,True),fill=color)
            y += size+10
        y += 8
    draw.text((265,552),scene.coaching,font=font(21,True),fill=GREEN)

    if caption:
        draw.rounded_rectangle((255,600,1242,690),radius=12,fill=NAVY)
        lines=wrapped(caption,920,25)
        if len(lines)>2:
            raise ValueError(f"Caption exceeds safe width: {caption}")
        for i,line in enumerate(lines):
            draw.text((749,642-(len(lines)*31)//2+i*31),line,font=font(25),fill=PAPER,anchor="ma")
    return image


def spoken_text(s):
    return (s.replace("’","'").replace("…","")
             .replace("Da Nang","Dah Nang").replace("Hue","Hweh")
             .replace("Mai","My").replace("Jo","Joe"))


def script(work):
    prompts = []
    for scene in SCENES:
        group = []
        for utterance in scene.speech:
            speaker, text = utterance if isinstance(utterance,tuple) else (0,utterance)
            name = work / f"speech-{len(prompts):03}.wav"
            part = dict(speaker=speaker, line=spoken_text(text), rate=-2, path=str(name))
            prompts.append(part)
            group.append((text,name))
        yield group
    (work/"speech.json").write_text(json.dumps(prompts),encoding="utf8")
    subprocess.run(["powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-File",
                    str(SYNTH),"-Plan",str(work/"speech.json")],check=True)


def timestamp(milliseconds):
    seconds, ms = divmod(milliseconds,1000)
    minutes, sec = divmod(seconds,60)
    hours, minute = divmod(minutes,60)
    return f"{hours:02d}:{minute:02d}:{sec:02d}.{ms:03d}"


def render(output=VIDEO):
    ffmpeg = os.environ.get("FFMPEG","ffmpeg")
    for scene in SCENES:
        if not isinstance(scene.board,tuple) or not scene.board:
            raise ValueError(f"Missing board rows: {scene.heading}")
    captions = ["WEBVTT",""]
    chapter_marks = []
    frames = []
    with tempfile.TemporaryDirectory(prefix="studyonline-lecture-") as folder:
        work = Path(folder)
        narration = list(script(work))
        with wave.open(str(work/"audio.wav"),"wb") as audio:
            audio.setparams((1,2,RATE,0,"NONE","not compressed"))
            def pause(seconds):
                audio.writeframesraw(bytes(2*round(RATE*seconds)))

            def still(img, elapsed):
                name=f"board-{len(frames)//2:04}.png"
                img.save(work/name,compress_level=2)
                frames.extend([f"file '{name}'",f"duration {elapsed:.6f}"])

            for index,(scene,utterances) in enumerate(zip(SCENES,narration,strict=True)):
                if not index or SCENES[index-1].section!=scene.section:
                    chapter_marks.append(Stop(round(audio.tell()*1000/RATE),SECTIONS[scene.section]))
                for step,(text,path) in enumerate(utterances):
                    start=audio.tell()
                    pause(.20)
                    cue_start=round(audio.tell()*1000/RATE)
                    with wave.open(str(path),"rb") as source:
                        if source.getparams()[:3]!=(1,2,RATE):
                            raise ValueError((path,source.getparams()))
                        audio.writeframesraw(source.readframes(source.getnframes()))
                    cue_end=round(audio.tell()*1000/RATE)
                    pause(.55 if step<len(utterances)-1 else .80)
                    if scene.captions:
                        captions.extend([f"{timestamp(cue_start)} --> {timestamp(cue_end)}",text,""])
                    still(frame(scene,step,len(utterances),text if scene.captions else ""),
                          (audio.tell()-start)/RATE)
                for t in range(scene.practice,0,-1):
                    pause(1)
                    still(frame(scene,len(utterances),len(utterances),remaining=t),1)
            duration=audio.tell()/RATE
            pause(.8)
            still(frame(SCENES[-1],1,1),.8)
        if duration<420:
            raise ValueError(f"Unexpected teaching duration: {duration:.1f} s")
        (work/"frames.txt").write_text("\n".join(frames+[frames[-2]]),encoding="ascii")
        mp4=work/"lesson.mp4"
        subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-xerror","-f","concat","-safe","1",
                        "-i","frames.txt","-i","audio.wav","-map","0:v","-map","1:a",
                        "-vf","fps=5,format=yuv420p","-af","loudnorm=I=-18:TP=-1.5:LRA=9",
                        "-c:v","libx264","-preset","veryfast","-crf","20","-tune","stillimage",
                        "-g","25","-c:a","aac","-ar","44100","-b:a","96k","-movflags","+faststart",
                        str(mp4)],cwd=work,check=True)
        subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-xerror","-i",str(mp4),
                        "-map","0:v:0","-map","0:a:0","-f","null","-"],check=True)
        output.write_bytes(mp4.read_bytes())
    SUBTITLES.write_text("\n".join(captions),encoding="utf8")
    SEEK_TABLE.write_text("\n".join(f"{timestamp(s.ms)[3:8]}  {s.label}" for s in chapter_marks)+"\n",encoding="utf8")
    print(f"{output} — {duration:.1f}s + final hold")


if __name__=="__main__":
    render()
