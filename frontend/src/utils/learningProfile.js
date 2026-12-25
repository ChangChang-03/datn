import { COURSE_LEVEL_LABELS } from '../components/common/CourseClassification';

export const LEARNING_GOALS = {
  exam: { label: 'Học ở trường và ôn thi', categories: ['hoc-thuat', 'luyen-thi'] },
  foundation: { label: 'Củng cố nền tảng và chuẩn bị đi làm', categories: ['giao-tiep'] },
  career: { label: 'Dùng tiếng Anh trong công việc', categories: ['nguoi-di-lam', 'chuyen-nganh'] },
};

export function readLearningGoal(value) {
  return Object.hasOwn(LEARNING_GOALS, value) ? value : '';
}

export function readLearningLevel(value) {
  return Object.hasOwn(COURSE_LEVEL_LABELS, value) ? value : '';
}

