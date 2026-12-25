import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import LevelOverview from './LevelOverview';
import useDashboardPlacement from './LearnerOnboarding';
import { useEffect, useMemo, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { courseService } from '../../services/courseService';
import { enrollmentService } from '../../services/enrollmentService';
import { progressService } from '../../services/progressService';
import { skills } from '../../services/placement';
import { LEARNING_GOALS } from '../../utils/learningProfile';
import { COURSE_LEVEL_LABELS } from '../../components/common/CourseClassification';
import { DashboardCards, StageProgress } from '../../components/common/SuggestedCourses';
import StudyRecommendationSummary from '../../components/common/StudyRecommendationSummary';
import { buildDashboardOverview } from '../../utils/dashboardOverview';
import '../../assets/css/student-dashboard.css';

function SkillSummary({ result }) {
  const current = result.stage.profile.current;
  return <section className="home-skills">
    <div className="home-row"><h2>Năng lực hiện tại</h2><Link className="home-link" to="/student/progress">Biểu đồ →</Link></div>
    {Object.entries(skills).map(([key,label]) =>
      <div className="home-score" key={key}>
        <span>{label}</span>
        <progress aria-label={label} max="100" value={current[key]} />
        <b>{current[key]}%</b>
      </div>)}
    <Link className="home-link" to="/student/placement">Xem kết quả và lộ trình →</Link>
  </section>;
}

function NextStep({ result, focus, choices, select, loading, failed, retry, pending }) {
  const { state } = useLocation();
  const stage = result?.stage;
  const recommended = result?.courses?.[0];
  const goal = result?.goal && LEARNING_GOALS[result.goal].label;
  const current = stage?.name === 'specialist' ? 'Chuyên sâu' : COURSE_LEVEL_LABELS[result?.level];
  let label, title, description, action, to;
  if (result?.in_progress || (pending && !result)) {
    label = 'Kiểm tra đầu vào';
    title = result?.in_progress ? 'Bạn có bài kiểm tra đang làm' : 'Bạn muốn học tiếng Anh để làm gì?';
    description = result?.in_progress ? 'Mở lại bài để tiếp tục hoặc xem kết quả nếu đã hết giờ.' :
      'Chọn mục tiêu và làm 40 câu trong 40 phút để nhận lộ trình phù hợp.';
    action = result?.in_progress ? 'Tiếp tục làm bài' : 'Chọn mục tiêu';
    to = '/student/placement';
  } else if (stage?.complete) {
    label = 'Kết quả chặng · ' + current;
    title = stage.score == null ? 'Hoàn tất các bài kiểm tra' : 'Điểm tổng hợp ' + stage.score + '/100';
    description = stage.score == null ? 'Bạn đã học đủ bài. Xem những điểm còn thiếu để được xét trình độ.' :
      stage.score < 50 ? 'Hãy bổ sung các kiến thức còn yếu.' : stage.score < 70 ? 'Hãy luyện thêm để cải thiện kết quả.' :
      stage.name==='advanced' ? 'Bạn đã đạt bậc cao nhất. Đạt 85 điểm để học chuyên sâu.' : 'Bạn đã hoàn thành chặng chuyên sâu.';
    action = 'Xem chi tiết chặng';
    to = '#home-courses';
  } else if (loading) {
    return <section className="home-focus" role="status">Đang tải khóa học…</section>;
  } else if (failed) {
    return <section className="home-focus" role="alert">Chưa tải được danh sách khóa học. {retry}</section>;
  } else if (focus) {
    label = focus.status === 'notstarted' ? 'Khóa đã đăng ký' : 'Tiếp tục học';
    title = focus.title;
    action = focus.status === 'notstarted' ? 'Bắt đầu học' : 'Vào học ngay';
    to = '/chapters?course_id=' + focus.id;
  } else if (recommended) {
    label = 'Lộ trình · ' + current;
    title = goal;
    description = 'Nên bắt đầu với “' + recommended.title + '”.';
    action = 'Xem khóa đề xuất';
    to = '#home-courses';
  } else if (result === undefined) {
    return <section className="home-focus"><h2>Khám phá khóa học</h2><div className="home-actions"><Link to="/student/courses">Xem danh mục →</Link></div></section>;
  } else if (!result) {
    label = 'Kiểm tra đầu vào';
    title = 'Xác định trình độ tiếng Anh';
    description = 'Hoàn thành bài kiểm tra 40 câu trong 40 phút để nhận gợi ý theo mục tiêu.';
    action = 'Làm bài đầu vào';
    to = '/student/placement';
  } else {
    label = 'Lộ trình · ' + current;
    title = goal;
    description = 'Khám phá thêm khóa học theo mục tiêu của bạn.';
    action = 'Khám phá khóa học';
    to = '/student/courses?goal='+result.goal+'&level='+result.level;
  }
  const studying = focus && to.startsWith('/chapters');
  return <section className="home-focus">
    <div className="home-kicker">{label}</div>
    <h2>{title}</h2>
    {description && <p>{description}</p>}
    {studying && focus.progress && <div className="home-completion">
      <div className="home-row"><span>{focus.progress.done}/{focus.progress.total} bài hoàn thành</span><b>{focus.progress.percent}%</b></div>
      <progress aria-label="Tiến độ khóa học" max="100" value={focus.progress.percent}/>
    </div>}
    <div className="home-actions">
      {to.startsWith('#') ? <a href={to}>{action} →</a> : <Link to={to} state={state}>{action} →</Link>}
      {studying && choices.length>1 && <select aria-label="Chọn khóa để học" value={focus.id} onChange={e=>select(e.target.value)}>
        {choices.map(c=><option key={c.id} value={c.id}>{c.title}</option>)}
      </select>}
    </div>
  </section>;
}

export default function Dashboard() {
  const { user } = useAuth();
  return <StudentHome key={user.id} user={user}/>;
}

function StudentHome({ user }) {
  const pending = user.onboarding_required;
  const { result, error, reload } = useDashboardPlacement();
  return <main className="s-main student-dashboard">
    <header className="home-row home-heading">
      <div><h1>Xin chào, {user.fullname || 'bạn'}!</h1><p>{user.email}</p></div>
      {!pending && <Link className="home-link" to="/student/my-courses">Khóa học của tôi →</Link>}
    </header>
    {error && <div className="home-error" role="alert">{error} <button onClick={reload}>Thử lại</button></div>}
    {result === undefined && !error ? <p role="status">Đang tải góc học tập…</p>
      : pending ? !error && <NextStep result={result} pending/>
      : <DashboardContent result={result}/>}
  </main>;
}

// Trạng thái ban đầu: các nguồn dữ liệu đều chưa có (null) và đang chờ tải
const INITIAL = {
  catalog: null,
  enrolledIds: null,
  progress: null,
  pending: { catalog: true, enrolledIds: true, progress: true },
};

function DashboardContent({ result }) {
  const [state, setState] = useState(INITIAL);
  // Tăng version để tải lại toàn bộ dữ liệu (nút "Thử lại")
  const [version, setVersion] = useState(0);
  const catalogRevision = useCatalogRevision();
  // Khóa học viên chọn ở ô "Chọn khóa để học" (rỗng = lấy khóa đầu tiên)
  const [selectedCourseId, setSelectedCourseId] = useState('');

  // Tải các nguồn dữ liệu song song để mỗi phần có thể cập nhật độc lập
  useEffect(() => {
    let active = true;
    setState(INITIAL);
    (async () => {
      const requests = [
        ['catalog', () => courseService.getCourses()], // danh mục khóa học
        ['enrolledIds', () => enrollmentService.getEnrolledIds()], // id các khóa đã đăng ký
        ['progress', () => progressService.getProgress()], // tiến độ từng khóa
      ];
      await Promise.allSettled(requests.map(async ([key, request]) => {
        let value = null;
        try {
          const response = await request();
          if (response?.ok && response.data?.success !== false) {
            const payload = key === 'progress' ? response.data?.data?.courses : response.data?.data;
            if (Array.isArray(payload)) value = payload;
          }
        } catch { /* Lỗi thì giữ value = null, ô tương ứng tự báo "Chưa tải được" */ }
        // Nguồn nào tải xong thì cập nhật riêng nguồn đó
        if (active) setState(previous => ({ ...previous, [key]: value, pending: { ...previous.pending, [key]: false } }));
      }));
    })();
    return () => { active = false; };
  }, [version, catalogRevision]);

  // Ghép danh mục + khóa đã đăng ký + tiến độ thành số liệu cho trang (hàm ở utils/dashboardOverview.js)
  const overview = useMemo(
    () => buildDashboardOverview(state.catalog, state.enrolledIds, state.progress),
    [state.catalog, state.enrolledIds, state.progress],
  );
  const { metrics } = overview;
  // Khóa hiển thị ở ô "Tiếp tục học": khóa đã chọn, mặc định là khóa đầu danh sách
  const focusCourse = overview.continueCourses.find(course => String(course.id) === selectedCourseId) || overview.continueCourses[0];
  const coreLoading = state.pending.catalog || state.pending.enrolledIds || (!!metrics.enrolled && state.pending.progress);
  // Các khóa đã đăng ký, truyền cho phần "Gợi ý học tập cho bạn"
  const selectedCourses = useMemo(
    () => overview.enrolled?.map(c => ({ course_id: c.id, course_title: c.title })) || [],
    [overview.enrolled],
  );
  // Nút "Thử lại" dùng chung cho mọi ô bị lỗi
  const retry = (
    <button type="button" className="s-btn s-btn-ghost s-btn-sm" onClick={() => setVersion(value => value + 1)}>
      Thử lại
    </button>
  );
  const stage = result?.stage;
  const catalog = useMemo(() => new Map(state.catalog?.map(c=>[Number(c.id), c])), [state.catalog]);
  const joined = new Set(state.enrolledIds?.map(Number));
  const stats = [
    ['Đã đăng ký', metrics.enrolled],
    ['Đang học', metrics.inProgress],
    ['Đã hoàn thành', metrics.completed],
    ['Bài đã học', metrics.totalLessons ? metrics.doneLessons + '/' + metrics.totalLessons : null],
  ];
  function enrolled(id) {
    setState(prev=>({...prev,enrolledIds:prev.enrolledIds && [...new Set([...prev.enrolledIds,id])]}));
  }
  return <>
    {stage && <LevelOverview stage={stage}/>}
    <div className={stage ? 'home-top' : ''}>
      <NextStep result={result} focus={focusCourse} choices={overview.continueCourses}
        select={setSelectedCourseId} loading={coreLoading} failed={!overview.enrolled} retry={retry}/>
      {stage && <SkillSummary result={result}/>}
    </div>
    {!!metrics.enrolled && <section className="home-stats" aria-label="Tổng quan học tập">
      {stats.map(([label,value])=><div key={label}><b>{value ?? '—'}</b><span>{label}</span></div>)}
      <Link className="home-link" to="/student/progress">Xem tiến độ →</Link>
    </section>}
    {!!metrics.enrolled && !state.pending.progress && !state.progress && <div role="alert" className="home-error">Chưa tải được tiến độ. {retry}</div>}
    {stage && <section id="home-courses" className="pt-recommendations">
      <div className="home-row">
        <h2>{stage.complete ? 'Chặng đã hoàn thành' : 'Khóa học đề xuất'}</h2>
        <Link className="home-link" to={'/student/courses?goal='+result.goal+'&level='+result.level}>Xem tất cả →</Link>
      </div>
      {(focusCourse || stage.complete) && <p className="home-goal">{LEARNING_GOALS[result.goal].label} · {stage.name==='specialist'?'Chuyên sâu':COURSE_LEVEL_LABELS[result.level]}</p>}
      {!!result.courses.length && (state.pending.catalog ? <p role="status">Đang tải danh mục…</p> :
        !state.catalog ? <div role="alert">Chưa tải được danh mục. {retry}</div> :
        <DashboardCards courses={result.courses} catalog={catalog} scores={stage.profile.current} joined={joined} onEnrolled={enrolled}/>)}
      <details id="stage-details" className="home-stage" open={!!stage.bonus.length || stage.complete || !!stage.review.length || !result.courses.length}>
        <summary>Tiến độ chặng · {stage.progress.filter(c=>c.done===c.total).length}/{stage.total} khóa hoàn thành</summary>
        <StageProgress stage={stage}/>
      </details>
    </section>}
    {!!metrics.enrolled && <StudyRecommendationSummary courses={selectedCourses} pageSize={3}/>}
    <nav className="home-tools" aria-label="Truy cập nhanh">
      <Link to="/quiz">Luyện Quiz ↗</Link>
      <Link to="/student/ai-tutor">Hỏi AI Tutor ↗</Link>
      <Link to="/student/progress">Tiến độ học tập ↗</Link>
      <Link to="/student/courses">Khám phá khóa học ↗</Link>
      {result === null && focusCourse && <Link to="/student/placement">Kiểm tra đầu vào ↗</Link>}
    </nav>
  </>;
}
