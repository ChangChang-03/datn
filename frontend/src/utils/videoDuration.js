// Thời lượng video được lưu theo giây. Thời gian làm quiz có đơn vị riêng.
export function videoTime(value) {
  const seconds = Math.floor(Number(value));
  if (!Number.isFinite(seconds) || seconds <= 0) return '';
  const pad = n => String(n).padStart(2, '0');
  const hours = Math.floor(seconds / 3600);
  return (hours ? hours + ':' : '') + pad(Math.floor(seconds / 60) % 60) + ':' + pad(seconds % 60);
}

export function chapterTime(lessons) {
  return videoTime(lessons.reduce((sum, lesson) =>
    sum + (lesson.video_url ? Number(lesson.duration) || 0 : 0), 0));
}
