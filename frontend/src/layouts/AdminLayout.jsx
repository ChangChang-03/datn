import RouteContent from '../components/common/RouteContent.jsx';
import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import AdminSidebar from '../components/admin/AdminSidebar.jsx';
import AdminTopbar from '../components/admin/AdminTopbar.jsx';
import '../assets/css/admin.css';

/**
 * Khung chung cho mọi trang /admin/*: thanh bên + thanh trên + nội dung trang con (<Outlet/>).
 * Kiểm tra đăng nhập và quyền admin đã làm ở router (ProtectedRoute roles=['admin']).
 *
 * `sidebarOpen`: màn hình dưới 992px thì studyonline.css ẩn thanh bên, nên cần state này
 * + nút mở menu (AdminTopbar) + lớp phủ, bấm ra ngoài để đóng.
 */
export default function AdminLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <>
      <div
        className={`sidebar-overlay${sidebarOpen ? ' active' : ''}`}
        onClick={() => setSidebarOpen(false)}
      />
      <AdminSidebar mobileOpen={sidebarOpen} onNavigate={() => setSidebarOpen(false)} />
      <div className="main-wrapper">
        <AdminTopbar onToggleSidebar={() => setSidebarOpen((v) => !v)} />
        <main className="main-content">
          <RouteContent><Outlet /></RouteContent>
        </main>
      </div>
    </>
  );
}
