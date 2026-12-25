"""Prepare bilingual recording scripts and illustrated video slides from the reviewed curriculum."""
import argparse
import csv
from functools import lru_cache
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps


BACKEND = Path(__file__).resolve().parents[2]
PLAN = BACKEND / "data" / "pdf-revision" / "plan.json"
PRODUCTION = BACKEND.parent / "docs" / "bai-giang-goc"
CLASSROOM = PRODUCTION / "anh-lop-hoc-482.jpg"
WIDTH, HEIGHT = 1280, 720
CAMERA = (904, 467, 312, 176)
INK, NAVY, PAPER = "#172733", "#142d3b", "#f9f5ec"
TEAL, MINT, GOLD = "#006653", "#68dcc1", "#f6c96d"


def load_curriculum():
    courses = json.loads(PLAN.read_text(encoding="utf-8"))["courses"]
    seen = set()
    for course in courses:
        ordered = [lesson for chapter in course["chapters"] for lesson in chapter["lessons"]]
        for order, lesson in enumerate(ordered):
            if lesson["id"] in seen or lesson["course_id"] != course["id"]:
                raise ValueError(f"Dữ liệu khóa học không khớp ở bài {lesson['id']}")
            seen.add(lesson["id"])
            yield {**lesson, "course": course["title"], "slug": course["slug"],
                   "next": ordered[order + 1]["title"] if order + 1 < len(ordered) else None}


def scene(title, kicker, board, takeaway, vi, en, instruction, pause=0):
    return {"title": title, "kicker": kicker, "board": board, "takeaway": takeaway,
            "vi": vi, "en": en, "instruction": instruction, "pause": pause}


