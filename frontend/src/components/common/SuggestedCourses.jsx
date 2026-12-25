import { useEffect, useState } from 'react';
import StudentCourseCards from './StudentCourseCards';
import { courseService } from '../../services/courseService';
import { Link } from 'react-router-dom';
import { COURSE_LEVEL_LABELS } from './CourseClassification';
import { LEARNING_GOALS } from '../../utils/learningProfile';
import { skills } from '../../services/placement';

import './StageProgress.css';

const stageLabel = name => name === 'specialist' ? 'Chuyên sâu' : COURSE_LEVEL_LABELS[name];

export function LevelSummary({ stage }) {
  return <div className="stage-overview">
    <div className="pt-between"><strong>Trình độ hiện tại · {stageLabel(stage.level)}</strong>
      <span>Đầu vào · {stageLabel(stage.initial)} ({stage.initial_score}/100)</span>
    </div>
    {stage.history.map(h=><p key={h.name}>
      {h.simulation && <strong>[Dữ liệu kiểm thử] </strong>}{stageLabel(h.name)} → {stageLabel(h.next)} · <b>{h.score}/100</b> (Quiz {h.quiz}%, cuối khóa {h.final}%, tiến độ 100%)
    </p>)}
    {stage.summary && <p><b>Nhận xét của AI</b> · {stage.summary}</p>}
  </div>;
}

export function StageProgress({ stage }) {
  const count = stage.progress.filter(c => c.done === c.total).length;
  return <div className="stage-overview">
    <p>Quiz chương (30%) · Kiểm tra cuối khóa (50%) · Tiến độ (20%)</p>
    <p>Hệ thống xét khi học đủ bài và có đủ điểm. Từ 70 điểm lên một bậc nếu còn bậc tiếp theo. Từ 85 điểm có thêm nội dung chuyên sâu.</p>
    {stage.score != null && <p><b>Điểm chặng {stage.score}/100</b> · Quiz {stage.quiz}% · Cuối khóa {stage.final}% · Tiến độ {stage.completion}%</p>}
    <div className="pt-between">
      <strong>{stage.name === 'specialist' ? 'Chặng chuyên sâu' : 'Chặng hiện tại'}</strong>
      <span>{count}/{stage.total} khóa đã hoàn thành trong chặng</span>
    </div>
    {stage.progress.map(c => <div key={c.id} className="stage-item">
      <div className="pt-between">
        <Link to={'/chapters?course_id='+c.id}>{c.title}</Link>
        <span>{c.done}/{c.total} bài · {Math.floor(100*c.done/c.total)}%</span>
      </div>
      <progress max={c.total} value={c.done} aria-label={c.title}/>
      {c.marks.map((m,i) => <small key={i} className={m.pct!=null && m.pct<70?'stage-weak':''}>
        {m.chapter ? 'Quiz chương '+m.chapter : 'Kiểm tra cuối khóa'} · {m.pct==null?'Chưa làm':m.pct+'%'+(m.pct<70?' · Nên ôn lại':'')}
      </small>)}
      {c.unconfigured && <p>Khóa chưa đủ bài kiểm tra. Vui lòng liên hệ giảng viên.</p>}
      {c.summary && <p><b>Nhận xét của AI</b> · {c.summary}</p>}
    </div>)}
    {stage.progress.length < stage.total && <p>Một số khóa trong chặng chưa có bài được xuất bản.</p>}
    {stage.complete && <div className="stage-next">
      <strong>{{
        missing: 'Đã học đủ bài. Cần đủ điểm Quiz chương và cuối khóa để xét trình độ.',
        supplement: 'Hãy học bổ sung các nội dung còn yếu trước khi luyện lại.',
        practice: 'Giữ trình độ hiện tại. Hãy ôn tập và cải thiện điểm Quiz.',
        passed: stage.name==='advanced'?'Bạn đã đạt bậc cao nhất. Từ 85 điểm, bạn có thêm chặng chuyên sâu.':'Bạn đã hoàn thành lộ trình chuyên sâu.',
        excellent: 'Bạn đã hoàn thành lộ trình chuyên sâu.'
      }[stage.outcome]}</strong>
      {stage.outcome==='missing' && <Link to="/quiz">Xem các bài kiểm tra →</Link>}
    </div>}
    {!!stage.bonus.length && <div className="stage-next"><strong>Nội dung chuyên sâu đã mở thêm</strong>
      {stage.bonus.map(c=><Link key={c.id} to={c.enrolled?'/lesson?id='+c.lesson_id:'/courses/'+c.id}>{c.title} →</Link>)}
    </div>}
    {!!stage.review.length && <div className="stage-review"><strong>Bài nên ôn lại</strong>
      {stage.review.map(c=><Link key={c.id} to={c.enrolled?'/lesson?id='+c.lesson_id:'/courses/'+c.id}>
        {c.title} · {c.lesson} →</Link>)}
    </div>}
  </div>;
}

