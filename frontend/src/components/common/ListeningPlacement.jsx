import { useEffect, useRef, useState } from 'react';
import { COURSE_LEVEL_LABELS } from './CourseClassification';


export default function ListeningPlacement({ sections, onSubmit, canSubmit, busy }) {
  const [answers, setAnswers] = useState({});
  const [playing, setPlaying] = useState('');
  const [audioStatus, setAudioStatus] = useState('');
  const run = useRef(0);
  const utterance = useRef(null);

  useEffect(() => () => {
    run.current += 1;
    window.speechSynthesis?.cancel();
  }, []);

  function stop() {
    run.current += 1;
    window.speechSynthesis?.cancel();
    utterance.current = null;
    setPlaying('');
    setAudioStatus('Đã dừng đoạn nghe.');
  }

  function listen(section) {
    const speech = window.speechSynthesis;
    if (!speech || !window.SpeechSynthesisUtterance) {
      setAudioStatus('Thiết bị chưa hỗ trợ giọng đọc. Bạn có thể mở kịch bản để tiếp tục.');
      return;
    }
    const activeRun = ++run.current;
    speech.cancel();
    const voices = speech.getVoices().filter((voice) => /^en(-|$)/i.test(voice.lang));
    const voice = voices.find((item) => item.lang.toLowerCase() === 'en-us') || voices[0];
    setPlaying(section.level);
    setAudioStatus(`Đang phát đoạn ${section.title}…`);

    function read(index) {
      if (run.current !== activeRun) return;
      if (index === section.script.length) {
        setPlaying('');
        setAudioStatus('Đã phát xong đoạn nghe.');
        utterance.current = null;
        return;
      }
      const sentence = new window.SpeechSynthesisUtterance(section.script[index]);
      if (voice) sentence.voice = voice;
      sentence.lang = voice?.lang || 'en-US';
      sentence.rate = 0.88;
      sentence.onend = () => read(index + 1);
      sentence.onerror = () => {
        if (run.current !== activeRun) return;
        setPlaying('');
        setAudioStatus('Không phát được giọng đọc. Hãy thử lại hoặc mở kịch bản để tiếp tục.');
        utterance.current = null;
      };
      utterance.current = sentence;
      speech.speak(sentence);
    }

    read(0);
  }

  function grade(event) {
    event.preventDefault();
    if (playing) stop();
    if (canSubmit && !busy) onSubmit(answers);
  }

  return (
    <form className="learning-placement" onSubmit={grade}>
      <p>Nghe 3 đoạn từ dễ đến khó. Mỗi đoạn có 3 câu và bạn có thể nghe lại.</p>
      {sections.map((section) => (
        <section className="learning-passage" key={section.level}>
          <h3>{COURSE_LEVEL_LABELS[section.level]} · {section.title}</h3>
          <div className="learning-actions">
            <button type="button" className="s-btn s-btn-outline" disabled={busy || playing === section.level}
              onClick={() => listen(section)}>Nghe đoạn {section.title}</button>
            {playing === section.level && <button type="button" className="s-btn s-btn-ghost" onClick={stop}>Dừng</button>}
          </div>
          <details className="learning-transcript">
            <summary>Xem kịch bản nếu không phát được giọng đọc</summary>
            <p lang="en">{section.script.join(' ')}</p>
          </details>
          {section.questions.map(({ id, prompt, choices }) => {
            return (
              <fieldset key={id} disabled={busy}>
                <legend lang="en">{prompt}</legend>
                {choices.map((choice, choiceIndex) => (
                  <label key={choice} lang="en">
                    <input type="radio" name={id} required checked={answers[id] === choiceIndex}
                      onChange={() => setAnswers((current) => ({ ...current, [id]: choiceIndex }))} />
                    {choice}
                  </label>
                ))}
              </fieldset>
            );
          })}
        </section>
      ))}
      {audioStatus && <p className="learning-audio-status" role="status">{audioStatus}</p>}
      <button type="submit" className="s-btn s-btn-primary" disabled={!canSubmit || busy}>
        {busy ? 'Đang chấm bài…' : 'Nộp bài và xem trình độ'}
      </button>
    </form>
  );
}

