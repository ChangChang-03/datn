"""Gợi ý khóa học theo mục tiêu nghề nghiệp (content-based, embedding ngữ nghĩa).

Ý tưởng: biểu diễn mục tiêu nghề của học viên và nội dung từng khóa (tên, mô tả,
chương, bài) thành vector bằng model embedding đa ngữ (fastembed, đã dùng cho RAG),
rồi xếp hạng khóa theo độ tương đồng cosine. Không cần dữ liệu hành vi người dùng.
Model embedding không dùng được -> tự chuyển sang khớp từ khóa (keyword) để vẫn chạy.
"""
import hashlib
import math
import re
import threading
import unicodedata

from app.core.database import q_all

# Các nghề gợi ý sẵn; mô tả viết theo kỹ năng công việc (không chép tên khóa) để so ngữ nghĩa
CAREERS = [
    {'key': 'frontend', 'label': 'Lập trình viên Frontend',
     'description': 'Xây dựng giao diện website, bố cục trang web responsive, tương tác người dùng trên trình duyệt, ứng dụng web một trang.'},
    {'key': 'backend', 'label': 'Lập trình viên Backend',
     'description': 'Xây dựng máy chủ và dịch vụ web, thiết kế API, lưu trữ và truy vấn dữ liệu, xác thực và phân quyền người dùng.'},
    {'key': 'fullstack', 'label': 'Lập trình viên Full-stack',
     'description': 'Phát triển trọn vẹn ứng dụng web: giao diện trình duyệt, máy chủ, API và cơ sở dữ liệu, quản lý mã nguồn khi làm việc nhóm.'},
    {'key': 'java', 'label': 'Lập trình viên Java',
     'description': 'Phát triển ứng dụng doanh nghiệp bằng Java, lập trình hướng đối tượng, xử lý ngoại lệ, làm việc với tập hợp dữ liệu.'},
    {'key': 'tester', 'label': 'Kiểm thử phần mềm (Tester/QA)',
     'description': 'Đảm bảo chất lượng phần mềm: viết test case, tìm và báo cáo lỗi, kiểm thử hồi quy, kiểm thử theo yêu cầu.'},
    {'key': 'sysadmin', 'label': 'Quản trị hệ thống và mạng',
     'description': 'Vận hành máy chủ, cấu hình mạng, địa chỉ IP và định tuyến, quản lý tiến trình, bộ nhớ và tài nguyên hệ điều hành.'},
    {'key': 'data', 'label': 'Phân tích / Kỹ sư dữ liệu',
     'description': 'Thu thập, lưu trữ và phân tích dữ liệu, viết truy vấn SQL, thiết kế cơ sở dữ liệu, xử lý dữ liệu bằng Python.'},
    {'key': 'cs_foundation', 'label': 'Nền tảng khoa học máy tính (thi / phỏng vấn)',
     'description': 'Kiến thức nền tảng để thi và phỏng vấn: thuật toán, cấu trúc dữ liệu, độ phức tạp, hệ điều hành, mạng máy tính.'},
]

LEVELS = ['beginner', 'intermediate', 'advanced']
LEVEL_LABELS = {'beginner': 'Cơ bản', 'intermediate': 'Trung cấp', 'advanced': 'Nâng cao'}

# Trừ điểm khi khóa khó hơn trình độ học viên (mỗi bậc), hoặc quá dễ với học viên nâng cao
HARDER_PENALTY = 0.06
EASIER_PENALTY = 0.03
# Trọng số: mức khớp toàn khóa và mức khớp của các bài sát nhất với mục tiêu
COURSE_WEIGHT, TOP_LESSONS = 0.5, 3
# Bỏ khóa có điểm quá thấp so với khóa đứng đầu (không liên quan tới mục tiêu)
RELATIVE_CUTOFF = 0.8

_cache: dict[str, list[float]] = {}
_lock = threading.Lock()


def career_text(career: str | None) -> str:
    """Nghề có sẵn -> dùng mô tả kỹ năng; học viên tự nhập -> dùng nguyên văn."""
    value = (career or '').strip()
    preset = next((c for c in CAREERS if value in (c['key'], c['label'])), None)
    return f"{preset['label']}. {preset['description']}" if preset else value


# Đọc các khóa đã xuất bản cùng chương và bài đã xuất bản để làm văn bản so khớp
def load_catalog(db) -> list[dict]:
    courses = q_all(db, "SELECT id,title,description,level,price FROM courses WHERE status='published' ORDER BY id")
    lessons = q_all(db, '''SELECT ch.course_id, ch.chapter_name, l.id, l.title FROM lessons l
        JOIN chapters ch ON ch.id=l.chapter_id JOIN courses c ON c.id=ch.course_id
        WHERE c.status='published' AND l.status='published' ORDER BY ch.order_index,ch.id,l.order_index,l.id''')
    by_course = {c['id']: {**c, 'chapters': [], 'lessons': []} for c in courses}
    for row in lessons:
        course = by_course.get(row['course_id'])
        if not course:
            continue
        if row['chapter_name'] and row['chapter_name'] not in course['chapters']:
            course['chapters'].append(row['chapter_name'])
        course['lessons'].append({'id': row['id'], 'title': row['title'], 'chapter': row['chapter_name']})
    return list(by_course.values())


def course_text(course: dict) -> str:
    parts = [course['title'], course.get('description') or '']
    if course.get('chapters'):
        parts.append('Nội dung: ' + '; '.join(course['chapters']))
    return '. '.join(p.strip() for p in parts if p and p.strip())


