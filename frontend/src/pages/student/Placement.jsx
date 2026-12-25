import { SkillPlan } from '../../components/common/SkillPlan';
import SuggestedCourses from '../../components/common/SuggestedCourses';
import { COURSE_LEVEL_LABELS } from '../../components/common/CourseClassification';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { LEARNING_GOALS } from '../../utils/learningProfile';
import { placement, skills, difficulties } from '../../services/placement';

const letters = 'ABCD';
const date = t => new Date(t * 1000).toLocaleString('vi-VN');
const level = s => s[0].toUpperCase() + s.slice(1);

function AudioPlayer({ text }) {
  const [status, setStatus] = useState('');
  useEffect(() => () => window.speechSynthesis?.cancel(), []);
  function play() {
    if (!window.speechSynthesis) return setStatus('Trình duyệt chưa hỗ trợ giọng đọc. Hãy dùng Chrome hoặc Edge.');
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = 'en-US';
    speech.rate = 0.92;
    speech.onend = () => setStatus('');
    speech.onerror = e => setStatus(['canceled','interrupted'].includes(e.error) ? '' : 'Lỗi phát âm thanh. Kiểm tra giọng đọc tiếng Anh và thử lại.');
    setStatus('Đang phát…');
    window.speechSynthesis.speak(speech);
  }
  return <div className="pt-row">
    <button type="button" disabled={status === 'Đang phát…'} onClick={play}>▶ Nghe tiếng Anh</button>
    <button type="button" className="soft" onClick={() => { window.speechSynthesis?.cancel(); setStatus(''); }}>Dừng</button>
    <span role="status">{status}</span>
  </div>;
}

function Exam({ paper, finish }) {
  const [answers, setAnswers] = useState(paper.answers);
  const [index, setIndex] = useState(0);
  const [seconds, setSeconds] = useState(paper.seconds);
  const [message, setMessage] = useState('Đã lưu');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const chain = useRef(Promise.resolve());
  const deadline = useRef(Date.now() + paper.seconds * 1000);
  const latest = useRef(answers);
  const submitting = useRef(false);
  const auto = useRef(false);
  const url = '/attempts/' + paper.id;
  const count = Object.keys(answers).length;
  const q = paper.questions[index];
  const timer = [Math.floor(seconds/60), seconds%60].map(n => String(n).padStart(2,'0')).join(':');

  function send(next, submit = false) {
    chain.current = chain.current.then(async () => {
      try {
        const data = await placement(url, { answers: next, submit });
        if (data.finished) return finish(data);
        deadline.current = Math.min(deadline.current, Date.now() + data.seconds * 1000);
        if (latest.current === next) setMessage('Đã lưu');
      } catch (e) {
        if (submit) {
          setError(e.message);
          submitting.current = false;
          setBusy(false);
        } else setMessage('Chưa lưu được');
      }
    });
  }

  function submit(expired = false) {
    if (submitting.current) return;
    if (!expired && !window.confirm('Nộp bài với ' + Object.keys(latest.current).length + '/40 câu đã trả lời? Câu trống sẽ tính 0 điểm.')) return;
    submitting.current = true;
    setBusy(true);
    setError('');
    window.speechSynthesis?.cancel();
    send(latest.current, true);
  }

  useEffect(() => {
    const tick = setInterval(() => {
      const left = Math.max(0, Math.ceil((deadline.current-Date.now())/1000));
      setSeconds(left);
      if (!left && !auto.current) { auto.current = true; submit(true); }
    }, 500);
    return () => clearInterval(tick);
  }, []);

  function choose(i) {
    const next = { ...answers, [q.id]: i };
    latest.current = next;
    setAnswers(next);
    setMessage('Đang lưu…');
    send(next);
  }

  return <>
    <div className="pt-panel pt-top">
      <div className="pt-between"><b>{count}/40 câu · {message}</b>
        <strong className={seconds < 300 ? 'pt-error' : ''} role="timer">{timer}</strong>
      </div>
      <progress value={count} max="40" aria-label="Tiến độ làm bài" />
      {message === 'Chưa lưu được' && <button onClick={() => send(answers)}>Thử lưu lại</button>}
      {error && <p className="pt-error" role="alert">{error}</p>}
      {!seconds && <p>Đã hết thời gian. Hệ thống chấm các câu đã lưu trước hạn.</p>}
    </div>
    <div className="pt-grid pt-exam">
      <section className="pt-panel pt-question">
        <small aria-live="polite">{skills[q.skill]} · Câu {index+1} / 40</small>
        <div className="pt-prompt" key={q.id} tabIndex={0} role="region" aria-label="Nội dung câu hỏi">
          {q.skill === 'reading' && <blockquote lang="en">{q.source}</blockquote>}
          {q.skill === 'listening' && <AudioPlayer text={q.source} />}
          <h2 lang="en">{q.prompt}</h2>
        </div>
        <div className="pt-answers" key={'answers-'+q.id}>
          {q.choices.map((choice,i) => <button key={i} className="pt-choice" lang="en"
            disabled={busy || !seconds} aria-pressed={answers[q.id] === i} onClick={() => choose(i)}>
            <b>{letters[i]}</b> {choice}
          </button>)}
        </div>
        <div className="pt-between">
          <button className="soft" disabled={!index} onClick={() => setIndex(index-1)}>← Trước</button>
          <button disabled={index === 39} onClick={() => setIndex(index+1)}>Câu tiếp →</button>
        </div>
      </section>
      <aside className="pt-panel">
        <h2>Danh sách câu hỏi</h2>
        <div className="pt-map">
        {Object.entries(skills).map(([key,label],i) => <div key={key}>
          <b>{label}</b>
          <div className="pt-numbers">{paper.questions.slice(i*10,i*10+10).map((item,j) => {
            const n = i*10+j;
            return <button key={item.id} className={answers[item.id] != null ? 'done' : 'soft'}
              aria-label={'Câu '+(n+1)+(answers[item.id] != null ? ' đã trả lời' : ' chưa trả lời')}
              aria-current={index===n} onClick={() => setIndex(n)}>{n+1}</button>;
          })}</div>
        </div>)}
        </div>
        <p>Xanh lá · Đã trả lời &nbsp; Viền xanh · Câu hiện tại</p>
        <button disabled={busy} onClick={() => submit(!seconds)}>{busy ? 'Đang nộp…' : 'Nộp bài'}</button>
      </aside>
    </div>
  </>;
}