def storyboard(lesson):
    title, objective = lesson["title"], lesson["objective"]
    rule, example, analysis = lesson["rule"], lesson["example"], lesson["analysis"]
    passage, question, answer = lesson["passage"], lesson["question"], lesson["answer"]
    gap, term, task, model = (lesson[key] for key in ("gap", "term", "task", "model"))
    next_step = f"Bài tiếp theo · {lesson['next']}" if lesson["next"] else "Đối chiếu mục tiêu với phiếu của chương"
    listen = ("Đọc câu hỏi trước. Khi tiếng Anh bắt đầu, hãy ghi một từ hoặc cụm từ làm bằng chứng. "
              "Sau lượt nghe, trả lời bằng một câu hoàn chỉnh.")
    scenes = [
        scene(title, "Mục tiêu bài học", [objective], "Watch · Try · Review",
              f"Bài hôm nay là «{title}». "
              f"Kết quả cần đạt là tự làm được việc sau. {objective} "
              "Trước khi xem phần giải thích, hãy thử nghĩ xem mình sẽ bắt đầu từ đâu. "
              "Giữ ý tưởng đó để so lại sau bài luyện.",
              "First, watch how I work through an example. Then apply the same idea on your own.",
              "Nhìn thẳng máy quay. Cho hiện mục tiêu sau khi gọi tên bài. Với bài 482, chèn ảnh hai bạn gặp nhau.", 7),
        scene("Cách làm", "Kiến thức", [rule], "Tìm dấu hiệu → Chọn mẫu → Kiểm tra ý nghĩa",
              f"{rule} Hãy tách thao tác này thành ba bước. Xác định điều mình cần tìm hoặc diễn đạt, áp dụng mẫu vừa học, "
              "rồi đọc lại để xem câu trả lời có còn đúng với ngữ cảnh hay không. Ngay sau đây chúng ta sẽ dùng một ví dụ cụ thể.",
              "Focus on the clue first. Then decide what that clue tells you to do.",
              "Đọc từng ý với nhịp chậm. Chỉ vào ô tương ứng khi giới thiệu từng bước."),
        scene("Thử trên ví dụ", "Ví dụ làm mẫu", [example], "Ghi một dấu hiệu trong câu",
              "Quan sát ví dụ trên bảng. Lần đầu, hãy nghe để hiểu tình huống. Lần thứ hai, đọc thầm và chọn một cụm từ "
              "có ảnh hưởng trực tiếp tới cách làm. Chúng ta sẽ đối chiếu lựa chọn sau khoảng dừng.",
              f"Listen to the example. {example} Which words would you use as evidence?",
              "Hiện câu nguyên vẹn. Đọc phần tiếng Anh theo nhịp tự nhiên. Tạm giữ phần phân tích.", 12),
        scene("Giáo viên phân tích", "Chữa ví dụ", [example, analysis], "Đọc lại theo cách vừa phân tích",
              f"{analysis} Đọc lại câu từ đầu đến cuối. Sau đó nói thành lời thao tác mình vừa làm, "
              "ví dụ chỉ ra cụm từ được dùng làm căn cứ và giải thích nó quyết định câu trả lời như thế nào.",
              "Read the example again. Explain the connection between the clue and your decision.",
              "Chuyển từ câu mẫu sang phần phân tích. Tô hoặc chỉ từng cụm khi giải thích.", 8),
        scene("Nghe và ghi bằng chứng", "Luyện có hướng dẫn", [question], "Lượt nghe đầu · Chỉ hiện câu hỏi",
              listen,
              f"{question} Listen carefully. {passage}",
              "Giữ nguyên câu hỏi trên màn hình. Đọc đúng số, tên và từ đính chính. Giữ bản chép lời cho cảnh kế.", 14),
        scene("Đối chiếu đoạn nghe", "Chữa bài nghe", [passage, answer], "Gạch chân cụm làm bằng chứng",
              "Mở bản chép lời để kiểm tra phần vừa ghi. Gạch chân từ hoặc cụm mà câu trả lời dựa vào. "
              "Nếu đáp án đầu tiên khác đáp án trên bảng, nghe và đọc lại ngay câu có dữ kiện quyết định.",
              f"{answer} Find the words in the transcript that support that answer.",
              "Đọc phần trả lời trước, rồi chỉ bằng chứng trong bản chép lời. Để người xem đọc lại một lượt.", 10),
        scene("Khôi phục từ bị thiếu", "Luyện ngữ cảnh", [gap], "Viết cụm còn thiếu rồi đọc cả câu",
              "Che phần chữa ở phiếu. Đọc từ ngay trước và ngay sau chỗ trống. Chọn một từ hoặc cụm khớp "
              "cả ngữ pháp lẫn nghĩa của toàn câu. Bạn có mười lăm giây để viết và đọc lại.",
              "Complete the gap. Read the whole sentence aloud before checking your answer.",
              "Giữ ô trống trên bảng. Chờ đủ thời gian để học viên đọc và tự điền.", 15),
        scene("Kiểm tra cụm từ", "Chữa bài điền từ", [term, passage], "Kiểm tra vị trí và ý nghĩa trong câu",
              f"Cụm cần điền là {term}. Hãy nghe cả câu, sau đó chỉ vào vị trí vừa điền. "
              "Nếu câu đọc lên nghe lạ, đối chiếu dạng từ và trật tự từ trước khi luyện thêm.",
              f"Listen to the completed version. {passage}",
              "Đưa cụm từ vào đúng chỗ trống. Đọc lại đoạn theo nhịp bình thường.", 7),
        scene("Áp dụng vào tình huống mới", "Bài tập thực hành", [task], "Tạm dừng nếu cần thêm thời gian",
              f"Bây giờ hãy tự làm yêu cầu này. {task} Trước khi hoàn thành, đối chiếu các chi tiết đề cho, "
              "sau đó chọn đúng cấu trúc vừa học. Dành ít nhất hai mươi lăm giây làm bài trước khi xem mẫu.",
              "Make your own response. Use the details on the screen and check that you have answered the whole task.",
              "Cắt sang slide đề bài. Giữ nguyên đề bài trong thời gian làm bài.", 25),
        scene("So với mẫu và sửa một chỗ", "Chữa bài thực hành", [model], "Đối chiếu dữ kiện · Cấu trúc · Mục đích",
              f"Đối chiếu câu trả lời với yêu cầu. {task} Trước hết kiểm tra dữ kiện. Sau đó chỉ ra phần trong câu mẫu "
              "áp dụng kiến thức của bài. Chỉnh một điểm, rồi đọc thành tiếng câu đã sửa.",
              f"Here is one way to do it. {model} Which part of your answer would you keep?",
              "Làm mẫu trọn câu bằng tiếng Anh. Chỉ lại vào đề bài để giải thích vì sao mẫu đáp ứng yêu cầu.", 12),
        scene("Tự kiểm tra trước khi kết thúc", "Ôn lại", [objective], next_step,
              f"Quay lại mục tiêu ban đầu. {objective} Hãy tự giải thích cách làm trong một câu và thử lại bài vận dụng "
              "mà không nhìn mẫu. Dùng tài liệu của bài để kiểm tra phần bạn còn phân vân.",
              "Say what you learned and give one example of your own. Then check your work in the worksheet.",
              "Quay lại góc nhìn thẳng máy quay. Chỉ người học đến phiếu PDF và bài kế tiếp.", 10),
    ]
    if lesson["id"] == 482:
        enrich_greeting(scenes)
    elif lesson["id"] == 578:
        enrich_reference_code(scenes)
    elif lesson["id"] == 814:
        enrich_prevention(scenes)
    return scenes


