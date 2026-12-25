import { useToast } from '../../hooks/useToast';
import { useEffect, useState } from 'react';
import { NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ROLE_LABELS, USER_MANAGEMENT_LABEL } from './labels';

/**
 * Thanh menu bên trái của trang quản trị.
 * <NavLink> tự thêm class "active" cho mục đang mở (style ở `.sidebar-menu a.active` trong studyonline.css).
 */
export default function AdminSidebar({ mobileOpen, onNavigate }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const { pathname } = useLocation();

  // Tự mở menu con khi đang ở trang quản lý người dùng.
  const inUsers = pathname.startsWith('/admin/users');
  const [usersOpen, setUsersOpen] = useState(inUsers);
  useEffect(() => {
    if (inUsers) setUsersOpen(true);
  }, [inUsers]);

  const fullname = user?.fullname || 'Admin';
  // Cùng quy ước initials/tên hiển thị với phần còn lại của app (vd StudentHeader.jsx):
  // initials = chữ cái đầu của 2 từ cuối cùng, tên hiển thị = từ cuối cùng.
  const initials = fullname
    .split(' ')
    .map((w) => w[0])
    .slice(-2)
    .join('')
    .toUpperCase();

  // Đăng xuất rồi về trang chủ
  async function handleLogout() {
    if (await logout()) navigate('/');
    else showToast('Chưa thể thu hồi phiên đăng nhập. Kiểm tra kết nối rồi thử đăng xuất lại.', 'error');
  }

  return (
    <aside className={`sidebar admin-sidebar${mobileOpen ? ' active' : ''}`} onClick={(e) => {
      // Đóng sidebar mobile khi bấm 1 link điều hướng (không ảnh hưởng desktop)
      if (e.target.closest('a')) onNavigate?.();
    }}>
      <div className="sidebar-brand">
        <div className="brand-icon">🎓</div>
        <div className="brand-text">
          <div className="brand-name">StudyOnline</div>
          <div className="brand-sub">Hệ thống Quản lý</div>
        </div>
      </div>

      <div className="admin-sidebar-scroll">
        <div className="sidebar-section">
          <div className="sidebar-section-label">Bảng điều khiển</div>
          <nav className="sidebar-menu">
            <NavLink to="/admin" end>
              <span className="menu-icon">📊</span> Dashboard
            </NavLink>
          </nav>
        </div>

        <div className="sidebar-section">
          <div className="sidebar-section-label">Quản trị hệ thống</div>
          <nav className="sidebar-menu">
            <div className={`sidebar-group${inUsers ? ' current' : ''}`}>
              <NavLink to="/admin/users" end onClick={() => setUsersOpen(true)}>
                <span className="menu-icon">👥</span> {USER_MANAGEMENT_LABEL}
              </NavLink>
              <button
                type="button"
                className="sidebar-group-toggle"
                aria-label={usersOpen ? 'Thu gọn' : 'Mở rộng'}
                aria-expanded={usersOpen}
                onClick={() => setUsersOpen((v) => !v)}
              >
                {usersOpen ? '▾' : '▸'}
              </button>
            </div>
            {usersOpen && (
              <div className="sidebar-submenu">
                <NavLink to="/admin/users/teachers">
                  <span className="menu-icon">👨‍🏫</span> {ROLE_LABELS.teacher}
                </NavLink>
                <NavLink to="/admin/users/students">
                  <span className="menu-icon">🎒</span> {ROLE_LABELS.student}
                </NavLink>
              </div>
            )}
            <NavLink to="/admin/course-categories">
              <span className="menu-icon">🗂️</span> Danh mục khóa học
            </NavLink>
            <NavLink to="/admin/courses">
              <span className="menu-icon">📚</span> Quản lý Khóa học
            </NavLink>
            <NavLink to="/admin/payments">
              <span className="menu-icon">💳</span> Quản lý Giao dịch
            </NavLink>
          </nav>
        </div>

        <div className="sidebar-section">
          <div className="sidebar-section-label">Báo cáo &amp; Cấu hình</div>
          <nav className="sidebar-menu">

            <NavLink to="/admin/reports">
              <span className="menu-icon">📄</span> Báo cáo
            </NavLink>

          </nav>
        </div>
      </div>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          <div className="avatar avatar-sm" style={{ background: 'var(--accent)' }}>
            {initials}
          </div>
          <div className="user-info">
            <div className="sidebar-user-name">{fullname}</div>
            <div className="sidebar-user-role">Super Admin</div>
          </div>
        </div>
        <button type="button" className="sidebar-logout" onClick={handleLogout}>
          <span aria-hidden="true">🚪</span> Đăng xuất
        </button>
      </div>
    </aside>
  );
}
