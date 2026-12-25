import '../../assets/css/learning-profile.css';

export default function CourseEnrollmentDialog({ course, busy, error, onClose, onSubmit }) {
  const price = Number(course.price).toLocaleString('vi-VN');

  return (
    <div className="modal-wrap open" id="paymentModal">
      <div className="modal-backdrop" onClick={onClose} />
      <section className="modal-box" role="dialog" aria-modal="true" aria-labelledby="payment-title">
        <div className="modal-body">
          <h2 id="payment-title">Mua khóa học</h2>
          <p className="enrollment-course"><strong>{course.title}</strong><span>{price}đ</span></p>
          <p className="enrollment-note">Thanh toán qua VNPay. Khóa học sẽ mở sau khi hệ thống xác nhận giao dịch thành công.</p>
          {error && <div className="s-alert s-alert-danger" role="alert">{error}</div>}
          <div className="learning-actions enrollment-actions">
            <button type="button" className="s-btn s-btn-ghost" disabled={busy} onClick={onClose}>Hủy</button>
            <button type="button" id="payBtn" className="s-btn s-btn-primary" disabled={busy} onClick={onSubmit}>
              {busy ? 'Đang chuyển sang VNPay…' : `Thanh toán ${price}đ qua VNPay`}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}