def lesson_text(lesson: dict) -> str:
    return f"{lesson['title']} ({lesson['chapter']})" if lesson.get('chapter') else lesson['title']


# Nhúng văn bản qua model RAG, có cache theo nội dung để mỗi khóa chỉ nhúng một lần
def embed(texts: list[str]) -> list[list[float]]:
    from app.ai.rag.embeddings import embed_texts
    keys = [hashlib.sha1(t.encode('utf-8')).hexdigest() for t in texts]
    missing = [(k, t) for k, t in zip(keys, texts) if k not in _cache]
    if missing:
        vectors = embed_texts([t for _, t in dict(missing).items()])
        with _lock:
            for (k, _), v in zip(dict(missing).items(), vectors):
                _cache[k] = v
    return [_cache[k] for k in keys]


def cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


# --- Phương án dự phòng / baseline: khớp từ khóa (tỉ lệ từ chung, bỏ dấu và từ nối) ---
_STOP = {'va', 'cac', 'cua', 'cho', 'voi', 'trong', 'theo', 'tu', 'de', 'la', 'mot', 'nhung', 'bang', 'khi',
         'toi', 'muon', 'lam', 'hoc', 'co', 'ban', 'nhu', 'the', 'nao', 've', 'tren', 'duoc'}


def _tokens(text: str) -> set[str]:
    plain = unicodedata.normalize('NFD', (text or '').lower().replace('đ', 'd'))
    plain = ''.join(ch for ch in plain if unicodedata.category(ch) != 'Mn')
    return {w for w in re.findall(r'[a-z0-9+#]+', plain) if w not in _STOP and len(w) > 1}


def keyword_similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / math.sqrt(len(ta) * len(tb)) if ta and tb else 0.0


# Chấm điểm mọi khóa cho một mục tiêu; similarity(query, texts) -> danh sách điểm
def score_courses(query: str, catalog: list[dict], similarity, course_weight: float = COURSE_WEIGHT) -> list[dict]:
    out = []
    for course in catalog:
        texts = [course_text(course)] + [lesson_text(l) for l in course['lessons']]
        sims = similarity(query, texts)
        course_sim, lesson_sims = sims[0], sims[1:]
        ranked = sorted(zip(lesson_sims, course['lessons']), key=lambda x: -x[0])
        top = [s for s, _ in ranked[:TOP_LESSONS]]
        lesson_part = sum(top) / len(top) if top else course_sim
        out.append({'course': course, 'relevance': course_weight * course_sim + (1 - course_weight) * lesson_part,
                    'matched_lessons': [l['title'] for _, l in ranked[:2]]})
    return out


def embedding_similarity(query: str, texts: list[str]) -> list[float]:
    vectors = embed([query] + texts)
    return [cosine(vectors[0], v) for v in vectors[1:]]


def keyword_scores(query: str, texts: list[str]) -> list[float]:
    return [keyword_similarity(query, t) for t in texts]


# Điều chỉnh theo trình độ và ghi chú giải thích cho học viên
def level_adjustment(course_level: str | None, learner_level: str | None) -> tuple[float, str]:
    if course_level not in LEVELS or learner_level not in LEVELS:
        return 0.0, ''
    gap = LEVELS.index(course_level) - LEVELS.index(learner_level)
    label = LEVEL_LABELS[course_level]
    if gap > 0:
        return -HARDER_PENALTY * gap, f'Trình độ {label}: cao hơn trình độ hiện tại của bạn, nên học khóa nền tảng trước.'
    if gap < 0 and learner_level == 'advanced':
        return -EASIER_PENALTY * -gap, f'Trình độ {label}: có thể hơi dễ với bạn, phù hợp để ôn lại nền tảng.'
    return 0.0, f'Trình độ {label}: phù hợp với trình độ của bạn.'


def recommend(catalog: list[dict], career: str, level: str | None = None, exclude_ids=(), limit: int = 4,
              method: str = 'embedding') -> dict:
    """Xếp hạng khóa cho mục tiêu nghề; trả về danh sách gợi ý kèm lý do và phương pháp đã dùng."""
    query = career_text(career)
    if not query:
        return {'method': None, 'items': []}
    candidates = [c for c in catalog if c['id'] not in set(exclude_ids)]
    if not candidates:
        return {'method': method, 'items': []}
    try:
        scored = score_courses(query, candidates, embedding_similarity if method == 'embedding' else keyword_scores)
    except Exception:  # model chưa tải được / lỗi ONNX -> vẫn gợi ý bằng từ khóa
        method = 'keyword'
        scored = score_courses(query, candidates, keyword_scores)
    for item in scored:
        delta, note = level_adjustment(item['course'].get('level'), level)
        item['score'] = item['relevance'] + delta
        item['level_note'] = note
    scored.sort(key=lambda x: (-x['score'], x['course']['id']))
    best = scored[0]['relevance']
    items = []
    for item in scored:
        if len(items) >= limit or best <= 0 or item['relevance'] < best * RELATIVE_CUTOFF:
            continue
        course = item['course']
        lessons = ', '.join(f'"{t}"' for t in item['matched_lessons'])
        items.append({'course_id': course['id'], 'title': course['title'], 'level': course.get('level'),
                      'price': float(course.get('price') or 0), 'score': round(item['score'], 4),
                      'relevance': round(item['relevance'], 4), 'matched_lessons': item['matched_lessons'],
                      'reason': f'Nội dung gần với mục tiêu của bạn, tiêu biểu là các bài {lessons}.' if lessons else
                                'Nội dung khóa gần với mục tiêu của bạn.',
                      'level_note': item['level_note']})
    return {'method': method, 'items': items}
