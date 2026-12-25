# Sửa giao diện khi hội đồng yêu cầu — tra nhanh

Số dòng tính theo code ngày 04/12/2026. Nếu file đã sửa thêm, số dòng có thể lệch vài dòng: tìm theo đoạn code mẫu.

## 0. Tìm code của bất kỳ chỗ nào trên màn hình (30 giây)

1. **Cách nhanh nhất:** chép một câu chữ đang hiện trên màn hình, bấm `Ctrl+Shift+F` trong VS Code và dán vào. Mọi chữ giao diện đều viết thẳng trong file `.jsx`, nên sẽ ra đúng dòng.
2. **Theo đường dẫn:** nhìn URL (ví dụ `/student/dashboard`), mở `frontend/src/routes/AppRoutes.jsx` và tìm đường dẫn đó để biết tên trang. Sau đó mở file trang trong `frontend/src/pages/`.
3. **Sửa xong:** bấm `Ctrl+S`, trình duyệt tự cập nhật (Vite), không cần chạy lại. Backend cũng tự nạp lại vì `start-dev.ps1` chạy uvicorn với `--reload`.
4. **Lỡ làm hỏng:** bấm `Ctrl+Z` rồi lưu lại. Lỗi hiện trên màn hình đỏ của Vite, hoặc ở F12 → Console.

| Muốn sửa | Mở ở đâu (trong `frontend/src/`) |
|---|---|
| Một trang | `pages/` gồm `Home.jsx`, `Login.jsx`, `Register.jsx`, các thư mục `student/`, `teacher/`, `admin/` |
| Menu bên trái | `components/layout/StudentSidebar.jsx`, `components/teacher/TeacherSidebar.jsx`, `components/admin/AdminSidebar.jsx` |
| Thanh trên cùng, chân trang (trang công khai) | `components/layout/Navbar.jsx`, `components/layout/Footer.jsx` |
| Màu, phông chữ khu học viên | `assets/css/student.css` |
| Màu, phông chữ khu giảng viên và admin | `assets/css/studyonline.css` |
| Màu trang chủ, đăng nhập, đăng ký | Class Tailwind viết ngay trong file `.jsx` (ví dụ `bg-blue-600`) |
| URL nào mở trang nào | `routes/AppRoutes.jsx` |

## 1. Màu, phông chữ, logo, tên web

| Yêu cầu | File:dòng | Sửa thế nào |
|---|---|---|
| Đổi màu chủ đạo khu học viên | `assets/css/student.css:2` | `--s-primary: #2563EB;`, ví dụ đổi thành `#16A34A` (xanh lá). Màu khi rê chuột ở dòng 3 (`--s-primary-dark`), màu phụ ở dòng 15 (`--s-accent`). |
| Đổi màu chủ đạo khu giảng viên và admin | `assets/css/studyonline.css:6` | `--primary: #2563eb;`. Màu khi rê chuột ở dòng 8 (`--primary-hover`). |
| Đổi màu nút Đăng nhập | `pages/Login.jsx:109` | Đổi `bg-blue-600 hover:bg-blue-700` thành `bg-emerald-600 hover:bg-emerald-700`. Nút Đăng ký ở `pages/Register.jsx:139`. |
| Đổi phông chữ | `student.css:34` (học viên), `studyonline.css:62` (giảng viên, admin) | Phông đã tải sẵn: `'Inter'`, `'Plus Jakarta Sans'` (link ở `frontend/index.html:9-12`). Phông có sẵn trong máy, dùng được ngay: `Arial`, `'Segoe UI'`, `Tahoma`. |
| Tên trên tab trình duyệt | `frontend/index.html:13` | `<title>StudyOnline</title>` |
| Biểu tượng trên tab | `frontend/index.html:6` | Thay file `frontend/public/favicon.svg` |
| Logo và tên trên thanh trên cùng | `components/layout/Navbar.jsx:30` | `🎓 <span ...>StudyOnline</span>` |
| Logo trong menu học viên / giảng viên / admin | `StudentSidebar.jsx:26-27`, `TeacherSidebar.jsx:41-43`, `AdminSidebar.jsx:47-49` | Đổi biểu tượng 🎓 hoặc chữ StudyOnline |
| Chân trang | `components/layout/Footer.jsx:18` (tên), `:44` (dòng ©) | |

