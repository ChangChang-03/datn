"""Validate published PDFs, AI document links and MP4 playback using FFmpeg."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pypdf import PdfReader
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.database import engine

def norm(t):
    return re.sub(r'\W','',unicodedata.normalize('NFC',t).casefold())

def inspect_video(item):
    ident, path, duration = item
    result = subprocess.run([os.environ.get("FFMPEG","ffmpeg"),"-hide_banner","-nostats","-xerror","-threads","2",
        "-i",str(path),"-map","0:v:0","-map","0:a:0","-af","volumedetect","-f","null","-"],
        capture_output=True,encoding="utf-8",errors="replace")
    log = result.stderr
    if result.returncode or "Video: h264" not in log or "Audio: aac" not in log:
        print(ident,"stream",log[-280:])
        return "check codec"
    h,m,s=re.search(r"Duration: (\d+):(\d+):([\d.]+)",log).groups()
    seconds=3600*int(h)+60*int(m)+float(s)
    vol=float(re.search(r"mean_volume: (-?[\d.]+) dB",log)[1])
    if abs(seconds-duration)>1 or vol < -36 or vol > -10:
        print(ident,"duration actual/db, dB",seconds,duration,vol)
        return "review"
    return "ok"

if __name__=="__main__":
    with engine.connect() as db:
        query=db.exec_driver_sql
        rows=query("""SELECT l.id,l.title,l.document_url,l.video_url,l.duration,c.id FROM lessons l
            JOIN chapters h ON h.id=l.chapter_id JOIN courses c ON c.id=h.course_id
            WHERE c.status='published' AND l.status='published'""").all()
        docs=query("""SELECT d.id,d.lesson_id,d.course_id,d.file_path,d.status,d.chunk_count,
                 (SELECT COUNT(*) FROM document_chunks dc WHERE dc.document_id=d.id)
                 FROM documents d JOIN courses c ON d.course_id=c.id WHERE c.status='published'""").all()
    videos=[]
    seen={}
    totals=Counter()
    for i,title,pdf,vid,seconds,cid in rows:
        path=Path(pdf.lstrip('/'))
        text=' '.join(p.extract_text() for p in PdfReader(path).pages)
        if norm(title) not in norm(text) or len(text)<350:
            print("check document",i)
        links=[d for d in docs if d.lesson_id==i and d.course_id==cid and Path(d.file_path).resolve()==path.resolve()]
        if not links:
            print("check index",i)
        totals['pdf']+=1
        if vid:
            videos.append((i,Path(vid.lstrip('/')),seconds))
        for url in (pdf,vid):
            if not url: continue
            digest=hashlib.sha256(Path(url.lstrip('/')).read_bytes()).digest()
            if digest in seen:print("duplicate",seen[digest],i,url)
            seen[digest]=i
    for d in docs:
        if not Path(d.file_path).is_file() or d.status!='indexed' or d.chunk_count!=d[-1]:
            print("check AI",d.id,d.status,d.chunk_count,d[-1])
        if d.lesson_id is None:
            assert any(p.extract_text().strip() for p in PdfReader(d.file_path).pages)
            totals['extra']+=1
    print('PDF',totals,'docs',len(docs),'video',len(videos),flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        print(Counter(pool.map(inspect_video,videos)))