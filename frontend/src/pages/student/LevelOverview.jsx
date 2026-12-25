import { COURSE_LEVEL_LABELS } from '../../components/common/CourseClassification';

const label = name => name === 'specialist' ? 'Chuyên sâu' : COURSE_LEVEL_LABELS[name];

export default function LevelOverview({ stage }) {
  const done = stage.progress.reduce((sum, c) => sum + c.done, 0);
  const total = stage.progress.reduce((sum, c) => sum + c.total, 0);
  const missing = stage.progress.flatMap(c => c.marks).filter(m => m.pct == null);
  const finals = missing.filter(m => m.chapter == null).length;
  const quizzes = missing.length - finals;
  const unavailable = stage.progress.length < stage.total || stage.progress.some(c => c.unconfigured);
  const next = { beginner: 'Trung cấp', intermediate: 'Nâng cao', advanced: 'Chuyên sâu' }[stage.name];
  const threshold = stage.name === 'advanced' ? 85 : 70;
  const left = [
    total > done && (total - done) + ' bài học',
    quizzes > 0 && quizzes + ' Quiz chương',
    finals > 0 && finals + ' bài cuối khóa',
  ].filter(Boolean);
  const previous = stage.history.at(-1);
  const passed = stage.score != null && stage.score >= threshold;
  const goal = next ? 'Để ' + (stage.name === 'advanced' ? 'mở chặng ' : 'lên ') + next : 'Để hoàn thành chặng chuyên sâu';
  return <section className="level-panel" aria-labelledby="current-level">
    <div className="level-grid">
      <div>
        <h2 id="current-level">Trình độ hiện tại</h2>
        <strong>{label(stage.level)}</strong>
        {previous && <p><b>{label(previous.name)} → {label(previous.next)} · {previous.score.toLocaleString('vi-VN')}/100</b></p>}
        {previous?.simulation && <p><b>Dữ liệu kiểm thử</b> · Không phải kết quả thực học</p>}
        <p>Đầu vào · {label(stage.initial)} ({stage.initial_score}/100)</p>
      </div>
      <div className="level-path">
        <div className="home-row">
          <b>{next ? 'Hướng tới ' + next : 'Chặng chuyên sâu'}</b>
          <span>{done}/{total} bài học</span>
        </div>
        <progress aria-label="Bài học đã hoàn thành trong chặng" value={done} max={total || 1}/>
        {left.length > 0 && <p>Còn {left.join(', ')}.</p>}
        {unavailable && <p>Chặng chưa đủ nội dung để xét. Hãy liên hệ giảng viên.</p>}
        {passed ? <p>Đã hoàn thành chặng chuyên sâu.</p> :
          <p>{goal}, cần đạt {threshold}/100 điểm{stage.score != null ? ' (còn thiếu ' + Number((threshold-stage.score).toFixed(2)) + ' điểm)' : ''}.</p>}
      </div>
      <div>
        <h3>Điểm chặng {label(stage.name)}</h3>
        <strong>{stage.score == null ? 'Chưa đủ điểm xét chặng' : stage.score + '/100'}</strong>
        <p>Quiz 30% · Cuối khóa 50% · Tiến độ 20%</p>
      </div>
    </div>
    <div className="level-footer">
      <a href="#stage-details" className="home-link" onClick={() => {
        const details = document.getElementById('stage-details');
        if (details) details.open = true;
      }}>Xem chi tiết chặng →</a>
      {previous ? <details>
        <summary>Lịch sử nâng trình độ · Chặng trước {previous.score}/100</summary>
        <ol>{stage.history.map(h => <li key={h.name}>
          {h.simulation && <b>[Kiểm thử] </b>}{new Date(h.earned * 1000).toLocaleDateString('vi-VN')} · {label(h.name)} → {label(h.next)} · <b>{h.score}/100</b>
          <p>Quiz {h.quiz}% · Cuối khóa {h.final}% · Tiến độ 100%</p>
          {h.simulation && <details>
            <summary>Xem dữ liệu mô phỏng từng khóa</summary>
            {h.progress.map(c => <div key={c.id}>
              <b>{c.title} · {c.done}/{c.total} bài</b>
              {h.simulation.quizzes.filter(q => q.course_id === c.id).map(q =>
                <p key={q.id}>{q.chapter ? 'Quiz chương '+q.chapter : 'Cuối khóa'} · {q.correct}/{q.total} câu đúng</p>)}
            </div>)}
          </details>}
        </li>)}</ol>
      </details> : <span>Chưa có lần nâng trình độ nào</span>}
    </div>
    {stage.summary && <p className="level-feedback"><b>Nhận xét của AI</b> · {stage.summary}</p>}
  </section>;
}
