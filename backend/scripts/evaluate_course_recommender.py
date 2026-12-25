"""Đánh giá gợi ý khóa học theo mục tiêu nghề trên danh mục thật (chỉ đọc DB).

    python scripts/evaluate_course_recommender.py

Tập nhãn bên dưới: với mỗi mục tiêu (nghề có sẵn hoặc câu học viên tự nhập),
những khóa nào THỰC SỰ phù hợp. Nhãn do người gán thủ công -> cần rà lại khi danh mục đổi.
So sánh: embedding ngữ nghĩa (nhiều trọng số) với khớp từ khóa.
Chỉ số: Hit@1 (khóa đầu tiên đúng), Precision@3, MRR (thứ hạng khóa đúng đầu tiên).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.ai import course_recommender as cr  # noqa: E402

# Mục tiêu -> tên khóa phù hợp (dùng tên để nhãn không phụ thuộc id trong từng DB)
LABELS = {
    'frontend': ['Nhập Môn HTML & CSS', 'JavaScript', 'ReactJS Chuyên Sâu'],
    'backend': ['Xây dựng API thực hành với FastAPI', 'MySQL & Thiết Kế Cơ Sở Dữ Liệu', 'Python Cơ Bản Cho Người Mới Bắt Đầu',
                'Python hướng đối tượng', 'Lập Trình Java Căn Bản'],
    'fullstack': ['Nhập Môn HTML & CSS', 'JavaScript', 'ReactJS Chuyên Sâu', 'Xây dựng API thực hành với FastAPI',
                  'MySQL & Thiết Kế Cơ Sở Dữ Liệu', 'Git & GitHub'],
    'java': ['Lập Trình Java Căn Bản', 'Cấu trúc dữ liệu và giải thuật'],
    'tester': ['Kiểm thử phần mềm'],
    'sysadmin': ['Nguyên lí hệ điều hành', 'Mạng máy tính'],
    'data': ['MySQL & Thiết Kế Cơ Sở Dữ Liệu', 'Python Cơ Bản Cho Người Mới Bắt Đầu', 'Cấu trúc dữ liệu và giải thuật'],
    'cs_foundation': ['Cấu trúc dữ liệu và giải thuật', 'Nguyên lí hệ điều hành', 'Mạng máy tính'],
    'Tôi muốn làm web, thiết kế giao diện trang web đẹp': ['Nhập Môn HTML & CSS', 'JavaScript', 'ReactJS Chuyên Sâu'],
    'Muốn đi làm kiểm tra lỗi phần mềm': ['Kiểm thử phần mềm'],
    'Làm việc với máy chủ Linux và hệ thống mạng công ty': ['Nguyên lí hệ điều hành', 'Mạng máy tính'],
    'Viết ứng dụng doanh nghiệp bằng Java': ['Lập Trình Java Căn Bản'],
    'Mới bắt đầu học lập trình từ con số 0': ['Python Cơ Bản Cho Người Mới Bắt Đầu', 'Nhập Môn HTML & CSS', 'JavaScript'],
    'Làm việc nhóm, quản lý phiên bản mã nguồn': ['Git & GitHub'],
    'Xây dựng REST API cho ứng dụng di động': ['Xây dựng API thực hành với FastAPI', 'MySQL & Thiết Kế Cơ Sở Dữ Liệu'],
    'Ôn thi môn giải thuật và lập trình thi đấu': ['Cấu trúc dữ liệu và giải thuật'],
}


def ranking(catalog, query, similarity, course_weight):
    scored = cr.score_courses(cr.career_text(query), catalog, similarity, course_weight)
    return [x['course']['title'] for x in sorted(scored, key=lambda x: (-x['relevance'], x['course']['id']))]


def metrics(ranked, relevant):
    first = next((i for i, title in enumerate(ranked, 1) if title in relevant), None)
    k = min(3, len(relevant))
    return {'hit1': float(ranked[0] in relevant), 'p3': sum(t in relevant for t in ranked[:k]) / k,
            'mrr': 1 / first if first else 0.0}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        catalog = cr.load_catalog(db)
    finally:
        db.close()
    titles = {c['title'] for c in catalog}
    missing = {t for ts in LABELS.values() for t in ts} - titles
    if missing:
        print('Nhãn tham chiếu khóa không có trong danh mục:', sorted(missing))
        return
    variants = [('Từ khóa (baseline)', cr.keyword_scores, cr.COURSE_WEIGHT)] + [
        (f'Embedding, trọng số khóa {w}', cr.embedding_similarity, w) for w in (1.0, 0.7, 0.5, 0.3, 0.0)]
    print(f'{len(catalog)} khóa · {len(LABELS)} mục tiêu có nhãn')
    print(f"{'Phương pháp':<32}{'Hit@1':>8}{'P@3':>8}{'MRR':>8}")
    for name, similarity, weight in variants:
        rows = [metrics(ranking(catalog, q, similarity, weight), set(rel)) for q, rel in LABELS.items()]
        avg = {k: sum(r[k] for r in rows) / len(rows) for k in rows[0]}
        print(f"{name:<32}{avg['hit1']:>8.3f}{avg['p3']:>8.3f}{avg['mrr']:>8.3f}")


if __name__ == '__main__':
    main()
