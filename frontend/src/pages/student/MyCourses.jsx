import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { courseService } from '../../services/courseService';
import { enrollmentService } from '../../services/enrollmentService';
import { progressService } from '../../services/progressService';
import { buildDashboardOverview } from '../../utils/dashboardOverview';
import CourseCard from '../../components/common/CourseCard';
import '../../assets/css/my-courses.css';

// Các tab lọc theo trạng thái học
const FILTERS = [
  { key: 'all', label: 'Tất cả' },
  { key: 'inprogress', label: 'Đang học' },
  { key: 'notstarted', label: 'Chưa bắt đầu' },
];

// 3 API cần cho trang này
const requests = {
  catalog: () => courseService.getCourses(),
  enrollments: () => enrollmentService.getEnrolledIds(),
  progress: () => progressService.getProgress(),
};

// Hook tải 1 nguồn dữ liệu theo tên (catalog / enrollments / progress).
// Trả về { data, loading, error, retry }; dữ liệu sai định dạng cũng coi là lỗi.
function useCourseResource(key, revision) {
  const [state, setState] = useState({ data: null, loading: true, error: false });
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    setState({ data: null, loading: true, error: false });
    (async () => {
      try {
        const response = await requests[key]();
        const data = key === 'progress' ? response?.data?.data?.courses : response?.data?.data;
        if (!response?.ok || response.data?.success !== true || !Array.isArray(data)) throw new Error('Unavailable resource');
        if (key === 'enrollments' && data.some(id => !Number.isSafeInteger(Number(id)) || Number(id) <= 0)) throw new Error('Invalid enrollment ID');
        if (active) setState({ data, loading: false, error: false });
      } catch {
        if (active) setState({ data: null, loading: false, error: true });
      }
    })();
    return () => { active = false; };
  }, [key, version, revision]);
  return { ...state, retry: () => setVersion(value => value + 1) };
}

