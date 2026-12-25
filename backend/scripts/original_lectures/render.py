"""Edit original instructor recordings and the prepared teaching slides into a lesson MP4."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

from prepare import BACKEND, CAMERA, PRODUCTION, font, load_curriculum


def ffmpeg_binary():
    if path := os.getenv("FFMPEG") or shutil.which("ffmpeg"):
        return path
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
    except ImportError as error:
        raise RuntimeError("Cần FFmpeg trên PATH hoặc gói imageio-ffmpeg.") from error
    return get_ffmpeg_exe()


def av_duration(ffmpeg, source):
    probe = subprocess.run([ffmpeg, "-hide_banner", "-i", str(source)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", probe)
    if not match or not re.search(r"Stream .+ Video:", probe) or not re.search(r"Stream .+ Audio:", probe):
        raise ValueError(f"Tệp cần có cả hình và tiếng, đọc được bằng FFmpeg: {source}")
    h, m, s = map(float, match.groups())
    return h * 3600 + m * 60 + s


def waiting_slide(source, target, pause):
    x, y, w, h = CAMERA
    with Image.open(source) as slide:
        draw = ImageDraw.Draw(slide)
        draw.rectangle((x, y, x + w, y + h), fill="#173b45")
        if pause:
            draw.text((x + w / 2, y + 55), "LƯỢT CỦA BẠN", font=font(23, True), fill="#68dcc1", anchor="mm")
            draw.text((x + w / 2, y + 108), f"{pause} giây", font=font(32), fill="white", anchor="mm")
        slide.save(target, quality=94, subsampling=0)


def render_segment(ffmpeg, slide, footage, video_seconds, pause, target):
    x, y, w, h = CAMERA
    total = video_seconds + pause
    base = target.with_name(f"{target.stem}.jpg")
    waiting_slide(slide, base, pause)
    filters = (
        f"[1:v]fps=24,scale={w}:{h}:force_original_aspect_ratio=decrease,"
        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x173b45,setsar=1,setpts=PTS-STARTPTS[instructor];"
        f"[0:v][instructor]overlay={x}:{y}:eof_action=pass:repeatlast=0,format=yuv420p[scene]"
    )
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-xerror",
                    "-loop", "1", "-framerate", "24", "-i", str(base), "-i", str(footage),
                    "-filter_complex_threads", "2", "-filter_complex", filters,
                    "-map", "[scene]", "-map", "1:a:0", "-t", f"{total:.3f}",
                    "-af", "loudnorm=I=-18:TP=-1.5:LRA=9,aresample=48000,apad",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-threads", "3", "-g", "48",
                    "-c:a", "pcm_s16le", "-ac", "2", "-ar", "48000", "-video_track_timescale", "24000",
                    "-y", str(target)], check=True)


def render(lesson, cameras, output):
    folder = PRODUCTION / "bo-quay" / lesson["slug"] / str(lesson["id"])
    slides = json.loads((folder / "scenes.json").read_text(encoding="utf-8"))
    sources = [(folder / scene["slide"], cameras / scene["camera"], scene["pause"]) for scene in slides]
    missing = [str(file) for slide, footage, _ in sources for file in (slide, footage) if not file.is_file()]
    if missing:
        raise FileNotFoundError("Thiếu tệp video quay hoặc slide của bài {}:\n{}".format(lesson["id"], "\n".join(missing)))

    ffmpeg = ffmpeg_binary()
    seconds = [av_duration(ffmpeg, footage) for _, footage, _ in sources]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="study-lecture-", dir=output.parent) as scratch:
        work = Path(scratch)
        segments = []
        for index, ((slide, footage, pause), duration) in enumerate(zip(sources, seconds, strict=True), 1):
            segment = work / f"{index:02d}.mov"
            render_segment(ffmpeg, slide, footage, duration, pause, segment)
            segments.append(f"file '{segment.name}'")
        (work / "concat.txt").write_text("\n".join(segments), encoding="ascii")
        video = work / "lecture.mp4"
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-xerror", "-f", "concat", "-safe", "1",
                        "-i", "concat.txt", "-c:v", "copy", "-af", "aresample=async=1000:first_pts=0",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", video.name],
                       cwd=work, check=True)
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-xerror", "-i", str(video),
                        "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], check=True)
        seconds = av_duration(ffmpeg, video)
        video.replace(output)
    return seconds


def publish(lesson, video, seconds):
    sys.path.insert(0, str(BACKEND))
    from app.core.database import engine
    from app.services.original_lectures import lecture_directory

    with engine.connect() as database:
        row = database.exec_driver_sql(
            "SELECT l.title, l.status, ch.course_id FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id "
            "WHERE l.id=%s", (lesson["id"],),
        ).first()
    if not row or (row.title, row.status, row.course_id) != (lesson["title"], "published", lesson["course_id"]):
        raise ValueError("Bài học hiện tại không khớp kịch bản. Hãy đối chiếu lại mã và tiêu đề.")

    folder = lecture_directory(lesson["id"])
    folder.mkdir(parents=True, exist_ok=True)
    digest = sha256()
    with video.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    name = digest.hexdigest()[:16] + ".mp4"
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        staged = Path(scratch) / name
        shutil.copyfile(video, staged)
        staged.replace(folder / name)
        manifest = Path(scratch) / "lecture.json"
        manifest.write_text(json.dumps({"file": name, "duration": round(seconds)}), encoding="utf-8")
        manifest.replace(folder / "lecture.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lesson", type=int, required=True)
    parser.add_argument("--recordings", type=Path, required=True, help="Thư mục chứa 01.mp4 đến 11.mp4")
    parser.add_argument("--out", type=Path, required=True, help="Tệp MP4 xuất để duyệt")
    parser.add_argument("--publish", action="store_true", help="Gắn bản dựng đã được duyệt vào bài trên StudyOnline")
    args = parser.parse_args()
    lesson = next((item for item in load_curriculum() if item["id"] == args.lesson), None)
    if lesson is None:
        parser.error("Mã bài không nằm trong danh mục đã xuất bản")
    if args.out.suffix.lower() != ".mp4":
        parser.error("Đầu ra cần có đuôi .mp4")
    seconds = render(lesson, args.recordings.resolve(), args.out.resolve())
    if args.publish:
        publish(lesson, args.out.resolve(), seconds)
    print(f"{args.out} · {seconds:.2f} giây")


if __name__ == "__main__":
    main()
