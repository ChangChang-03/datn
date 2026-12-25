import { Link } from 'react-router-dom';
import { skills } from '../../services/placement';
import { COURSE_LEVEL_LABELS } from './CourseClassification';
import './SkillProfile.css';

export function SkillPlan({ profile }) {
  if (!profile?.plan.lessons.length) return null;
  const {plan}=profile;
  return <section className="skill-plan">
    <h3>{plan.ai?'Lộ trình luyện tập do AI đề xuất':'Bài luyện theo năng lực hiện tại'}</h3>
    {plan.pending && <p role="status">Đang phân tích thêm bằng AI. Bạn có thể bắt đầu với các gợi ý hiện tại.</p>}
    {plan.summary && <p>{plan.summary}</p>}
    {!!profile.weak_topics.length && <p>Nội dung từng trả lời sai · {profile.weak_topics.join(', ')}</p>}
    <ol>{plan.lessons.map(l=><li key={l.id}>
      <Link to={l.enrolled?'/lesson?id='+l.id:'/courses/'+l.course_id}>
        <span>{l.title} →</span><small>{skills[l.skill]} · {COURSE_LEVEL_LABELS[l.level]} · {l.course}</small>
      </Link>
    </li>)}</ol>
  </section>;
}
