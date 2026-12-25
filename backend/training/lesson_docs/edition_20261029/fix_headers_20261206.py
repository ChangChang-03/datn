"""Sửa tiêu đề phần "Thực hành và hỏi đáp" (phụ lục 29/10/2026) của các PDF bài học — 06/12/2026.

Lỗi cũ: tên chương trong CSDL đã có sẵn chữ "Chương N:" nên tiêu đề in ra bị lặp
("Chương 1: Chương 1: ..."); khóa HĐH có order_index = 0 nên in sai "Chương 0 ... Bài 0".
Kèm theo: dựng lại sổ tay cuối khóa HĐH để dùng tên khóa mới (thay cho "Nguyên Lí HDH").

Chạy từ thư mục backend, theo thứ tự:
    .venv/Scripts/python.exe training/lesson_docs/edition_20261029/fix_headers_20261206.py build
    .venv/Scripts/python.exe training/lesson_docs/edition_20261029/fix_headers_20261206.py apply <thư mục sao lưu>
    .venv/Scripts/python.exe training/lesson_docs/edition_20261029/fix_headers_20261206.py verify

build : dựng lại HTML/PDF phụ lục, ghép lại PDF bài học, tạo sẵn đoạn RAG mới. Chưa đụng tới web/CSDL.
apply : sao lưu file đang dùng, chép đè file mới (giữ nguyên tên file nên lessons.document_url không đổi),
        thay các đoạn RAG của đúng những tài liệu này trong 1 transaction.
verify: kiểm tra file trên web trùng file đã dựng, đoạn RAG khớp số trang, không còn tiêu đề lỗi.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manage as M  # noqa: E402  (đặt sys.path, chdir về backend và nạp kết nối CSDL)
from pypdf import PdfReader, PdfWriter  # noqa: E402
from sqlalchemy import bindparam, text  # noqa: E402
from app.core.database import engine  # noqa: E402
from training.lesson_docs.build_pdfs import find_chrome  # noqa: E402

STATE = M.OUT / 'fix-20261206.json'
RELEASE = M.BACKEND / 'training' / 'course_release_20261031' / 'generated'
HANDBOOK_KEY = 'existing_7_handbook'
OLD_OS_NAME = 'Nguyên Lí HDH'
APPENDIX_DESC = 'Phần bổ sung cho bài học · biên soạn 29/10/2026'


# Tách "Chương 2: Tên chương" -> (2, "Tên chương"); "Bài 3: Tên bài" -> (3, "Tên bài").
# Không có tiền tố thì dùng số thứ tự trong CSDL.
def split_number(label, word, fallback):
    m = re.match(rf'^\s*{word}\s+(\d+)\s*[:.]\s*(.+)$', label, re.I)
    return (int(m[1]), m[2].strip()) if m else (fallback, label.strip())


# Đọc tên khóa / chương / bài hiện tại trong CSDL cho các bài thuộc phụ lục 29/10
def current_rows(ids):
    sql = text('''SELECT l.id, l.title, l.order_index, ch.chapter_name, ch.order_index AS chapter_no,
                         c.id AS course_id, c.title AS course_title, c.slug
                  FROM lessons l JOIN chapters ch ON ch.id = l.chapter_id JOIN courses c ON c.id = ch.course_id
                  WHERE l.id IN :ids''').bindparams(bindparam('ids', expanding=True))
    with engine.connect() as conn:
        return {r['id']: dict(r) for r in conn.execute(sql, {'ids': list(ids)}).mappings()}


# Tiêu đề đúng của phụ lục: "<Khóa> · Chương N: <tên chương> · Bài M" và h1 "<tên bài> — Thực hành và hỏi đáp"
def appendix_meta(row):
    chapter_no, chapter_name = split_number(row['chapter_name'], 'Chương', row['chapter_no'])
    lesson_no, lesson_name = split_number(row['title'], 'Bài', row['order_index'])
    assert chapter_no > 0 and lesson_no > 0, row
    return {'course_title': row['course_title'], 'chapter_no': chapter_no, 'chapter_name': chapter_name,
            'lesson_no': lesson_no, 'title': lesson_name + ' — Thực hành và hỏi đáp', 'description': APPENDIX_DESC}


# Lấy phần tiêu đề (dòng tag + h1) của file HTML phụ lục đang dùng để so với tiêu đề đúng
def current_heading(html_path):
    m = re.search(r'<div class="tag">(.*?)</div><h1>(.*?)</h1>', Path(html_path).read_text(encoding='utf-8'))
    return m[1], m[2]


# Nội dung phụ lục lấy từ file Markdown của khóa, đúng như lúc dựng ngày 29/10
def appendix_body(record, row, sources):
    key = M.MAPPING.get(row['slug']) or ('os' if row['course_id'] == 7 else None)
    assert key, row
    if key not in sources:
        full = (M.HERE / (key + '.md')).read_text(encoding='utf-8')
        sections = dict(re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |^# |\Z)', full, re.M | re.S))
        sources[key] = (sections, full.split('# Tài liệu tham khảo\n', 1)[1].strip())
    sections, reference = sources[key]
    body = sections[record['title']].strip()
    # Nội dung phải trùng hệt bản 29/10 (cùng mã băm), chỉ phần tiêu đề được phép thay đổi
    identity = hashlib.sha256((record['source_sha256'] + body + reference).encode()).hexdigest()[:12]
    assert identity == record['content_sha256'], record['id']
    return '## Tình huống, ví dụ và tự kiểm tra\n' + body + '\n\n## Nguồn học tiếp\n' + reference


# Chia PDF thành đoạn + embedding giống hệt cách manage.py index (bỏ phần gốc nếu đã có index riêng)
def stage_chunks(pdf_path, start_page):
    from app.ai.rag import embeddings, text_splitter
    pdf = PdfReader(pdf_path)
    pages = [(i + 1, pdf.pages[i].extract_text() or '') for i in range(start_page, len(pdf.pages))]
    chunks = text_splitter.split_pages(pages)
    vectors = embeddings.embed_texts([c['text'] for c in chunks])
    assert chunks and len(chunks) == len(vectors) and all(len(v) == 384 for v in vectors)
    return [{'idx': c['index'], 'page': c['page'], 'content': c['text'], 'embedding': json.dumps(v),
             'tokens': text_splitter.approx_tokens(c['text'])} for c, v in zip(chunks, vectors)]


def build():
    m = M.load()
    rows = current_rows([r['id'] for r in m['lessons']])
    sources, tasks, fixed = {}, [], []

    # 1. Chọn các bài có tiêu đề phụ lục khác tiêu đề đúng, ghi lại HTML mới
    for r in m['lessons']:
        row = rows[r['id']]
        meta = appendix_meta(row)
        stem = Path(r['bundle']).stem
        html_path = M.OUT / (stem + '.html')
        tag = f"{meta['course_title']} · Chương {meta['chapter_no']}: {meta['chapter_name']} · Bài {meta['lesson_no']}"
        if current_heading(html_path) == (M.html.escape(tag), M.html.escape(meta['title'])):
            continue
        html_path.write_text(M.render(meta, appendix_body(r, row, sources)), encoding='utf-8')
        tasks.append({'html': str(html_path), 'pdf': r['appendix']})
        fixed.append({'id': r['id'], 'course_id': r['course_id'], 'tag': tag, 'h1': meta['title'],
                      'previous_sha256': r['sha256'], 'previous_pages': r['pages']})
    print('Số bài cần sửa tiêu đề:', len(fixed), 'thuộc các khóa', sorted({f['course_id'] for f in fixed}), flush=True)

    # 2. Dựng lại trang mục lục của các khóa có bài được sửa (dùng tên khóa/chương/bài hiện tại)
    fixed_ids = {f['id'] for f in fixed}
    courses = sorted({f['course_id'] for f in fixed})
    for course in m['courses']:
        if course['id'] not in courses:
            continue
        lessons = [r for r in m['lessons'] if r['course_id'] == course['id']]
        title = rows[lessons[0]['id']]['course_title']
        toc = '## Mục lục\n' + '\n'.join(f"- {rows[r['id']]['chapter_name']} — {rows[r['id']]['title']}" for r in lessons)
        meta = {'course_title': title, 'chapter_no': 'Tổng hợp', 'chapter_name': 'Giáo trình và thực hành',
                'lesson_no': 'Toàn khóa', 'title': title, 'description': 'Tài liệu gốc kèm thực hành bổ sung · 29/10/2026'}
        page = M.OUT / f"course_{course['id']}_toc.html"
        page.write_text(M.render(meta, toc), encoding='utf-8')
        tasks.append({'html': str(page), 'pdf': course['toc']})

    # 3. In HTML ra PDF bằng Playwright (render.cjs), giống lần dựng 29/10
    with tempfile.TemporaryDirectory() as tmp:
        task_file = Path(tmp) / 'tasks.json'
        task_file.write_text(json.dumps(tasks, ensure_ascii=False), encoding='utf-8')
        subprocess.run(['node', str(M.HERE / 'render.cjs'), str(task_file)], check=True)

    # 4. Ghép PDF bài học = phần gốc (không đổi) + phụ lục mới; rồi tạo đoạn RAG mới
    for r in m['lessons']:
        if r['id'] not in fixed_ids:
            continue
        assert M.digest(r['source']) == r['source_sha256'], 'Phần gốc đã bị thay đổi: ' + r['source']
        appendix_text = '\n'.join(p.extract_text() or '' for p in PdfReader(r['appendix']).pages)
        assert len(appendix_text) > 300 and 'Nguồn học tiếp' in appendix_text
        writer = PdfWriter()
        writer.append(r['source'], import_outline=False)
        writer.append(r['appendix'], import_outline=False)
        writer.add_outline_item('Thực hành và hỏi đáp', r['original_pages'])
        writer.write(r['bundle'])
        f = next(x for x in fixed if x['id'] == r['id'])
        f.update(pages=len(writer.pages), sha256=M.digest(r['bundle']), bundle=r['bundle'],
                 upload=str(M.BACKEND / 'uploads' / 'documents' / r['upload_name']), document_id=r['document_id'])
        start = r['original_pages'] if r['has_core_index'] else 0
        M.dump(M.OUT / (Path(r['bundle']).stem + '.rag.json'),
               {'pdf_sha256': f['sha256'], 'chunks': stage_chunks(r['bundle'], start)})
        print('Đã dựng bài', r['id'], f['tag'], flush=True)

    # 5. Ghép lại bản toàn khóa (mục lục + từng bài) cho các khóa có bài được sửa
    for course in m['courses']:
        if course['id'] not in courses:
            continue
        writer = PdfWriter()
        writer.append(course['toc'], import_outline=False)
        for r in m['lessons']:
            if r['course_id'] == course['id']:
                start = len(writer.pages)
                writer.append(r['bundle'], import_outline=False)
                writer.add_outline_item(rows[r['id']]['chapter_name'] + ' — ' + rows[r['id']]['title'], start)
        writer.write(course['complete'])

    # 6. Sổ tay cuối khóa HĐH: thay tên khóa cũ bằng tên hiện tại rồi in lại bằng Chrome như bản 31/10
    os_title = next(row['course_title'] for row in rows.values() if row['course_id'] == 7)
    handbook = None
    for suffix in ('.md', '.html'):
        path = RELEASE / (HANDBOOK_KEY + suffix)
        content = path.read_text(encoding='utf-8')
        if OLD_OS_NAME in content:
            path.write_text(content.replace(OLD_OS_NAME, os_title), encoding='utf-8')
    pdf_path = RELEASE / (HANDBOOK_KEY + '.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([find_chrome(), '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                        f'--user-data-dir={Path(tmp) / "profile"}', f'--print-to-pdf={pdf_path}',
                        (RELEASE / (HANDBOOK_KEY + '.html')).as_uri()], check=True, capture_output=True, timeout=120)
    from app.ai.rag import document_loader
    reader = PdfReader(pdf_path)
    handbook_text = '\n'.join(p.extract_text() or '' for p in reader.pages)
    assert len(reader.pages) >= 2 and 'StudyOnline' in handbook_text and 'HDH' not in handbook_text
    release = json.loads((RELEASE / 'manifest.json').read_text(encoding='utf-8'))
    doc = next(d for d in release['documents'] if d['key'] == HANDBOOK_KEY)
    pages, _ = document_loader.extract(str(pdf_path), 'pdf')
    handbook = {'document_id': doc['document_id'], 'pdf': str(pdf_path), 'sha256': M.digest(pdf_path),
                'pages': len(reader.pages), 'text_chars': len(handbook_text), 'previous_sha256': doc['sha256'],
                'title': doc['title'].replace(OLD_OS_NAME, os_title),
                'upload': str(M.BACKEND / 'uploads' / 'documents' / doc['upload_name'])}
    from app.ai.rag import embeddings, text_splitter
    chunks = text_splitter.split_pages(pages)
    vectors = embeddings.embed_texts([c['text'] for c in chunks])
    M.dump(RELEASE / (HANDBOOK_KEY + '.rag.json'), {'sha256': handbook['sha256'], 'chunks': [
        {'idx': c['index'], 'page': c['page'], 'content': c['text'], 'embedding': json.dumps(v),
         'tokens': text_splitter.approx_tokens(c['text'])} for c, v in zip(chunks, vectors)]})
    print('Đã dựng sổ tay khóa HĐH:', handbook['pages'], 'trang,', len(chunks), 'đoạn RAG', flush=True)

    M.dump(STATE, {'lessons': fixed, 'courses': courses, 'handbook': handbook, 'applied': False})
    print('Xong bước build. Kiểm tra PDF trong generated/ rồi chạy apply.', flush=True)


# Thay đoạn RAG + số trang của 1 tài liệu (gọi bên trong transaction)
def replace_chunks(conn, document_id, upload, chunks, pages):
    doc = conn.execute(text('SELECT course_id, lesson_id, file_path FROM documents WHERE id=:id FOR UPDATE'),
                       {'id': document_id}).mappings().one()
    assert Path(doc['file_path']).name == Path(upload).name, (document_id, doc['file_path'])
    conn.execute(text('DELETE FROM document_chunks WHERE document_id=:d'), {'d': document_id})
    conn.execute(text('''INSERT INTO document_chunks(document_id,course_id,lesson_id,chunk_index,page,content,embedding,token_count)
                         VALUES(:d,:c,:l,:idx,:page,:content,:embedding,:tokens)'''),
                 [dict(ch, d=document_id, c=doc['course_id'], l=doc['lesson_id']) for ch in chunks])
    conn.execute(text('UPDATE documents SET pages=:p, chunk_count=:n WHERE id=:id'),
                 {'p': pages, 'n': len(chunks), 'id': document_id})


def apply(backup_dir):
    state = json.loads(STATE.read_text(encoding='utf-8'))
    assert not state['applied'], 'Đã apply rồi.'
    handbook = state['handbook']

    # Danh sách (file mới đã dựng, file đang dùng trên web, đoạn RAG, số trang, id tài liệu)
    jobs = []
    for f in state['lessons']:
        cache = json.loads((M.OUT / (Path(f['bundle']).stem + '.rag.json')).read_text(encoding='utf-8'))
        assert M.digest(f['bundle']) == f['sha256'] == cache['pdf_sha256']
        jobs.append((f['bundle'], f['upload'], cache['chunks'], f['pages'], f['document_id'], f['previous_sha256']))
    cache = json.loads((RELEASE / (HANDBOOK_KEY + '.rag.json')).read_text(encoding='utf-8'))
    assert M.digest(handbook['pdf']) == handbook['sha256'] == cache['sha256']
    jobs.append((handbook['pdf'], handbook['upload'], cache['chunks'], handbook['pages'], handbook['document_id'],
                 handbook['previous_sha256']))

    # Sao lưu file đang dùng (phải đúng bản cũ đã ghi trong manifest) trước khi chép đè
    saved = Path(backup_dir) / 'uploads_before_fix'
    saved.mkdir(parents=True, exist_ok=True)
    for _, upload, _, _, _, previous in jobs:
        assert M.digest(upload) == previous, 'File trên web khác bản ghi trong manifest: ' + upload
        shutil.copy2(upload, saved / Path(upload).name)

    # Chép đè file mới; nếu cập nhật CSDL lỗi thì trả lại file cũ để web và RAG luôn khớp nhau
    try:
        for new, upload, _, _, _, _ in jobs:
            shutil.copyfile(new, upload)
        with engine.begin() as conn:
            for _, upload, chunks, pages, document_id, _ in jobs:
                replace_chunks(conn, document_id, upload, chunks, pages)
            conn.execute(text('UPDATE documents SET title=:t WHERE id=:id'),
                         {'t': handbook['title'], 'id': handbook['document_id']})
    except Exception:
        for _, upload, _, _, _, _ in jobs:
            shutil.copyfile(saved / Path(upload).name, upload)
        raise

    # Ghi lại kết quả vào manifest của 2 đợt tài liệu để verify/rollback cũ vẫn dùng được
    m = M.load()
    for f in state['lessons']:
        r = next(x for x in m['lessons'] if x['id'] == f['id'])
        r.update(pages=f['pages'], sha256=f['sha256'])
    for course in m['courses']:
        if course['id'] in state['courses']:
            course.update(pages=len(PdfReader(course['complete']).pages), sha256=M.digest(course['complete']))
    m.setdefault('fixes', []).append({'date': '2026-12-06', 'what': 'Sửa tiêu đề phụ lục (Chương lặp, Chương 0/Bài 0)',
                                      'lessons': [f['id'] for f in state['lessons']]})
    M.dump(M.MANIFEST, m)
    release_path = RELEASE / 'manifest.json'
    release = json.loads(release_path.read_text(encoding='utf-8'))
    doc = next(d for d in release['documents'] if d['key'] == HANDBOOK_KEY)
    doc.update(title=handbook['title'], sha256=handbook['sha256'], pages=handbook['pages'],
               text_chars=handbook['text_chars'], source_sha256=M.digest(doc['source']))
    release_path.write_text(json.dumps(release, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    state['applied'] = True
    M.dump(STATE, state)
    print('Đã áp dụng:', len(jobs), 'tài liệu; bản cũ lưu tại', saved, flush=True)


def verify():
    state = json.loads(STATE.read_text(encoding='utf-8'))
    assert state['applied']
    m = M.load()
    bad_heading = re.compile(r'Chương\s+\d+\s*:\s*Chương|Chương\s+0\s*:|·\s*Bài\s+0\b', re.I)
    squash = lambda s: re.sub(r'\s+', '', s)
    with engine.connect() as conn:
        # File trên web phải trùng bản đã dựng; mọi đoạn RAG phải nằm đúng trang PDF.
        # Phụ lục bài học được index từ chữ thô của pypdf; sổ tay index qua document_loader (đã làm sạch).
        from app.ai.rag import document_loader
        raw_pages = lambda path: {i + 1: p.extract_text() or '' for i, p in enumerate(PdfReader(path).pages)}  # noqa: E731
        loader_pages = lambda path: dict(document_loader.extract(path, 'pdf')[0])  # noqa: E731
        h = state['handbook']
        targets = [(f['upload'], f['sha256'], f['document_id'], raw_pages) for f in state['lessons']]
        targets.append((h['upload'], h['sha256'], h['document_id'], loader_pages))
        for upload, sha, document_id, read_pages in targets:
            assert M.digest(upload) == sha, upload
            pages = read_pages(upload)
            doc = conn.execute(text('SELECT pages, chunk_count FROM documents WHERE id=:id'), {'id': document_id}).one()
            rows = conn.execute(text('SELECT page, content FROM document_chunks WHERE document_id=:id'), {'id': document_id}).all()
            assert doc.pages == len(PdfReader(upload).pages) and doc.chunk_count == len(rows) > 0, document_id
            for page, content in rows:
                assert squash(content) in squash(pages.get(page, '')), (document_id, page)
        # Toàn bộ 101 PDF bài học của đợt 29/10 không còn tiêu đề lỗi; bài đã sửa có đúng tiêu đề mới
        for r in m['lessons']:
            pdf = PdfReader(M.BACKEND / 'uploads' / 'documents' / r['upload_name'])
            appendix = '\n'.join(p.extract_text() or '' for p in pdf.pages[r['original_pages']:])
            assert not bad_heading.search(appendix), r['id']
        for f in state['lessons']:
            first = PdfReader(f['upload']).pages[next(r for r in m['lessons'] if r['id'] == f['id'])['original_pages']]
            assert squash(f['tag']).lower() in squash(first.extract_text() or '').lower(), f['id']
        assert 'HDH' not in '\n'.join(p.extract_text() or '' for p in PdfReader(h['upload']).pages)
    print('Kiểm tra đạt:', len(state['lessons']), 'bài +1 sổ tay; 101 PDF bài học không còn tiêu đề lỗi', flush=True)


if __name__ == '__main__':
    phase = sys.argv[1] if len(sys.argv) > 1 else ''
    if phase == 'build':
        build()
    elif phase == 'apply' and len(sys.argv) > 2:
        apply(sys.argv[2])
    elif phase == 'verify':
        verify()
    else:
        sys.exit(__doc__)
