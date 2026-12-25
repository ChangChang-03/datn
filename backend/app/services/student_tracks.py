"""Student tracks use course slugs so local and imported databases can have different ids."""
LEVELS = ("beginner", "intermediate", "advanced")
TRACKS = {
    "foundation": (
        ("nen-tang-sinh-vien", "giao-tiep-co-ban", "tieng-anh-thuc-hanh"),
        ("lam-viec-nhom", "giao-tiep-hang-ngay", "tieng-anh-thuc-hanh"),
        ("phan-bien-hoi-thao", "giao-tiep-nang-cao", "tieng-anh-thuc-hanh"),
    ),
    "exam": (
        ("on-thi-nhap-mon", "nghe-de-co-ban"),
        ("viet-hoc-thuat", "luyen-toeic"),
        ("doc-nghe-nghien-cuu", "luyen-ielts"),
    ),
    "career": (
        ("ung-tuyen-thuc-tap", "ngay-dau-di-lam"),
        ("email-hop-truc-tuyen", "tieng-anh-cong-so", "tieng-anh-chuyen-nganh"),
        ("dam-phan-du-an", "xu-ly-khung-hoang"),
    ),
}
SPECIALISTS = {
    "career": ("phong-van-quoc-te", "thuyet-trinh-chuyen-nghiep", "thuong-mai-quoc-te"),
    "exam": ("thuyet-trinh-chuyen-nghiep",),
    "foundation": ("thuyet-trinh-chuyen-nghiep",),
}
CATEGORY_GOAL = {"giao-tiep": "foundation", "hoc-thuat": "exam", "luyen-thi": "exam",
                 "nguoi-di-lam": "career", "chuyen-nganh": "career"}

# Primary skill practiced in each lesson, grouped by chapter in teaching order.
SKILL_CODES = {"V": "vocabulary", "G": "grammar", "R": "reading", "L": "listening"}
SKILLS = {
    "phong-van-quoc-te": ("LR", "GV", "RV", "LG", "VR"),
    "thuyet-trinh-chuyen-nghiep": ("LR", "GV", "VR", "LG", "VL"),
    "thuong-mai-quoc-te": ("LR", "GV", "RV", "LG", "VR"),
    "nen-tang-sinh-vien": ("VG", "LR", "LV", "RG", "VL"),
    "lam-viec-nhom": ("LG", "RV", "VG", "LV", "GR"),
    "phan-bien-hoi-thao": ("LR", "GV", "VR", "LG", "RG"),
    "nghe-de-co-ban": ("LR", "GV", "LL", "LV", "GL"),
    "doc-nghe-nghien-cuu": ("RL", "VG", "RV", "LL", "GR"),
    "ngay-dau-di-lam": ("LR", "GV", "LV", "RG", "VL"),
    "email-hop-truc-tuyen": ("RL", "GV", "RV", "LG", "VR"),
    "xu-ly-khung-hoang": ("LR", "GV", "LV", "RG", "VR"),
    "tieng-anh-thuc-hanh": ("GLV", "RGL", "GVL", "RVG", "GRL", "RVR", "LR", "GV", "RG"),
    "giao-tiep-co-ban": ("VL", "LL", "LV", "GL", "VG"),
    "giao-tiep-hang-ngay": ("VL", "GV", "LV", "GR", "VL"),
    "giao-tiep-nang-cao": ("VR", "LL", "LV", "GL", "RG"),
    "on-thi-nhap-mon": ("RR", "GV", "GG", "GR", "RV"),
    "viet-hoc-thuat": ("RR", "VG", "RV", "GR", "VG"),
    "luyen-toeic": ("LL", "RR", "VV", "GG", "LL", "RV", "GR"),
    "luyen-ielts": ("LL", "RR", "VV", "GG", "LR", "VG", "RG"),
    "ung-tuyen-thuc-tap": ("RV", "GV", "VG", "LV", "RG"),
    "tieng-anh-cong-so": ("VV", "LG", "RV", "LG", "VR"),
    "tieng-anh-chuyen-nganh": ("VLV", "VGR", "VL", "GR", "VR"),
    "dam-phan-du-an": ("GV", "VR", "VR", "GL", "RG"),
}


def classify(course):
    slug = course.get("slug")
    levels = list(LEVELS) if slug == "tieng-anh-thuc-hanh" else [course.get("level")]
    goals = [goal for goal, stages in TRACKS.items() if slug in SPECIALISTS[goal] or any(slug in stage for stage in stages)]
    fallback = CATEGORY_GOAL.get(course.get("category_slug"))
    return {**course, "learning_levels": levels, "learning_goals": goals or ([fallback] if fallback else [])}


def lesson_skill(item):
    chapters = SKILLS.get(item.get("slug"), ())
    chapter = (item.get("chapter_order", 1) or 0) - 1
    position = (item.get("lesson_order", 1) or 0) - 1
    if 0 <= chapter < len(chapters) and 0 <= position < len(chapters[chapter]):
        return SKILL_CODES[chapters[chapter][position]]
    return None


def ranked_lessons(lessons, goal, level, priority, specialist=False):
    stage = SPECIALISTS[goal] if specialist else TRACKS[goal][LEVELS.index(level)]
    ranked = []
    for item in lessons:
        slug = item.get("slug")
        lesson_level = item["level"]
        if slug == "tieng-anh-thuc-hanh":
            chapter = item["chapter_order"]
            if not 1 <= chapter <= len(SKILLS[slug]):
                continue
            # Chapters 7–9 apply advanced skills to a single capstone project.
            lesson_level = LEVELS[min((chapter-1)//2, len(LEVELS)-1)]
        if lesson_level != level:
            continue
        if slug not in stage and (specialist or slug in SKILLS or CATEGORY_GOAL.get(item.get("category_slug")) != goal):
            continue
        skill = lesson_skill(item)
        rank = (priority.index(skill) if skill in priority else 4,
                stage.index(slug) if slug in stage else len(stage))
        ranked.append((rank, dict(item, level=lesson_level, skill=skill)))
    return [lesson for _,lesson in sorted(ranked, key=lambda pair: pair[0])]
