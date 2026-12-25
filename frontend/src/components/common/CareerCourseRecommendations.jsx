import { useEffect, useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { recommendationService } from '../../services/recommendationService';

const LEVELS = [
  { value: '', label: 'Chưa chọn' },
  { value: 'beginner', label: 'Cơ bản' },
  { value: 'intermediate', label: 'Trung cấp' },
  { value: 'advanced', label: 'Nâng cao' },
];
const LEVEL_LABEL = { beginner: 'Cơ bản', intermediate: 'Trung cấp', advanced: 'Nâng cao' };
const OTHER = '__other__';
// Mục tiêu nghề ghi nhớ trên trình duyệt, tách riêng cho từng tài khoản (dùng khi DB chưa có cột career_goal)
const careerKey = (userId) => `career_goal_${userId}`;

// Khối "Gợi ý theo mục tiêu nghề nghiệp" trên trang Khám phá khóa học.
// courses: danh mục đầy đủ để mở hộp thoại chi tiết; enrolledIds: ẩn khóa vừa đăng ký mà chưa tải lại gợi ý.
export default function CareerCourseRecommendations({ courses, enrolledIds, onOpen }) {
  const { user } = useAuth();
  const userId = user?.id;
  const [careers, setCareers] = useState([]);
  const [choice, setChoice] = useState('');
  const [customGoal, setCustomGoal] = useState('');
  const [level, setLevel] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Lần đầu: lấy danh sách nghề + hồ sơ đã lưu; đã có mục tiêu thì hiện gợi ý luôn.
  // DB không trả về mục tiêu nghề thì dùng mục tiêu trình duyệt đã ghi nhớ và tính gợi ý theo mục tiêu đó.
  useEffect(() => {
    let active = true;
    (async () => {
      const res = await recommendationService.courses();
      if (!active) return;
      const data = res?.data?.data;
      if (!res?.ok || !res.data?.success || !data) { setError(res?.data?.message || 'Chưa tải được gợi ý khóa học.'); setLoading(false); return; }
      const storedGoal = data.profile?.career_goal || '';
      const goal = storedGoal || (userId ? localStorage.getItem(careerKey(userId)) || '' : '');
      let shown = storedGoal ? data : null;
      if (goal && !storedGoal) {
        const again = await recommendationService.courses({ career: goal });
        if (!active) return;
        if (again?.ok && again.data?.success && again.data.data) shown = again.data.data;
        else setError(again?.data?.message || 'Chưa tải được gợi ý khóa học.');
      }
      setCareers(data.careers || []);
      const preset = (data.careers || []).find(c => c.key === goal);
      setChoice(goal ? (preset ? goal : OTHER) : '');
      setCustomGoal(goal && !preset ? goal : '');
      setLevel(data.profile?.level || '');
      setResult(shown);
      setLoading(false);
    })();
    return () => { active = false; };
  }, [userId]);

  const goal = choice === OTHER ? customGoal.trim() : choice;

  // Lưu mục tiêu vào hồ sơ và ghi nhớ trên trình duyệt (dự phòng khi DB chưa có cột career_goal),
  // rồi tính lại gợi ý theo đúng mục tiêu vừa chọn
  async function submit(event) {
    event.preventDefault();
    if (!goal || saving) return;
    setSaving(true); setError('');
    const saved = await recommendationService.saveCareerProfile({ career_goal: goal, level: level || null });
    if (!saved?.ok || !saved.data?.success) {
      setError(saved?.data?.message || 'Chưa lưu được mục tiêu. Vui lòng thử lại.'); setSaving(false); return;
    }
    if (userId) localStorage.setItem(careerKey(userId), goal);
    const res = await recommendationService.courses({ career: goal });
    if (res?.ok && res.data?.success) setResult(res.data.data);
    else setError(res?.data?.message || 'Chưa tải được gợi ý khóa học.');
    setSaving(false);
  }

  const items = (result?.items || []).filter(item => !enrolledIds?.has(Number(item.course_id)));

  return <section className="career-recs" aria-labelledby="career-recs-title">
    <div className="career-recs-head">
      <h2 id="career-recs-title">🎯 Gợi ý theo mục tiêu nghề nghiệp</h2>
      <p>Chọn công việc bạn muốn hướng tới, hệ thống so khớp với nội dung từng khóa học để đề xuất khóa phù hợp.</p>
    </div>
    <form className="career-recs-form" onSubmit={submit}>
      <label><span>Mục tiêu nghề</span>
        <select value={choice} onChange={e => setChoice(e.target.value)} disabled={loading || saving}>
          <option value="">— Chọn nghề —</option>
          {careers.map(c => <option key={c.key} value={c.key}>{c.label}</option>)}
          <option value={OTHER}>Khác (tự nhập)…</option>
        </select>
      </label>
      {choice === OTHER && <label className="career-recs-custom"><span>Mô tả mục tiêu</span>
        <input type="text" maxLength={160} value={customGoal} onChange={e => setCustomGoal(e.target.value)}
          placeholder="Ví dụ: làm việc với máy chủ Linux và mạng công ty" disabled={saving} /></label>}
      <label><span>Trình độ hiện tại</span>
        <select value={level} onChange={e => setLevel(e.target.value)} disabled={loading || saving}>
          {LEVELS.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
        </select>
      </label>
      <button type="submit" className="s-btn s-btn-primary" disabled={!goal || loading || saving}>{saving ? 'Đang tính…' : 'Gợi ý cho tôi'}</button>
    </form>

    {error && <p className="career-recs-error" role="alert">{error}</p>}
    {loading ? <p className="career-recs-muted" role="status">Đang tải…</p>
      : result && (items.length ? <div className="career-recs-list">
        {items.map((item, index) => {
          const course = courses?.find(c => Number(c.id) === Number(item.course_id));
          return <article className="career-rec" key={item.course_id}>
            <span className="career-rec-rank" aria-hidden="true">{index + 1}</span>
            <div className="career-rec-body">
              <h3>{item.title}</h3>
              <p className="career-rec-meta">{LEVEL_LABEL[item.level] || 'Chưa rõ trình độ'} · {item.price > 0 ? `${Number(item.price).toLocaleString('vi-VN')}đ` : 'Miễn phí'}</p>
              <p>{item.reason}</p>
              {item.level_note && <p className="career-rec-level">{item.level_note}</p>}
            </div>
            {course && <button type="button" className="s-btn s-btn-outline s-btn-sm" onClick={() => onOpen(course)}>Xem chi tiết</button>}
          </article>;
        })}
      </div> : <p className="career-recs-muted">Chưa tìm thấy khóa chưa đăng ký nào phù hợp với mục tiêu này. Hãy thử mô tả mục tiêu theo cách khác.</p>)}
    {result?.method && <p className="career-recs-method">
      {result.method === 'embedding'
        ? 'Cách gợi ý: so khớp ngữ nghĩa (embedding đa ngữ) giữa mục tiêu nghề và tên, mô tả, chương, bài của từng khóa; điều chỉnh theo trình độ; không gợi ý khóa bạn đã đăng ký.'
        : 'Mô hình ngữ nghĩa chưa sẵn sàng, đang gợi ý tạm bằng so khớp từ khóa.'}
    </p>}
  </section>;
}
