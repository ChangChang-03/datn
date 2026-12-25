import { useEffect, useMemo, useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { userService } from '../../services/userService';
import { useToast } from '../../hooks/useToast';
import { useConfirm } from '../../hooks/useConfirm';
import Modal from '../../components/common/Modal.jsx';
import { ROLE_LABELS, USER_MANAGEMENT_LABEL } from '../../components/admin/labels';

/** Chữ hiển thị trong avatar ở mỗi dòng: 2 ký tự đầu của từ cuối trong họ tên, in hoa */
function rowInitials(fullname) {
  return fullname ? fullname.split(' ').pop().slice(0, 2).toUpperCase() : 'U';
}

// Màu nhãn vai trò: admin đỏ, giảng viên xanh lá, học viên xanh dương
function roleBadgeClass(role) {
  return role === 'admin' ? 'badge-danger' : role === 'teacher' ? 'badge-success' : 'badge-primary';
}

// Tiêu đề trang theo tab đang xem (giảng viên / học viên / tất cả)
const TITLE_BY_FILTER = {
  teacher: '👨‍🏫 Quản lý giảng viên',
  student: '🎒 Quản lý học viên',
};
const DEFAULT_TITLE = `👥 ${USER_MANAGEMENT_LABEL}`;

// Các tab quản lý người dùng
const USER_TABS = [
  { to: '/admin/users', label: '👥 Tất cả', role: null },
  { to: '/admin/users/teachers', label: `👨‍🏫 ${ROLE_LABELS.teacher}`, role: 'teacher' },
  { to: '/admin/users/students', label: `🎒 ${ROLE_LABELS.student}`, role: 'student' },
];

// Giá trị rỗng của form thêm/sửa người dùng
const emptyForm = { id: '', fullname: '', email: '', password: '', role: 'student' };

/**
 * Trang quản lý người dùng của admin — dùng chung cho 3 mục menu: tất cả người dùng,
 * giảng viên và học viên, phân biệt qua prop roleFilter (null = tất cả, 'teacher'/'student' = lọc theo vai trò).
 *
 * @param {{ roleFilter: null | 'teacher' | 'student' }} props
 */
export default function AdminUsers({ roleFilter }) {
  const { showToast } = useToast();
  const confirm = useConfirm();
  const [allUsers, setAllUsers] = useState(null); // null = đang tải
  const [search, setSearch] = useState('');
  const [roleSelect, setRoleSelect] = useState('all');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const isEditing = !!form.id;

  // Tải danh sách người dùng từ API (lỗi thì hiển thị danh sách rỗng)
  async function loadUsers() {
    const res = await userService.getUsers();
    if (res?.ok && res.data?.success) {
      setAllUsers(res.data.data || []);
    } else {
      setAllUsers([]);
    }
  }

  useEffect(() => {
    loadUsers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Lọc danh sách theo vai trò và ô tìm kiếm (tên hoặc email); chỉ tính lại khi dữ liệu / bộ lọc đổi
  const filtered = useMemo(() => {
    let list = allUsers || [];
    // roleFilter (từ route /admin/teachers, /admin/students) luôn thắng; ngược lại
    // (tab /admin/users chung) thì dùng select role trong trang, như filterUsersList() gốc.
    const effectiveRole = roleFilter || (roleSelect !== 'all' ? roleSelect : null);
    if (effectiveRole) {
      list = list.filter((u) => u.role === effectiveRole);
    }
    const q = search.toLowerCase().trim();
    if (q) {
      list = list.filter((u) => u.fullname.toLowerCase().includes(q) || u.email.toLowerCase().includes(q));
    }
    return list;
  }, [allUsers, roleFilter, roleSelect, search]);

  // Đếm số user theo vai trò để hiện trên tab
  const countByRole = useMemo(() => {
    const list = allUsers || [];
    return {
      all: list.length,
      teacher: list.filter((u) => u.role === 'teacher').length,
      student: list.filter((u) => u.role === 'student').length,
    };
  }, [allUsers]);

  const pageTitle = TITLE_BY_FILTER[roleFilter] || DEFAULT_TITLE;

  // Mở form thêm mới; vai trò mặc định theo tab đang đứng
  function openCreateModal() {
    setForm({ ...emptyForm, role: roleFilter || 'student' });
    setModalOpen(true);
  }

  // Mở form sửa với dữ liệu người dùng; để trống mật khẩu = không đổi mật khẩu
  function openEditModal(u) {
    setForm({ id: u.id, fullname: u.fullname, email: u.email, password: '', role: u.role });
    setModalOpen(true);
  }

  // Lưu form: có id thì cập nhật (chỉ gửi mật khẩu nếu admin nhập mật khẩu mới), không thì tạo mới
  async function handleSubmit(e) {
    e.preventDefault();
    const fullname = form.fullname.trim();
    const email = form.email.trim();
    const password = form.password.trim();
    const role = form.role;

    try {
      const res = isEditing
        ? await userService.updateUser({ id: form.id, fullname, email, role, ...(password ? { password } : {}) })
        : await userService.createUser({ fullname, email, password, role });

      if (res?.ok && res.data?.success) {
        showToast(res.data.message || 'Thực hiện thành công', 'success');
        setModalOpen(false);
        loadUsers();
      } else {
        showToast(res?.data?.message || 'Có lỗi xảy ra', 'error');
      }
    } catch {
      showToast('Không thể kết nối máy chủ.', 'error');
    }
  }

  // Khóa / mở khóa tài khoản (có hỏi xác nhận trước)
  async function handleToggleActive(u) {
    const locking = !!u.is_active;
    const msg = locking
      ? `Khóa tài khoản "${u.fullname}"? Người này sẽ bị đăng xuất và không thể đăng nhập lại.`
      : `Mở khóa tài khoản "${u.fullname}"?`;
    const ok = await confirm(msg, {
      title: locking ? 'Khóa tài khoản' : 'Mở khóa tài khoản',
      confirmLabel: locking ? 'Khóa tài khoản' : 'Mở khóa',
      tone: locking ? 'danger' : 'default',
    });
    if (!ok) return;
    try {
      const res = await userService.setUserStatus(u.id, !locking);
      if (res?.ok && res.data?.success) {
        showToast(res.data.message, 'success');
        loadUsers();
      } else {
        showToast(res?.data?.message || 'Có lỗi xảy ra', 'error');
      }
    } catch {
      showToast('Lỗi kết nối máy chủ', 'error');
    }
  }

  // Xóa tài khoản; backend từ chối nếu tài khoản đã có dữ liệu
  async function handleDelete(id) {
    const ok = await confirm('Xóa vĩnh viễn người dùng này? (Chỉ xóa được tài khoản chưa có dữ liệu học tập / khóa học / thanh toán)', {
      title: 'Xóa người dùng', confirmLabel: 'Xóa', tone: 'danger',
    });
    if (!ok) return;
    try {
      const res = await userService.deleteUser(id);
      if (res?.ok && res.data?.success) {
        showToast('Xóa người dùng thành công!', 'success');
        loadUsers();
      } else {
        showToast(res?.data?.message || 'Có lỗi xảy ra', 'error');
      }
    } catch {
      showToast('Lỗi kết nối máy chủ', 'error');
    }
  }

  return (
    <>
      <div className="page-header">
        <div className="breadcrumb">
          <Link to="/admin">Admin</Link> /{' '}
          {roleFilter ? (
            <>
              <Link to="/admin/users">{USER_MANAGEMENT_LABEL}</Link> / <span>{ROLE_LABELS[roleFilter]}</span>
            </>
          ) : (
            <span>{USER_MANAGEMENT_LABEL}</span>
          )}
        </div>
        <h1 className="page-title">{pageTitle}</h1>
        <p className="page-subtitle">
          {roleFilter === 'teacher'
            ? 'Quản trị viên tạo tài khoản giảng viên và cấp thông tin đăng nhập. Giảng viên đổi mật khẩu tại Hồ sơ cá nhân.'
            : 'Xem danh sách, phân quyền và chỉnh sửa thông tin người dùng.'}
        </p>
      </div>

      <div className="user-tabs">
        {USER_TABS.map((t) => (
          <NavLink key={t.to} to={t.to} end className="user-tab">
            {t.label}
            {allUsers !== null && <span className="user-tab-count">{countByRole[t.role || 'all']}</span>}
          </NavLink>
        ))}
      </div>

      <div className="card">
        <div className="card-header">
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>{DEFAULT_TITLE}</h3>
          <button className="btn btn-primary btn-sm" onClick={openCreateModal}>
            {roleFilter ? `+ Thêm ${ROLE_LABELS[roleFilter].toLowerCase()}` : '+ Thêm người dùng'}
          </button>
        </div>
        <div className="card-body">
          <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
            <input
              type="text"
              className="form-control"
              placeholder="Tìm tên hoặc email..."
              style={{ maxWidth: 300 }}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            {!roleFilter && (
              <select
                className="form-control"
                style={{ maxWidth: 180 }}
                value={roleSelect}
                onChange={(e) => setRoleSelect(e.target.value)}
              >
                <option value="all">Tất cả vai trò</option>
                <option value="admin">{ROLE_LABELS.admin}</option>
                <option value="teacher">{ROLE_LABELS.teacher}</option>
                <option value="student">{ROLE_LABELS.student}</option>
              </select>
            )}
          </div>

          <div className="table-wrapper">
            {/* Bảng danh sách người dùng: tên, email, vai trò, trạng thái, ngày tham gia, nút Sửa / Khóa / Xóa */}
            <table>
              <thead>
                <tr>
                  <th>Họ và tên</th>
                  <th>Email</th>
                  <th>Vai trò</th>
                  <th>Trạng thái</th>
                  <th>Ngày tham gia</th>
                  <th style={{ textAlign: 'right' }}>Hành động</th>
                </tr>
              </thead>
              <tbody>
                {allUsers === null && (
                  <tr>
                    <td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                      Đang tải danh sách người dùng...
                    </td>
                  </tr>
                )}
                {allUsers !== null && filtered.length === 0 && (
                  <tr>
                    <td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                      Không tìm thấy người dùng phù hợp.
                    </td>
                  </tr>
                )}
                {filtered.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                        <div className="avatar avatar-sm" style={{ background: 'var(--primary)', fontSize: '0.75rem' }}>
                          {rowInitials(u.fullname)}
                        </div>
                        <strong style={{ color: 'var(--secondary)' }}>{u.fullname}</strong>
                      </div>
                    </td>
                    <td>{u.email}</td>
                    <td>
                      <span className={`badge ${roleBadgeClass(u.role)}`}>{ROLE_LABELS[u.role] ?? u.role}</span>
                    </td>
                    <td>
                      <span
                        className={`badge ${u.is_active ? 'badge-success' : 'badge-danger'}`}
                        style={{ whiteSpace: 'nowrap' }}
                      >
                        {u.is_active ? 'Hoạt động' : 'Đã khóa'}
                      </span>
                    </td>
                    <td>{u.created_at ? u.created_at.split(' ')[0] : '—'}</td>
                    <td style={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
                      <button
                        className="btn btn-outline btn-sm"
                        style={{ padding: '0.25rem 0.5rem', marginRight: '0.25rem' }}
                        onClick={() => openEditModal(u)}
                      >
                        Sửa
                      </button>
                      <button
                        className="btn btn-outline btn-sm"
                        style={{ padding: '0.25rem 0.5rem', marginRight: '0.25rem' }}
                        onClick={() => handleToggleActive(u)}
                      >
                        {u.is_active ? 'Khóa' : 'Mở khóa'}
                      </button>
                      <button
                        className="btn btn-secondary btn-sm"
                        style={{ padding: '0.25rem 0.5rem', background: 'var(--danger)' }}
                        onClick={() => handleDelete(u.id)}
                      >
                        Xóa
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Hộp thoại thêm / sửa người dùng */}
      <Modal open={modalOpen} onClose={() => setModalOpen(false)}>
        <div
          className="card modal-panel"
          style={{ width: '100%', maxWidth: 460, margin: '1.5rem', animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)' }}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="card-header">
            <h3>{isEditing ? 'Cập nhật người dùng' : form.role === 'teacher' ? 'Tạo tài khoản giảng viên' : 'Thêm người dùng mới'}</h3>
            <button className="btn-icon" onClick={() => setModalOpen(false)}>
              ✕
            </button>
          </div>
          <div className="card-body">
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label className="form-label" htmlFor="admin-user-fullname">Họ và tên</label>
                <input
                  id="admin-user-fullname"
                  type="text"
                  className="form-control"
                  required
                  placeholder="Nguyễn Văn A"
                  value={form.fullname}
                  onChange={(e) => setForm({ ...form, fullname: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="admin-user-email">Email</label>
                <input
                  id="admin-user-email"
                  type="email"
                  className="form-control"
                  required
                  placeholder="example@gmail.com"
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                />
              </div>
              {isEditing && form.role === 'admin' ? (
                <p className="text-sm text-slate-500">Quản trị viên đổi mật khẩu bằng mật khẩu hiện tại. Nếu quên mật khẩu, hãy dùng quy trình khôi phục riêng trên máy chủ.</p>
              ) : <div className="form-group">
                <label className="form-label" htmlFor="admin-user-password">
                  {isEditing ? 'Đặt lại mật khẩu' : form.role === 'teacher' ? 'Mật khẩu ban đầu' : 'Mật khẩu'}
                </label>
                <input
                  id="admin-user-password"
                  type="password"
                  className="form-control"
                  required={!isEditing}
                  minLength={6}
                  autoComplete="new-password"
                  placeholder={isEditing ? 'Để trống nếu không đổi' : 'Tối thiểu 6 ký tự'}
                  value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
              </div>}
              <div className="form-group">
                <label className="form-label" htmlFor="admin-user-role">Vai trò</label>
                <select
                  id="admin-user-role"
                  className="form-control"
                  value={form.role}
                  onChange={(e) => setForm({ ...form, role: e.target.value })}
                >
                  <option value="student">{ROLE_LABELS.student}</option>
                  <option value="teacher">{ROLE_LABELS.teacher}</option>
                  <option value="admin">{ROLE_LABELS.admin}</option>
                </select>
              </div>
              {!isEditing && form.role === 'teacher' && (
                <p style={{ fontSize: '.85rem', color: 'var(--text-muted)', lineHeight: 1.6 }}>
                  Cấp email và mật khẩu ban đầu cho giảng viên qua kênh riêng. Sau khi đăng nhập,
                  giảng viên vào Hồ sơ cá nhân → Đổi mật khẩu để đặt mật khẩu của mình.
                </p>
              )}
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '1.75rem' }}>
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
