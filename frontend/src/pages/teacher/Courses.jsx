import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import CourseClassification, { CategoryOptions } from '../../components/common/CourseClassification';
import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { useToast } from '../../hooks/useToast';
import { useConfirm } from '../../hooks/useConfirm';
import { courseService } from '../../services/courseService';
import { enrollmentService } from '../../services/enrollmentService';
import Modal from '../../components/common/Modal.jsx';
import { uploadFile } from '../../services/uploadService';
import CourseCard, { CourseStatus } from '../../components/common/CourseCard.jsx';

const emptyForm = { category_id: '', audience: '', level: 'beginner', title: '', description: '', thumbnail: '', status: 'draft' };

/** Trang quản lý khóa học của giảng viên: thêm, sửa, xóa khóa học */
export default function TeacherCourses() {
  const { user } = useAuth();
  const catalogRevision = useCatalogRevision();
  const { showToast } = useToast();
  const confirm = useConfirm();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [teacherCourses, setTeacherCourses] = useState([]);
  const [enrollments, setEnrollments] = useState([]);

  const [search, setSearch] = useState('');
  const [categories, setCategories] = useState([]);
  const [categoryFilter, setCategoryFilter] = useState('');
  useEffect(() => {
    let active = true;
    courseService.getCategories().then(response => {
      if (active && response.ok && response.data.success) setCategories(response.data.data);
    }).catch(() => {
      if (active) showToast('Không tải được danh mục khóa học.', 'error');
    });
    return () => { active = false; };
  }, [showToast, catalogRevision]);
  const [statusFilter, setStatusFilter] = useState('all');

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);
  const [thumbUploading, setThumbUploading] = useState(false);
  const [thumbPct, setThumbPct] = useState(0);

  // Tải ảnh bìa khóa học lên server (hiện % tiến trình), xong thì điền URL ảnh vào form
  async function handleThumbUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    e.target.value = '';
    setThumbUploading(true);
    setThumbPct(0);
    try {
      const res = await uploadFile(file, 'image', (pct) => setThumbPct(pct));
      if (res?.data?.success && res.data?.url) {
        setForm((prev) => ({ ...prev, thumbnail: res.data.url }));
        showToast('Upload ảnh thành công!', 'success');
      } else {
        showToast(res?.data?.message || 'Upload thất bại.', 'error');
      }
    } catch {
      showToast('Lỗi kết nối khi upload ảnh.', 'error');
    } finally {
      setThumbUploading(false);
      setThumbPct(0);
    }
  }

  // Tải khóa học của giảng viên (admin thấy tất cả) + danh sách ghi danh để đếm học viên mỗi khóa
  async function loadData() {
    setLoading(true);
    const [coursesRes, enrollRes] = await Promise.all([courseService.getCourses(), enrollmentService.getEnrollments()]);
    const allCourses = coursesRes?.ok ? coursesRes.data.data || [] : [];
    setTeacherCourses(allCourses.filter((c) => c.teacher_id === user?.id || user?.role === 'admin'));
    setEnrollments(enrollRes?.ok ? enrollRes.data.data || [] : []);
    setLoading(false);
  }

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, catalogRevision]);

  // Lọc khóa học theo ô tìm kiếm
  const filteredCourses = useMemo(() => {
    let list = teacherCourses;
    const q = search.toLowerCase().trim();
    if (q) list = list.filter(c => [c.title, c.category_name, c.audience].some(value => value?.toLowerCase().includes(q)));
    if (categoryFilter) list = list.filter(c => String(c.category_id) === categoryFilter);
    if (statusFilter !== 'all') list = list.filter((c) => c.status === statusFilter);
    return list;
  }, [teacherCourses, search, statusFilter, categoryFilter]);

  // Mở form thêm khóa học
  function openCreateModal() {
    setEditingId(null);
    setForm(emptyForm);
    setModalOpen(true);
  }

  // Mở form sửa với dữ liệu khóa học hiện tại
  function openEditModal(c) {
    setEditingId(c.id);
    setForm({
      title: c.title || '',
      edit_revision: c.edit_revision,
      description: c.description || '',
      thumbnail: c.thumbnail || '',
      status: c.status || 'published',
      category_id: String(c.category_id ?? ''),
      audience: c.audience || '',
      level: c.level || 'beginner',
    });
    setModalOpen(true);
  }

  // Lưu khóa học: có id thì cập nhật, không thì tạo mới
  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    const payload = {
      title: form.title.trim(),
      description: form.description.trim(),
      thumbnail: form.thumbnail.trim(),
      status: form.status,
      category_id: form.category_id ? Number(form.category_id) : null,
      audience: form.audience.trim(),
      level: form.level,
    };
    const res = editingId
      ? await courseService.updateCourse({ id: Number(editingId), edit_revision: form.edit_revision, ...payload })
      : await courseService.createCourse(payload);
    setSaving(false);

    if (res?.ok && res.data?.success) {
      showToast(editingId ? 'Cập nhật khóa học thành công!' : 'Tạo khóa học thành công!', 'success');
      setModalOpen(false);
      loadData();
    } else {
      showToast(res?.data?.message || 'Lỗi thao tác.', 'error');
    }
  }

  // Xóa khóa học (backend từ chối nếu đã có học viên / giao dịch)
  async function handleDelete(id) {
    const ok = await confirm(
      'Xóa vĩnh viễn khóa học này cùng toàn bộ chương và bài học? (Khóa đã có học viên hoặc giao dịch sẽ không xóa được — hãy chuyển sang "Lưu trữ".)',
      { title: 'Xóa khóa học', confirmLabel: 'Xóa', tone: 'danger' },
    );
    if (!ok) return;
    const res = await courseService.deleteCourse(id);
    if (res?.ok) {
      showToast('Xóa khóa học thành công!', 'success');
      loadData();
    } else {
      showToast(res?.data?.message || 'Không thể xóa khóa học.', 'error');
    }
  }

  // Chuyển sang trang quản lý chương của khóa học
  function manageCourseChapters(courseId) {
    navigate(`/teacher/chapters?course_id=${courseId}`);
  }

  return (
    <>
      <div className="page-header">
        <h1 className="page-title">📚 Khóa học của tôi</h1>
        <p className="page-subtitle">Quản lý thông tin chi tiết, trạng thái kích hoạt khóa học.</p>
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
        <select
          className="form-control"
          aria-label="Lọc theo trạng thái"
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
        >
          <option value="all">Tất cả trạng thái</option>
          <option value="published">Đã xuất bản</option>
          <option value="draft">Bản nháp</option>
          <option value="archived">Lưu trữ</option>
        </select>
        <button type="button" className="btn btn-primary" onClick={openCreateModal}>
          + Thêm Khóa học
        </button>
      </div>

      <div className="catalog-grid">
        {loading && <p className="catalog-list-message" role="status">Đang tải danh sách khóa học...</p>}
        {!loading && filteredCourses.length === 0 && (
          <p className="catalog-list-message">Không tìm thấy khóa học nào.</p>
        )}
        {!loading && filteredCourses.map((c) => {
          const courseEnrolled = enrollments.filter((e) => e.course_id === c.id);
          const avgProgress = courseEnrolled.length > 0
            ? Math.round(courseEnrolled.reduce((sum, e) => {
                const total = Number(e.total_lessons || 0);
                const completed = Number(e.completed_lessons || 0);
                return sum + (total > 0 ? (completed / total) * 100 : 0);
              }, 0) / courseEnrolled.length)
            : 0;

          return (
            <CourseCard
              key={c.id}
              course={c}
              status={<CourseStatus status={c.status} />}
              teacherFallback="Chưa phân công"
              actions={(
                <>
                  <button type="button" className="catalog-action" onClick={() => openEditModal(c)}>Sửa</button>
                  <button type="button" className="catalog-action catalog-action-danger" onClick={() => handleDelete(c.id)}>Xóa</button>
                  <button type="button" className="catalog-action catalog-action-primary" onClick={() => manageCourseChapters(c.id)}>
                    Quản lý
                  </button>
                </>
              )}
            >
              {c.audience && <p className="catalog-card-note">{c.audience}</p>}
              <p className="catalog-card-note catalog-card-description">{c.description || 'Chưa có mô tả ngắn...'}</p>
              <div className="catalog-card-metrics">
                <span>{courseEnrolled.length} học viên</span>
                <span>Tiến độ trung bình {avgProgress}%</span>
              </div>
              <div className="course-progress-bar" role="progressbar" aria-label="Tiến độ trung bình"
                aria-valuenow={avgProgress} aria-valuemin={0} aria-valuemax={100}>
                <div className="course-progress-fill" style={{ width: `${avgProgress}%` }} />
              </div>
            </CourseCard>
          );
        })}
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)}>
        <div
          className="card modal-panel"
          style={{ width: '100%', maxWidth: 480, margin: '1.5rem', animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)' }}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="card-header">
            <h3>{editingId ? 'Chỉnh sửa khóa học' : 'Tạo khóa học mới'}</h3>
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
                  placeholder="Lập trình React JS nâng cao"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Mô tả ngắn</label>
                <textarea
                  className="form-control"
                  rows={3}
                  required
                  placeholder="Mô tả tóm tắt nội dung..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>
              <CourseClassification form={form} setForm={setForm} categories={categories} required={!editingId} />
              <div className="form-group">
                <label className="form-label">Thumbnail URL</label>
                {/* Preview */}
                {form.thumbnail && (
                  <div style={{ marginBottom: '0.5rem', borderRadius: 8, overflow: 'hidden', height: 100, background: '#1e293b', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <img src={form.thumbnail} alt="preview" style={{ maxHeight: '100%', maxWidth: '100%', objectFit: 'cover', width: '100%' }} />
                  </div>
                )}
                <input
                  type="text"
                  className="form-control"
                  placeholder="https://images.unsplash.com/..."
                  value={form.thumbnail}
                  onChange={(e) => setForm({ ...form, thumbnail: e.target.value })}
                />
                {/* Upload từ máy */}
                <div style={{ marginTop: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <label
                    style={{
                      display: 'inline-flex', alignItems: 'center', gap: '0.4rem',
                      padding: '0.3rem 0.75rem', borderRadius: 6, cursor: 'pointer',
                      background: 'var(--surface-2,#1e293b)', border: '1px solid var(--border,#334155)',
                      fontSize: '0.8rem', color: 'var(--text-muted)', whiteSpace: 'nowrap',
                      opacity: thumbUploading ? 0.5 : 1,
                      pointerEvents: thumbUploading ? 'none' : 'auto',
                    }}
                  >
                    🖼️ Chọn ảnh từ máy
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/gif,image/webp"
                      style={{ display: 'none' }}
                      onChange={handleThumbUpload}
                    />
                  </label>
                  {thumbUploading && (
                    <div style={{ flex: 1, height: 6, background: 'var(--border,#334155)', borderRadius: 99, overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${thumbPct}%`, background: 'var(--primary)', transition: 'width 0.2s' }} />
                    </div>
                  )}
                  {thumbUploading && (
                    <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', flexShrink: 0 }}>{thumbPct}%</span>
                  )}
                </div>
              </div>
              <div className="form-group">
                  <label className="form-label">Trạng thái</label>
                  <select className="form-control" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                    <option value="published">Đã xuất bản</option>
                    <option value="draft">Bản nháp — chỉ bạn thấy</option>
                    <option value="archived">Lưu trữ — ngừng nhận học viên mới</option>
                  </select>
                  <small>Quản trị viên cần đặt giá trước khi khóa học được xuất bản.</small>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '1.5rem' }}>
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)}>
                  Hủy
                </button>
                <button type="submit" className="btn btn-primary btn-sm" disabled={saving}>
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
