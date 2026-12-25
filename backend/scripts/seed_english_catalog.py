"""Install the English-learning catalog after applying the database migrations."""

import argparse
import sys

from pathlib import Path



from sqlalchemy import text



sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings

from app.core.database import engine, q_one

from scripts.seed_course_tracks import install_tracks, load_tracks
from scripts.seed_kids_english import install_kids_course



CATEGORIES = (

    ("giao-tiep", "Tiếng Anh giao tiếp", "Luyện phản xạ và hội thoại từ tình huống đơn giản đến trao đổi có lập luận."),

    ("hoc-sinh", "Tiếng Anh cho học sinh", "Ôn từ vựng, ngữ pháp và bốn kỹ năng theo từng khối lớp."),

    ("nguoi-di-lam", "Tiếng Anh cho người đi làm", "Sử dụng tiếng Anh trong công sở, cuộc họp, email và tuyển dụng."),

    ("luyen-thi", "Luyện thi tiếng Anh", "Luyện từng kỹ năng và cách tự kiểm tra khi chuẩn bị cho các kỳ thi tiếng Anh."),

    ("tre-em", "Tiếng Anh cho trẻ em", "Hoạt động ngắn, gần gũi để làm quen từ mới, âm và câu tiếng Anh đơn giản."),

    ("chuyen-nganh", "Tiếng Anh chuyên ngành", "Thực hành tiếng Anh trong các tình huống cụ thể của từng ngành nghề."),

)



# Each numbered section is a course. Each following line defines a chapter and its first lesson.

CURRICULUM = """

# giao-tiep | giao-tiep-co-ban | Giao tiếp tiếng Anh cơ bản | beginner | Người mới học, người muốn lấy lại căn bản | Chào hỏi, giới thiệu bản thân và đặt câu hỏi với mẫu câu ngắn.

Làm quen | Chào hỏi và giới thiệu bản thân | Dùng Hello, I'm… và Nice to meet you. Mẫu: Hi, I'm Linh. I'm from Hue. Thực hành giới thiệu tên và quê quán rồi hỏi lại bằng Where are you from?

Hỏi và đáp | Hỏi giờ và xác nhận thông tin | Dùng What time is it? khi hỏi giờ và It starts at… khi nói giờ bắt đầu. Mẫu: It starts at nine. Thực hành hỏi và xác nhận giờ mở cửa.

# giao-tiep | giao-tiep-hang-ngay | Giao tiếp tiếng Anh hằng ngày | intermediate | Người đã biết mẫu câu cơ bản và muốn giao tiếp hằng ngày | Tập gọi món, đổi lịch và xử lý câu hỏi trong tình huống quen thuộc.

Dịch vụ hằng ngày | Gọi món và xác nhận đơn | Dùng I'd like… và For here or to go? Mẫu: I'd like a tea to go, please. Thực hành gọi hai món và xác nhận tổng tiền.

Lịch hẹn | Dời cuộc hẹn một cách lịch sự | Dùng Could we move it to…? và Does that work for you? Thực hành nêu lý do, thời điểm mới và xin xác nhận.

# giao-tiep | giao-tiep-nang-cao | Giao tiếp tiếng Anh nâng cao | advanced | Người giao tiếp tự tin, muốn thảo luận và giải thích ý phức tạp | Luyện làm rõ hàm ý, phản hồi quan điểm trái chiều và chốt bước tiếp theo.

Trao đổi quan điểm | Bất đồng có dẫn chứng | Dùng I see your point; however,… và đưa một căn cứ cụ thể. Thực hành công nhận lập luận trước khi nêu giới hạn của nó.

Làm rõ và chốt ý | Xử lý hiểu nhầm khi thảo luận | Dùng To clarify, what I meant was… rồi kiểm tra cách hiểu bằng Have I got that right? Tóm tắt hai việc cả nhóm đã thống nhất.

# nguoi-di-lam | tieng-anh-cong-so | Tiếng Anh công sở | intermediate | Nhân viên văn phòng và người mới vào môi trường dùng tiếng Anh | Giới thiệu vai trò, đặt lịch và cập nhật tiến độ công việc.

Môi trường làm việc | Giới thiệu nhiệm vụ | Dùng I'm responsible for… và I work with… để giới thiệu nhiệm vụ và phối hợp với đồng nghiệp.

Lịch công việc | Xác nhận thời hạn | Phân biệt by Friday với on Friday. Gửi một tin nhắn xác nhận thời hạn và người phụ trách.

# tre-em | giao-tiep-co-ban-tre-em | Giao tiếp tiếng Anh cơ bản cho trẻ em | beginner | Trẻ khoảng 7–10 tuổi đã biết vài từ quen thuộc | Tập nói điều mình thích, xin phép và chơi hội thoại ngắn cùng người lớn.

Sở thích | Nói điều em thích | Dùng I like apples và hỏi Do you like bananas? Thực hành bằng ba thẻ hoa quả.

Ở lớp | Xin phép và cảm ơn | Dùng Can I borrow a pencil, please? và Thank you. Luân phiên hỏi và đáp trong hai tình huống ở lớp.
"""