def enrich_greeting(scenes):
    scenes[0].update(
        vi="Hãy tưởng tượng bạn vừa bước vào lớp tiếng Anh buổi tối. Bạn ngồi cạnh một người mới. "
           "Bạn cần nói tên, quê của mình, rồi giới thiệu người đang ngồi bên cạnh. Nghe cô làm mẫu, "
           "rồi thay tên và thành phố bằng thông tin của bạn.",
        en="Hello. I’m Kim. I’m from Busan. This is Tom. He’s from Seoul. Nice to meet you! "
           "Now it’s your turn. Say your name, then tell me where you’re from.")
    scenes[1].update(
        board=["I + am → I’m", "You + are → You’re", "He / she + is → He’s / she’s"],
        takeaway="Chủ ngữ + be + from + địa danh",
        vi="Khi nói về bản thân, chọn I am. Hai từ này thường được nói gọn thành I’m. Khi nói với người đối diện, "
           "dùng you are. Khi giới thiệu một người khác, dùng he is hoặc she is. Ở mẫu nói quê quán, "
           "giữ từ from ngay trước tên thành phố. Hãy nghe dạng đầy đủ rồi nhắc lại dạng rút gọn.",
        en="I am Kim. I’m Kim. He is Tom. He’s Tom. You are my classmate. You’re my classmate. "
           "Listen to the city names. I’m from Busan. He’s from Seoul. Now say the sentences with your own information.",
        pause=14)
    scenes[3].update(
        board=["You are from Hue. → Are you from Hue?", "Where are you from?", "I’m from Busan."],
        vi="Trong câu kể, you đứng trước are. Khi đặt câu hỏi có hoặc không, đưa are lên trước you. "
           "Nếu đã đoán là Huế, hỏi Are you from Hue. Nếu cần nghe tên thành phố, bắt đầu bằng where. "
           "Giữ nguyên trật tự are rồi đến you. Với Tom, thay you bằng he và dùng is.",
        en="Are you from Hue? Yes, I am. Where are you from? I’m from Busan. Where is Tom from? He’s from Seoul. "
           "Now look at me and ask, Where are you from? Then ask a question about Tom.",
        takeaway="Where + be + chủ ngữ + from?", pause=15)
    scenes[7].update(
        board=["I from Hue. → I’m from Hue.", "Tom are from Seoul. → Tom is from Seoul.",
               "Where you are from? → Where are you from?"],
        vi="Trong đoạn nghe, từ bị thiếu trước Perth là from. Giờ mình sửa thêm ba lỗi hay gặp. "
           "Câu đầu thiếu am. Câu thứ hai dùng are với Tom, trong khi Tom là một người và cần is. "
           "Câu cuối đã có are, chỉ cần đổi vị trí của are và you. Đọc ba câu đã sửa bằng giọng của bạn.",
        en="I’m from Hue. Tom is from Seoul. Where are you from? Look away from the screen and say the question again.",
        takeaway="So lại dạng be và trật tự câu hỏi", pause=15)
    scenes[9].update(
        vi="Mình giới thiệu Ben bằng This is. Câu tiếp theo dùng he vì mình đang nói về Ben. "
           "Khi quay sang hỏi người nghe, mình chuyển sang you và đặt are trước you. "
           "Hãy kiểm tra cả ba lượt nói, rồi tự đổi Ben và London thành người và nơi bạn biết.",
        en="This is Ben. He’s from London. Where are you from? Now introduce someone you know. "
           "Tell me where that person is from, and then ask me the same question.", pause=25)


