import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import CourseClassification, { CategoryOptions } from '../../components/common/CourseClassification';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { courseService } from '../../services/courseService';
import { userService } from '../../services/userService';
import { useToast } from '../../hooks/useToast';
import { useConfirm } from '../../hooks/useConfirm';
import Modal from '../../components/common/Modal.jsx';
import CourseCard, { CourseStatus } from '../../components/common/CourseCard.jsx';

const emptyForm = { category_id: '', audience: '', level: 'beginner', id: '', title: '', description: '', thumbnail: '', price: '', status: 'draft', teacher_id: '' };

/** Trang quản lý khóa học của admin */
export default function AdminCourses() {
  const { showToast } = useToast();
  const catalogRevision = useCatalogRevision();
  const confirm = useConfirm();
  const [allCourses, setAllCourses] = useState(null); // null = đang tải
  const [teachers, setTeachers] = useState([]);
  const [search, setSearch] = useState('');
  const [categories, setCategories] = useState([]);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('current');
  useEffect(() => {
    let active = true;
    courseService.getCategories().then(response => {
      if (active && response.ok && response.data.success) setCategories(response.data.data);
    }).catch(() => {
      if (active) showToast('Không tải được danh mục khóa học.', 'error');
    });
    return () => { active = false; };
  }, [showToast, catalogRevision]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [pendingCourseId, setPendingCourseId] = useState(null);
  const courseRequest = useRef(0);
  const isEditing = !!form.id;

  // Tải danh sách khóa học (admin thấy tất cả mọi trạng thái)
  async function loadCourses() {
    const request = ++courseRequest.current;
    const res = await courseService.getCourses();
    if (request !== courseRequest.current) return;
    if (res?.ok && res.data?.success) {
      setAllCourses(res.data.data || []);
    } else {
      setAllCourses([]);
    }
  }

  // Khi mở trang: tải khóa học + danh sách giảng viên đang hoạt động (để chọn người phụ trách)
  useEffect(() => { loadCourses(); }, [catalogRevision]);
  useEffect(() => {
    userService.getUsers().then((res) => {
      if (res?.ok && res.data?.success) {
        setTeachers((res.data.data || []).filter((u) => u.role === 'teacher' && u.is_active));
      }
    });
  }, []);

  // Lọc danh sách theo trạng thái, từ khóa và danh mục
  const filtered = useMemo(() => {
    let list = allCourses || [];
    if (statusFilter === 'current') list = list.filter(course => course.status !== 'archived');
    if (statusFilter === 'archived') list = list.filter(course => course.status === 'archived');
    const q = search.toLowerCase().trim();
    if (q) list = list.filter(c => [c.title, c.category_name, c.audience].some(value => value?.toLowerCase().includes(q)));
    if (categoryFilter) list = list.filter(c => String(c.category_id) === categoryFilter);
    return list;
  }, [allCourses, search, categoryFilter, statusFilter]);

  // Mở form thêm khóa học mới
  function openCreateModal() {
    setForm(emptyForm);
    setModalOpen(true);
  }

  // Mở form sửa với dữ liệu khóa học hiện tại
  function openEditModal(c) {
    setForm({
      id: c.id,
      edit_revision: c.edit_revision,
      title: c.title,
      description: c.description || '',
      thumbnail: c.thumbnail || '',
      price: Number(c.price) > 0 ? String(Number(c.price)) : '',
      status: c.status || 'published',
      category_id: String(c.category_id ?? ''),
      audience: c.audience || '',
      level: c.level || 'beginner',
      teacher_id: String(c.teacher_id || ''),
    });
    setModalOpen(true);
  }

  // Lưu form: có id thì cập nhật, không thì tạo mới; chỉ gửi teacher_id khi admin có chọn giảng viên
  async function handleSubmit(e) {
    e.preventDefault();
    const payload = {
      title: form.title.trim(),
      description: form.description.trim(),
      thumbnail: form.thumbnail.trim(),
      ...(form.price !== '' ? { price: Number(form.price) } : {}),
      status: form.status,
      category_id: form.category_id ? Number(form.category_id) : null,
      audience: form.audience.trim(),
      level: form.level,
      ...(form.teacher_id ? { teacher_id: Number(form.teacher_id) } : {}),
    };

    try {
      const res = isEditing
        ? await courseService.updateCourse({ id: form.id, edit_revision: form.edit_revision, ...payload })
        : await courseService.createCourse(payload);

      if (res?.ok && res.data?.success) {
        showToast(res.data.message || 'Thực hiện thành công', 'success');
        setModalOpen(false);
        loadCourses();
      } else {
        showToast(res?.data?.message || 'Có lỗi xảy ra', 'error');
      }
    } catch {
      showToast('Lỗi máy chủ', 'error');
    }
  }

  async function removeCourse(course) {
    const archive = course.can_delete === false;
    const action = archive ? 'Lưu trữ' : 'Xóa';
    const accepted = await confirm(
      archive
        ? `Lưu trữ khóa học “${course.title}” để ngừng nhận học viên mới và giữ dữ liệu ghi danh, thanh toán?`
        : `Xóa vĩnh viễn khóa học “${course.title}” cùng chương, bài học và bài kiểm tra?`,
      { title: `${action} khóa học`, confirmLabel: action, tone: archive ? 'default' : 'danger' },
    );
    if (!accepted) return;
    setPendingCourseId(course.id);
    try {
      const res = archive
        ? await courseService.updateCourse({
            id: course.id, title: course.title, status: 'archived', edit_revision: course.edit_revision,
          })
        : await courseService.deleteCourse(course.id);
      if (res?.ok && res.data?.success) {
        showToast(`${action} khóa học thành công.`, 'success');
        await loadCourses();
      } else {
        showToast(res?.data?.message || `Không thể ${action.toLowerCase()} khóa học.`, 'error');
        if (res?.status === 409 || res?.status === 404) await loadCourses();
      }
    } catch {
      showToast('Lỗi máy chủ', 'error');
    } finally {
      setPendingCourseId(null);
    }
  }

  return (
    <>
      <div className="page-header">
        <div className="breadcrumb">
          <Link to="/admin">Admin</Link> / <span>Quản lý Khóa học</span>
        </div>
        <h1 className="page-title">📚 Quản lý Khóa học</h1>
        <p className="page-subtitle">Thiết lập danh sách khóa học giảng dạy.</p>
      </div>

      <div className="catalog-management-tools">
        <input
          type="search"
          className="form-control"
          aria-label="Tìm khóa học"
          placeholder="Tìm tên khóa học..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <select className="form-control" aria-label="Lọc theo danh mục"
          value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}>
          <CategoryOptions categories={categories} />
        </select>
        <select className="form-control" aria-label="Lọc theo trạng thái"
          value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
          <option value="current">Chưa lưu trữ</option>
          <option value="archived">Lưu trữ</option>
          <option value="all">Tất cả trạng thái</option>
        </select>
        <button type="button" className="btn btn-primary" onClick={openCreateModal}>
          + Thêm Khóa học
        </button>
      </div>

      <div className="catalog-grid">
        {allCourses === null && <p className="catalog-list-message" role="status">Đang tải danh sách khóa học...</p>}
        {allCourses !== null && filtered.length === 0 && (
          <p className="catalog-list-message">Không tìm thấy khóa học nào.</p>
        )}
        {filtered.map((c) => (
          <CourseCard
            key={c.id}
            course={c}
            status={<CourseStatus status={c.status} />}
            teacherFallback="Chưa phân công"
            actions={(
              <>
                <button type="button" className="catalog-action" onClick={() => openEditModal(c)}>Sửa</button>
                <Link className="catalog-action" to={`/admin/courses/chapters?course_id=${c.id}`}>Xem nội dung</Link>
                <Link className="catalog-action" to={`/admin/payments?status=completed&course_id=${c.id}`}>Học viên đã mua</Link>
                {c.can_delete !== false ? (
                  <button type="button" className="catalog-action catalog-action-danger" disabled={pendingCourseId !== null}
                    onClick={() => removeCourse(c)}>
                    {pendingCourseId === c.id ? 'Đang xóa…' : 'Xóa'}
                  </button>
                ) : c.status !== 'archived' ? (
                  <button type="button" className="catalog-action" disabled={pendingCourseId !== null}
                    onClick={() => removeCourse(c)}>
                    {pendingCourseId === c.id ? 'Đang lưu trữ…' : 'Lưu trữ'}
                  </button>
                ) : null}
              </>
            )}
          >
            {c.audience && <p className="catalog-card-note">{c.audience}</p>}
            {c.can_delete === false && <p className="catalog-card-note">Khóa học có ghi danh hoặc giao dịch cần lưu.</p>}
          </CourseCard>
        ))}
      </div>

      {/* Hộp thoại thêm / sửa khóa học */}
      <Modal open={modalOpen} onClose={() => setModalOpen(false)}>
        <div
          className="card modal-panel"
          style={{ width: '100%', maxWidth: 460, margin: '1.5rem', animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)' }}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="card-header">
            <h3>{isEditing ? 'Cập nhật khóa học' : 'Thêm khóa học mới'}</h3>
            <button className="btn-icon" onClick={() => setModalOpen(false)}>
              ✕
            </button>
          </div>
          <div className="card-body">
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label className="form-label">Tên khóa học</label>
                <input
                  type="text"
                  className="form-control"
                  required
                  placeholder="Lập trình React JS"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Mô tả khóa học</label>
                <textarea
                  className="form-control"
                  rows={2}
                  placeholder="Mô tả tóm tắt..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>
              <CourseClassification form={form} setForm={setForm} categories={categories} required={!isEditing} />
              <div className="form-group">
                <label className="form-label">Thumbnail URL</label>
                <input
                  type="text"
                  className="form-control"
                  placeholder="https://images.unsplash.com/..."
                  value={form.thumbnail}
                  onChange={(e) => setForm({ ...form, thumbnail: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Giảng viên phụ trách</label>
                <select
                  className="form-control"
                  value={form.teacher_id}
                  onChange={(e) => setForm({ ...form, teacher_id: e.target.value })}
                >
                  {!form.teacher_id && <option value="">— Tôi (Admin) —</option>}
                  {form.teacher_id && !teachers.some((t) => String(t.id) === form.teacher_id) && (
                    <option value={form.teacher_id}>(Giữ nguyên người hiện tại)</option>
                  )}
                  {teachers.map((t) => (
                    <option key={t.id} value={String(t.id)}>
                      {t.fullname} — {t.email}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-2">
                <div className="form-group">
                  <label className="form-label">Giá (VNĐ)</label>
                  <input
                    type="number"
                    min="10000"
                    max="99999999"
                    step="1"
                    required={form.status === 'published'}
                    className="form-control"
                    placeholder="Ví dụ 249000"
                    value={form.price}
                    onChange={(e) => setForm({ ...form, price: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Trạng thái</label>
                  <select
                    className="form-control"
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value })}
                  >
                    <option value="published">Đã xuất bản</option>
                    <option value="draft">Bản nháp</option>
                    <option value="archived">Lưu trữ</option>
                  </select>
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '1rem' }}>
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)}>
                  Hủy
                </button>
                <button type="submit" className="btn btn-primary btn-sm">
                  Lưu lại
                </button>
              </div>
            </form>
          </div>
        </div>
      </Modal>
    </>
  );
}