function CourseSuggestions({ data, setStage }) {
  const [courses, setCourses] = useState(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const refresh = () => setAttempt(n => n + 1);
    window.addEventListener('focus', refresh);
    return () => window.removeEventListener('focus', refresh);
  }, []);

  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    setError('');
    placement('/results/' + data.id + '/courses?details=true')
      .then(rows => { if (active) { setCourses(rows.courses); setStage(rows.stage); } })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [data.id, attempt, setStage]);

  useEffect(() => {
    if (!data.stage?.profile?.plan.pending && data.stage?.summary!==null && !data.stage?.progress.some(c=>c.summary===null)) return;
    const timer = setTimeout(()=>setAttempt(n=>n+1), 8000);
    return ()=>clearTimeout(timer);
  }, [data.stage]);

  return <SuggestedCourses data={data} courses={courses} error={error} onRetry={() => setAttempt(n => n + 1)} />;
}

function Results({ data, setData }) {
  const { plan, review, parts } = data;
  const [stage,setStage] = useState(null);
  const lessons = plan?.lessons.filter(l=>!stage || stage.remaining.includes(l.id));
  const { state } = useLocation();
  const from = state?.from;
  useEffect(() => {
    if (plan) return;
    let alive = true;
    const id = setInterval(async () => {
      try {
        const fresh = await placement('/results/'+data.id);
        if (alive && fresh.plan) setData(fresh);
      } catch { /* next poll retries */ }
    }, 4000);
    return () => { alive = false; clearInterval(id); };
  }, [plan, data.id, setData]);

  return <>
    <section className="pt-panel">
      {stage && <div className="stage-overview" role="status">
        <strong>Trình độ hiện tại · {COURSE_LEVEL_LABELS[stage.level]} ({level(stage.level)})</strong>
        {stage.history.length > 0 && <p>
          {stage.history.at(-1).simulation && <b>[Dữ liệu kiểm thử] </b>}
          Điểm chặng trước · {stage.history.at(-1).score}/100
        </p>}
      </div>}
      <small>Kết quả đầu vào · {date(data.finished)}</small>
      <h2>{data.score}/100 · {COURSE_LEVEL_LABELS[data.level]} ({level(data.level)})</h2>
      <p><b>Mục tiêu đã chọn</b> · {LEARNING_GOALS[data.goal].label}</p>
      <p><b>Thời gian học</b> · {data.minutes} phút mỗi ngày</p>
      <p>{review.filter(q=>q.correct).length}/40 câu đúng · Phân loại nội bộ, không phải chứng nhận CEFR.</p>
      <p><b>Điểm mạnh</b> · {Object.keys(parts).filter(k => parts[k] >= 17.5).map(k => skills[k]).join(', ') || 'Chưa có phần đạt 70%.'}</p>
      <p><b>Cần củng cố</b> · {Object.keys(parts).filter(k => parts[k] < 17.5).map(k => skills[k]).join(', ') || 'Cả bốn phần đều đạt ít nhất 70%.'}</p>
      {Object.entries(parts).map(([key,score]) => <div key={key}>
        <div className="pt-between pt-score-row">
          <b>{skills[key]} · {score < 10 ? 'Cơ bản' : score < 17.5 ? 'Trung cấp' : 'Nâng cao'}</b>
          <strong>{score}/25</strong>
        </div>
        <progress value={score} max="25" aria-label={skills[key]} />
      </div>)}
    </section>
    <SkillPlan profile={stage?.profile}/>
    <CourseSuggestions key={data.id} data={{...data,stage,level:stage?.level || data.level}} setStage={setStage} />
    <section className="pt-panel">
      <h2>{plan?.ai ? 'Nhận xét của AI' : 'Phân tích kết quả'}</h2>

      {!plan ? <p role="status">Đang chuẩn bị lộ trình. Bạn có thể quay lại Dashboard để xem sau.</p> : <>
        {!plan.ai && <small>Gợi ý theo quy tắc khi AI chưa khả dụng</small>}
        <p>{plan.summary}</p>
        {plan.topics.length > 0 && <p><b>Chủ đề cần ôn</b> · {plan.topics.join(', ')}</p>}
        <h2>Gợi ý từ bài đầu vào</h2>
        <p>{plan.priority.map(s=>skills[s]).join(' → ')}</p>
        <p>Mỗi buổi dành {Math.max(1, Math.floor(data.minutes * 0.7))} phút học và {data.minutes - Math.max(1, Math.floor(data.minutes * 0.7))} phút luyện tập, tự kiểm tra.</p>
        {lessons.map((l,i) => <Link className="pt-lesson" key={l.id} to={'/chapters?course_id='+l.course_id}>
          <small>Buổi {i+1} · {l.course}{l.chapter_order && ` · Chương ${l.chapter_order}, bài ${l.lesson_order}`}</small><br/>{l.title} ↗
        </Link>)}
        {!lessons.length && <p>Xem bước học tiếp theo ở mục khóa học phù hợp phía trên.</p>}
      </>}
      <Link className="pt-link" to={from?.pathname?.startsWith('/student/') ? from :
        '/student/courses?goal='+data.goal+'&level='+(stage?.level || data.level)}>Tiếp tục học →</Link>
    </section>
    <details className="pt-panel"><summary>Xem đáp án và giải thích 40 câu</summary>
      {review.map((q,i)=><article key={q.id}>
        <small>{skills[q.skill]} · {difficulties[q.difficulty]} · {q.topic}</small>
        <h3>{i+1}. {q.prompt}</h3>
        {q.source && <blockquote>{q.source}</blockquote>}
        <p>{q.correct ? '✓ Đúng' : q.chosen == null ? 'Bỏ trống' : 'Sai · Bạn chọn '+letters[q.chosen]+'. '+q.choices[q.chosen]}</p>
        <b>Đáp án {letters[q.answer]}. {q.choices[q.answer]}</b>
        <p>{q.explanation}</p>
      </article>)}
    </details>
  </>;
}

