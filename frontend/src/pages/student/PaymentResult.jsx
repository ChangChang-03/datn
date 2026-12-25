import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { paymentService } from '../../services/paymentService';

// Định dạng tiền và ngày giờ hiển thị trên biên nhận
function fmtMoney(n) {
  return Number(n || 0).toLocaleString('vi-VN') + 'đ';
}
function fmtDateTime(str) {
  if (!str) return '—';
  const d = new Date(String(str).replace(' ', 'T'));
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString('vi-VN');
}

const RESULTS = {
  completed: { icon: '✅', title: 'Thanh toán thành công', message: 'Hệ thống đã ghi nhận thanh toán thành công.' },
  pending: { icon: '⏳', title: 'Thanh toán đang chờ xác nhận', message: 'Hệ thống chưa có kết quả cuối cùng. Bạn có thể kiểm tra lại trạng thái sau ít phút.' },
  failed: { icon: '❌', title: 'Thanh toán không thành công', message: 'Hệ thống ghi nhận giao dịch không thành công.' },
  refunded: { icon: '↩️', title: 'Đã hoàn tiền', message: 'Hệ thống ghi nhận đơn hàng đã được hoàn tiền. Thời điểm tiền về tài khoản phụ thuộc ngân hàng.' },
  unknown: { icon: '🔎', title: 'Chưa xác minh được thanh toán', message: 'Hiện chưa đủ thông tin để xác nhận kết quả thanh toán.' },
};

/**
 * Trang kết quả thanh toán VNPay. Backend (/api/payments/vnpay/return) đã kiểm tra chữ ký
 * và cập nhật đơn rồi chuyển về đây kèm ?ref=...&status=...; trang đọc lại trạng thái
 * thật của đơn từ API để hiển thị (không tin tham số trên URL).
 */
