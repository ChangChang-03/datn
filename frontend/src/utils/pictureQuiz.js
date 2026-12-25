const KIDS_COURSE_SLUG = 'kham-pha-tieng-anh-cung-be';
const PICTURE_QUIZ_CHAPTER = 'Trò chơi ôn tập';

export function isKidsCourse(slug) {
  return slug === KIDS_COURSE_SLUG;
}

export function isPictureQuiz(quiz) {
  return isKidsCourse(quiz?.course_slug) && quiz.chapter_name === PICTURE_QUIZ_CHAPTER;
}

