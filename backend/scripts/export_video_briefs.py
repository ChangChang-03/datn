"""Export instructor filming briefs using the reviewed lesson PDF content."""
from collections import defaultdict
from pathlib import Path
import csv
import json
import re
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.core.database import engine


def presentation(title):
    topic = title.casefold()
    if re.search(r"nghe|phát âm|đánh vần|trọng âm", topic):
        return "Nghe và chữa theo tín hiệu trong lời nói"
    if re.search(r"^đọc|^nhận diện|^phát hiện|^tìm|^ghép tiêu|^kiểm tra", topic):
        return "Cùng đọc, đánh dấu bằng chứng và giải thích lựa chọn"
    if re.search(r"viết|email|biên tập|bản thảo|^soạn|^chỉnh kết", topic):
        return "Giáo viên viết mẫu, giải thích và chữa bài"
    return "Giáo viên làm mẫu, luyện có hướng dẫn rồi đổi tình huống"


def export():
    source = BACKEND / "data/pdf-revision/plan.json"
    courses = json.loads(source.read_text(encoding="utf8"))["courses"]
    with engine.connect() as db:
        rows = db.exec_driver_sql("""SELECT l.id,l.title,l.document_url,h.order_index chapter_no,
                     c.id course_id,c.level,l.order_index seq
                     FROM lessons l JOIN chapters h ON h.id=l.chapter_id JOIN courses c ON c.id=h.course_id
                     WHERE c.status='published' AND l.status='published'""")
        current = {row.id: row for row in rows}
        questions = defaultdict(dict)
        for row in db.exec_driver_sql("""SELECT q.knowledge_lesson_id,q.content,q.explanation
                     FROM questions q JOIN lessons l ON l.id=q.knowledge_lesson_id
                     JOIN chapters h ON h.id=l.chapter_id JOIN courses c ON c.id=h.course_id
                     WHERE c.status='published' AND l.status='published' ORDER BY q.id"""):
            questions[row.knowledge_lesson_id][row.content] = row.explanation
    briefs = []
    for course in courses:
        for chapter in course["chapters"]:
            for lesson in chapter["lessons"]:
                row = current.pop(lesson["id"])
                expected = (course["id"], chapter["no"], lesson["seq"], lesson["title"])
                if (row.course_id, row.chapter_no, row.seq, row.title) != expected:
                    raise ValueError(f"Đề cương đã đổi ở bài {row.id}")
                level = row.level
                if course["slug"] == "tieng-anh-thuc-hanh":
                    level = ["beginner", "intermediate", "advanced"][min((row.chapter_no-1)//2, 2)]
                assessment = "\n\n".join(
                    prompt + (f"\nGiải thích: {answer}" if answer else "")
                    for prompt, answer in questions[row.id].items()
                )
                briefs.append({
                    "Mã khóa": course["id"], "Khóa học": course["title"],
                    "Chương": chapter["no"], "Tên chương": chapter["name"],
                    "Bài": row.seq, "Mã bài": row.id, "Tên bài": row.title,
                    "Tệp quay": f"{row.id}-{lesson['key']}.mp4",
                    "Thời lượng dự kiến (phút)": {"beginner":"8–10","intermediate":"9–12","advanced":"10–14"}[level],
                    "Cách thể hiện": presentation(row.title),
                    "Mục tiêu": lesson["objective"], "Điểm cần giải thích": lesson["rule"],
                    "Ví dụ trên bảng": lesson["example"], "Cách phân tích": lesson["analysis"],
                    "Lời thoại theo PDF": lesson["passage"], "Câu hỏi từ lời thoại": lesson["question"],
                    "Chữa phần nghe": lesson["answer"], "Bài vận dụng": lesson["task"],
                    "Mẫu chữa": lesson["model"], "Câu ôn tập cần đối chiếu": assessment,
                    "PDF đang dùng": row.document_url,
                })
    if current or not briefs:
        raise ValueError("Danh mục PDF và MySQL chưa đồng bộ")
    output = BACKEND.parent / "docs/ghi-hinh-bai-giang/danh-muc-254-bai.csv"
    with output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(briefs[0]))
        writer.writeheader()
        writer.writerows(briefs)
    with output.open(encoding="utf-8-sig", newline="") as file:
        readback = list(csv.DictReader(file))
    if len(readback) != len(briefs) or len({r["Mã bài"] for r in readback}) != len(briefs):
        raise ValueError(output)
    print(f"{len(readback)} bài · {output}")


if __name__ == "__main__":
    export()