export default function PaymentResult() {
  const [params] = useSearchParams();
  const ref = params.get('ref') || '';
  const [refresh, setRefresh] = useState(0);
  const [result, setResult] = useState({ ref: '', payment: null, error: '', loading: true });

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    if (!ref) {
      setResult({ ref, payment: null, error: 'Liên kết thiếu mã đơn hàng. Vui lòng kiểm tra lại liên kết hoặc liên hệ Admin.', loading: false });
      return;
    }
    setResult({ ref, payment: null, error: '', loading: true });
    (async () => {
      let payment = null;
      let error = '';
      try {
        const res = await paymentService.getStatus(ref, { signal: controller.signal, timeout: 15000 });
        const data = res?.data?.data;
        if (res?.ok && res.data?.success && data && !Array.isArray(data) && data.transaction_ref === ref) {
          payment = data;
        } else {
          error = res?.status === 404
            ? 'Không tìm thấy đơn hàng trong tài khoản của bạn. Vui lòng kiểm tra mã đơn hoặc liên hệ Admin.'
            : 'Không thể lấy trạng thái thanh toán lúc này. Vui lòng kiểm tra kết nối và thử kiểm tra lại.';
        }
      } catch {
        error = 'Không thể lấy trạng thái thanh toán lúc này. Vui lòng kiểm tra kết nối và thử kiểm tra lại.';
      }
      if (active) setResult({ ref, payment, error, loading: false });
    })();
    return () => { active = false; controller.abort(); };
  }, [ref, refresh]);

  // Khi URL đổi sang đơn khác, không được hiện tạm kết quả của đơn trước
  const loading = result.loading || result.ref !== ref;
  if (loading) {
    return (
      <main className="s-main" style={{ textAlign: 'center', padding: '5rem 1rem', color: 'var(--s-text-muted)' }}>
        <p role="status">⏳ Đang kiểm tra kết quả thanh toán...</p>
      </main>
    );
  }

  const { payment, error } = result;
  const state = Object.hasOwn(RESULTS, payment?.status) ? payment.status : 'unknown';
  const display = RESULTS[state];
  const canLearn = state === 'completed' && payment.enrolled === true && payment.course_id;
  const canCheck = ref && (state === 'pending' || state === 'unknown' || (state === 'completed' && !canLearn));
  const needsBankCheck = state === 'pending' || state === 'unknown' || state === 'failed';
  const message = error || display.message;

  return (
    <main className="s-main">
      <div
        style={{
          maxWidth: 520,
          margin: '2rem auto',
          background: 'var(--s-surface, #fff)',
          border: '1px solid var(--s-border, #e2e8f0)',
          borderRadius: 16,
          padding: '2rem 1.75rem',
          textAlign: 'center',
        }}
      >
        {/* Biểu tượng + tiêu đề kết quả */}
        <div aria-hidden="true" style={{ fontSize: '3rem', lineHeight: 1 }}>{display.icon}</div>
        <h1 style={{ fontSize: '1.4rem', fontWeight: 800, margin: '0.75rem 0 0.35rem' }}>
          {display.title}
        </h1>
        <p style={{ color: 'var(--s-text-muted)', fontSize: '0.9rem' }}>{message}</p>
        {state === 'completed' && <p style={{ fontSize: '0.9rem', marginTop: '0.75rem' }}>
          {canLearn ? 'Khóa học đã được mở. Chúc bạn học tốt!' : 'Quyền truy cập khóa học chưa được xác nhận. Hãy kiểm tra lại hoặc liên hệ Admin kèm mã đơn hàng.'}
        </p>}
        {needsBankCheck && <p style={{ fontSize: '0.86rem', marginTop: '1rem', lineHeight: 1.6 }}>
          Vui lòng kiểm tra lịch sử giao dịch ngân hàng trước khi thanh toán lại. Nếu đã bị trừ tiền, hãy liên hệ Admin kèm mã đơn hàng để được hỗ trợ đối soát.
        </p>}

        {/* Thông tin đơn hàng */}
        {payment ? (
          <div style={{ textAlign: 'left', background: 'var(--s-surface-2)', borderRadius: 10, padding: '1rem 1.1rem', margin: '1.25rem 0', fontSize: '0.86rem' }}>
            {[
              ['Khóa học', payment.course_title],
              ['Số tiền', fmtMoney(payment.amount)],
              ['Mã đơn hàng', payment.transaction_ref],
              // Giao dịch bị hủy: VNPay trả mã giao dịch "0" -> coi như chưa có
              ['Mã GD VNPay', payment.gateway_txn_no && payment.gateway_txn_no !== '0' ? payment.gateway_txn_no : '—'],
              ['Ngân hàng', payment.bank_code || '—'],
              ['Thời gian', fmtDateTime(payment.paid_at || payment.created_at)],
            ].map(([k, v]) => (
              <div key={k} style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', padding: '0.3rem 0' }}>
                <span style={{ color: 'var(--s-text-muted)' }}>{k}</span>
                <strong style={{ textAlign: 'right', wordBreak: 'break-word' }}>{v}</strong>
              </div>
            ))}
          </div>
        ) : (
          ref && <p style={{ margin: '1.25rem 0', fontSize: '0.86rem', color: 'var(--s-text-muted)', overflowWrap: 'anywhere' }}>
            Mã đơn hàng: <strong>{ref}</strong>
          </p>
        )}

        {/* Hành động tiếp theo */}
        <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'center', flexWrap: 'wrap' }}>
          {canCheck && <button type="button" className="s-btn s-btn-primary" onClick={() => setRefresh((value) => value + 1)}>
            Kiểm tra lại trạng thái
          </button>}
          {canLearn ? (
            <Link className="s-btn s-btn-primary" to={`/chapters?course_id=${payment.course_id}`}>
              🚀 Vào học ngay
            </Link>
          ) : (state === 'failed' || state === 'refunded') ? (
            <Link className="s-btn s-btn-ghost" to="/student/courses">
              Xem khóa học
            </Link>
          ) : null}
          <Link className="s-btn s-btn-ghost" to="/student/my-courses">
            Khóa học của tôi
          </Link>
        </div>
      </div>
    </main>
  );
}
