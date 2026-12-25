import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useSearchParams } from 'react-router-dom';
import { enrollmentService } from '../../services/enrollmentService';
import { paymentService } from '../../services/paymentService';
import { useToast } from '../../hooks/useToast';
import CourseThumb from './CourseThumb';
import CourseCard from './CourseCard';
import { videoTime } from '../../utils/videoDuration';
import CourseEnrollmentDialog from './CourseEnrollmentDialog';
import '../../assets/css/student-courses.css';

// Biểu tượng và màu nền trang trí thẻ khóa học (chọn theo id khóa)
const EMOJIS = ['🎨', '💻', '📊', '🔬', '🌐', '📱', '🎵', '✏️', '🧪', '📐', '🚀', '🔐'];
const COLORS = [
  '#2563EB,#8B5CF6',
  '#0F766E,#06B6D4',
  '#7C3AED,#EC4899',
  '#DC2626,#F59E0B',
  '#059669,#2563EB',
  '#D97706,#EF4444',
  '#1D4ED8,#06B6D4',
  '#7C3AED,#2563EB',
];
// Trình độ dùng cho nhãn hiển thị
const LEVELS = ['Cơ bản', 'Trung cấp', 'Nâng cao'];
const LEVEL_DB = ['beginner', 'intermediate', 'advanced'];
const LEVEL_CLS = ['level-begin', 'level-mid', 'level-adv'];

// Số bài học / tài liệu đã xuất bản lấy trực tiếp từ API khóa học
function courseMeta(c) {
  const lessons = Number(c.lesson_count) || 0;
  const documents = Number(c.document_count) || 0;
  const lvlIdx = LEVEL_DB.indexOf(c.level);
  return { lessons, documents, lvlIdx };
}