def enrich_reference_code(scenes):
    scenes[0].update(
        board=["REFERENCE  [ Letter ] [ Digit ] [ Digit ]"],
        takeaway="Phân biệt mã xác nhận và số phòng",
        vi="Trên màn hình là ô mã của một phiếu đặt chỗ. Ô đầu dành cho một chữ cái, hai ô sau là chữ số. "
           "Khi nhân viên cho cả mã xác nhận và số phòng, bạn cần ghi đúng dữ kiện của từng ô. "
           "Cuối bài, bạn sẽ tự đọc một mã và dùng cách đọc từng chữ số để người nghe kiểm tra.",
        en="The first box takes a letter. The next two boxes take digits. Listen for the reference code. "
           "If you also hear a room number, keep it in a separate field.")
    scenes[3].update(
        board=["C for Charlie + four zero → C40", "Room number → 14"],
        takeaway="Mã ở sau reference · Số phòng ở sau room number",
        vi="Charlie xác nhận chữ cái C. Forty cho biết số bốn mươi, và four zero giúp ta kiểm tra thứ tự chữ số. "
           "Ghi C40 vào ô mã. Số fourteen xuất hiện sau room number nên đi vào ô số phòng. "
           "Bây giờ nghe mình đọc hai số một lần nữa. Chú ý trọng âm trong fourTEEN và FORty.",
        en="C for Charlie, followed by forty. Four zero. The room number is fourteen. "
           "In forty, I stress the first syllable. In fourteen, I can make the final syllable stronger for this contrast.")
    scenes[5].update(
        vi="Trong bản chép lời, B for Bravo xác nhận chữ cái B. Sau followed by là sixteen. "
           "Mình nghe được one six, tức chữ số một rồi chữ số sáu. Cụm not six zero phủ định cách đọc sáu mươi. "
           "So lại ô bạn đã ghi. Nếu viết B60, hãy gạch phần 60 và thay bằng 16.",
        en="Write B sixteen. B for Bravo, followed by one six. The speaker says not six zero, so sixty is ruled out.")
    scenes[9].update(
        vi="Đọc D for Delta để người nghe nhận rõ chữ D. Dùng followed by để báo hiệu phần số. "
           "Đọc fourteen một lần, rồi đọc one four để người nghe đối chiếu. "
           "Luyện thêm với mã F18. Đọc câu của bạn rồi nghe lại bản ghi để kiểm tra thứ tự hai chữ số.",
        en="D for Delta, followed by fourteen. That’s one four. For the next code, use F for Foxtrot. "
           "Then say eighteen and check it by reading one eight.", pause=20)


def enrich_prevention(scenes):
    scenes[0].update(
        vi="Một nhóm vừa khắc phục tình trạng hỗ trợ chậm vì phát hiện hàng đợi quá muộn. Nhóm định thêm cảnh báo. "
           "Sau hai tuần, họ cần biết cảnh báo có giúp phát hiện nhanh hơn hay không. "
           "Trong bài này, bạn sẽ học cách mô tả kế hoạch bằng tiếng Anh để người đọc biết ai làm gì và kiểm tra ra sao.",
        en="Our team plans to add alerts. The plan also needs a way to measure their effect. "
           "By the end, you’ll write down who will check the results, when, and what they will measure.")
    scenes[1].update(
        board=["Hành động và chủ việc", "Hạn triển khai", "Mốc đánh giá và chỉ số"],
        vi="Tách kế hoạch thành ba dòng. Dòng đầu nêu thay đổi và người phụ trách. Dòng hai đặt hạn triển khai. "
           "Dòng ba ghi ai đánh giá, lúc nào và bằng chỉ số gì. Nếu dùng detection time, thống nhất mốc bắt đầu "
           "và kết thúc phép đo. Khi so trước và sau, giữ cùng định nghĩa để hai kết quả có ý nghĩa.",
        en="Name the action and the owner, set the deadline, and choose a measure of success. "
           "Use the same definition of detection time before and after the change.")
    scenes[3].update(
        board=["Monday · Support adds queue alerts", "Later · The lead compares detection times"],
        takeaway="Triển khai trước · Đo hiệu quả sau",
        vi="Support will add cho biết đội hỗ trợ triển khai. On Monday cho biết khi nào. "
           "Câu thứ hai chuyển sang nhiệm vụ đánh giá và giao cho the lead. Compare detection times là phép đánh giá. "
           "Nếu cần chốt cả mốc sau thử, thêm after two weeks vào câu thứ hai.",
        en="Support will add queue alerts on Monday. After two weeks, the lead will compare detection times "
           "before and after the change. Say which words identify the owner and which words describe the measure.")
    scenes[5].update(
        vi="By Friday là hạn cài cảnh báo. After two weeks là mốc đánh giá. Phần bắt đầu bằng by reviewing chỉ ra cách đo. "
           "Vì câu hỏi yêu cầu dấu hiệu cho biết cảnh báo có hiệu quả, ta chọn detection times, tức thời gian phát hiện sự cố.",
        en="Detection times will indicate whether alerts help. Friday tells us when Operations must introduce the alerts. "
           "After two weeks tells us when the support lead will assess the results.")
    scenes[9].update(
        vi="Mẫu giao cho trưởng nhóm hỗ trợ, đặt mốc sau một tháng và chọn tốc độ phản hồi làm nội dung đánh giá. "
           "Nếu viết dùng trong công việc, hãy nói rõ cách so sánh. Ví dụ thời gian phản hồi trung vị tháng sau có thể "
           "đối chiếu với tháng trước, với cùng mốc bắt đầu và kết thúc đo.",
        en="The support lead will assess response times after one month and report the change. "
           "For a more specific measure, compare the median response time for the month before and the month after the change.",
        pause=20)


