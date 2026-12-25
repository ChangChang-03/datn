import { useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import RichText from './common/RichText.jsx';
import './KidsPictureQuiz.css';

const pictures = {
  cat: ['Mèo', 0], dog: ['Chó', 1], duck: ['Vịt', 2], rabbit: ['Thỏ', 3],
  apple: ['Táo', 4], banana: ['Chuối', 5], bread: ['Bánh mì', 6], milk: ['Sữa', 7],
  bus: ['Xe buýt', 8], bike: ['Xe đạp', 9], train: ['Tàu hỏa', 10], boat: ['Thuyền', 11],
};

const optionKeys = ['A', 'B', 'C', 'D'];

function getPicture(word) {
  const key = word?.trim().toLowerCase();
  return Object.hasOwn(pictures, key) ? pictures[key] : null;
}

function Picture({ entry }) {
  const [, cell] = entry;
  return (
    <span
      className="kids-picture"
      aria-hidden="true"
      style={{ backgroundPosition: `${(cell % 4) * 100 / 3}% ${Math.floor(cell / 4) * 50}%` }}
    />
  );
}

export default function KidsPictureQuiz({
  quiz, question, index, total, selected, answered, starting, submitting, inProgress, exhausted,
  timer, alert, onStart, onChoose, onBack, onNext, onSubmit, backTo, embedded = false,
}) {
  const heading = useRef(null);
  const [audioUnavailable, setAudioUnavailable] = useState(false);
  const word = question?.content?.trim();
  const canListen = Boolean(getPicture(word));
  const isLast = index === total - 1;
  const Container = embedded ? 'div' : 'main';
  const QuestionHeading = embedded ? 'h3' : 'h1';

  useEffect(() => {
    setAudioUnavailable(false);
    if (question) heading.current?.focus();
    return () => window.speechSynthesis?.cancel();
  }, [question]);

  function playWord() {
    setAudioUnavailable(false);
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
      setAudioUnavailable(true);
      return;
    }
    const speech = new window.SpeechSynthesisUtterance(word);
    speech.lang = 'en-US';
    speech.rate = 0.78;
    speech.onerror = ({ error }) => {
      if (error !== 'canceled' && error !== 'interrupted') setAudioUnavailable(true);
    };
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(speech);
  }

  return (
    <Container className={embedded ? 'kids-quiz-embedded' : 's-main kids-quiz'}>
      {!embedded && (
        <div className="kids-quiz-top">
          <Link to={backTo}>← Về khóa học</Link>
          {timer && <span>⏱ {timer}</span>}
          {question && <span>Câu {index + 1} / {total}</span>}
        </div>
      )}

      {question && !embedded && <progress value={answered} max={total} aria-label="Số câu đã chọn đáp án" />}
      {alert && <p className="kids-quiz-error" role="alert">{alert.text}</p>}

      {!question ? (
        <section className="kids-quiz-panel kids-quiz-intro">
          <div className="kids-quiz-samples">
            {['cat', 'apple', 'bus'].map((sample) => <Picture key={sample} entry={getPicture(sample)} />)}
          </div>
          <h1>{quiz.title}</h1>
          <p>Nghe tiếng Anh và chạm vào hình phù hợp.</p>
          {quiz.question_count > 0 && <p>{quiz.question_count} câu</p>}
          {exhausted && <p>Bé đã hết lượt chơi.</p>}
          {!quiz.can_attempt && <p>Bé cần đăng ký khóa học để chơi.</p>}
          {!quiz.question_count && <p>Bài này chưa có câu hỏi.</p>}
          <button type="button" className="kids-quiz-primary" onClick={onStart}
            disabled={starting || !quiz.can_attempt || !quiz.question_count || exhausted}>
            {starting ? 'Đang mở…' : inProgress ? 'Chơi tiếp' : 'Bắt đầu chơi'}
          </button>
        </section>
      ) : (
        <section className="kids-quiz-panel">
          <QuestionHeading ref={heading} tabIndex={-1}>
            {canListen ? 'Bé nghe và chọn hình' : <RichText text={question.content} />}
          </QuestionHeading>
          {canListen && (
            <div className="kids-quiz-audio">
              <button type="button" className="kids-quiz-listen" onClick={playWord}>
                <span aria-hidden="true">🔊</span> Nghe từ
              </button>
              {audioUnavailable ? (
                <p role="status">Hãy nhờ người lớn đọc từ <strong lang="en">{word}</strong>.</p>
              ) : (
                <details><summary>Xem từ</summary><strong lang="en">{word}</strong></details>
              )}
            </div>
          )}
          <div className="kids-quiz-options" role="group" aria-label="Chọn một hình">
            {optionKeys.map((key) => {
              const option = question[`option_${key.toLowerCase()}`];
              if (!option) return null;
              const entry = getPicture(option);
              return (
                <button key={key} type="button" className="kids-quiz-option"
                  aria-pressed={selected === key} aria-label={entry?.[0]}
                  disabled={submitting} onClick={() => onChoose(question.id, key)}>
                  {entry ? <Picture entry={entry} /> : <RichText text={option} />}
                  {selected === key && <span className="kids-quiz-check" aria-hidden="true">✓</span>}
                </button>
              );
            })}
          </div>
          <div className="kids-quiz-actions">
            {!embedded && (
              <button type="button" className="kids-quiz-back" onClick={onBack}
                disabled={index === 0 || submitting}>← Lùi lại</button>
            )}
            <button type="button" className="kids-quiz-primary" onClick={isLast ? onSubmit : onNext}
              disabled={!selected || submitting || (isLast && answered < total)}>
              {submitting ? 'Đang nộp…' : isLast ? 'Xong rồi ✓' : 'Tiếp theo →'}
            </button>
          </div>
        </section>
      )}
    </Container>
  );
}