export default function Placement() {
  const { user } = useAuth();
  return <PlacementForStudent key={user.id} />;
}

function PlacementForStudent() {
  const { user, token, login } = useAuth();
  const [status, setStatus] = useState(null);
  const [paper,setPaper] = useState(null);
  const [result,setResult] = useState(null);
  const [goal,setGoal] = useState('');
  const [minutes,setMinutes] = useState(30);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);


  function unlock() {
    if (user.onboarding_required) login(token, {...user,onboarding_required:false});
  }
  useEffect(() => {
    let alive = true;
    placement().then(data => {
      if (!alive) return;
      setStatus(data);
      setPaper(data.active);
      if (data.latest) unlock();
      setResult(data.latest);
    }).catch(e=>alive && setError(e.message));
    return () => { alive=false; };
  }, []);
  async function action(fn) {
    setBusy(true);
    setError('');
    try { await fn(); } catch(e) { setError(e.message); }
    finally { setBusy(false); }
  }
  function finish(data) {
    unlock();
    setPaper(null);
    setResult(data);
    setStatus(null);
    window.scrollTo(0,0);
  }

  return <main className="s-main pt">
    {!paper && <small>STUDYONLINE · PLACEMENT TEST</small>}
    <h1 className={paper ? 'sr-only' : undefined}>{result && !paper ? 'Kết quả kiểm tra trình độ' : 'Kiểm tra trình độ tiếng Anh'}</h1>
    {!paper && user.email && <p style={{overflowWrap:'anywhere'}}>Tài khoản · <b>{user.email}</b></p>}
    {error && <p role="alert" className="pt-error">{error}</p>}
    {paper ? <Exam paper={paper} finish={finish}/> : <>
      {!status && !result && !error && <p>Đang tải…</p>}
      {status?.history.length > 1 && <div className="pt-panel pt-row">
        <label>Lịch sử thi <select disabled={busy} value={result?.id || ''} onChange={e=>{
          const id=e.target.value;
          action(async()=>setResult(await placement('/results/'+id)));
        }}>
          {!result && <option value="">Chọn lần thi</option>}
          {status.history.map(h=><option key={h.id} value={h.id}>{date(h.finished)} · {h.score}/100</option>)}
        </select></label>
      </div>}
      {result ? <Results key={result.id} data={result} setData={setResult}/> : status && <section className="pt-panel">
        {!status.latest && <p role="status">Tài khoản này chưa có kết quả kiểm tra đầu vào. Nếu bạn đã làm bài, hãy kiểm tra lại email đăng nhập ở trên.</p>}
        <small>40 câu · 40 phút · 100 điểm</small>
        <p><b>Bài đầu vào chỉ làm một lần.</b> Sau đó trình độ được cập nhật theo kết quả học tập.</p>
        <h2>Bạn muốn cải thiện tiếng Anh để làm gì?</h2>
        {Object.entries(LEARNING_GOALS).map(([k,v])=><button key={k} className="pt-choice"
          aria-pressed={goal===k} onClick={()=>setGoal(k)}>{v.label}</button>)}
        <label>Thời gian học mỗi ngày (phút) <input type="number" min="5" max="240" value={minutes}
          onChange={e=>setMinutes(e.target.value)}/></label>
        <h2>Trước khi làm bài</h2>
        <p>Từ vựng, ngữ pháp, đọc và nghe hiểu, mỗi phần 10 câu. Chọn một đáp án mỗi câu. Mỗi câu đúng được 2,5 điểm.</p>
        <p>Kiểm tra loa và giọng đọc tiếng Anh trước khi bắt đầu. Đồng hồ vẫn chạy khi đóng trang. Hết giờ, hệ thống tự nộp các câu đã lưu.</p>
        <AudioPlayer text="Welcome to your English placement test. Can you hear me clearly?" />
        <button disabled={!goal || busy || !Number.isInteger(+minutes) || +minutes<5 || +minutes>240}
          onClick={()=>action(async()=>{setPaper(await placement('/start',{goal,minutes:+minutes}));window.scrollTo(0,0);})}>
          Bắt đầu làm bài
        </button>
      </section>}
    </>}
  </main>;
}