@lru_cache(maxsize=None)
def font(size, bold=False):
    return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)


def wrap(text, face, width):
    lines = []
    for paragraph in text.splitlines():
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if line and face.getlength(candidate) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


def text_block(draw, area, text, size, color, *, bold=False):
    x, y, width, height = area
    for px in range(size, 16, -1):
        face = font(px, bold)
        lines = wrap(text, face, width)
        step = int(px * 1.34)
        if step * len(lines) <= height and all(face.getlength(line) <= width for line in lines):
            for line in lines:
                draw.text((x, y), line, fill=color, font=face, anchor="lt")
                y += step
            return
    raise ValueError(f"Chữ không vừa khung {area}: {text}")


def render_slide(lesson, part, position, total, file):
    dark = position in (1, 5, 7, 9, total)
    surface, words = (NAVY, PAPER) if dark else (PAPER, INK)
    accent, muted = (MINT, "#bcd0cd") if dark else (TEAL, "#4b6265")
    if part["pause"] >= 20:
        accent = GOLD if dark else "#835636"
    image = Image.new("RGB", (WIDTH, HEIGHT), surface)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, 8), fill=accent)
    draw.text((60, 42), "STUDYONLINE", fill=accent, font=font(22, True), anchor="lt")
    text_block(draw, (290, 45, 926, 42), lesson["course"], 23, muted)
    draw.line((60, 89, 1216, 89), fill="#8eaaa9", width=1)
    text_block(draw, (60, 119, 1130, 34), part["kicker"].upper(), 24, accent, bold=True)
    diagram_or_photo = position == 1 or position == 2
    title_width = 710 if diagram_or_photo else 1140
    text_block(draw, (60, 167, title_width, 138), part["title"], 61 if position == 1 else 55, words, bold=True)

    items = part["board"]
    top = 316 if position == 1 else 258
    row_height = 108 if len(items) == 3 else 126 if len(items) == 2 else 222
    left = 60
    box_width = 796 if diagram_or_photo else 1148
    for i, line in enumerate(items):
        y = top + row_height * i
        w = min(box_width, 796) if y + row_height > CAMERA[1] else box_width
        draw.rounded_rectangle((left, y, left + w, y + row_height - 12), 14,
                               fill="#234454" if dark else "#ffffff")
        draw.rounded_rectangle((left, y + 12, left + 6, y + row_height - 24), 3, fill=accent)
        text_block(draw, (left + 25, y + 23, w - 50, row_height - 43), line,
                   39 if len(items) == 1 else 35, words, bold=i == 0)

    if diagram_or_photo:
        if position == 1 and lesson["id"] == 482 and CLASSROOM.is_file():
            with Image.open(CLASSROOM) as source:
                illustration = ImageOps.fit(source.convert("RGB"), (336, 206), centering=(.52, .48))
                image.paste(illustration, (880, 230))
        else:
            steps = ("Quan sát", "Làm mẫu", "Thực hành") if position == 1 else ("Dấu hiệu", "Cách làm", "Kiểm tra")
            for row, label in enumerate(steps):
                y = 225 + row * 70
                draw.rounded_rectangle((895, y, 1216, y + 46), 10, fill="#234454" if dark else "#e0efe6")
                draw.ellipse((913, y + 13, 933, y + 33), fill=accent)
                draw.text((950, y + 10), label, font=font(24, True), fill=words, anchor="lt")
                if row < 2:
                    draw.line((923, y + 47, 923, y + 67), fill=accent, width=2)

    # The export replaces this reserved panel with the instructor camera for the scene.
    x, y, w, h = CAMERA
    draw.rounded_rectangle((x-2, y-2, x+w+2, y+h+2), radius=7, fill="#294757" if dark else "#e2e7dc")
    draw.text((x + w / 2, y + h / 2), "Góc máy giáo viên", font=font(21), fill=muted, anchor="mm")
    text_block(draw, (60, 609, 790, 42), part["takeaway"], 26, accent, bold=True)
    draw.line((60, 665, 1216, 665), fill="#8eaaa9", width=1)
    draw.text((60, 678), f"Chương {lesson['chapter_no']}   ·   Bài {lesson['seq']}",
              font=font(19), fill=muted, anchor="lt")
    draw.text((1216, 678), f"{position:02d} / {total:02d}", font=font(19, True), fill=accent, anchor="rt")
    image.save(file, quality=93, optimize=True, subsampling=0)


