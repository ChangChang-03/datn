"""Render narrated teaching slides and append them to the existing lesson when present."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
import os
import re
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont
from catalog import HERE, WORK, VIDEOS, Path, plan, player_seconds

FF = os.getenv("FFMPEG", "ffmpeg")
CACHE = WORK / "speech"
OUTPUT = WORK / "rendered"


def slides(r):
    q, passage, key = r["question"], r["passage"], r["term"]
    # Body, teaching note, spoken lines, response window in seconds.
    yield "Mục tiêu", r["title"], r["rule"], [
        "Listen for the answer to this question.", q], 2
    yield "Nghe lần đầu", q, "Ghi nhanh các từ giúp bạn trả lời. Bản chép lời sẽ xuất hiện ở lượt sau.", [
        passage], 5
    yield "Đọc đối chiếu", passage, "Đối chiếu với ghi chú. Chi tiết nào giúp bạn trả lời?", [
        "Now follow the text as you listen.", passage], 2
    yield "Trả lời", q, "Nói một câu hoàn chỉnh và nêu bằng chứng trong đoạn vừa nghe.", [
        q, "Explain your choice in your own words."], 7
    yield "Giải thích", r["answer"], q, [r["answer"]], 2
    extra = r.get("extra")
    if extra:
        yield "Mở rộng vốn từ", extra["word"] + "  ·  " + extra["meaning"], extra["example"], [
            extra["word"], extra["example"]], 3
    yield "Điền cụm từ", r["gap"], "Khôi phục phần còn thiếu rồi đọc liền cả câu.", [
        "Which words are missing? Read the complete sentence aloud."], 6
    yield "Kiểm tra", key, passage, [
        "Listen to the expression.", key, "Now listen to it in context.", passage], 2
    yield "Đổi tình huống", r["task"], "Tự nói hoặc viết bằng tiếng Anh. Dừng video nếu cần thêm thời gian.", [
        "Try the new task on your own. Use the details on the screen and record your response."], 12
    yield "Câu trả lời mẫu", r["model"], r["task"], [
        "Here is one possible response.", r["model"]], 3
    yield "Luyện nói theo", r["model"], "Nghe nhịp câu, sau đó nói lại mà không nhìn màn hình.", [
        "Listen once more, then repeat after me.", r["model"]], max(5, len(r["model"].split()) // 2)
    yield "Tự kiểm tra", r["task"], "Đổi một chi tiết trong câu vừa luyện. Giữ đúng ngữ pháp và kiểm tra xem ý nghĩa thay đổi thế nào.", [
        "Change one detail in your response. Say it again, then compare both versions. What changed?"], 6


def utterances(r, slide, n):
    for i, line in enumerate(slide[3]):
        line = re.sub(r"\bCV\b", "C V", line)
        speaker = int((n in (1, 4, 8) and i == len(slide[3])-1) or line == r["model"])
        rate = -2 if r["level"] == "beginner" else -1
        token = hashlib.sha256(f"{speaker} {rate} {line}".encode()).hexdigest()[:24]
        yield dict(speaker=speaker, line=line, rate=rate, path=str((CACHE / (token+".wav")).resolve()))


def synthesize(batch):
    speech = {}
    for r in batch:
        for n, slide in enumerate(slides(r)):
            for item in utterances(r, slide, n):
                path = Path(item["path"])
                if not path.exists() or path.stat().st_size < 100:
                    speech[path] = item
    if speech:
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            script = Path(tmp) / "plan.json"
            script.write_text(json.dumps(list(speech.values())), encoding="utf8")
            subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                            str(HERE/"speak.ps1"), "-Plan", str(script.resolve())], check=True)


@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def fit(s, width, height, size, bold):
    for px in range(size, 19, -2):
        face = font(px, bold)
        lines = [""]
        for word in s.split():
            combined = (lines[-1] + " " + word).strip()
            if face.getlength(combined) > width:
                lines.append(word)
            else:
                lines[-1] = combined
        if len(lines)*px*1.4 <= height:
            return face, lines, int(px*1.4)
    raise ValueError(s)


def draw_slide(r, slide, n, total, target):
    label, main, note, _, _ = slide
    dark = label in ("Nghe lần đầu", "Điền cụm từ", "Đổi tình huống", "Tự kiểm tra")
    ink, mint = "#112D49", "#72E3C5"
    paper = "#F3F7FB"
    image = Image.new("RGB", (1280, 720), ink if dark else paper)
    draw = ImageDraw.Draw(image)
    fg = "white" if dark else ink
    accent = mint if dark else "#007664"
    draw.text((68, 40), "STUDYONLINE", font=font(25, True), fill=accent)
    draw.text((1210, 40), r["course"], font=font(25), fill=fg, anchor="ra")
    draw.line((68, 99, 1212, 99), "#36526A" if dark else "#C7D6E3", 2)
    draw.text((68, 128), f"{n+1:02}   /   {label.upper()}", font=font(28, True), fill=accent)
    face, lines, dh = fit(main, 1132, 273, 59, True)
    for i, line in enumerate(lines):
        draw.text((68, 321 - len(lines)*dh//2 + i*dh), line, font=face, fill=fg)
    draw.rounded_rectangle((68, 478, 1212, 626), 20, "#234661" if dark else "#DDEAF6")
    face, lines, dh = fit(note, 1080, 128, 32, False)
    for i, line in enumerate(lines):
        draw.text((98, 550 - len(lines)*dh//2 + i*dh), line, font=face, fill=fg)
    for i in range(total):
        x = 68 + (1144*i)//total
        draw.rounded_rectangle((x, 670, x+1144//total-7, 678), 4,
                               accent if i<=n else "#416079" if dark else "#CCDAE7")
    image.save(target, compress_level=1)


def render(r, *, align_end=False):
    key = r["key"]
    out = VIDEOS / (key+".mp4")
    parts = list(slides(r))
    fingerprint = hashlib.sha256(json.dumps([r, parts], sort_keys=True).encode()).hexdigest()
    record = OUTPUT / (key+".json")
    if not align_end and record.exists() and out.exists():
        data = json.loads(record.read_text())
        if data["source"] == fingerprint and data["size"] == out.stat().st_size:
            return data
        raise FileExistsError("Different content, choose a new release folder for "+key)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        folder = Path(tmp)
        frames = []
        with wave.open(str(folder/"track.wav"), "wb") as dst:
            dst.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            for n, slide in enumerate(parts):
                draw_slide(r, slide, n, len(parts), folder/f"{n}.png")
                start = dst.tell()
                for item in utterances(r, slide, n):
                    dst.writeframesraw(bytes(22050))
                    with wave.open(item["path"]) as src:
                        if src.getparams()[:3] != (1, 2, 22050):
                            raise ValueError(src.getparams())
                        dst.writeframesraw(src.readframes(src.getnframes()))
                dst.writeframesraw(bytes(44100*slide[4]))
                frames.extend([f"file '{n}.png'", f"duration {(dst.tell()-start)/22050:.6f}"])
        (folder/"frames.txt").write_text("\n".join(frames+[frames[-2]]))
        cmd = [FF, "-v", "error", "-xerror", "-f", "concat", "-i", "frames.txt", "-i", "track.wav"]
        # Keep seek points close together even within the longer practice windows.
        filters = "[0:v]fps=2,format=yuv420p,setsar=1[v];[1:a]aresample=44100[a]"
        if "id" in r:
            source = Path(r["video_url"].lstrip("/")).resolve()
            cmd.extend(["-i", str(source)])
            filters += (";[2:v]scale=1280:720,fps=6,format=yuv420p,setsar=1[b];"
                        "[2:a]aresample=44100,pan=mono|c0=c0,asetpts=N/SR/TB[c];"
                        "[b][c][v][a]concat=n=2:v=1:a=1[outv][outa]")
            streams = ["[outv]", "[outa]"]
        else:
            streams = ["[v]", "[a]"]
        # A variable frame rate at the splice can make Chrome end a fraction of a
        # second before the final slide. Keep the audio through the last frame.
        if align_end:
            target = json.loads(record.read_text())["duration"]
            filters += f";[outa]apad=whole_dur={target + .15}[aligned]"
            streams[1] = "[aligned]"
        subprocess.run(cmd+["-filter_complex", filters, "-map", streams[0], "-map", streams[1],
                       "-fps_mode", "vfr", "-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-tune", "stillimage",
                       "-crf", "21", "-g", "12", "-c:a", "aac", "-b:a", "80k", "-movflags", "+faststart",
                       "out.mp4"], cwd=folder, check=True)
        duration = player_seconds(folder/"out.mp4")
        if duration < r.get("duration", 0)+85:
            raise ValueError((key, duration))
        if align_end:
            from audit_student_media import inspect_video
            if duration != target or inspect_video((key,folder/"out.mp4",target)) != "ok":
                raise ValueError(key)
            (folder/"out.mp4").replace(out)
        else:
            (folder/"out.mp4").rename(out)
        data = dict(key=key, duration=duration, size=out.stat().st_size, source=fingerprint)
        record.write_text(json.dumps(data))
        return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--group", choices=["workbook", "new"])
    parser.add_argument("--align-end", action="store_true", help="Rebuild only clips with a measured early cutoff")
    args = parser.parse_args()
    for path in (VIDEOS, CACHE, OUTPUT):
        path.mkdir(parents=True, exist_ok=True)
    catalog = plan()
    (WORK / "plan.json").write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf8")
    lessons = catalog[:args.limit]
    if args.align_end:
        measured = json.loads((WORK/"chrome-seconds.json").read_text())
        checked = json.loads((WORK/"checked.json").read_text())
        lessons = [r for r in lessons if "id" in r and
                   0 < checked[r["key"]]["duration"] - measured[str(r["id"])] < .5]
    if args.group == "workbook":
        lessons = [r for r in lessons if r.get("extra")]
    if args.group == "new":
        lessons = [r for r in lessons if "id" not in r]
    print("Planned", len(lessons), flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0, len(lessons), 10):
            batch = lessons[i:i+10]
            synthesize(batch)
            for data in pool.map(lambda r: render(r,align_end=args.align_end), batch):
                if args.align_end:
                    path = VIDEOS/(data["key"]+".mp4")
                    checked[data["key"]].update(size=data["size"],mtime=path.stat().st_mtime_ns)
                    (WORK/"checked.json").write_text(json.dumps(checked,indent=2))
                print(data["key"], data["duration"], flush=True)
