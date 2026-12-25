import CourseThumb from './CourseThumb';
import './CourseCover.css';

// Illustration tile, accent color, background tint and phrase to emphasize.
const designs = {
  'nen-tang-sinh-vien': [5, '#0d6668', '#e5f8f7', 'đại học'],
  'lam-viec-nhom': [12, '#125f64', '#e8f9f6', 'thuyết trình'],
  'phan-bien-hoi-thao': [9, '#983942', '#ffeff0', 'học thuật'],
  'nghe-de-co-ban': [8, '#13498d', '#e9f3ff', 'cơ bản'],
  'doc-nghe-nghien-cuu': [13, '#294e97', '#e6f0ff', 'nghiên cứu'],
  'ngay-dau-di-lam': [7, '#255897', '#ecf3ff', 'đi làm'],
  'email-hop-truc-tuyen': [15, '#673698', '#f4edff', 'trực tuyến'],
  'xu-ly-khung-hoang': [3, '#5a3893', '#f4edff', 'khách hàng'],
  'on-thi-nhap-mon': [13, '#164f98', '#e8f2ff', 'ôn thi'],
  'viet-hoc-thuat': [14, '#146359', '#e4f6f2', 'học thuật'],
  'ung-tuyen-thuc-tap': [15, '#673698', '#f4edff', 'thực tập'],
  'dam-phan-du-an': [6, '#5c3788', '#f4efff', 'quản lý dự án'],
  'tieng-anh-thuc-hanh': [0, '#1d53a0', '#eaf2ff', 'thực hành'],
  'giao-tiep-co-ban': [1, '#176b63', '#e7f6ef', 'cơ bản'],
  'giao-tiep-hang-ngay': [2, '#a33d42', '#fff0e9', 'hằng ngày'],
  'giao-tiep-nang-cao': [3, '#5f399d', '#f3edff', 'nâng cao'],
  'tieng-anh-tieu-hoc': [4, '#95600d', '#fff5db', 'mới bắt đầu'],
  'tieng-anh-thcs': [5, '#176977', '#e7f6fa', 'nền tảng'],
  'tieng-anh-thpt': [6, '#573c94', '#f2edff', 'nâng cao'],
  'tieng-anh-cong-so': [7, '#255899', '#e9f0fb', 'công sở'],
  'luyen-toeic': [8, '#114e99', '#e8f1ff', 'TOEIC'],
  'luyen-ielts': [9, '#ae3445', '#fff0ee', 'IELTS'],
  'kham-pha-tieng-anh-cung-be': [10, '#356a3e', '#edf8e6', 'cùng bé'],
  'giao-tiep-co-ban-tre-em': [11, '#9b4064', '#fff0f6', 'cho trẻ em'],
  'tieng-anh-chuyen-nganh': [12, '#235f64', '#e7f6f3', 'chuyên ngành'],
};

const fallbackDesigns = [
  [13, '#1d53a0', '#eaf2ff', ''],
  [14, '#176b63', '#e7f6ef', ''],
  [15, '#5f399d', '#f3edff', ''],
];

export default function CourseCover({ course, compact = false }) {
  const known = Object.hasOwn(designs, course.slug);
  const fallbackIndex = Math.abs(Number(course.id) || 0) % fallbackDesigns.length;
  const [tile, accent, tint, phrase] = known ? designs[course.slug] : fallbackDesigns[fallbackIndex];
  const artwork = (
    <span
      className="course-cover-art"
      style={{ backgroundPosition: `${(tile % 4) * 100 / 3}% ${Math.floor(tile / 4) * 100 / 3}%` }}
    />
  );

  const illustration = known ? artwork : (
    <CourseThumb src={course.thumbnail} className="course-cover-photo" fallback={artwork} />
  );

  if (compact) {
    return (
      <span className="course-cover-thumbnail" style={{ backgroundColor: tint }} aria-hidden="true">
        {illustration}
      </span>
    );
  }

  const title = course.title || 'Khóa học';
  const start = phrase ? title.indexOf(phrase) : -1;

  return (
    <div className="course-cover" style={{ '--cover-accent': accent, '--cover-tint': tint }} aria-hidden="true">
      <div className="course-cover-inner">
        <span className={`course-cover-title${phrase === 'TOEIC' || phrase === 'IELTS' ? ' course-cover-exam' : ''}`}>
          {start < 0 ? title : (
            <>
              {title.slice(0, start)}
              <span>{title.slice(start, start + phrase.length)}</span>
              {title.slice(start + phrase.length)}
            </>
          )}
        </span>
        {illustration}
      </div>
    </div>
  );
}
