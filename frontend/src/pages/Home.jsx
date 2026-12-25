import { useCatalogRevision } from '../context/CatalogSyncContext.jsx';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { courseService } from '../services/courseService';
import CourseCover from '../components/common/CourseCover';
import { isKidsCourse } from '../utils/pictureQuiz';
import { videoTime } from '../utils/videoDuration';

// Tên tiếng Việt của trình độ khóa học
const LEVEL_LABEL = { beginner: 'Cơ bản', intermediate: 'Trung cấp', advanced: 'Nâng cao' };

// 6 thẻ của mục "Tại sao chọn StudyOnline?". Thêm/bớt thẻ thì thêm/bớt 1 dòng ở đây
const FEATURES = [
  { icon: '🎯', title: 'Học theo lộ trình', text: 'Nội dung chia theo chương và bài, sắp xếp từ cơ bản đến nâng cao, giúp bạn tiến bộ vững chắc.' },
  { icon: '🤖', title: 'Hỏi đáp với AI Tutor', text: 'Đặt câu hỏi về nội dung khóa học và nhận câu trả lời dựa trên tài liệu của khóa, kèm nguồn trích dẫn.' },
  { icon: '🏆', title: 'Quiz kiểm tra', text: 'Hệ thống bài thi trắc nghiệm giúp bạn kiểm tra kiến thức và theo dõi kết quả học tập.' },
  { icon: '📈', title: 'Theo dõi tiến độ', text: 'Biết mình đã học được bao nhiêu bài và nhận gợi ý những bài nên ôn lại dựa trên kết quả quiz.' },
  { icon: '📱', title: 'Học mọi thiết bị', text: 'Giao diện responsive hoàn toàn, học trên máy tính, tablet hay điện thoại đều mượt mà.' },
  { icon: '💳', title: 'Thanh toán trực tuyến', text: 'Thanh toán khóa học ngay trên web, được vào học ngay khi giao dịch thành công.' },
];

// Hiển thị giá: 0 -> "Miễn phí", còn lại dạng 499.000đ
function formatPrice(price) {
  const p = Number(price);
  if (!p) return { text: 'Miễn phí', free: true };
  return { text: `${p.toLocaleString('vi-VN')}đ`, free: false };
}

