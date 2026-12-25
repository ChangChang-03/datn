import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { authService } from '../services/authService';

export default function Register() {
  const navigate = useNavigate();
  const { state } = useLocation();
  // Nội dung 4 ô nhập; submitting = đang gửi (khóa nút); alert = thông báo thành công/lỗi
  const [fullname, setFullname] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [alert, setAlert] = useState(null);

  // Tạo tài khoản xong, học viên đăng nhập trước khi làm bài kiểm tra đầu vào.
  // Mật khẩu tối thiểu 6 ký tự và mật khẩu nhập lại phải khớp: backend kiểm tra (backend/app/routers/auth.py)
  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setAlert(null);

    try {
      const res = await authService.register(
        fullname.trim(),
        email.trim(),
        password.trim(),
        confirmPassword.trim(),
      );

      if (res?.ok && res.data?.success) {
        navigate('/login', {
          replace: true,
          state: { registeredEmail: email.trim(), purchaseCourseId: state?.purchaseCourseId },
        });
        return;
      }

      setAlert({ type: 'danger', message: res?.data?.message || 'Đăng ký thất bại.' });
      setSubmitting(false);
    } catch {
      setAlert({ type: 'danger', message: 'Đã xảy ra lỗi không mong muốn. Vui lòng thử lại.' });
      setSubmitting(false);
    }
  }

  return (
    <main className="flex-grow flex items-center justify-center py-16 px-4 bg-gradient-to-tr from-slate-50 via-primary-light/20 to-slate-50">
      <div className="w-full max-w-[440px]">
        <div className="bg-white border border-slate-200 rounded-2xl shadow-xl p-8 sm:p-10 space-y-6">
          {/* Biểu tượng + tiêu đề */}
          <div className="text-center">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-primary to-violet-600 rounded-2xl text-3xl shadow-md shadow-primary/25 mb-4 select-none">
              🎓
            </div>
            <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">Tạo tài khoản học viên</h1>
            <p className="text-sm text-slate-500 mt-1">Sau khi tạo tài khoản, hãy đăng nhập để chọn mục tiêu và làm bài kiểm tra trình độ.</p>
          </div>

          {/* Hộp thông báo: xanh khi thành công (success), đỏ khi lỗi (danger) */}
          <div id="alertBox">
            {alert && <div className={`alert alert-${alert.type}`}>{alert.message}</div>}
          </div>

          {/* Form đăng ký: họ tên, email, mật khẩu, nhập lại mật khẩu */}
          <form className="space-y-4" onSubmit={handleSubmit}>
            {/* Ô họ và tên */}
            <div>
              <label htmlFor="fullname" className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                Họ và tên
              </label>
              <input
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 placeholder-slate-400 focus:outline-none focus:border-primary focus:bg-white focus:ring-4 focus:ring-primary/10 transition-all duration-200"
                type="text"
                id="fullname"
                name="fullname"
                placeholder="Nguyễn Văn A"
                required
                value={fullname}
                onChange={(e) => setFullname(e.target.value)}
              />
            </div>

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

            {/* Ô mật khẩu */}
            <div>
              <label htmlFor="password" className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                Mật khẩu
              </label>
              <input
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 placeholder-slate-400 focus:outline-none focus:border-primary focus:bg-white focus:ring-4 focus:ring-primary/10 transition-all duration-200"
                type="password"
                id="password"
                name="password"
                placeholder="Ít nhất 6 ký tự"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            {/* Ô nhập lại mật khẩu */}
            <div>
              <label
                htmlFor="confirm_password"
                className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2"
              >
                Xác nhận mật khẩu
              </label>
              <input
                className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-800 placeholder-slate-400 focus:outline-none focus:border-primary focus:bg-white focus:ring-4 focus:ring-primary/10 transition-all duration-200"
                type="password"
                id="confirm_password"
                name="confirm_password"
                placeholder="Nhập lại mật khẩu mới"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
              />
            </div>

            {/* Nút đăng ký: khi đang gửi thì hiện vòng xoay và khóa nút */}
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3.5 bg-primary hover:bg-primary-hover active:scale-95 text-white font-bold text-sm rounded-xl transition-all shadow-md hover:shadow-lg flex items-center justify-center gap-2 cursor-pointer mt-4"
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
                '🚀 Đăng ký ngay'
              )}
            </button>
          </form>

          {/* Ghi chú: trang này chỉ tạo tài khoản học viên */}
          <p className="text-sm text-slate-500 leading-relaxed">
            Tài khoản Giảng viên do Admin cấp. Nếu bạn là giảng viên, hãy liên hệ Admin để nhận tài khoản đăng nhập.
          </p>

          {/* Liên kết sang trang đăng nhập */}
          <p className="text-center text-sm text-slate-500">
            Đã có tài khoản?{' '}
            <Link to="/login" state={state} className="inline-block py-1 font-bold text-primary hover:underline">
              Đăng nhập
            </Link>
          </p>
        </div>
      </div>
    </main>
  );
}