def run(db, sql, **params):

    return db.execute(text(sql), params)





def load_courses():

    course = None

    for line in filter(str.strip, CURRICULUM.splitlines()):

        if line.startswith("# "):

            if course:

                yield course

            group, slug, title, level, audience, description = line[2:].split(" | ")

            course = dict(group=group, slug=slug, title=title, level=level, audience=audience,

                          description=description, chapters=[])

        else:

            course["chapters"].append(line.split(" | "))

    if course:

        yield course





def main(*, kids_only=False):

    base = settings.public_base_url.rstrip("/")

    uploads = Path(settings.upload_dir)

    with engine.begin() as db:

        existing = q_one(db, "SELECT id, teacher_id, thumbnail FROM courses WHERE slug='tieng-anh-thuc-hanh'")

        owner = existing or q_one(db, "SELECT id AS teacher_id FROM users WHERE role='teacher' AND is_active=1 ORDER BY id LIMIT 1")

        if not owner:

            raise RuntimeError("An active teacher account is required.")

        categories = {}

        for slug, name, description in CATEGORIES:
            if kids_only and slug != "tre-em":
                continue
            row = q_one(db, "SELECT id FROM course_categories WHERE slug=:slug OR name=:name ORDER BY slug=:slug DESC LIMIT 1",

                        slug=slug, name=name)

            categories[slug] = row["id"] if row else run(db, """INSERT INTO course_categories (slug,name,description)

                VALUES (:slug,:name,:description)""", slug=slug, name=name, description=description).lastrowid

        kids_cover = "english-tre-em.png"
        kids_thumbnail = (
            f"{base}/uploads/images/{kids_cover}" if (uploads / "images" / kids_cover).is_file()
            else (existing or {}).get("thumbnail") or f"{base}/uploads/images/tieng-anh-thuc-hanh.png"
        )
        kids_id, kids_created = install_kids_course(
            db, category_id=categories["tre-em"], teacher_id=owner["teacher_id"], thumbnail=kids_thumbnail,
        )
        if kids_only:
            print(f"Prepared children's English course #{kids_id}.")
            return

        if existing:

            run(db, """UPDATE courses SET category_id=COALESCE(category_id,:category),

                    audience=COALESCE(NULLIF(audience,''),:audience) WHERE id=:id""",

                category=categories["giao-tiep"], audience="Người học từ nền tảng đến nâng cao", id=existing["id"])

        added = int(kids_created)

        for course in load_courses():

            if q_one(db, "SELECT id FROM courses WHERE slug=:slug", slug=course["slug"]):

                continue

            cover = f"english-{course['group']}.png"

            thumbnail = f"{base}/uploads/images/{cover}" if (uploads / "images" / cover).is_file() else (

                (existing or {}).get("thumbnail") or f"{base}/uploads/images/tieng-anh-thuc-hanh.png")

            course_id = run(db, """INSERT INTO courses

                (teacher_id,category_id,title,slug,audience,description,thumbnail,price,level,status)

                VALUES (:teacher,:category,:title,:slug,:audience,:description,:thumbnail,0,:level,'published')""",

                teacher=owner["teacher_id"], category=categories[course["group"]], thumbnail=thumbnail,

                **{key: course[key] for key in ("title","slug","audience","description","level")}).lastrowid

            for order, (chapter, lesson, content) in enumerate(course["chapters"], 1):

                chapter_id = run(db, """INSERT INTO chapters (course_id,chapter_name,order_index)

                    VALUES (:course,:name,:idx)""", course=course_id, name=chapter, idx=order).lastrowid

                run(db, """INSERT INTO lessons (chapter_id,title,description,order_index,is_free,status)

                    VALUES (:chapter,:title,:content,1,:preview,'published')""",

                    chapter=chapter_id, title=lesson, content=content, preview=int(order == 1))

            added += 1

        added += install_tracks(db, categories, owner["teacher_id"])

        added += install_tracks(db, categories, owner["teacher_id"], tracks=load_tracks(("tieng-anh-chuyen-nganh",)))

    print(f"Prepared {len(categories)} categories; inserted {added} starter courses.")





if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kids-only", action="store_true", help="Install only the children’s beginner course.")
    main(kids_only=parser.parse_args().kids_only)



