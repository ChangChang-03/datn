import { COURSE_LEVEL_LABELS } from './CourseClassification';
import CourseCover from './CourseCover';
import { videoTime } from '../../utils/videoDuration';
import './CourseCard.css';

const courseStatuses = {
  published: 'Đã xuất bản',
  draft: 'Bản nháp',
  archived: 'Lưu trữ',
};

export function CourseStatus({ status }) {
  const isKnown = Object.hasOwn(courseStatuses, status);
  return (
    <span className={`catalog-tag${isKnown ? ` catalog-status-${status}` : ''}`}>
      {isKnown ? courseStatuses[status] : status || '—'}
    </span>
  );
}

export default function CourseCard({
  course,
  id,
  status,
  teacherFallback = 'Giảng viên StudyOnline',
  showPrice = true,
  actions,
  children,
}) {
  const price = Number(course.price);
  return (
    <article className="catalog-card" id={id} data-course-id={course.id}>
      <CourseCover course={course} />
      <div className="catalog-card-body">
        <h3>{course.title || 'Khóa học'}</h3>
        <div className="catalog-card-tags">
          {course.category_name && <span className="catalog-tag">{course.category_name}</span>}
          <span className="catalog-tag">{course.learning_levels?.length > 1 ? 'Cơ bản đến nâng cao' : COURSE_LEVEL_LABELS[course.level] || 'Chưa cập nhật trình độ'}</span>
          {status}
        </div>
        <p className="catalog-card-note">{course.teacher_name || teacherFallback}</p>
        {(course.lesson_count != null || course.document_count != null) && (
          <div className="catalog-card-metrics">
            {course.chapter_count != null && <span>{course.chapter_count} chương</span>}
            {course.lesson_count != null && <span>{Number(course.lesson_count) || 0} bài học</span>}
            {course.document_count != null && <span>{Number(course.document_count) || 0} tài liệu</span>}
            {videoTime(course.video_duration) && (
              <span className="catalog-video-time">Thời lượng video · {videoTime(course.video_duration)}</span>
            )}
          </div>
        )}
        {children}
        {showPrice && (
          <p className="catalog-card-price">
            {price > 0 ? `${price.toLocaleString('vi-VN')} ₫` : 'Miễn phí'}
          </p>
        )}
      </div>
      {actions && <div className="catalog-card-actions">{actions}</div>}
    </article>
  );
}
