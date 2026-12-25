import { useToast } from '../../hooks/useToast';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

// Thêm class 'active' cho mục menu đang mở (style ở .sidebar-menu a.active trong studyonline.css)
const navLinkClass = ({ isActive }) => (isActive ? 'active' : undefined);

// Chữ viết tắt làm avatar: chữ cái đầu của 2 từ đầu trong tên
function getInitials(fullname) {
  if (!fullname) return 'TC';
  return fullname
    .split(' ')
    .map((n) => n[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();
}

/** Thanh menu bên trái của khu vực giảng viên */
export default function TeacherSidebar({ mobileOpen, onNavigate }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { showToast } = useToast();

  // Đăng xuất rồi về trang chủ
  async function doTeacherLogout() {
    if (await logout()) navigate('/');
    else showToast('Chưa thể thu hồi phiên đăng nhập. Kiểm tra kết nối rồi thử đăng xuất lại.', 'error');
  }

  const name = user?.fullname || 'Instructor';
  const initials = getInitials(name);

  return (
    <aside className={`sidebar${mobileOpen ? ' active' : ''}`} onClick={(e) => {
      // Đóng sidebar mobile khi bấm 1 link điều hướng (không ảnh hưởng desktop)
      if (e.target.closest('a')) onNavigate?.();
    }}>
      <div className="sidebar-brand">
        <div className="brand-icon">🎓</div>
        <div className="brand-text">
          <div className="brand-name">StudyOnline</div>
          <div className="brand-sub">Instructor Panel</div>
        </div>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-section-label">Giảng dạy</div>
        <nav className="sidebar-menu">
          <NavLink to="/teacher" end className={navLinkClass}>
            <span className="menu-icon">📊</span> Dashboard
          </NavLink>
          <NavLink to="/teacher/courses" className={navLinkClass}>
            <span className="menu-icon">📚</span> Khóa học của tôi
          </NavLink>
          <NavLink to="/teacher/chapters" className={navLinkClass}>
            <span className="menu-icon">📖</span> Chương học
          </NavLink>
          <NavLink to="/teacher/lessons" className={navLinkClass}>
            <span className="menu-icon">🎥</span> Bài học
          </NavLink>
          <NavLink to="/teacher/placement" className={navLinkClass}><span className="menu-icon">📋</span> Đề kiểm tra đầu vào</NavLink>
          <NavLink to="/teacher/quizzes" className={navLinkClass}>
            <span className="menu-icon">📝</span> Quiz trắc nghiệm
          </NavLink>
          <NavLink to="/teacher/documents" className={navLinkClass}>
            <span className="menu-icon">🤖</span> Tài liệu AI Tutor
          </NavLink>
        </nav>
      </div>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          <div className="avatar avatar-sm" style={{ background: 'var(--accent)' }}>
            {initials}
          </div>
          <div className="user-info">
            <div className="sidebar-user-name">{name}</div>
            <div className="sidebar-user-role">Giảng viên</div>
          </div>
        </div>
        <button className="sidebar-logout" onClick={doTeacherLogout}>
          🚪 Đăng xuất
        </button>
      </div>
    </aside>
  );
}
