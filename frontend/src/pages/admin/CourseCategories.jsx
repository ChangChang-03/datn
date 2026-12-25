import { useEffect, useState } from 'react';
import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import { Link } from 'react-router-dom';
import Modal from '../../components/common/Modal';
import { useConfirm } from '../../hooks/useConfirm';
import { useToast } from '../../hooks/useToast';
import { courseService } from '../../services/courseService';
import { quizService } from '../../services/quizService';
import { isKidsCourse, isPictureQuiz } from '../../utils/pictureQuiz';

const emptyForm = { name: '', description: '' };

export default function CourseCategories() {
  const revision = useCatalogRevision();
  const [rows, setRows] = useState(null);
  const [pictureQuiz, setPictureQuiz] = useState(null);
  const [error, setError] = useState('');
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const { showToast } = useToast();
  const confirm = useConfirm();

  async function loadCategories() {
    try {
      const response = await courseService.getCategories();
      if (!response.ok || !response.data.success) throw new Error();
      setRows(response.data.data);
      setError('');
    } catch {
      setError('Không tải được danh mục khóa học.');
    }
  }

  useEffect(() => {
    document.title = 'Danh mục khóa học — StudyOnline';
    loadCategories();
  }, [revision]);

  useEffect(() => {
    let active = true;

    async function loadPictureQuiz() {
      const catalog = await courseService.getCourses();
      if (!active || !catalog?.ok || !Array.isArray(catalog.data?.data)) return;
      const course = catalog.data.data.find((item) => isKidsCourse(item.slug));
      if (!course?.category_id) return;

      const quizzes = await quizService.getQuizzes(course.id);
      if (!active || !quizzes?.ok || !Array.isArray(quizzes.data?.data)) return;
      const quiz = quizzes.data.data.find((item) => item.question_count > 0 && isPictureQuiz(item));
      if (quiz) setPictureQuiz({ categoryId: Number(course.category_id), id: quiz.id });
    }

    loadPictureQuiz().catch(() => {});
    return () => { active = false; };
  }, []);

  async function save(event) {
    event.preventDefault();
    setSaving(true);
    try {
      const data = { name: form.name.trim(), description: form.description.trim() };
      const response = form.id ? await courseService.updateCategory(form.id, data) : await courseService.createCategory(data);
      if (!response.ok || !response.data.success) {
        showToast(response.data?.message || 'Không lưu được danh mục.', 'error');
        return;
      }
      setForm(null);
      showToast(response.data.message, 'success');
      await loadCategories();
    } catch {
      showToast('Không lưu được danh mục.', 'error');
    } finally {
      setSaving(false);
    }
  }

  async function remove(row) {
    if (!await confirm(`Xóa danh mục “${row.name}”?`, { title: 'Xóa danh mục', confirmLabel: 'Xóa', tone: 'danger' })) return;
    try {
      const response = await courseService.deleteCategory(row.id);
      if (!response.ok || !response.data.success) {
        showToast(response.data?.message || 'Không xóa được danh mục.', 'error');
        return;
      }
      showToast(response.data.message, 'success');
      await loadCategories();
    } catch {
      showToast('Không xóa được danh mục.', 'error');
    }
  }

  return <>
    <div className="page-header">
      <div className="breadcrumb"><Link to="/admin">Admin</Link> / Danh mục khóa học</div>
      <h1 className="page-title">Danh mục khóa học</h1>
    </div>
    <div className="card">
      <div className="card-header">
        <Link to="/admin/courses" className="btn btn-outline btn-sm">Quản lý khóa học</Link>
        <button type="button" className="btn btn-primary btn-sm" onClick={() => setForm(emptyForm)}>Thêm danh mục</button>
      </div>
      <div className="card-body">
        {error && <div role="alert">{error} <button type="button" className="btn btn-outline btn-sm" onClick={loadCategories}>Thử lại</button></div>}
        {!error && !rows && <p role="status">Đang tải danh mục…</p>}
        {rows?.length === 0 && <p>Chưa có danh mục.</p>}
        {!!rows?.length && <div className="table-wrapper">
          <table>
            <thead><tr><th>Danh mục</th><th>Mô tả</th><th>Hành động</th></tr></thead>
            <tbody>{rows.map(row => <tr key={row.id}>
              <td><strong>{row.name}</strong></td>
              <td>{row.description || '—'}</td>
              <td>
                <button type="button" className="btn btn-outline btn-sm" onClick={() => setForm(row)}>Sửa</button>{' '}
                <button type="button" className="btn btn-outline btn-sm" onClick={() => remove(row)}>Xóa</button>
                {pictureQuiz?.categoryId === Number(row.id) && (
                  <>{' '}<Link to={`/quiz-show?id=${pictureQuiz.id}`} className="btn btn-primary btn-sm">Quiz hình ảnh</Link></>
                )}
              </td>
            </tr>)}</tbody>
          </table>
        </div>}
      </div>
    </div>
    {form && <Modal open onClose={() => !saving && setForm(null)}
      overlayClassName="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-[2000] overflow-y-auto p-4 md:p-10">
      <div className="card modal-panel" role="dialog" aria-modal="true" aria-labelledby="category-form-title"
        style={{ width: 'min(460px, calc(100vw - 32px))' }}>
        <div className="card-header"><h3 id="category-form-title">{form.id ? 'Sửa danh mục' : 'Thêm danh mục'}</h3></div>
        <form className="card-body" onSubmit={save}>
          <div className="form-group">
            <label className="form-label" htmlFor="category-name">Tên danh mục</label>
            <input id="category-name" className="form-control" required maxLength={120} value={form.name}
              onChange={event => setForm({ ...form, name: event.target.value })} />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="category-description">Mô tả</label>
            <textarea id="category-description" className="form-control" rows={3} maxLength={2000} value={form.description}
              onChange={event => setForm({ ...form, description: event.target.value })} />
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end', marginTop: '1rem' }}>
            <button type="button" className="btn btn-outline" disabled={saving} onClick={() => setForm(null)}>Hủy</button>
            <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Đang lưu…' : 'Lưu danh mục'}</button>
          </div>
        </form>
      </div>
    </Modal>}
  </>;
}