## 2. Chữ trên trang (tìm bằng `Ctrl+Shift+F` là ra)

| Chỗ | File:dòng |
|---|---|
| Lời chào "Xin chào, …! 👋" (Dashboard học viên) | `pages/student/Dashboard.jsx:98` |
| Tiêu đề và chữ nút trang Đăng nhập | `pages/Login.jsx:55` (tiêu đề), `:120` (`'🔑 Đăng nhập'`) |
| Tiêu đề và chữ nút trang Đăng ký | `pages/Register.jsx:53`, `:150` (`'🚀 Đăng ký ngay'`) |
| Banner trang chủ | `pages/Home.jsx:99-107` |
| Mục "Tại sao chọn StudyOnline?" | `pages/Home.jsx:20-27`, mảng `FEATURES` (6 thẻ; thêm thẻ: thêm 1 dòng `{ icon, title, text }`) |
| Tiêu đề Dashboard giảng viên | `pages/teacher/Overview.jsx:130` |
| Chữ nút trên thẻ "Khóa học của tôi" | `pages/student/MyCourses.jsx:203` |
| Đăng nhập xong chuyển tới trang nào (theo vai trò) | `pages/Login.jsx:7-11` (`DASHBOARD_BY_ROLE`) |

## 3. Bảng: thêm một cột

Ví dụ: thêm cột **ID** vào bảng Quản lý người dùng (admin), file `pages/admin/Users.jsx`.

1. **Tiêu đề cột:** thêm `<th>ID</th>` ngay trên dòng 247 (`<th>Họ và tên</th>`).
2. **Ô dữ liệu:** thêm `<td>{u.id}</td>` ngay dưới dòng 271 (`<tr key={u.id}>`). Thứ tự `<td>` phải khớp thứ tự `<th>`.
3. **Dòng báo trống:** đổi `colSpan={6}` thành `colSpan={7}` ở dòng 258 và 265. Đây là dòng "không có dữ liệu", phải trải hết chiều ngang bảng.

Các bảng khác làm giống hệt:
- Bảng học viên của giảng viên: `pages/teacher/Overview.jsx`. Tiêu đề ở dòng 273-283, mỗi dòng dữ liệu bắt đầu ở dòng 300 (`<tr key=...>`), `colSpan={7}` ở dòng 287.
- Bảng khóa học của admin: `pages/admin/Courses.jsx`, tiêu đề ở dòng 163-170.

## 4. Form: thêm kiểm tra dữ liệu

**Mật khẩu ít nhất 8 ký tự và nhập lại phải khớp** (`pages/Register.jsx`). Chèn ngay dưới dòng 18 (`e.preventDefault();`):

```jsx
    // Kiểm tra trên trình duyệt trước khi gửi lên máy chủ
    if (password.trim().length < 8) {
      setAlert({ type: 'danger', message: 'Mật khẩu phải có ít nhất 8 ký tự.' });
      return;
    }
    if (password.trim() !== confirmPassword.trim()) {
      setAlert({ type: 'danger', message: 'Mật khẩu nhập lại không khớp.' });
      return;
    }
```

- Đổi chữ gợi ý ở dòng 108: `placeholder="Ít nhất 6 ký tự"` thành `"Ít nhất 8 ký tự"`.
- **Nói thêm khi trình bày:** backend mới là chốt chặn thật, ở `backend/app/routers/auth.py:62-65`. Hiện tại backend kiểm tra khớp mật khẩu và ít nhất **6** ký tự. Kiểm tra ở frontend chỉ giúp báo lỗi nhanh hơn. Nếu đổi hẳn quy tắc thành 8 thì sửa cả `if len(password) < 6:` ở dòng 64.

**Thêm ô "Hiện mật khẩu"** (`pages/Login.jsx`):

1. Thêm dòng sau vào cạnh các `useState` (dòng 17-20):
   ```jsx
   const [showPassword, setShowPassword] = useState(false);
   ```
2. Ở dòng 95, đổi `type="password"` thành `type={showPassword ? 'text' : 'password'}`.
3. Thêm khối sau ngay dưới thẻ `<input ... />` của mật khẩu (sau dòng 102, chỗ có `/>`):
   ```jsx
   <label className="flex items-center gap-2 mt-2 text-xs text-slate-500">
     <input type="checkbox" checked={showPassword} onChange={(e) => setShowPassword(e.target.checked)} />
     Hiện mật khẩu
   </label>
   ```

