"""Gợi ý khóa học theo mục tiêu nghề: xếp hạng, trình độ, loại khóa đã đăng ký, dự phòng."""
from app.ai import course_recommender as cr


def course(id, title, level='beginner', lessons=(), description=''):
    return {'id': id, 'title': title, 'description': description, 'level': level, 'price': 0,
            'chapters': ['Chương 1'], 'lessons': [{'id': id * 10 + i, 'title': t, 'chapter': 'Chương 1'} for i, t in enumerate(lessons)]}


CATALOG = [
    course(1, 'Kiểm thử phần mềm', lessons=['Thiết kế test case', 'Báo cáo lỗi', 'Kiểm thử hồi quy']),
    course(2, 'Nhập môn HTML CSS', lessons=['Thẻ HTML', 'Bố cục responsive']),
    course(3, 'ReactJS chuyên sâu', 'advanced', lessons=['Hooks', 'Giao diện component']),
    course(4, 'Mạng máy tính', lessons=['Địa chỉ IP', 'Định tuyến']),
]


def test_preset_career_uses_skill_description_and_free_text_is_kept():
    assert 'test case' in cr.career_text('tester')
    assert cr.career_text('Kiểm thử phần mềm (Tester/QA)') == cr.career_text('tester')
    assert cr.career_text('  Tôi muốn làm game  ') == 'Tôi muốn làm game'
    assert cr.career_text('') == ''


def test_keyword_ranking_puts_matching_course_first_with_lesson_reason():
    result = cr.recommend(CATALOG, 'tester', 'beginner', method='keyword')
    assert result['method'] == 'keyword'
    first = result['items'][0]
    assert first['course_id'] == 1
    assert 'test case' in first['reason'].lower() or 'kiểm thử' in first['reason'].lower()
    assert 'phù hợp với trình độ' in first['level_note']


def test_enrolled_courses_are_excluded_and_empty_goal_returns_nothing():
    assert all(i['course_id'] != 1 for i in cr.recommend(CATALOG, 'tester', exclude_ids=[1], method='keyword')['items'])
    assert cr.recommend(CATALOG, '   ')['items'] == []
    assert cr.recommend(CATALOG, 'tester', exclude_ids=[1, 2, 3, 4], method='keyword')['items'] == []


def test_harder_course_is_penalized_and_explained():
    delta, note = cr.level_adjustment('advanced', 'beginner')
    assert delta == -2 * cr.HARDER_PENALTY and 'cao hơn' in note
    delta, note = cr.level_adjustment('beginner', 'advanced')
    assert delta < 0 and 'dễ' in note
    assert cr.level_adjustment('intermediate', None) == (0.0, '')


def test_level_penalty_reorders_equally_relevant_courses(monkeypatch):
    # Hai khóa khớp như nhau: học viên mới bắt đầu thấy khóa cơ bản trước khóa nâng cao
    monkeypatch.setattr(cr, 'embedding_similarity', lambda q, texts: [0.5] * len(texts))
    items = cr.recommend([CATALOG[2], CATALOG[1]], 'frontend', 'beginner')['items']
    assert [i['course_id'] for i in items] == [2, 3]
    assert items[0]['relevance'] == items[1]['relevance'] and items[0]['score'] > items[1]['score']


def test_unrelated_courses_are_cut_relative_to_best_match(monkeypatch):
    scores = {1: 0.6, 2: 0.55, 3: 0.2, 4: 0.1}
    monkeypatch.setattr(cr, 'score_courses', lambda q, catalog, sim, *a: [
        {'course': c, 'relevance': scores[c['id']], 'matched_lessons': []} for c in catalog])
    items = cr.recommend(CATALOG, 'tester', None)['items']
    assert [i['course_id'] for i in items] == [1, 2]


def test_embedding_failure_falls_back_to_keywords(monkeypatch):
    def broken(query, texts):
        raise RuntimeError('model chưa tải được')
    monkeypatch.setattr(cr, 'embedding_similarity', broken)
    result = cr.recommend(CATALOG, 'tester', 'beginner')
    assert result['method'] == 'keyword' and result['items'][0]['course_id'] == 1


def test_embedding_cache_embeds_each_text_once(monkeypatch):
    calls = []
    import app.ai.rag.embeddings as emb
    monkeypatch.setattr(emb, 'embed_texts', lambda texts: calls.append(list(texts)) or [[float(len(t)), 1.0] for t in texts])
    monkeypatch.setattr(cr, '_cache', {})
    first = cr.embed(['a', 'bb', 'a'])
    second = cr.embed(['bb', 'ccc'])
    assert first[0] == first[2] and second[0] == first[1]
    assert calls == [['a', 'bb'], ['ccc']]
