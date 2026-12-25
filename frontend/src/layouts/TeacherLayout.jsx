import RouteContent from '../components/common/RouteContent.jsx';
import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import '../assets/css/teacher.css';
import TeacherSidebar from '../components/teacher/TeacherSidebar.jsx';
import TeacherTopbar from '../components/teacher/TeacherTopbar.jsx';

/**
 * Khung chung cho mọi trang /teacher/*: thanh bên + thanh trên + nội dung trang con.
 * Mỗi mục menu là một route con (index, courses, chapters, ...) hiển thị qua <Outlet/>.
 *
 * `sidebarOpen`: màn hình dưới 992px thì studyonline.css ẩn thanh bên, nên cần state này
 * + nút mở menu (TeacherTopbar) + lớp phủ, bấm ra ngoài để đóng.
 */
export default function TeacherLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <>
      <div
        className={`sidebar-overlay${sidebarOpen ? ' active' : ''}`}
        onClick={() => setSidebarOpen(false)}
      />
      <TeacherSidebar mobileOpen={sidebarOpen} onNavigate={() => setSidebarOpen(false)} />
      <div className="main-wrapper">
        <TeacherTopbar onToggleSidebar={() => setSidebarOpen((v) => !v)} />
        <main className="main-content">
          <RouteContent><Outlet /></RouteContent>
        </main>
      </div>
    </>
  );
}