## 5. Menu: thêm hoặc đổi thứ tự mục

Ví dụ: thêm **Hồ sơ cá nhân** vào menu học viên. Trang `/student/profile` đã có sẵn (`routes/AppRoutes.jsx:119`), chỉ cần thêm link. Trong `components/layout/StudentSidebar.jsx`, chèn ngay trên dòng 54 (`</nav>`):

```jsx
        <NavLink className={navClass} to="/student/profile">
          <span className="nav-icon">👤</span>
          <span className="nav-label">Hồ sơ cá nhân</span>
        </NavLink>
```

- **Đổi thứ tự menu:** cắt cả khối `<NavLink>…</NavLink>` rồi dán vào chỗ khác.
- **Menu giảng viên:** `components/teacher/TeacherSidebar.jsx:51-68`, mỗi mục 3 dòng.
- **Menu admin:** `components/admin/AdminSidebar.jsx:57-106`.
- **Trang hoàn toàn mới:**
  1. Tạo file trong `pages/`.
  2. Khai báo `<Route path="..." element={...} />` trong `routes/AppRoutes.jsx`, xem dòng 116-127 làm mẫu.
  3. Thêm link vào menu như ví dụ trên.

## 6. Số lượng hiển thị, phân trang, sắp xếp, số cột

| Yêu cầu | File:dòng | Sửa |
|---|---|---|
| Số khóa "nổi bật" ở trang chủ (đang 4, xếp theo số học viên) | `pages/Home.jsx:86` | `ranked.slice(0, 4)`. Khung chờ tải: `length: 4` ở dòng 137. Số cột trên màn rộng: `lg:grid-cols-4` ở dòng 135. |
| Số khóa "Khám phá thêm" ở Dashboard học viên (đang 3) | `pages/student/Dashboard.jsx:312` | `slice(0, 3)` |
| Số "Hoạt động gần đây" (đang 3) | `pages/student/Dashboard.jsx:274` | `slice(0, 3)` |
| Số gợi ý học tập mỗi trang ở Dashboard (đang 3) | `pages/student/Dashboard.jsx:225` | `pageSize={3}` |
| Số dòng mỗi trang, bảng học viên của giảng viên (đang 10) | `pages/teacher/Overview.jsx:107` | `const pageSize = 10;` |
| Số giao dịch mỗi trang của admin (đang 20) | `pages/admin/Payments.jsx:49` | `const PAGE_SIZE = 20;` |
| Số cột thẻ khóa học (khu học viên) | `assets/css/student.css:540` | `minmax(280px, 1fr)`: 280px là bề rộng tối thiểu của 1 thẻ. Tăng số này thì ít cột hơn, giảm thì nhiều cột hơn. |
| Thêm cách sắp xếp ở trang Khám phá | `pages/student/Courses.jsx` | Xem đoạn mẫu bên dưới |

Ví dụ thêm sắp xếp "Nhiều bài học nhất":
- Thêm `<option value="lessons_desc">Nhiều bài học nhất</option>` vào ô chọn ở dòng 241-246.
- Thêm dòng sau dưới dòng 122:

```jsx
    if (currentSort === 'lessons_desc') list = [...list].sort((a, b) => (+b.lesson_count || 0) - (+a.lesson_count || 0));
```

## 7. Thêm ô thống kê

- **Dashboard học viên:** mảng `stats` ở `pages/student/Dashboard.jsx:85-90`. Thêm 1 dòng, ví dụ:
  `{ icon: '📚', label: 'Tổng số bài', value: metrics.totalLessons, tone: 'blue' },`
  Các số có sẵn trong `metrics`: `enrolled`, `inProgress`, `completed`, `doneLessons`, `totalLessons`.
- **Dashboard giảng viên:** mảng `cards` ở `pages/teacher/Overview.jsx:116-123`. Ví dụ:
  `{ icon: '🧾', value: summary.enrollments, label: 'Lượt đăng ký', resource: enrollments },`
  Các số có sẵn trong `summary`: `courses`, `students`, `enrollments`, `lessons`, `quizzes`, `avgProgress`, `revenue`, `completedLessons`.

