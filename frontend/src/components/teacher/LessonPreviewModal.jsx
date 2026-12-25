import { useEffect, useState } from 'react';
import { useCatalogRevision } from '../../context/CatalogSyncContext.jsx';
import { lessonService } from '../../services/lessonService';
import Modal from '../common/Modal.jsx';
import LessonYoutubeVideo, { LessonVideoSelect } from '../LessonYoutubeVideos.jsx';
import { videoTime } from '../../utils/videoDuration';
import { isYoutubeUrl, getEmbedUrl } from '../../utils/videoUrl';

// Thư mục dự phòng khi bài học chỉ lưu tên file (dữ liệu cũ, không có link do API cấp)
const FALLBACK_VIDEO_BASE = '/studyonline/frontend/uploads/videos/';
const FALLBACK_DOC_BASE = '/studyonline/frontend/uploads/documents/';

/**
 * Hộp thoại xem trước bài học (video + tài liệu) của giảng viên — dùng chung cho trang Chương
 * (nút "👀 Xem trước" trong cây bài học) và trang Bài học (nút "Xem trước" trong bảng).
 */
export default function LessonPreviewModal({ open, onClose, lesson: initialLesson, courseId }) {
  const revision = useCatalogRevision(courseId);
  const [latest, setLatest] = useState(null);
  const lessonId = initialLesson?.id;
  useEffect(() => {
    if (!open || !lessonId) return;
    let active = true;
    lessonService.getLesson(lessonId).then(res => {
      if (active && (res.ok || res.status === 403 || res.status === 404)) {
        setLatest({ initialLesson, data: res.ok ? res.data.data : null });
      }
    });
    return () => { active = false; };
  }, [open, lessonId, revision, initialLesson]);
  if (!initialLesson) return null;
  const lesson = latest?.initialLesson === initialLesson ? latest.data : initialLesson;
  if (!lesson) {
    return <Modal open={open} onClose={onClose}>
      <div className="card"><div className="card-body">Bài học hiện không còn truy cập được.</div>
        <button className="btn btn-secondary" onClick={onClose}>Đóng xem trước</button></div>
    </Modal>;
  }

  // *_src: link có chữ ký do API cấp cho file upload; *_url: giá trị gốc (YouTube, CDN, đường dẫn cũ).
  // Xác định link phát video: YouTube -> link embed; file upload -> link có chữ ký (video_src);
  // link tuyệt đối -> giữ nguyên; tên file cũ -> ghép với thư mục gốc cũ
  const isAbsolute = (u) => u.startsWith('http://') || u.startsWith('https://');
  const videoUrl = lesson.video_url;
  const hasYoutubeVideos = lesson.youtube_videos?.length > 0;
  const isYoutube = isYoutubeUrl(videoUrl);
  const videoSrc = videoUrl
    ? isYoutube
      ? getEmbedUrl(videoUrl)
      : lesson.video_src || (isAbsolute(videoUrl) ? videoUrl : FALLBACK_VIDEO_BASE + videoUrl)
    : null;

  // Link tài liệu PDF xác định theo cùng quy tắc
  const docUrl = lesson.document_url;
  const docHref = docUrl ? lesson.document_src || (isAbsolute(docUrl) ? docUrl : FALLBACK_DOC_BASE + docUrl) : null;

  return (
    <Modal open={open} onClose={onClose}>
      <div
        className="card"
        style={{ width: '100%', maxWidth: 720, margin: '1.5rem', animation: 'modalFadeIn 0.2s cubic-bezier(0.16, 1, 0.3, 1)' }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="card-header">
          <h3>{lesson.title}{!hasYoutubeVideos && (lesson.lecture || videoUrl) && videoTime(lesson.lecture?.duration || lesson.duration) && ` · ${videoTime(lesson.lecture?.duration || lesson.duration)}`}</h3>
          <button className="btn-icon" onClick={onClose}>
            ✕
          </button>
        </div>
        <div className="card-body" style={{ padding: '1.5rem' }}>
          {hasYoutubeVideos ? (
            <LessonVideoPreview key={lesson.id} lesson={lesson} videoSrc={videoSrc} isYoutube={isYoutube} />
          ) : (
            <>
              {lesson.lecture && (
                <section aria-label="Bài giảng StudyOnline">
                  <LessonPracticePreview title={lesson.title} videoSrc={lesson.lecture.src} />
                </section>
              )}
              <LessonPracticePreview duration={lesson.duration} title={lesson.title}
                videoSrc={videoSrc} isYoutube={isYoutube} separate={Boolean(lesson.lecture)} />
            </>
          )}
          <h4 style={{ fontWeight: 500, marginBottom: '0.75rem', whiteSpace: 'pre-line' }}>
            {lesson.description || 'Chưa có mô tả cho bài học này.'}
          </h4>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '.5rem',
              borderTop: '1px solid var(--border)',
              paddingTop: '1rem',
              marginTop: '1rem',
            }}
          >
            {docHref ? (
              <a href={docHref} className="btn btn-outline btn-sm" target="_blank" rel="noreferrer">
                📎 Tải tài liệu PDF học tập
              </a>
            ) : (
              <span>Tài liệu: Không có</span>
            )}
            <button className="btn btn-secondary btn-sm" onClick={onClose}>
              Đóng xem trước
            </button>
          </div>
        </div>
      </div>
    </Modal>
  );
}

