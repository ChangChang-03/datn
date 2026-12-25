import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import { CategoryOptions, COURSE_LEVEL_LABELS } from '../../components/common/CourseClassification';
import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { courseService } from '../../services/courseService';
import { enrollmentService } from '../../services/enrollmentService';
import { LEARNING_GOALS, readLearningGoal, readLearningLevel } from '../../utils/learningProfile';
import StudentCourseCards from '../../components/common/StudentCourseCards';
import '../../assets/css/student-courses.css';

// Request lỗi thì giữ trạng thái "không rõ", không được coi là danh sách rỗng
function useDiscoveryList(request, transform, revision) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(false);
    (async () => {
      try {
        const response = await request();
        const rows = response?.data?.data;
        if (!response?.ok || response.data?.success !== true || !Array.isArray(rows)) throw new Error('Unavailable list');
        if (active) setData(transform(rows));
      } catch {
        if (active) { setData(null); setError(true); }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, [request, transform, version, revision]);
  return { data, setData, loading, error, retry: () => setVersion(value => value + 1) };
}
const loadCatalog = () => courseService.getCourses();
const loadCategories = () => courseService.getCategories();
const searchKey = (value) => (value || '').toLowerCase().normalize('NFD').replace(/\p{Mark}/gu, '').replace(/đ/g, 'd');
const loadEnrollments = () => enrollmentService.getEnrolledIds();
const keepRows = rows => rows;
const normalizeEnrollmentIds = rows => {
  if (rows.some(id => !Number.isSafeInteger(Number(id)) || Number(id) <= 0)) throw new Error('Invalid enrollment IDs');
  return new Set(rows.map(Number));
};

/** Trang khám phá khóa học của học viên (/student/courses) */
export default function Courses() {

  const [searchParams, setSearchParams] = useSearchParams();
  const goalFilter = readLearningGoal(searchParams.get('goal'));
  const levelFilter = readLearningLevel(searchParams.get('level'));

  function setProfileFilter(key, value) {
    setSearchParams((params) => {
      const next = new URLSearchParams(params);
      if (value) next.set(key, value);
      else next.delete(key);
      return next;
    }, { replace: true });
  }

  const revision = useCatalogRevision();
  const catalog = useDiscoveryList(loadCatalog, keepRows, revision);
  const categories = useDiscoveryList(loadCategories, keepRows, revision).data ?? [];
  const enrollments = useDiscoveryList(loadEnrollments, normalizeEnrollmentIds, revision);
  const allCourses = catalog.data;
  const enrolledIds = enrollments.data;
  const setEnrolledIds = enrollments.setData;
  const loading = catalog.loading || enrollments.loading;
  const ready = !loading && !catalog.error && !enrollments.error && allCourses !== null && enrolledIds !== null;
  // Bộ lọc: từ khóa tìm kiếm, cách sắp xếp
  const [searchVal, setSearchVal] = useState('');
  const [currentSort, setCurrentSort] = useState('newest');
  const [categoryFilter, setCategoryFilter] = useState('');

  // Khóa chưa đăng ký: trang Khám phá chỉ hiện các khóa này (khóa đã đăng ký nằm ở "Khóa học của tôi")
  const available = useMemo(
    () => (allCourses && enrolledIds ? allCourses.filter((c) => c.status === 'published' && !enrolledIds.has(Number(c.id))) : []),
    [allCourses, enrolledIds],
  );

  // Lọc theo từ khóa (tên hoặc mô tả), rồi sắp xếp theo lựa chọn (A-Z, Z-A, giá tăng/giảm)
  const filtered = useMemo(() => {
    const q = searchKey(searchVal.trim());
    let list = available.filter(c =>
      (!categoryFilter || String(c.category_id) === categoryFilter) &&
      (!goalFilter || (c.learning_goals?.includes(goalFilter) ?? LEARNING_GOALS[goalFilter].categories.includes(c.category_slug))) &&
      (!levelFilter || (c.learning_levels ?? [c.level]).includes(levelFilter)) &&
      (!q || [c.title, c.description, c.audience, c.category_name].some(field => searchKey(field).includes(q)))
    );
    if (currentSort === 'az') list = [...list].sort((a, b) => (a.title || '').localeCompare(b.title || ''));
    if (currentSort === 'za') list = [...list].sort((a, b) => (b.title || '').localeCompare(a.title || ''));
    if (currentSort === 'price_asc') list = [...list].sort((a, b) => (+a.price || 0) - (+b.price || 0));
    if (currentSort === 'price_desc') list = [...list].sort((a, b) => (+b.price || 0) - (+a.price || 0));
    return list;
  }, [available, searchVal, currentSort, categoryFilter, goalFilter, levelFilter]);

  return (
    <main className="s-main">
      {/* Hero */}
      <div className="explore-hero">
        <h1>🌐 Khám phá khóa học</h1>
        <p>Tìm khóa học phù hợp, xem nội dung và đăng ký để bắt đầu học.</p>
        <div className="hero-search">
          <input
            type="search"
            aria-label="Tìm kiếm khóa học"
            id="heroSearch"
            placeholder="Tìm tên khóa học, chủ đề, kỹ năng..."
            autoComplete="off"
            value={searchVal}
            onChange={(e) => setSearchVal(e.target.value)}
          />

        </div>
        <div className="stats-row" id="statsRow">
          {loading ? (
            <span>⏳ Đang tải...</span>
          ) : !ready ? <span>Chưa xác định được số khóa học chưa đăng ký</span> : (
            <>
              <span>📚 {available.length} khóa học chưa đăng ký</span>
              <span>✅ {enrolledIds.size} đã đăng ký</span>
            </>
          )}
        </div>
      </div>

      {/* Sort bar */}
      <div className="sort-bar" style={{ flexWrap: 'wrap', gap: '0.5rem' }}>
        <div className="count" id="countLabel">
          {loading ? (
            'Đang tải...'
          ) : !ready ? 'Chưa tải đủ dữ liệu' : (
            <>
              Hiển thị <strong>{filtered.length}</strong> / {available.length} khóa học
            </>
          )}
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
          <select aria-label="Lọc theo mục tiêu" disabled={!ready} value={goalFilter}
            onChange={event => { setCategoryFilter(''); setProfileFilter('goal', event.target.value); }}>
            <option value="">Tất cả mục tiêu</option>
            {Object.entries(LEARNING_GOALS).map(([key, item]) => <option key={key} value={key}>{item.label}</option>)}
          </select>
          <select aria-label="Lọc theo danh mục" disabled={!ready} value={categoryFilter}
            onChange={event => setCategoryFilter(event.target.value)}>
            <CategoryOptions categories={categories.filter(cat => allCourses?.some(c => c.status === 'published' && c.category_id === cat.id))} />
          </select>
          <select aria-label="Lọc theo trình độ" disabled={!ready} value={levelFilter}
            onChange={event => setProfileFilter('level', event.target.value)}>
            <option value="">Tất cả trình độ</option>
            {Object.entries(COURSE_LEVEL_LABELS).map(([level, label]) => <option key={level} value={level}>{label}</option>)}
          </select>
        <select disabled={!ready} aria-label="Sắp xếp khóa học" id="sortSelect" value={currentSort} onChange={(e) => setCurrentSort(e.target.value)}>
          <option value="newest">Mới nhất</option>
          <option value="az">A → Z</option>
          <option value="za">Z → A</option>
          <option value="price_asc">Giá thấp → cao</option>
          <option value="price_desc">Giá cao → thấp</option>
        </select>
        </div>
      </div>

      {catalog.error && <div className="explore-load-error" role="alert">
        <div><strong>Chưa tải được danh sách khóa học.</strong><p>Vui lòng kiểm tra kết nối và thử lại.</p></div>
        <button type="button" className="s-btn s-btn-outline s-btn-sm" onClick={catalog.retry}>Thử lại danh sách khóa học</button>
      </div>}
      {enrollments.error && <div className="explore-load-error" role="alert">
        <div><strong>Chưa tải được trạng thái đăng ký.</strong><p>Cần kiểm tra các khóa bạn đã đăng ký trước khi hiển thị khóa mới.</p></div>
        <button type="button" className="s-btn s-btn-outline s-btn-sm" onClick={enrollments.retry}>Thử lại trạng thái đăng ký</button>
      </div>}
      {/* Course Grid */}
      <div className="catalog-grid" id="courseGrid">
        {loading && (
          <>
            <div className="skeleton-card">
              <div className="sk sk-thumb"></div>
              <div className="sk-body">
                <div className="sk sk-line w80"></div>
                <div className="sk sk-line w60"></div>
                <div className="sk sk-line w40"></div>
              </div>
            </div>
            <div className="skeleton-card">
              <div className="sk sk-thumb"></div>
              <div className="sk-body">
                <div className="sk sk-line w80"></div>
                <div className="sk sk-line w60"></div>
                <div className="sk sk-line w40"></div>
              </div>
            </div>
            <div className="skeleton-card">
              <div className="sk sk-thumb"></div>
              <div className="sk-body">
                <div className="sk sk-line w80"></div>
                <div className="sk sk-line w60"></div>
                <div className="sk sk-line w40"></div>
              </div>
            </div>
          </>
        )}

        {ready && filtered.length === 0 && (
          // Đã đăng ký hết mọi khóa -> báo riêng, khác với trường hợp lọc không ra kết quả
          <div className="no-result">
            {allCourses.length > 0 && available.length === 0 ? (
              <>
                <div className="icon">🎉</div>
                <h3>Bạn đã đăng ký tất cả khóa học</h3>
                <p>
                  Tiếp tục học tại <Link to="/student/my-courses">Khóa học của tôi</Link>.
                </p>
              </>
            ) : allCourses.length === 0 ? <>
              <div className="icon">📚</div><h3>Chưa có khóa học để khám phá</h3><p>Hãy quay lại khi có khóa học mới.</p>
            </> : (
              <>
                <div className="icon">🔎</div>
                <h3>Không tìm thấy khóa học</h3>
                <p>{goalFilter || levelFilter ? 'Hãy thử đổi trình độ hoặc bỏ bộ lọc mục tiêu.' : 'Thử từ khóa khác nhé.'}</p>
                {searchVal && <button type="button" className="s-btn s-btn-outline s-btn-sm" onClick={() => setSearchVal('')}>Xóa tìm kiếm</button>}
              </>
            )}
          </div>
        )}

        {ready && <StudentCourseCards courses={filtered} available={available}
          onEnrolled={id => setEnrolledIds(previous => new Set(previous).add(id))} />}
      </div>
    </main>
  );
}
