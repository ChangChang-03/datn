import { Navigate } from 'react-router-dom';
import PublicCourses from '../pages/PublicCourses.jsx';
import { useAuth } from '../hooks/useAuth';

const COURSES_BY_ROLE = {
  admin: '/admin/courses',
  teacher: '/teacher/courses',
  student: '/student/courses',
};

/** /courses (link ở trang chủ, footer) -> trang khóa học đúng vai trò; khách xem danh mục công khai. */
export default function CoursesRedirect() {
  const { isLoggedIn, user } = useAuth();
  if (!isLoggedIn) {
    return <PublicCourses />;
  }
  return <Navigate to={COURSES_BY_ROLE[user?.role] || '/student/courses'} replace />;
}