function LessonVideoPreview({ lesson, videoSrc, isYoutube }) {
  const videos = lesson.youtube_videos;
  const [selected, setChoice] = useState(videos[0].id);
  const valid = videos.some(video => video.id === selected) || (selected === 'lecture' && lesson.lecture)
    || (selected === 'practice' && videoSrc);
  const choice = valid ? selected : videos[0].id;
  const youtubeVideo = videos.find((video) => video.id === choice);

  return (
    <section aria-label="Video bài giảng" style={{ marginBottom: '1rem' }}>
      <LessonVideoSelect videos={videos} hasLecture={Boolean(lesson.lecture)}
        hasPractice={Boolean(videoSrc)} value={choice} onChange={setChoice} />
      {youtubeVideo ? (
        <LessonYoutubeVideo video={youtubeVideo} />
      ) : (
        <LessonPracticePreview title={lesson.title} videoSrc={choice === 'lecture' ? lesson.lecture.src : videoSrc}
          isYoutube={choice === 'practice' && isYoutube} />
      )}
    </section>
  );
}

function LessonPracticePreview({ duration, title, videoSrc, isYoutube, separate }) {
  const player = (
    <div
      style={{
        width: '100%',
        aspectRatio: '16 / 9',
        background: '#000',
        borderRadius: 12,
        overflow: 'hidden',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: '1rem',
      }}
    >
      {!videoSrc && <p style={{ color: '#fff' }}>🚫 Không có tệp video gắn kèm.</p>}
      {videoSrc && isYoutube && (
        <iframe
          src={videoSrc}
          style={{ width: '100%', height: '100%', border: 'none' }}
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          allowFullScreen
          title={title}
        />
      )}
      {videoSrc && !isYoutube && (
        <video controls preload={separate ? 'none' : 'metadata'} style={{ width: '100%', height: '100%', objectFit: 'contain' }}>
          <source src={videoSrc} type="video/mp4" />
          Trình duyệt của bạn không hỗ trợ phát video HTML5.
        </video>
      )}
    </div>
  );
  if (!separate) return player;
  if (!videoSrc) return null;
  return <details style={{ marginBottom: '1rem' }}>
    <summary style={{ padding: '.5rem 0', cursor: 'pointer' }}>
      Video luyện theo phiếu{videoTime(duration) && ` · ${videoTime(duration)}`}
    </summary>
    {player}
  </details>;
}