const sampleQuestion = {
  id: 'sample',
  content: 'dog',
  option_a: 'cat',
  option_b: 'dog',
  option_c: 'duck',
};

export function KidsQuizDiscovery({ quizId }) {
  const titleId = useId();
  const [stage, setStage] = useState('intro');
  const [selected, setSelected] = useState(null);

  function startSample() {
    setSelected(null);
    setStage('playing');
  }

  return (
    <section className="kids-quiz kids-quiz-discovery" aria-labelledby={titleId}>
      <div className="kids-quiz-discovery-header">
        <div className="kids-quiz-discovery-copy">
          <h2 id={titleId}>Quiz hình ảnh cho bé 3–5 tuổi</h2>
          <p>Nghe từ tiếng Anh và chạm vào hình phù hợp.</p>
          <div className="kids-quiz-discovery-actions">
            {quizId ? (
              <Link className="kids-quiz-primary" to={`/quiz-show?id=${quizId}`}>Chơi quiz hình ảnh</Link>
            ) : stage === 'intro' && (
              <button type="button" className="kids-quiz-primary" onClick={startSample}>Chơi thử 1 câu</button>
            )}
          </div>
        </div>
        {stage === 'intro' && (
          <div className="kids-quiz-discovery-art" aria-hidden="true">
            <Picture entry={pictures.cat} />
            <Picture entry={pictures.dog} />
          </div>
        )}
      </div>
      {stage === 'playing' && (
        <KidsPictureQuiz embedded question={sampleQuestion} index={0} total={1}
          selected={selected} answered={selected ? 1 : 0}
          onChoose={(_, answer) => setSelected(answer)} onSubmit={() => setStage('answered')} />
      )}
      {stage === 'answered' && (
        <div className="kids-quiz-sample-result">
          <p role="status">{selected === 'B' ? 'Đúng rồi! Dog là con chó.' : 'Dog là con chó. Bé thử lại nhé!'}</p>
          <button type="button" className="kids-quiz-listen" onClick={startSample}>Chơi lại câu mẫu</button>
        </div>
      )}
    </section>
  );
}

export function KidsQuizResult({ quiz, score, total, attemptsLeft, details, revealed }) {
  return (
    <main className="s-main kids-quiz">
      <div className="kids-quiz-top">
        <Link to={`/chapters?course_id=${quiz.course_id}`}>← Về khóa học</Link>
      </div>
      <section className="kids-quiz-panel kids-quiz-intro">
        <span className="kids-quiz-star" aria-hidden="true">★</span>
        <h1>Bé làm xong rồi!</h1>
        <p>Bé chọn đúng <strong>{score}/{total}</strong> hình.</p>
        {revealed && details?.length > 0 && (
          <details className="kids-quiz-review">
            <summary>Xem các hình đúng</summary>
            <ul>
              {details.map((detail) => {
                const answer = detail[`option_${detail.correct_answer?.toLowerCase()}`];
                const entry = getPicture(answer);
                return (
                  <li key={detail.question_id}>
                    {entry && <Picture entry={entry} />}
                    <span lang="en">{entry ? answer : <RichText text={answer} />}</span>
                  </li>
                );
              })}
            </ul>
          </details>
        )}
        {attemptsLeft !== 0 && <Link className="kids-quiz-primary" to={`/quiz-show?id=${quiz.id}`}>Chơi lại</Link>}
      </section>
    </main>
  );
}

