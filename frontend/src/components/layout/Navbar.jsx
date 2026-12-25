import { useToast } from '../../hooks/useToast';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

// Nút "vào trang quản lý" trên navbar, theo vai trò của người đang đăng nhập
const PANEL_BY_ROLE = {
  admin: { to: '/admin', label: 'Admin Panel' },
  teacher: { to: '/teacher', label: 'Teacher Panel' },
  student: { to: '/student/dashboard', label: 'Dashboard' },
};

/** Thanh điều hướng trên cùng của các trang công khai (Home, Login, Register, Courses), viết bằng Tailwind */
export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const panel = user?.role ? PANEL_BY_ROLE[user.role] : null;

  // Đăng xuất rồi về trang chủ
  async function handleLogout() {
    if (await logout()) navigate('/');
    else showToast('Chưa thể thu hồi phiên đăng nhập. Kiểm tra kết nối rồi thử đăng xuất lại.', 'error');
  }

  return (
    <nav id="navbar" className="bg-white border-b border-slate-200 sticky top-0 z-50 shadow-sm">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 flex items-center justify-between h-16 gap-2">
        <div className="flex items-center gap-1 min-w-0">
          <Link to="/" className="text-primary font-extrabold text-lg sm:text-xl flex items-center gap-2 whitespace-nowrap">
            🎓 <span className="text-slate-900">StudyOnline</span>
          </Link>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {panel && (
            <Link
              to={panel.to}
              className="whitespace-nowrap text-slate-600 hover:text-primary font-medium text-sm px-2 sm:px-3 py-2 rounded-lg hover:bg-slate-100 transition-all"
            >
              {panel.label}
            </Link>
          )}
          {user ? (
            <button
              onClick={handleLogout}
              className="whitespace-nowrap px-3 sm:px-4 py-2 border border-primary text-primary hover:bg-primary hover:text-white font-semibold text-sm rounded-lg transition-all"
            >
              Đăng xuất<span className="hidden sm:inline"> ({user.fullname?.split(' ').pop()})</span>
            </button>
          ) : (
            <>
              <Link
                to="/login"
                className="whitespace-nowrap px-3 sm:px-4 py-2 border border-primary text-primary hover:bg-primary-light font-semibold text-sm rounded-lg transition-all"
              >
                Đăng nhập
              </Link>
              <Link
                to="/register"
                className="whitespace-nowrap px-3 sm:px-4 py-2 bg-primary text-white hover:bg-primary-hover font-semibold text-sm rounded-lg transition-all shadow-sm"
              >
                Đăng ký
              </Link>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}