## 8. Ẩn một phần trang

- Cách an toàn: bọc phần đó trong `{false && ( ... )}`. Muốn hiện lại thì đổi `false` thành `true`.
- Ví dụ: muốn ẩn "Truy cập nhanh" ở Dashboard học viên thì bọc khối `<nav className="dash-tools">…</nav>` ở dòng 204-220.

## 9. Thông báo nổi (toast) và hộp xác nhận

```jsx
import { useToast } from '../../hooks/useToast';      // trang nằm trong pages/student|teacher|admin
const { showToast } = useToast();
showToast('Đã lưu thay đổi!', 'success');            // 'success' | 'error' | 'info'

import { useConfirm } from '../../hooks/useConfirm';
const confirm = useConfirm();
const ok = await confirm('Bạn chắc chắn muốn xóa?', { title: 'Xác nhận xóa', confirmLabel: 'Xóa', tone: 'danger' });
if (!ok) return;
```

- Trang nằm ngay trong `pages/` (như `Login.jsx`) thì đường dẫn là `'../hooks/...'`.
- Mẫu đang chạy thật: `pages/student/AiTutor.jsx:96`, `pages/admin/Courses.jsx:114`.

## 10. Định dạng tiền: đang nằm ở nhiều file

| Nơi hiển thị | File:dòng | Kiểu hiện tại |
|---|---|---|
| Trang chủ | `pages/Home.jsx:66-70`, chữ "🆓 Miễn phí" ở dòng 167 | 499.000đ |
| Khám phá khóa học | `pages/student/Courses.jsx:37-40`, hộp chi tiết ở dòng 396 | 499.000đ |
| Dashboard học viên | `pages/student/Dashboard.jsx:343` | 499.000đ |
| Gợi ý khóa theo nghề | `components/common/CareerCourseRecommendations.jsx:97` | 499.000đ |
| Dashboard giảng viên | `pages/teacher/Overview.jsx:94`, `:122` | 499.000đ |
| Admin: Khóa học | `pages/admin/Courses.jsx:20-21` | 499.000 ₫ |
| Admin: Giao dịch | `pages/admin/Payments.jsx:10-11` | 499.000đ |
| Admin: Tổng quan, Báo cáo | `pages/admin/Overview.jsx:29-30`, `pages/admin/Reports.jsx:14-15` | 499.000 ₫ |
| Kết quả thanh toán, giả lập | `pages/student/PaymentResult.jsx:6-7`, `pages/student/PaymentSimulator.jsx:5-6` | 499.000đ |

**Nếu bị hỏi "sao không dùng chung một hàm?":** nói thật là mỗi trang tự định dạng. Hướng cải tiến là gom vào một hàm chung (ví dụ `utils/format.js`) để sửa một chỗ là đổi cả web.

## 11. Năm lỗi JSX hay gặp khi sửa trực tiếp

1. Thẻ không có nội dung phải tự đóng: `<br />`, `<img ... />`, `<input ... />`.
2. Dùng `className` thay cho `class`, `htmlFor` thay cho `for`.
3. `style` dùng 2 cặp ngoặc và tên viết kiểu camelCase: `style={{ fontSize: '14px', marginTop: 8 }}`.
4. Muốn trả về nhiều thẻ liền nhau thì bọc trong `<>...</>`.
5. Ghi chú trong phần giao diện viết `{/* ... */}`. Ghi chú `//` chỉ dùng trong phần JavaScript.

## 12. Cách trình bày khi sửa

- Nói trước: "Em sửa ở file …, vì phần này hiển thị …", rồi mới sửa.
- Sửa ít nhất có thể, bấm lưu, rồi cho hội đồng xem kết quả trên trình duyệt.
- Yêu cầu cần cả dữ liệu mới (ví dụ thêm số điện thoại khi đăng ký) thì nói rõ 3 lớp phải sửa:
  1. Giao diện thêm ô nhập.
  2. Backend nhận thêm trường, ở `backend/app/routers/auth.py`.
  3. Cơ sở dữ liệu thêm cột, bằng migration Alembic.

  Làm phần giao diện trước để hội đồng thấy kết quả.