def prepare_lesson(lesson, folder):
    folder.mkdir(parents=True, exist_ok=True)
    parts = storyboard(lesson)
    lines = [f"# {lesson['title']}", "", f"{lesson['course']} · Chương {lesson['chapter_no']} · Bài {lesson['seq']} · Mã {lesson['id']}", "",
             "Quay một tệp MP4 cho mỗi cảnh. Giảng viên có thể diễn đạt tự nhiên. Giữ nguyên ví dụ và dữ kiện của đoạn nghe. "
             "Đọc phần Việt–Anh theo kịch bản. Thời gian chờ bên dưới được cộng khi dựng.", ""]
    for i, part in enumerate(parts, 1):
        slide = f"{i:02d}.jpg"
        render_slide(lesson, part, i, len(parts), folder / slide)
        part["slide"], part["camera"] = slide, f"{i:02d}.mp4"
        lines += [f"## {i:02d} · {part['title']}", "", f"[Slide {i:02d}]({slide}) · Tệp quay `{part['camera']}`", "",
                  f"**Hình ảnh và chỉ dẫn quay**  \n{part['instruction']}", "",
                  f"**Giáo viên · Tiếng Việt**  \n{part['vi']}", "",
                  f"**Teacher · English**  \n{part['en']}", ""]
        if part["pause"]:
            lines += [f"Giữ câu hỏi hoặc bài tập trên màn hình thêm {part['pause']} giây.", ""]
    (folder / "kich-ban.md").write_text("\n".join(lines), encoding="utf-8")
    (folder / "scenes.json").write_text(json.dumps(parts, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lesson", nargs="+", type=int)
    parser.add_argument("--out", type=Path, default=PRODUCTION / "bo-quay")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    lessons = [lesson for lesson in load_curriculum() if not args.lesson or lesson["id"] in args.lesson]
    if args.lesson and set(args.lesson) != {lesson["id"] for lesson in lessons}:
        parser.error("Có mã bài không thuộc danh mục đã xuất bản")
    rows = []
    for lesson in lessons:
        relative = Path(lesson["slug"]) / str(lesson["id"])
        prepare_lesson(lesson, args.out / relative)
        rows.append([lesson["id"], lesson["course"], lesson["chapter_no"], lesson["seq"], lesson["title"],
                     (relative / "kich-ban.md").as_posix(), f"/lesson?id={lesson['id']}&page=1"])
    if not args.lesson:
        with (args.out / "danh-muc.csv").open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Mã bài", "Khóa", "Chương", "Thứ tự", "Bài học", "Kịch bản", "Mở PDF trong bài học"])
            writer.writerows(rows)
    print(f"{len(rows)} bộ quay · {len(rows) * 11} slide · {args.out}")


if __name__ == "__main__":
    main()
