import { useEffect, useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import { useToast } from '../../hooks/useToast';
import { useConfirm } from '../../hooks/useConfirm';
import { courseService } from '../../services/courseService';
import { chapterService } from '../../services/chapterService';
import { lessonService } from '../../services/lessonService';
import { uploadFile } from '../../services/uploadService';
import Modal from '../../components/common/Modal.jsx';
import LessonPreviewModal from '../../components/teacher/LessonPreviewModal.jsx';
import { videoTime } from '../../utils/videoDuration';

const emptyForm = { title: '', description: '', video_url: '', document_url: '', order_index: '0', duration_min: '0', duration_sec: '0', status: 'published', youtube_urls: '' };

function durationFields(seconds) {
  return { duration_min: String(Math.floor(seconds / 60)), duration_sec: String(seconds % 60) };
}

function readDuration(file) {
  const video = document.createElement('video');
  const url = URL.createObjectURL(file);
  video.preload = 'metadata';
  return new Promise(resolve => {
    const timeout = setTimeout(() => resolve(0), 8000);
    video.onloadedmetadata = () => {
      clearTimeout(timeout);
      resolve(Number.isFinite(video.duration) ? Math.floor(video.duration) : 0);
    };
    video.onerror = () => {
      clearTimeout(timeout);
      resolve(0);
    };
    video.src = url;
  }).finally(() => URL.revokeObjectURL(url));
}

/**
 * Trang quản lý bài học của giảng viên: chọn khóa học rồi chọn chương,
 * bảng bên dưới hiện bài học của chương đó để thêm/sửa/xóa.
 */
export default function TeacherLessons() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const confirm = useConfirm();

  const [teacherCourses, setTeacherCourses] = useState([]);
  const [selectedCourseId, setSelectedCourseId] = useState('');
  const catalogRevision = useCatalogRevision();
  const contentRevision = useCatalogRevision(selectedCourseId);
  const [chapters, setChapters] = useState([]);
  const [selectedChapterId, setSelectedChapterId] = useState('');
  const [reload, setReload] = useState(0);
  const [lessons, setLessons] = useState(null); // null = loading / chưa chọn chương

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [saving, setSaving] = useState(false);

  const [previewLesson, setPreviewLesson] = useState(null);
  const [previewOpen, setPreviewOpen] = useState(false);

  // Upload state: { video: {pct, uploading}, document: {pct, uploading} }
  const [uploadState, setUploadState] = useState({ video: { pct: 0, uploading: false }, document: { pct: 0, uploading: false } });

  // Tải file video / PDF lên server (hiện % tiến trình); xong thì điền URL trả về vào ô tương ứng của form
  async function handleFileUpload(e, type) {
    const file = e.target.files?.[0];
    if (!file) return;
    e.target.value = ''; // reset input
    setUploadState((prev) => ({ ...prev, [type]: { pct: 0, uploading: true } }));
    try {
      const res = await uploadFile(file, type, (pct) =>
        setUploadState((prev) => ({ ...prev, [type]: { pct, uploading: true } }))
      );
      if (res?.data?.success && res.data?.url) {
        const field = type === 'video' ? 'video_url' : 'document_url';
        const seconds = type === 'video' ? await readDuration(file) : null;
        setForm((prev) => ({ ...prev, [field]: res.data.url, ...(seconds === null ? {} : durationFields(seconds)) }));
        if (seconds === 0) showToast('Đã tải video lên. Hãy nhập thời lượng vì trình duyệt không đọc được thông tin tệp.', 'info');
        else showToast('Upload thành công!', 'success');
      } else {
        showToast(res?.data?.message || 'Upload thất bại.', 'error');
      }
    } catch {
      showToast('Lỗi kết nối khi upload file.', 'error');
    } finally {
      setUploadState((prev) => ({ ...prev, [type]: { pct: 0, uploading: false } }));
    }
  }

  // Load khóa học của giảng viên — ô chọn mặc định chọn khóa học đầu tiên (không có lựa chọn rỗng)
  useEffect(() => {
    let cancelled = false;
    async function loadCourses() {
      const res = await courseService.getCourses();
      const allCourses = res?.ok ? res.data.data || [] : [];
      const mine = allCourses.filter((c) => c.teacher_id === user?.id || user?.role === 'admin');
      if (cancelled) return;
      setTeacherCourses(mine);
      setSelectedCourseId(current => mine.some(c => String(c.id) === current) ? current : mine.length ? String(mine[0].id) : '');
    }
    loadCourses();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, catalogRevision]);

  // onLessonCourseChange(): tải danh sách chương của khóa học đã chọn, mặc định chọn chương đầu tiên
  useEffect(() => {
    let cancelled = false;
    async function loadChapters() {
      if (!selectedCourseId) {
        setChapters([]);
        setSelectedChapterId('');
        return;
      }
      const res = await chapterService.getChapters(Number(selectedCourseId));
      const list = res?.ok ? res.data.data || [] : [];
      if (cancelled) return;
      setChapters(list);
      setSelectedChapterId(current => list.some(ch => String(ch.id) === current) ? current : list.length ? String(list[0].id) : '');
    }
    loadChapters();
    return () => {
      cancelled = true;
    };
  }, [selectedCourseId, contentRevision]);

  useEffect(() => {
    setLessons(null);
  }, [selectedChapterId]);

  useEffect(() => {
    let active = true;
    if (selectedChapterId) {
      lessonService.getLessons(Number(selectedChapterId)).then(res => {
        if (active) setLessons(res?.ok ? res.data.data || [] : []);
      });
    }
    return () => { active = false; };
  }, [selectedChapterId, contentRevision, reload]);

  // Mở form thêm bài học (phải chọn chương trước)
  function openCreateModal() {
    if (!selectedChapterId) {
      showToast('Vui lòng chọn chương học trước!', 'error');
      return;
    }
    setEditingId(null);
    setForm(emptyForm);
    setModalOpen(true);
  }

  // Mở form sửa với dữ liệu bài học (đổi thời lượng từ giây sang phút để hiển thị)
  function openEditModal(l) {
    setEditingId(l.id);
    setForm({
      title: l.title || '',
      status: l.status,
      edit_revision: l.edit_revision,
      youtube_urls: (l.youtube_videos || []).map(video =>
        `https://www.youtube.com/watch?v=${video.id}${video.start ? `&t=${video.start}s` : ''}`
      ).join('\n'),
      description: l.description || '',
      video_url: l.video_url || '',
      document_url: l.document_url || '',
      order_index: String(l.order_index ?? 0),
      ...durationFields(l.duration || 0),
    });
    setModalOpen(true);
  }

  // Lưu bài học: có editingId thì cập nhật, không thì tạo mới trong chương đang chọn
  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    const payload = {
      chapter_id: Number(selectedChapterId),
      status: form.status,
      youtube_urls: form.youtube_urls.split(/\r?\n/).map(url => url.trim()).filter(Boolean),
      title: form.title.trim(),
      description: form.description.trim(),
      video_url: form.video_url.trim(),
      document_url: form.document_url.trim(),
      order_index: Number(form.order_index || 0),
      duration: form.video_url.trim() ? Number(form.duration_min) * 60 + Number(form.duration_sec) : 0,
    };
    const res = editingId
      ? await lessonService.updateLesson({ id: Number(editingId), edit_revision: form.edit_revision, ...payload })
      : await lessonService.createLesson(payload);
    setSaving(false);

    if (res?.ok && res.data?.success) {
      showToast(editingId ? 'Cập nhật bài học thành công!' : 'Tạo bài học thành công!', 'success');
      setModalOpen(false);
      setReload(count => count + 1);
    } else {
      showToast(res?.data?.message || 'Có lỗi xảy ra.', 'error');
    }
  }

  // Xóa bài học (có xác nhận)
  async function handleDelete(id) {
    const ok = await confirm('Xóa bài giảng này? Tiến độ học của học viên với bài này cũng sẽ bị xóa vĩnh viễn.', {
      title: 'Xóa bài giảng', confirmLabel: 'Xóa', tone: 'danger',
    });
    if (!ok) return;
    const res = await lessonService.deleteLesson(id);
    if (res?.ok) {
      showToast('Đã xóa bài học!', 'success');
      setReload(count => count + 1);
    } else {
      showToast(res?.data?.message || 'Không thể xóa.', 'error');
    }
  }

  // Xem trước bài học trong hộp thoại (như học viên sẽ thấy)
  async function handlePreview(id) {
    const res = await lessonService.getLesson(id);
    const lesson = res?.ok ? res.data.data : null;
    if (!lesson) {
      showToast('Không tìm thấy thông tin bài học', 'error');
      return;
    }
    setPreviewLesson(lesson);
    setPreviewOpen(true);
  }

  return (
    <>
      <div className="page-header">
        <h1 className="page-title">🎥 Quản lý Bài học</h1>
        <p className="page-subtitle">Cập nhật tài liệu, video bài giảng cho từng chương học.</p>
      </div>

      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <div className="card-body" style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <div style={{ flex: 1, minWidth: 200 }}>
            <label className="form-label">Chọn Khóa học:</label>
            <select className="form-control" value={selectedCourseId} onChange={(e) => setSelectedCourseId(e.target.value)}>
              {teacherCourses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>
          </div>
          <div style={{ flex: 1, minWidth: 200 }}>
            <label className="form-label">Chọn Chương học:</label>
            <select className="form-control" value={selectedChapterId} onChange={(e) => setSelectedChapterId(e.target.value)}>
              {chapters.length === 0 && <option value="">(Chưa có chương học)</option>}
              {chapters.map((ch) => (
                <option key={ch.id} value={ch.id}>
                  {ch.chapter_name}
                </option>
              ))}
            </select>
          </div>
          <button className="btn btn-primary" onClick={openCreateModal}>
            + Thêm Bài học mới
          </button>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>🎥 Danh sách bài giảng</h3>
        </div>
        <div className="card-body" style={{ padding: 0 }}>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>STT</th>
                  <th>Tên bài học</th>
                  <th>Video URL</th>
                  <th>Tài liệu PDF</th>
                  <th>Truy cập</th>
                  <th>Ngày tạo</th>
                  <th style={{ textAlign: 'right' }}>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {!selectedChapterId && (
                  <tr>
                    <td colSpan={7} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                      Vui lòng chọn hoặc thêm chương học trước.
                    </td>
                  </tr>
                )}
                {selectedChapterId && lessons === null && (
                  <tr>
                    <td colSpan={7} style={{ textAlign: 'center', padding: '2rem' }}>
                      <span
                        className="spinner"
                        style={{ width: 20, height: 20, border: '2px solid rgba(255,255,255,.3)', borderTopColor: 'var(--primary)' }}
                      ></span>{' '}
                      Đang tải bài giảng...
                    </td>
                  </tr>
                )}
                {selectedChapterId && lessons !== null && lessons.length === 0 && (
                  <tr>
                    <td colSpan={7} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                      Chưa có bài học nào trong chương này. Bấm nút Thêm Bài học phía trên để bắt đầu.
                    </td>
                  </tr>
                )}
                {selectedChapterId &&
                  lessons !== null &&
                  lessons.map((l, i) => (
                    <tr key={l.id}>
                      <td>
                        <strong>{i + 1}</strong>
                      </td>
                      <td>
                        <strong className="teacher-lesson-title" title={l.title}>{l.title}</strong>
                        {l.video_url && videoTime(l.duration) && <small>Video · {videoTime(l.duration)}</small>}
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', maxWidth: 250, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                          {l.description || '—'}
                        </div>
                      </td>
                      <td>
                        <span style={{ fontSize: '0.8rem', fontFamily: 'monospace', color: 'var(--primary)' }}>
                          {l.youtube_videos?.length ? `${l.youtube_videos.length} video YouTube` : l.video_url || 'Chưa upload'}
                        </span>
                      </td>
                      <td>
                        <span style={{ fontSize: '0.8rem', color: 'var(--accent)' }}>{l.document_url ? '📎 Xem PDF' : 'Trống'}</span>
                      </td>
                      <td>
                        <span className="badge badge-primary" style={{ whiteSpace: 'nowrap' }}>
                          {l.status === 'published' ? 'Đã xuất bản' : 'Bản nháp'}
                        </span>
                      </td>
                      <td>
                        {l.created_at
                          ? new Date(String(l.created_at).replace(' ', 'T')).toLocaleDateString('vi-VN')
                          : '—'}
                      </td>
                      <td style={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
                        <div style={{ display: 'inline-flex', gap: '0.25rem', justifyContent: 'flex-end', alignItems: 'center' }}>
                          <button className="btn btn-outline btn-sm" style={{ padding: '0.25rem 0.5rem' }} onClick={() => handlePreview(l.id)}>
                            Xem trước
                          </button>
                          <button className="btn btn-ghost btn-sm" style={{ padding: '0.25rem 0.5rem' }} onClick={() => openEditModal(l)}>
                            ✏️
                          </button>
                          <button className="btn btn-ghost btn-sm" style={{ padding: '0.25rem 0.5rem', color: 'var(--danger)' }} onClick={() => handleDelete(l.id)}>
                            ✕
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)}>
        <div
          className="card modal-panel"
          style={{ width: '100%', maxWidth: 560, margin: '1.5rem', animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)' }}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="card-header">
            <h3>{editingId ? 'Sửa bài học' : 'Tạo bài học mới'}</h3>
            <button className="btn-icon" onClick={() => setModalOpen(false)}>
              ✕
            </button>
          </div>
          <div className="card-body">
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label className="form-label">Tên bài học</label>
                <input
                  type="text"
                  className="form-control"
                  required
                  placeholder="Bài 1: Cài đặt môi trường Dev"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Mô tả bài học</label>
                <textarea
                  className="form-control"
                  rows={2}
                  placeholder="Nội dung tóm tắt bài giảng..."
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="lesson-status">Trạng thái bài học</label>
                <select id="lesson-status" className="form-control" value={form.status}
                  onChange={e => setForm({ ...form, status: e.target.value })}>
                  <option value="published">Đã xuất bản</option>
                  <option value="draft">Bản nháp</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="lesson-youtube">Video bài giảng YouTube</label>
                <textarea id="lesson-youtube" className="form-control" rows={2} value={form.youtube_urls}
                  placeholder="Mỗi dòng một liên kết, theo thứ tự phát"
                  onChange={e => setForm({ ...form, youtube_urls: e.target.value })} />
              </div>
              <div className="grid grid-2">
                <div className="form-group">
                  <label className="form-label">Video bổ sung hoặc tệp tải lên</label>
                  <div style={{ display: 'flex', gap: '0.4rem' }}>
                    <input
                      type="text"
                      className="form-control"
                      placeholder="URL hoặc chọn file"
                      value={form.video_url}
                      onChange={(e) => setForm({ ...form, video_url: e.target.value })}
                      style={{ flex: 1, minWidth: 0 }}
                    />
                    <label
                      title="Chọn video từ máy"
                      style={{
                        display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                        width: 42, flexShrink: 0, borderRadius: 'var(--radius)', cursor: 'pointer',
                        background: 'var(--surface-2,#1e293b)', border: '1.5px solid var(--border,#334155)',
                        fontSize: '1rem',
                        opacity: uploadState.video.uploading ? 0.5 : 1,
                        pointerEvents: uploadState.video.uploading ? 'none' : 'auto',
                      }}
                    >
                      🎬
                      <input
                        type="file"
                        accept="video/mp4,video/webm,video/ogg,video/quicktime,.mkv"
                        style={{ display: 'none' }}
                        onChange={(e) => handleFileUpload(e, 'video')}
                      />
                    </label>
                  </div>
                  {uploadState.video.uploading && (
                    <div style={{ marginTop: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <div style={{ flex: 1, height: 6, background: 'var(--border,#334155)', borderRadius: 99, overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${uploadState.video.pct}%`, background: 'var(--primary)', transition: 'width 0.2s' }} />
                      </div>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', flexShrink: 0 }}>{uploadState.video.pct}%</span>
                    </div>
                  )}
                </div>
                <div className="form-group">
                  <label className="form-label">Tài liệu PDF</label>
                  <div style={{ display: 'flex', gap: '0.4rem' }}>
                    <input
                      type="text"
                      className="form-control"
                      placeholder="URL hoặc chọn file"
                      value={form.document_url}
                      onChange={(e) => setForm({ ...form, document_url: e.target.value })}
                      style={{ flex: 1, minWidth: 0 }}
                    />
                    <label
                      title="Chọn PDF từ máy"
                      style={{
                        display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
                        width: 42, flexShrink: 0, borderRadius: 'var(--radius)', cursor: 'pointer',
                        background: 'var(--surface-2,#1e293b)', border: '1.5px solid var(--border,#334155)',
                        fontSize: '1rem',
                        opacity: uploadState.document.uploading ? 0.5 : 1,
                        pointerEvents: uploadState.document.uploading ? 'none' : 'auto',
                      }}
                    >
                      📄
                      <input
                        type="file"
                        accept="application/pdf,.pdf"
                        style={{ display: 'none' }}
                        onChange={(e) => handleFileUpload(e, 'document')}
                      />
                    </label>
                  </div>
                  {uploadState.document.uploading && (
                    <div style={{ marginTop: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <div style={{ flex: 1, height: 6, background: 'var(--border,#334155)', borderRadius: 99, overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${uploadState.document.pct}%`, background: 'var(--accent)', transition: 'width 0.2s' }} />
                      </div>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', flexShrink: 0 }}>{uploadState.document.pct}%</span>
                    </div>
                  )}
                </div>
              </div>
              <div className="grid grid-2">
                <div className="form-group">
                  <label className="form-label">Thứ tự trong chương</label>
                  <input
                    type="number"
                    min="0"
                    className="form-control"
                    value={form.order_index}
                    onChange={(e) => setForm({ ...form, order_index: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <span className="form-label">Thời lượng video</span>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                    <input aria-label="Phút" type="number" min="0" className="form-control"
                      value={form.duration_min} onChange={e => setForm({ ...form, duration_min: e.target.value })} />
                    <small>phút</small>
                    <input aria-label="Giây" type="number" min="0" max="59" className="form-control"
                      value={form.duration_sec} onChange={e => setForm({ ...form, duration_sec: e.target.value })} />
                    <small>giây</small>
                  </div>
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => setModalOpen(false)}>
                  Hủy
                </button>
                <button type="submit" className="btn btn-primary btn-sm" disabled={saving || uploadState.video.uploading || uploadState.document.uploading}>
                  Lưu bài học
                </button>
              </div>
            </form>
          </div>
        </div>
      </Modal>

      <LessonPreviewModal open={previewOpen} onClose={() => setPreviewOpen(false)} lesson={previewLesson} courseId={selectedCourseId} />
    </>
  );
}
