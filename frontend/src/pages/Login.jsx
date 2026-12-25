import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { authService } from '../services/authService';
import { useAuth } from '../hooks/useAuth';

// Trang chuyển tới sau khi đăng nhập, theo vai trò
const DASHBOARD_BY_ROLE = {
  admin: '/admin',
  teacher: '/teacher',
  student: '/student/dashboard',
};

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const { state } = useLocation();
  // Nội dung 2 ô nhập; submitting = đang gửi (khóa nút); alert = câu báo lỗi
  const [email, setEmail] = useState(typeof state?.registeredEmail === 'string' ? state.registeredEmail : '');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [alert, setAlert] = useState(null);

  // Gửi email + mật khẩu; thành công thì lưu phiên đăng nhập và chuyển tới trang theo vai trò, sai thì hiện lỗi
  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setAlert(null);

    try {
      const res = await authService.login(email.trim(), password.trim());

      if (res?.ok && res.data?.success) {
        const user = res.data.user;
        login(res.data.token, user);
        const courseId = state?.purchaseCourseId;
        const purchase = user?.role === 'student' && Number.isSafeInteger(courseId) && courseId > 0
          ? { pathname: '/student/courses', search: `?buy=${courseId}` }
          : null;
        if (user?.onboarding_required) {
          navigate('/student/dashboard', { replace: true, state: purchase ? { from: purchase } : undefined });
          return;
        }
        navigate(purchase || DASHBOARD_BY_ROLE[user?.role] || '/student/dashboard', { replace: true });
        return;
      }

      setAlert(res?.data?.message || 'Đăng nhập thất bại.');
    } catch {
      setAlert('Đã xảy ra lỗi không mong muốn. Vui lòng thử lại.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex-grow flex items-center justify-center py-16 px-4 bg-gradient-to-tr from-slate-50 via-primary-light/20 to-slate-50">
      <div className="w-full max-w-[420px]">
        <div className="bg-white border border-slate-200 rounded-2xl shadow-xl p-8 sm:p-10 space-y-6">
          {/* Biểu tượng + tiêu đề */}
          <div className="text-center">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-primary to-violet-600 rounded-2xl text-3xl shadow-md shadow-primary/25 mb-4 select-none">
              🎓
            </div>
            <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Chào mừng quay trở lại</h1>
            <p className="text-sm text-slate-500 mt-1">Đăng nhập vào tài khoản StudyOnline của bạn</p>
          </div>

          {/* Hộp báo lỗi (sai mật khẩu, mất kết nối…) */}
          <div id="alertBox">
            {alert ? <div className="alert alert-danger" role="alert">{alert}</div> : state?.registeredEmail && (
              <div className="alert alert-success" role="status">Đã tạo tài khoản. Đăng nhập để chọn mục tiêu và làm bài kiểm tra đầu vào.</div>
            )}
          </div>

          {/* Form đăng nhập */}
          <form className="space-y-4" onSubmit={handleSubmit}>
            {/* Ô email */}
            <div>
              <label htmlFor="email" className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                Địa chỉ Email
              </label>
              <input
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 placeholder-slate-400 focus:outline-none focus:border-primary focus:bg-white focus:ring-4 focus:ring-primary/10 transition-all duration-200"
                type="email"
                id="email"
                name="email"
                placeholder="example@email.com"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            {/* Ô mật khẩu + liên kết "Quên mật khẩu?" */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <label htmlFor="password" className="block text-xs font-bold text-slate-700 uppercase tracking-wider">
                  Mật khẩu
                </label>
                <Link to="/forgot-password" className="inline-block py-1 text-xs font-semibold text-primary hover:underline">
                  Quên mật khẩu?
                </Link>
              </div>
              <input
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 placeholder-slate-400 focus:outline-none focus:border-primary focus:bg-white focus:ring-4 focus:ring-primary/10 transition-all duration-200"
                type="password"
                id="password"
                name="password"
                placeholder="••••••••"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            {/* Nút đăng nhập: khi đang gửi thì hiện vòng xoay và khóa nút */}
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3.5 bg-primary hover:bg-primary-hover active:scale-95 text-white font-bold text-sm rounded-xl transition-all shadow-md hover:shadow-lg flex items-center justify-center gap-2 cursor-pointer mt-2"
            >
              {submitting ? (
                <>
                  <span
                    className="spinner"
                    style={{ width: 16, height: 16, border: '2px solid rgba(255,255,255,.4)', borderTopColor: '#fff' }}
                  />{' '}
                  Đang xử lý...
                </>
              ) : (
                '🔑 Đăng nhập'
              )}
            </button>
          </form>

          {/* Liên kết sang trang đăng ký */}
          <p className="text-center text-sm text-slate-500">
            Chưa có tài khoản?{' '}
            <Link to="/register" state={{ purchaseCourseId: state?.purchaseCourseId }} className="inline-block py-1 font-bold text-primary hover:underline">
              Đăng ký ngay
            </Link>
          </p>
        </div>
      </div>
    </main>
  );
}