export default function StudentCourseCards({ courses, available, onEnrolled, renderHint }) {
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const registrationPending = useRef(false);

  const [detailCourse, setDetailCourse] = useState(null);
  const [registrationCourse, setRegistrationCourse] = useState(null);
  const [registrationError, setRegistrationError] = useState('');
  const [registering, setRegistering] = useState(false);

  // Khóa cuộn trang nền khi đang mở hộp thoại
  useEffect(() => {
    if (!detailCourse && !registrationCourse) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previous;
    };
  }, [detailCourse, registrationCourse]);

  useEffect(() => {
    const requestedCourseId = Number(searchParams.get('buy'));
    if (!available || !requestedCourseId) return;
    const course = available.find((item) => Number(item.id) === requestedCourseId);
    if (course && Number(course.price) > 0) {
      setRegistrationError('');
      setRegistrationCourse(course);
    }
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      next.delete('buy');
      return next;
    }, { replace: true });
  }, [available, searchParams, setSearchParams]);

  // Mở / đóng hộp thoại chi tiết khóa học
  function openDetail(course) {
    setDetailCourse(course);
  }
  function closeDetail() {
    setDetailCourse(null);
  }

  function startEnroll(course) {
    if (course.enrolled || registrationPending.current) return;
    if (Number(course.price) > 0) {
      setRegistrationError('');
      setRegistrationCourse(course);
    } else {
      confirmRegistration(course);
    }
  }

  function closeRegistration() {
    if (!registrationPending.current) setRegistrationCourse(null);
  }

  async function confirmRegistration(course) {
    if (!course || registrationPending.current) return;
    const courseId = Number(course.id);
    const price = Number(course.price) || 0;
    const paid = price > 0;
    registrationPending.current = true;
    setRegistering(true);
    setRegistrationError('');
    let redirecting = false;
    try {
      const response = paid
        ? await paymentService.createVnpay(courseId, price)
        : await enrollmentService.enroll(courseId);
      const result = response?.data;
      if (response?.ok && result?.success) {
        if (paid && result.payment_url) {
          window.location.assign(result.payment_url);
          redirecting = true;
          return;
        }
        if (!paid || result.enrolled) {
          onEnrolled(courseId);
          setRegistrationCourse(null);
          showToast('Bạn có thể bắt đầu học trong “Khóa học của tôi”.', 'success');
          return;
        }
      }
      const message = result?.message || (paid ? 'Không thể tạo đơn thanh toán.' : 'Đăng ký thất bại. Vui lòng thử lại.');
      if (paid) setRegistrationError(message);
      else showToast(message, 'error');
    } catch {
      if (paid) setRegistrationError('Không thể kết nối để thanh toán. Vui lòng thử lại.');
      else showToast('Không thể kết nối để đăng ký. Vui lòng thử lại.', 'error');
    } finally {
      if (!redirecting) {
        registrationPending.current = false;
        setRegistering(false);
      }
    }
  }

  return <>
    {courses.map(c => (
      <CourseCard key={c.id} course={c} id={`card-${c.id}`}
        actions={<>
          <button type="button" className="catalog-action" onClick={() => openDetail(c)}>Xem chi tiết</button>
          {c.enrolled ? <Link className="catalog-action catalog-action-primary" to={'/lesson?id='+c.lesson_id}>Vào học</Link>
            : <button type="button" className="catalog-action catalog-action-primary"
                disabled={registering} onClick={() => startEnroll(c)}>
                {+c.price > 0 ? 'Mua ngay' : 'Đăng ký'}
              </button>}
        </>} />
    ))}
    {createPortal(<>
      {/* Detail Modal */}
      {detailCourse &&
        (() => {
          const origIdx = Math.max(0, (available || courses).findIndex(c => c.id === detailCourse.id));
          const { lessons, documents, lvlIdx } = courseMeta(detailCourse);
          const color = COLORS[origIdx % COLORS.length];
          return (
            <div className="modal-wrap open" id="detailModal">
              <div className="modal-backdrop" onClick={closeDetail}></div>
              <div className="modal-box">
                <div
                  className="modal-thumb"
                  style={{
                    background: `linear-gradient(135deg,${color})`,
                    height: 160,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '4rem',
                    borderRadius: '12px 12px 0 0',
                  }}
                >
                  <CourseThumb src={detailCourse.thumbnail} alt={detailCourse.title} style={{ width: '100%', height: '100%', objectFit: 'cover', borderRadius: '12px 12px 0 0' }} fallback={EMOJIS[origIdx % EMOJIS.length]} />
                </div>
                <div className="modal-body">
                  <div style={{ display: 'flex', gap: '.5rem', flexWrap: 'wrap', marginBottom: '.75rem' }}>
                    <span className={`level-badge ${LEVEL_CLS[lvlIdx] || ''}`}>{detailCourse.learning_levels?.length > 1 ? 'Cơ bản đến nâng cao' : LEVELS[lvlIdx] || 'Chưa cập nhật trình độ'}</span>
                  </div>
                  <h2 style={{ fontSize: '1.2rem', fontWeight: 800, marginBottom: '.5rem' }}>{detailCourse.title || 'Khóa học'}</h2>
                  <p style={{ fontSize: '.85rem', color: 'var(--s-text-muted)', marginBottom: '1rem', lineHeight: 1.6 }}>
                    {detailCourse.description || 'Chưa có mô tả.'}
                  </p>
                  {renderHint?.(detailCourse, courses.findIndex(c => c.id === detailCourse.id))}
                  {detailCourse.category_name && <p><strong>Danh mục</strong> · {detailCourse.category_name}</p>}
                  {detailCourse.audience && <p><strong>Đối tượng phù hợp</strong> · {detailCourse.audience}</p>}
                  <p><strong>{detailCourse.chapter_count} chương</strong>
                    {videoTime(detailCourse.video_duration) && ` · Thời lượng video ${videoTime(detailCourse.video_duration)}`}
                  </p>
                  <div className="detail-stats">
                    <div>
                      <strong>{lessons}</strong>
                      <span>Bài học</span>
                    </div>
                    <div>
                      <strong>{documents}</strong>
                      <span>Tài liệu</span>
                    </div>
                    <div>
                      <strong>{detailCourse.learning_levels?.length > 1 ? 'Cơ bản đến nâng cao' : LEVELS[lvlIdx] || 'Chưa cập nhật trình độ'}</strong>
                      <span>Trình độ</span>
                    </div>
                    <div>
                      <strong>{+detailCourse.price > 0 ? Number(detailCourse.price).toLocaleString('vi-VN') + 'đ' : 'Miễn phí'}</strong>
                      <span>Học phí</span>
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '.75rem', marginTop: '1.25rem' }}>
                    <button className="s-btn s-btn-ghost s-btn-sm" style={{ flex: 1 }} onClick={closeDetail}>
                      Đóng
                    </button>
                    {detailCourse.enrolled ? <Link className="s-btn s-btn-primary" style={{ flex: 2 }} to={'/lesson?id='+detailCourse.lesson_id}>Vào học</Link> : <button
                      className="s-btn s-btn-primary"
                      style={{ flex: 2 }}
                      disabled={registering}
                      onClick={() => {
                        const course = detailCourse;
                        closeDetail();
                        startEnroll(course);
                      }}
                    >
                      {+detailCourse.price > 0 ? '💳 Mua khóa học' : '📥 Đăng ký miễn phí'}
                    </button>}
                  </div>
                </div>
              </div>
            </div>
          );
        })()}

      {registrationCourse && (
        <CourseEnrollmentDialog
          key={registrationCourse.id}
          course={registrationCourse}

          busy={registering}
          error={registrationError}
          onClose={closeRegistration}
          onSubmit={() => confirmRegistration(registrationCourse)}
        />
      )}
    </>, document.body)}
  </>;
}
