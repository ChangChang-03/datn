"""Curriculum and activity prompts for the beginner children's English course."""

SLUG = "kham-pha-tieng-anh-cung-be"
TITLE = "Khám phá tiếng Anh cùng bé"
AUDIENCE = "Trẻ khoảng 5–9 tuổi mới bắt đầu, có thể học cùng người lớn."
DESCRIPTION = (
    "Bé làm quen với 26 chữ cái và âm tiếng Anh, học từ vựng theo chủ đề gần gũi, "
    "nghe và nói theo mẫu, rồi luyện hội thoại ngắn và ôn tập qua trò chơi tương tác."
)


def question(prompt, answer, *distractors, audio=None):
    return {"prompt": prompt, "choices": [answer, *distractors], "answer": answer, "audio": audio}


def listen(word, answer, *distractors):
    return question("Nghe và chọn thẻ phù hợp.", answer, *distractors, audio=word)


# Chapter name, previous chapter name (if any), then its lessons.
# A lesson has a title, text, phrases with Vietnamese meanings, and game rounds.
CHAPTERS = (
    ("Bảng chữ cái A–Z", None, (
        ("Làm quen chữ A đến M",
         "Tìm cặp chữ hoa và chữ thường. Bấm nghe tên từng chữ rồi đọc theo. "
         "Tên chữ và âm trong từ có thể khác nhau. Ví dụ chữ B có tên là ‘bee’ và thường có âm /b/ như trong ball.\n\n"
         "Thực hành: viết a, b, c lên ba thẻ. Nghe tên một chữ rồi giơ thẻ tương ứng.",
         [(letter, f"Chữ {letter} {letter.lower()}") for letter in "ABCDEFGHIJKLM"],
         [listen("A", "a", "e", "i"), listen("B", "b", "d", "g"), listen("M", "m", "n", "l")]),
        ("Làm quen chữ N đến Z",
         "Bấm nghe tên từng chữ từ N đến Z. Chỉ chữ hoa rồi tìm chữ thường. "
         "X ở cuối box thường có hai âm /ks/, còn S ở đầu sun có âm /s/.\n\n"
         "Thực hành: xếp n, o, p, q theo thứ tự rồi cùng đọc cả bảng chữ cái.",
         [(letter, f"Chữ {letter} {letter.lower()}") for letter in "NOPQRSTUVWXYZ"],
         [listen("N", "n", "m", "p"), listen("S", "s", "x", "z"), listen("W", "w", "v", "u")]),
    )),
    ("Nghe và luyện âm đầu", "Âm đầu", (
        ("Nghe và phân biệt /k/ và /d/",
         "Nghe âm đầu trong cat và dog. Nói chậm từng từ rồi ghép cat với cup, dog với door.",
         [("cat", "con mèo"), ("cup", "cái cốc"), ("dog", "con chó"), ("door", "cánh cửa")],
         [listen("cat", "cat", "dog", "cup"), listen("door", "door", "cup", "cat"),
          question("Từ nào bắt đầu bằng âm giống cat?", "cup", "dog", "door")]),
        ("Nghe và phân biệt /p/ và /b/ ở đầu từ",
         "Khép hai môi rồi mở để nói pin và bin. Đặt tay trước miệng để cảm nhận hơi bật ở đầu từ pin.",
         [("pin", "cái ghim"), ("bin", "thùng đựng"), ("pen", "bút mực"), ("ball", "quả bóng")],
         [listen("bin", "bin", "pin"), listen("pen", "pen", "ball", "pin"),
          question("Từ nào bắt đầu bằng âm giống bin?", "ball", "pin", "pen")]),
    )),
    ("Gia đình, màu sắc và số đếm", None, (
        ("Gia đình của bé",
         "Chỉ vào ảnh gia đình và nói This is my mom. Đổi mom thành dad, sister hoặc brother. "
         "Hỏi Who is this? để bạn giới thiệu người trong ảnh.",
         [("mom", "mẹ"), ("dad", "bố"), ("sister", "chị hoặc em gái"),
          ("brother", "anh hoặc em trai"), ("This is my mom.", "Đây là mẹ mình.")],
         [listen("sister", "chị hoặc em gái", "mẹ", "anh hoặc em trai"),
          question("Chọn câu giới thiệu bố.", "This is my dad.", "This is my mom.", "This is my sister.")]),
        ("Màu sắc quanh bé",
         "Tìm đồ vật màu đỏ, xanh dương, vàng và xanh lá. Hỏi What color is it? rồi trả lời It’s red. "
         "Đổi màu và luân phiên hỏi đáp.",
         [("red", "đỏ"), ("blue", "xanh dương"), ("yellow", "vàng"), ("green", "xanh lá"),
          ("black", "đen"), ("white", "trắng"), ("What color is it?", "Nó màu gì?")],
         [listen("green", "xanh lá", "xanh dương", "đỏ"),
          question("Quả chanh vàng có màu gì?", "yellow", "blue", "black")]),
        ("Đếm từ một đến mười",
         "Xếp mười chiếc bút. Chạm vào từng cây bút khi đọc số. "
         "Hỏi How many pencils? và trả lời Three pencils khi có ba cây.",
         list(zip("one two three four five six seven eight nine ten".split(), map(str, range(1, 11)))),
         [listen("three", "3", "6", "8"), listen("seven", "7", "4", "9"),
          question("Số nào đứng ngay sau nine?", "ten", "eight", "six")]),
    )),
    ("Động vật quanh bé", "Từ theo chủ đề", (
        ("Động vật quen thuộc",
         "Chỉ vào một con vật rồi nói It’s a cat. Chỉ vào nhiều con rồi thử They’re cats.",
         [("cat", "mèo"), ("dog", "chó"), ("duck", "vịt"), ("rabbit", "thỏ")],
         [listen("duck", "vịt", "mèo", "thỏ"),
          question("Chọn câu chỉ một con chó.", "It’s a dog.", "They’re dogs.", "It’s a cat.")]),
        ("Miêu tả con vật bằng màu và khả năng",
         "Nói màu với It’s yellow. Nói khả năng với It can swim. Sau can, dùng động từ như run hoặc jump.",
         [("It’s a black cat.", "Đó là một con mèo đen."),
          ("A duck can swim.", "Vịt biết bơi."), ("A rabbit can jump.", "Thỏ biết nhảy.")],
         [question("Con vật nào biết bơi?", "A duck.", "A toy car.", "A pencil."),
          listen("A rabbit can jump.", "Thỏ biết nhảy.", "Vịt biết bơi.", "Mèo màu đen.")]),
    )),
    ("Đồ ăn và thức uống", None, (
        ("Món bé thích",
         "Gọi tên các món trong một bữa nhẹ. Nói I like apples. "
         "Hỏi Do you like bananas? và tập đáp Yes, I do. hoặc No, I don’t.",
         [("apple", "táo"), ("banana", "chuối"), ("bread", "bánh mì"), ("rice", "cơm"),
          ("milk", "sữa"), ("water", "nước"), ("Do you like bananas?", "Bạn có thích chuối không?")],
         [listen("milk", "sữa", "nước", "cơm"),
          question("Bé thích táo. Bé nói gì?", "I like apples.", "I like bananas.", "I like bread.")]),
        ("Mời bạn và gọi món",
         "A: Can I have some water, please?\nB: Here you are.\nA: Thank you!\n\n"
         "Thay water bằng milk và đổi vai. Dùng please khi xin và thank you khi nhận.",
         [("Can I have some water, please?", "Cho mình xin một ít nước nhé?"),
          ("Here you are.", "Của bạn đây."), ("Thank you!", "Cảm ơn!")],
         [question("Bạn đưa cốc nước cho bé. Bé nói gì?", "Thank you!", "Goodbye!", "What’s your name?")]),
    )),
    ("Trường học và đồ chơi", "Chỉ dẫn ngắn", (
        ("Đồ dùng trong lớp",
         "Chỉ và gọi tên sách, bút, cặp. Hỏi What is it? rồi trả lời It’s a pencil. "
         "Luân phiên giấu một món đồ và đoán tên.",
         [("book", "quyển sách"), ("pen", "bút mực"), ("pencil", "bút chì"), ("school bag", "cặp đi học"),
          ("It’s a pencil.", "Đó là một cây bút chì.")],
         [listen("school bag", "cặp đi học", "quyển sách", "bút chì")]),
        ("Listen, look và point",
         "Nghe từng lệnh và làm theo. Tập ra hiệu cho bạn bằng Look at the book hoặc Point to the pen.",
         [("Listen!", "Hãy nghe!"), ("Look at the book.", "Hãy nhìn vào quyển sách."),
          ("Point to the pen.", "Hãy chỉ vào cây bút mực.")],
         [listen("Point to the pen.", "Chỉ vào cây bút.", "Nhìn vào sách.", "Giơ tay.")]),
        ("Nghe và làm theo hai bước",
         "Đặt bút và sách trên bàn. Làm từng bước theo thứ tự câu lệnh. "
         "Từ then báo hiệu việc cần làm tiếp theo.",
         [("Show me the book, then point to the pen.", "Cho mình xem sách, rồi chỉ vào bút."),
          ("Point to the pen, then show me the book.", "Chỉ vào bút, rồi cho mình xem sách.")],
         [listen("Show me the book, then point to the pen.", "Xem sách trước.", "Chỉ bút trước.", "Không cần làm gì.")]),
        ("Đồ chơi của bé",
         "Xếp đồ chơi thành một hàng. Hỏi What is it? và chọn một món để đáp It’s a ball. "
         "Đổi vai và thêm màu bằng It’s a red ball.",
         [("ball", "quả bóng"), ("doll", "búp bê"), ("teddy bear", "gấu bông"), ("kite", "diều"),
          ("It’s a red ball.", "Đó là một quả bóng đỏ.")],
         [listen("kite", "diều", "búp bê", "quả bóng"),
          question("Chọn câu gọi tên quả bóng đỏ.", "It’s a red ball.", "It’s a blue ball.", "It’s a red kite.")]),
    )),
    ("Phương tiện giao thông", None, (
        ("Bé đi bằng gì?",
         "Chỉ vào tranh phương tiện và gọi tên. Hỏi How do you go to school? "
         "Tập đáp I go by bus hoặc I walk to school. Đổi vai và chọn cách đi của mình.",
         [("bus", "xe buýt"), ("car", "ô tô"), ("bike", "xe đạp"), ("train", "tàu hỏa"), ("boat", "thuyền"),
          ("I go by bus.", "Mình đi bằng xe buýt."), ("I walk to school.", "Mình đi bộ đến trường.")],
         [listen("train", "tàu hỏa", "thuyền", "xe đạp"),
          question("Bé đi học bằng xe buýt. Bé nói gì?", "I go by bus.", "I walk to school.", "I go by bike.")]),
    )),
    ("Chào hỏi và hội thoại", "Chào hỏi", (
        ("Hello và Goodbye",
         "Dùng Hello hoặc Hi khi gặp bạn, Goodbye hoặc Bye khi rời đi. Cùng diễn hai tình huống bằng con rối.",
         [("Hello!", "Xin chào!"), ("Goodbye!", "Tạm biệt!")],
         [question("Bé vừa gặp bạn mới. Bé nói gì?", "Hello!", "Goodbye!")]),
        ("Hỏi và nói tên khi làm quen",
         "A: Hi! What’s your name?\nB: I’m Sam. What’s your name?\nA: I’m Mia. Nice to meet you!\n\n"
         "Đổi tên trong hội thoại rồi đổi vai.",
         [("What’s your name?", "Bạn tên gì?"), ("I’m Sam.", "Mình là Sam."),
          ("Nice to meet you!", "Rất vui được gặp bạn!")],
         [question("Bạn hỏi What’s your name? Bé đáp thế nào?", "I’m Sam.", "I go by bus.", "It’s yellow.")]),
    )),
    ("Trò chơi ôn tập", None, (
        ("Săn kho báu tiếng Anh",
         "Chơi cả ba lượt thử thách: nghe và chọn, tìm từ theo chủ đề, rồi chọn câu nói trong tình huống. "
         "Chơi lại để luyện những câu còn khó. Sau khi chơi, hãy rủ bạn diễn một hội thoại đã học.",
         [],
         [listen("B", "b", "d", "p"), listen("seven", "7", "5", "9"),
          question("Từ nào bắt đầu bằng âm giống cat?", "cup", "dog", "door"),
          listen("yellow", "vàng", "đỏ", "xanh lá"),
          question("Từ nào chỉ một người trong gia đình?", "sister", "pencil", "doll"),
          listen("train", "tàu hỏa", "xe buýt", "xe đạp"),
          question("Chọn câu dùng khi xin nước.", "Can I have some water, please?", "What’s your name?", "I like apples."),
          question("Chọn từng lời theo thứ tự hỏi tên rồi trả lời.",
                   "What’s your name? → I’m Mia.", "I’m Mia. → What’s your name?", "Goodbye! → I’m Mia.")]),
    )),
)

ACTIVITIES = {
    title: {"samples": samples, "rounds": rounds}
    for _, _, lessons in CHAPTERS
    for title, _, samples, rounds in lessons
}