export default function Home() {
  const revision = useCatalogRevision();
  const [featured, setFeatured] = useState(null); // null = đang tải

  // Xếp các khóa học dành cho đối tượng chính theo số học viên đăng ký.
  // Khi bằng nhau thì khóa mới hơn đứng trước.
  useEffect(() => {
    let active = true;
    (async () => {
      const res = await courseService.getCourses();
      if (!active) return;
      const list = res?.ok ? res.data?.data || [] : [];
      const ranked = list
        .filter((c) => c.status === 'published' && c.category_slug !== 'tre-em' && !isKidsCourse(c.slug))
        .sort((a, b) => (Number(b.enrollment_count) || 0) - (Number(a.enrollment_count) || 0) || Number(b.id) - Number(a.id));
      setFeatured(ranked.slice(0, 4));
    })();
    return () => {
      active = false;
    };
  }, [revision]);

  return (
    <>
      {/* HERO — Banner giới thiệu */}
      <section className="bg-gradient-to-br from-primary via-violet-600 to-cyan-500 text-white py-24 text-center relative overflow-hidden">
        <div className="absolute inset-0 opacity-10 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-white to-transparent" />
        <div className="relative z-10 max-w-3xl mx-auto px-6">
          <h1 className="text-4xl md:text-5xl font-extrabold mb-5 leading-tight">
            Học trực tuyến cho sinh viên và người đi làm
          </h1>
          <p className="text-lg opacity-85 mb-8 max-w-xl mx-auto">
            Học tiếng Anh và lập trình để phục vụ môn học, chuẩn bị đi làm hoặc nâng cao kỹ năng trong công việc.
            Theo dõi tiến độ và nhận gợi ý ôn tập từ kết quả quiz.
          </p>
          <div className="flex gap-4 justify-center flex-wrap">
            <Link
              to="/courses"
              className="px-8 py-3.5 bg-white text-primary font-bold rounded-xl hover:bg-primary-light transition-all duration-300 shadow-lg hover:shadow-xl hover:-translate-y-0.5"
            >
              Khám phá khóa học
            </Link>
            <Link
              to="/register"
              className="px-8 py-3.5 border-2 border-white/50 text-white font-semibold rounded-xl hover:bg-white/10 transition-all duration-300"
            >
              Tạo tài khoản
            </Link>
          </div>
        </div>
      </section>

      {/* FEATURED COURSES — Khóa học nổi bật (nhiều học viên nhất) */}
      <section className="py-20 px-6 bg-slate-50">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-extrabold text-slate-900 mb-3">🔥 Khóa học nổi bật</h2>
            <p className="text-slate-500 max-w-xl mx-auto">
              Khám phá những khóa được nhiều học viên đăng ký để học tập và phát triển kỹ năng nghề nghiệp.
            </p>
          </div>

          {featured?.length === 0 && <p className="text-center text-slate-500">Chưa có khóa học để hiển thị.</p>}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {featured === null
              ? Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="bg-white rounded-2xl border border-slate-100 shadow-sm h-80 animate-pulse" />
                ))
              : featured.map((c) => {
                  const price = formatPrice(c.price);
                  const level = c.learning_levels?.length > 1 ? 'Cơ bản đến nâng cao' : LEVEL_LABEL[c.level] || 'Cơ bản';
                  return (
                    <div
                      key={c.id}
                      className="course-display-card bg-white overflow-hidden hover:shadow-md hover:-translate-y-1 transition-all duration-300 flex flex-col"
                    >
                      <CourseCover course={c} />
                      <div className="p-5 flex flex-col flex-1">
                        <span className="text-xs font-semibold text-primary mb-1.5">{level}</span>
                        {c.category_name && <span className="course-display-category mb-1">{c.category_name}</span>}
                        <h3 className="font-bold text-slate-900 mb-1.5 leading-snug break-words">{c.title}</h3>
                        <p className="text-xs text-slate-500 mb-3">
                          👨‍🏫 {c.teacher_name || 'Giảng viên StudyOnline'}
                          {c.enrollment_count != null && <> · 👥 {Number(c.enrollment_count) || 0} học viên</>}
                        </p>
                        <p className="text-sm text-slate-500 mb-4 line-clamp-2 flex-1">{c.description}</p>
                        <p className="text-xs text-slate-600 mb-3">
                          {c.chapter_count} chương · {c.lesson_count} bài học
                          {videoTime(c.video_duration) && ` · Video ${videoTime(c.video_duration)}`}
                        </p>
                        <div className="flex items-center justify-between mt-auto pt-1">
                          <span className={`font-bold text-sm ${price.free ? 'text-emerald-600' : 'text-primary'}`}>
                            {price.free ? '🆓 Miễn phí' : price.text}
                          </span>
                          <Link to={`/courses/${c.id}`} className="inline-block py-1 text-sm font-semibold text-primary hover:text-primary-hover">
                            Xem thêm →
                          </Link>
                        </div>
                      </div>
                    </div>
                  );
                })}
          </div>

          <div className="text-center mt-10">
            <Link
              to="/courses"
              className="inline-block px-8 py-3 border-2 border-primary text-primary font-semibold rounded-xl hover:bg-primary-light transition-all duration-300"
            >
              Xem tất cả khóa học →
            </Link>
          </div>
        </div>
      </section>

      {/* FEATURES — Lý do chọn StudyOnline (nội dung lấy từ mảng FEATURES ở đầu file) */}
      <section className="py-20 px-6">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-extrabold text-center mb-12 text-slate-900">Tại sao chọn StudyOnline?</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6">
            {FEATURES.map((f) => (
              <div
                key={f.title}
                className="bg-white rounded-2xl p-8 shadow-sm border border-slate-100 text-center hover:shadow-md hover:-translate-y-1 transition-all duration-300"
              >
                <div className="text-4xl mb-4">{f.icon}</div>
                <h3 className="text-lg font-bold mb-2">{f.title}</h3>
                <p className="text-slate-500 text-sm">{f.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA — Lời kêu gọi đăng ký */}
      <section className="bg-gradient-to-r from-primary to-violet-600 text-white text-center py-20 px-6">
        <div className="max-w-3xl mx-auto">
          <h2 className="text-3xl font-extrabold mb-4">Học theo lịch của bạn</h2>
          <p className="opacity-85 mb-8 text-lg">Tạo tài khoản để lưu tiến độ và tiếp tục học khi có thời gian.</p>
          <Link
            to="/register"
            className="inline-block px-10 py-4 bg-white text-primary font-bold rounded-xl hover:bg-primary-light transition-all duration-300 shadow-lg hover:shadow-xl hover:-translate-y-0.5 text-base"
          >
            Tạo tài khoản
          </Link>
        </div>
      </section>
    </>
  );
}
