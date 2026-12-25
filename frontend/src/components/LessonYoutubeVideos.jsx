import { videoTime } from '../utils/videoDuration';

export function LessonVideoSelect({ videos, hasLecture, hasPractice, value, onChange }) {
  const options = [...videos];
  if (hasLecture) options.push({ id: 'lecture', title: 'Bài giảng StudyOnline' });
  if (hasPractice) options.push({ id: 'practice', title: 'Video luyện tập' });
  if (options.length < 2) return null;

  return (
    <label style={{ display: 'grid', gap: '.35rem', marginBottom: '.75rem', minWidth: 0 }}>
      Chọn video
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        style={{ minWidth: 0, maxWidth: '100%', border: '1px solid currentColor', borderRadius: 8, padding: '.5rem', font: 'inherit' }}
      >
        {options.map((option) => <option key={option.id} value={option.id}>{option.title}</option>)}
      </select>
    </label>
  );
}

export default function LessonYoutubeVideo({ video, playerId }) {
  const params = new URLSearchParams({ rel: '0', hl: 'vi', playsinline: '1' });
  if (video.start) params.set('start', String(video.start));
  if (video.language === 'en') {
    params.set('cc_lang_pref', 'vi');
    params.set('cc_load_policy', '1');
  }

  const language = video.bilingual ? 'Tiếng Việt và tiếng Anh' : {
    vi: 'Giải thích bằng tiếng Việt',
    en: 'Giảng bằng tiếng Anh',
  }[video.language];
  const details = [video.channel, videoTime(video.duration), language]
    .filter(Boolean).join(' · ');

  return (
    <div style={{ minWidth: 0 }}>
      <div className="l-video-container" style={{ aspectRatio: '16 / 9', minHeight: 200, borderRadius: 12, overflow: 'hidden', background: '#000' }}>
        <iframe
          id={playerId}
          key={video.id}
          src={`https://www.youtube-nocookie.com/embed/${video.id}?${params}`}
          title={video.title}
          loading="lazy"
          referrerPolicy="strict-origin-when-cross-origin"
          allow="encrypted-media; picture-in-picture; web-share"
          allowFullScreen
          style={{ display: 'block', width: '100%', height: '100%', minHeight: 200, border: 0 }}
        />
      </div>
      <div style={{ display: 'grid', gap: '.25rem', marginTop: '.6rem', fontSize: '.875rem' }}>
        <strong>{video.title}</strong>
        {details && <span>{details}</span>}
        <a
          href={`https://www.youtube.com/watch?v=${video.id}${video.start ? `&t=${video.start}s` : ''}`}
          target="_blank"
          rel="noopener noreferrer"
          style={{ width: 'fit-content', textDecoration: 'underline' }}
        >
          Mở trên YouTube
        </a>
      </div>
    </div>
  );
}