export default function MyCourses() {
  // Tải song song: danh mục khóa, id các khóa đã đăng ký, tiến độ
  const revision = useCatalogRevision();
  const catalog = useCourseResource('catalog', revision);
  const enrollments = useCourseResource('enrollments', revision);
  const progress = useCourseResource('progress');
  // Ghép 3 nguồn thành danh sách khóa đã đăng ký, kèm tiến độ và trạng thái học
  const overview = buildDashboardOverview(catalog.data, enrollments.data, progress.data);
  const allCourses = overview.enrolled || [];
  const loading = catalog.loading || enrollments.loading;
  const ready = !loading && !catalog.error && !enrollments.error;
  const [currentFilter, setCurrentFilter] = useState('all');
  const [searchVal, setSearchVal] = useState('');
  const clearFilters = () => { setCurrentFilter('all'); setSearchVal(''); };

  // Lọc theo tab trạng thái + ô tìm kiếm tên khóa
  const filtered = (allCourses || []).filter((c) => {
    const matchFilter = currentFilter === 'all' || c.status === currentFilter;
    const matchSearch = !searchVal || (c.title || '').toLowerCase().includes(searchVal.toLowerCase());
    return matchFilter && matchSearch;
  });

  return (
    <main className="s-main">
      <div className="s-page-title">📚 Khóa học của tôi</div>
      <div className="s-page-subtitle">Các khóa học đã mua và tiến độ học của bạn</div>

      {/* Báo lỗi riêng cho từng nguồn dữ liệu chưa tải được, kèm nút "Thử lại" */}
      {[
        ['catalog', catalog, 'danh sách khóa học'],
        ['enrollments', enrollments, 'trạng thái đăng ký'],
        ['progress', progress, 'tiến độ học tập'],
      ].map(([key, resource, label]) => resource.error && (
        <div className="my-courses-notice" role="alert" key={key}>
          <div>
            <strong>Chưa tải được {label}.</strong>
            <p>{key === 'progress' ? 'Bạn vẫn có thể vào học. Hãy thử lại để lọc theo tiến độ.' : 'Vui lòng thử lại để xem đúng các khóa đã đăng ký.'}</p>
          </div>
          <button type="button" className="s-btn s-btn-outline s-btn-sm" onClick={resource.retry}>Thử lại {label}</button>
        </div>
      ))}
      {ready && enrollments.data.length > allCourses.length && (
        <p className="my-courses-notice" role="status">Một số khóa đã đăng ký hiện không có trong danh mục truy cập được.</p>
      )}

      {/* Thanh lọc: ô tìm kiếm + các tab trạng thái (danh sách tab ở mảng FILTERS) */}
      <div className="s-filter-bar">
        <input
          className="s-input"
          type="search"
          aria-label="Tìm khóa học đã đăng ký"
          placeholder="🔍 Tìm tên khóa học..."
          value={searchVal}
          onChange={(e) => setSearchVal(e.target.value)}
        />
        <div className="s-filter-tabs">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              aria-pressed={currentFilter === f.key}
              disabled={!ready || (f.key !== 'all' && (progress.loading || progress.error))}
              className={`s-filter-tab${currentFilter === f.key ? ' active' : ''}`}
              onClick={() => setCurrentFilter(f.key)}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <div className="catalog-grid" id="courseGrid">
        {loading && (
          <div style={{ color: 'var(--s-text-muted)', padding: '2rem' }}>Đang tải khóa học...</div>
        )}

        {/* Không có khóa nào: chưa đăng ký, hoặc bộ lọc không khớp */}
        {ready && filtered.length === 0 && (
          <div className="s-empty" style={{ gridColumn: '1/-1' }}>
            <div className="icon">📭</div>
            <h3>{enrollments.data.length === 0 ? 'Bạn chưa mua khóa học nào' : 'Không có khóa học phù hợp bộ lọc'}</h3>
            {enrollments.data.length === 0 ? (
              <Link to="/student/courses" className="s-btn s-btn-primary s-btn-sm">Khám phá khóa học</Link>
            ) : (
              <>
                <p>Thử thay đổi bộ lọc hoặc từ khóa tìm kiếm.</p>
                <button type="button" className="s-btn s-btn-outline s-btn-sm" onClick={clearFilters}>Xóa bộ lọc</button>
              </>
            )}
          </div>
        )}

        {/* Mỗi khóa là 1 thẻ: ảnh bìa, tên, giảng viên, tiến độ, nút vào học */}
        {ready &&
          filtered.map((c) => {
            const { status } = c;
            const pct = c.progress?.percent;
            const totalLessons = c.progress?.total;
            const doneLessons = c.progress?.done;

            // Nhãn trạng thái học ở góc thẻ
            const statusBadge =
              status === 'done' ? (
                <span className="s-badge s-badge-green">✅ Hoàn thành</span>
              ) : status === 'notstarted' ? (
                <span className="s-badge s-badge-gray">⏸ Chưa bắt đầu</span>
              ) : status === 'empty' ? (
                <span className="s-badge s-badge-gray">Chưa có bài học</span>
              ) : status === 'inprogress' ? (
                <span className="s-badge s-badge-warn">▶ Đang học</span>
              ) : null;

            return (
              <CourseCard
                key={c.id}
                course={c}
                status={statusBadge}
                showPrice={false}
                actions={(
                  <>
                    <span className="catalog-card-note">Khóa đã đăng ký</span>
                    <Link to={`/chapters?course_id=${c.id}`} className="catalog-action catalog-action-primary">
                      {status === 'notstarted' ? 'Bắt đầu' : status === 'done' ? 'Xem lại' : status === 'inprogress' ? 'Tiếp tục' : 'Vào khóa học'}
                    </Link>
                  </>
                )}
              >
                {c.progress && totalLessons > 0 && (
                  <>
                    <div className="catalog-card-metrics">
                      <span>{doneLessons}/{totalLessons} bài hoàn thành</span>
                      <span>{pct}% hoàn thành</span>
                    </div>
                    <div className="s-progress" role="progressbar" aria-label={`Tiến độ ${c.title}`}
                      aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
                      <div className={`s-progress-bar${status === 'done' ? ' green' : ''}`} style={{ width: `${pct}%` }} />
                    </div>
                  </>
                )}
              </CourseCard>
            );
          })}
      </div>
    </main>
  );
}