function RecommendedGrid({ courses, scores }) {
  const [catalog, setCatalog] = useState(null);
  const [retry, setRetry] = useState(0);
  const [joined, setJoined] = useState(new Set());
  useEffect(() => {
    let active = true;
    setCatalog(null);
    courseService.getCourses().then(response => {
      const rows = response?.data?.data;
      if (active) setCatalog(response?.ok && Array.isArray(rows)
        ? new Map(rows.map(c => [Number(c.id), c])) : false);
    }).catch(() => { if (active) setCatalog(false); });
    return () => { active = false; };
  }, [retry]);

  if (catalog === null) return <p role="status">Đang tải thông tin khóa học…</p>;
  if (!catalog) return <p role="alert">Không tải được thông tin khóa học. <button onClick={() => setRetry(n => n+1)}>Thử lại</button></p>;
  return <DashboardCards courses={courses} scores={scores} catalog={catalog} joined={joined} onEnrolled={id=>setJoined(previous=>new Set(previous).add(id))} />;
}

export function DashboardCards({ courses, scores, catalog, joined, onEnrolled }) {
  const cards = courses.map(c => {
    const info = catalog.get(Number(c.id));
    return info && { ...c, ...info, enrolled: c.enrolled || joined.has(Number(c.id)) };
  }).filter(Boolean);
  if (!cards.length) return <p>Chưa có khóa học phù hợp trong danh mục.</p>;
  return <div className="catalog-grid">
    <StudentCourseCards courses={cards} onEnrolled={onEnrolled}
      renderHint={(course, index) => {
        const gaps = course.skills.filter(skill => scores[skill] < 70);
        const focus = (gaps.length ? gaps : course.skills).slice(0, 2);
        return <div className="course-hint">
          <strong>{index === 0 ? 'Ưu tiên học trước' : 'Gợi ý học tập'}</strong>
          {focus.length > 0 && <div>{gaps.length ? 'Củng cố' : 'Luyện thêm'} {focus.map(s => skills[s].toLowerCase() + ' (' + scores[s] + '%)').join(' và ')}.</div>}
          <div>Chương {course.chapter}, bài {course.position} · {course.lesson}</div>
        </div>;
      }} />
  </div>;
}

export default function SuggestedCourses({ data, courses, error, onRetry }) {
  return <section className="pt-panel pt-recommendations">
    <div className="pt-between">
      <h2>Khóa học phù hợp với bạn</h2>
    </div>
    <p>{LEARNING_GOALS[data.goal].label} · {COURSE_LEVEL_LABELS[data.level]}</p>
    {data.stage && <><LevelSummary stage={data.stage}/><StageProgress stage={data.stage}/></>}
    {error ? <div role="alert">{error} <button onClick={onRetry}>Thử lại</button></div>
      : !courses ? <p role="status">Đang tìm khóa học…</p>
      : data.stage?.complete ? null : !courses.length ? <p>Hiện không có bài học mới phù hợp với mục tiêu và trình độ này.</p>
      : <RecommendedGrid courses={courses} scores={data.stage.profile.current}/>}
    <Link className="pt-all-courses" to={'/student/courses?goal='+data.goal+'&level='+data.level}>
      Xem tất cả khóa phù hợp →
    </Link>
  </section>;
}
