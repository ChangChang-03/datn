import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import StudentAvatar from './StudentAvatar.jsx';

/** Thanh trên của khu vực học viên: avatar + nút mở/thu gọn menu, dùng chung mọi trang học viên */
export default function StudentHeader({ onToggleSidebar }) {
  const { user } = useAuth();

  const displayName = user?.fullname?.split(' ').pop() || 'Học viên';

  return (
    <header className="s-header">
      <button className="s-toggle-btn" id="sidebarToggle" title="Toggle sidebar" onClick={onToggleSidebar}>
        ☰
      </button>
      <div className="s-header-actions">
        {/* Bấm avatar mở trang hồ sơ cá nhân. */}
        <Link className="s-avatar-wrap" id="avatarWrap" to="/student/profile" aria-label="Mở hồ sơ cá nhân" title="Hồ sơ cá nhân" style={{ textDecoration: 'none' }}>
          <StudentAvatar className="s-avatar" id="headerAvatar" avatar={user?.avatar} name={user?.fullname} />
          <span className="s-avatar-name" id="headerName">
            {displayName}
          </span>
        </Link>
      </div>
    </header>
  );
}
