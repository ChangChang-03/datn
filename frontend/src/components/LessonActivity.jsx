import { useEffect, useState } from 'react';
import './LessonActivity.css';

function shuffleChoices(rounds) {
  return rounds.map((round) => {
    const choices = [...round.choices];
    for (let i = choices.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [choices[i], choices[j]] = [choices[j], choices[i]];
    }
    return { ...round, choices };
  });
}

export default function LessonActivity({ activity }) {
  const { samples, rounds } = activity;
  const [questions, setQuestions] = useState(() => shuffleChoices(rounds));
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState(null);
  const [score, setScore] = useState(0);
  const [audioError, setAudioError] = useState(false);
  const question = questions[index];

  useEffect(() => () => window.speechSynthesis?.cancel(), []);

  function speak(phrase) {
    setAudioError(false);
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
      setAudioError(true);
      return;
    }

    const speech = new window.SpeechSynthesisUtterance(phrase);
    const voices = window.speechSynthesis.getVoices();
    const englishVoice = voices.find((voice) => voice.lang.toLowerCase() === 'en-us')
      || voices.find((voice) => voice.lang.toLowerCase().startsWith('en'));
    if (englishVoice) speech.voice = englishVoice;
    speech.lang = englishVoice?.lang || 'en-US';
    speech.rate = 0.8;
    speech.onerror = (event) => {
      if (event.error !== 'canceled' && event.error !== 'interrupted') setAudioError(true);
    };
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(speech);
  }

  function choose(choice) {
    if (answer !== null) return;
    setAnswer(choice);
    if (choice === question.answer) setScore(score + 1);
  }

  function advance() {
    window.speechSynthesis?.cancel();
    setAudioError(false);
    setAnswer(null);
    setIndex(index + 1);
  }

  function restart() {
    setQuestions(shuffleChoices(rounds));
    setIndex(0);
    setScore(0);
  }

  return (
    <section className="lesson-activity" aria-label="Luyện nghe và trò chơi">
      {samples.length > 0 && (
        <>
          <h2>Nghe mẫu và đọc theo</h2>
          <div className="lesson-activity-samples">
            {samples.map(([phrase, meaning]) => (
              <button key={phrase} type="button" onClick={() => speak(phrase)}>
                <strong lang="en">{phrase}</strong>
                <span>{meaning}</span>
              </button>
            ))}
          </div>
        </>
      )}
      {rounds.length > 0 && (
        <div className="lesson-activity-game">
          <h2>Trò chơi ôn tập</h2>
          {question ? (
            <>
              <div className="lesson-activity-prompt" aria-live="polite">
                <p>Câu {index + 1}/{rounds.length}</p>
                <strong>{question.prompt}</strong>
              </div>
              {question.audio && (
                <button type="button" className="s-btn s-btn-primary" onClick={() => speak(question.audio)}>
                  Nghe câu hỏi
                </button>
              )}
              {audioError && (
                <div role="status">
                  <p>Không phát được âm thanh trên thiết bị này.</p>
                  {question.audio && (
                    <details>
                      <summary>Xem chữ để tiếp tục chơi</summary>
                      <p lang="en">{question.audio}</p>
                    </details>
                  )}
                </div>
              )}
              <div className="lesson-activity-choices">
                {question.choices.map((choice) => (
                  <button
                    key={choice}
                    type="button"
                    disabled={answer !== null}
                    className={answer !== null && choice === question.answer ? 'is-correct'
                      : answer === choice ? 'is-incorrect' : undefined}
                    onClick={() => choose(choice)}
                  >
                    {choice}
                  </button>
                ))}
              </div>
              {answer !== null && (
                <>
                  <p role="status">
                    {answer === question.answer ? 'Đúng rồi!' : `Đáp án đúng là ${question.answer}.`}
                  </p>
                  <button type="button" className="s-btn s-btn-primary" onClick={advance}>
                    {index + 1 === rounds.length ? 'Xem kết quả' : 'Câu tiếp theo'}
                  </button>
                </>
              )}
            </>
          ) : (
            <>
              <p role="status">Bé trả lời đúng {score}/{rounds.length} câu!</p>
              <button type="button" className="s-btn s-btn-primary" onClick={restart}>Chơi lại</button>
            </>
          )}
        </div>
      )}
    </section>
  );
}
