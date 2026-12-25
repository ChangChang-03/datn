# Bộ tài liệu demo: thêm lại khóa "Nhập Môn HTML & CSS"

Lấy từ khóa đang có trong hệ thống (id 4). Dùng để **thêm một khóa mới** khi demo, hoặc dựng lại khóa nếu cần.
**Lưu ý:** đừng đặt trùng tên với khóa gốc; hãy đặt tên khác, ví dụ `HTML & CSS (demo)`, rồi xóa khóa demo sau buổi tập.

## Các file trong bộ này
| File | Dùng ở bước |
|---|---|
| `anh-bia-khoa-hoc.png` | Ảnh bìa khóa học (1280×720). Ảnh gốc của khóa là link ngoài nên mình tạo ảnh mới |
| 9 file PDF `chuong-X-bai-Y-….pdf` | Tài liệu từng bài (3 trang mỗi bài, riêng bài dự án 6 trang) |
| `de-trac-nghiem-html-css-full-A.docx` | 15 câu trắc nghiệm của quiz "Kiểm tra HTML & CSS", đúng định dạng trình nhập Word |

## Thông tin điền vào form
**Khóa học** (Giảng viên → Khóa học → *+ Thêm Khóa học*)
- Tên: `HTML & CSS (demo)`
- Mô tả: `Khóa học miễn phí giúp bạn xây dựng nền tảng HTML, CSS và thiết kế giao diện responsive.`
- Ảnh bìa: tải `anh-bia-khoa-hoc.png`
- Giá: `0`, trạng thái: Đã xuất bản

**3 chương** (Giảng viên → Chương → *+ Thêm Chương mới*): `Chương 1: HTML Cơ Bản` (1), `Chương 2: CSS Cơ Bản` (2), `Chương 3: Responsive Design` (3)

**9 bài học** (Giảng viên → Bài học → chọn khóa, chương → *+ Thêm Bài học mới*; dán link vào ô video, tải PDF ở ô tài liệu)
| Chương | Tên bài | PDF | Video YouTube | Thời lượng | Học thử |
|---|---|---|---|---|---|
| 1 | Bài 1: Cấu trúc tài liệu HTML | chuong-1-bai-1-… | https://www.youtube.com/watch?v=LEmh1uZ4OO8 | 19 phút | Có |
| 1 | Bài 2: Form và bảng biểu | chuong-1-bai-2-… | https://www.youtube.com/watch?v=2FvP6epKrog | 12 phút | Có |
| 1 | Bài 3: Semantic HTML | chuong-1-bai-3-… | https://www.youtube.com/watch?v=kuWMFTTcQKU | 18 phút | |
| 2 | Bài 1: Selector & thuộc tính CSS | chuong-2-bai-1-… | https://www.youtube.com/watch?v=hzn_VKpGdTg | 23 phút | |
| 2 | Bài 2: Box Model & Flexbox | chuong-2-bai-2-… | https://www.youtube.com/watch?v=G6mL3t3QzLw | 13 phút | |
| 2 | Bài 3: CSS Grid | chuong-2-bai-3-… | https://www.youtube.com/watch?v=hJHQVpv6-Z8 | 28 phút | |
| 3 | Bài 1: Media Query | chuong-3-bai-1-… | https://www.youtube.com/watch?v=YgkzJkmDP3U | 18 phút | |
| 3 | Bài 2: Mobile First Design | chuong-3-bai-2-… | https://www.youtube.com/watch?v=zj-bTXp3ZeQ | 12 phút | |
| 3 | Bài 3: Dự án: Landing Page Responsive | chuong-3-bai-3-… | https://www.youtube.com/watch?v=lee1YZhpPxA | 8 phút | |

**Quiz** (Giảng viên → Quiz → *+ Tạo Quiz mới* → *Nhập từ file Word*): chọn khóa demo, ô *Lưu vào* chọn quiz mới, tải `de-trac-nghiem-html-css-full-A.docx` → đọc **15 câu, không lỗi** → bấm *Duyệt & lưu*.

## Gợi ý demo nhanh (khi không đủ thời gian)
Không cần làm hết 9 bài. Chỉ làm **1 chương (3 bài)** + quiz: khoảng 5–6 phút. Các chương còn lại nói là đã chuẩn bị sẵn.

## Câu hỏi AI mẫu (đáp án có thật trong PDF)
Hỏi sau khi AI đã nạp tài liệu (lần đầu bấm *Hỏi AI* hệ thống tự nạp, chờ vài giây).
| Câu hỏi | AI nên trả lời | Bài |
|---|---|---|
| HTML là gì? | Ngôn ngữ đánh dấu mô tả cấu trúc trang web; không phải ngôn ngữ lập trình | Ch.1 Bài 1 |
| Dòng `<!DOCTYPE html>` dùng để làm gì? | Báo cho trình duyệt biết tài liệu dùng chuẩn HTML5 | Ch.1 Bài 1 |
| Phần head và body khác nhau thế nào? | head chứa thông tin mô tả trang (title, meta, link CSS); body chứa nội dung hiển thị | Ch.1 Bài 1 |
| Box Model gồm những lớp nào? | content, padding, border, margin (từ trong ra ngoài) | Ch.2 Bài 2 |
| box-sizing: border-box có tác dụng gì? | Chiều rộng đã bao gồm cả padding và border | Ch.2 Bài 2 |
| Làm sao bật Flexbox? | Đặt `display: flex` cho phần tử cha | Ch.2 Bài 2 |
| *(câu ngoài khóa)* Cách nấu phở? | "Tôi không tìm thấy thông tin phù hợp trong tài liệu khóa học." | không có |

## Trước ngày bảo vệ
- Tập **một lượt hoàn chỉnh** trước, rồi xóa khóa demo (Admin → Khóa học).
- Cần Internet cho video YouTube, và đã khởi động lại backend.
- Có thể chọn khóa gốc (id 4) để học viên demo, và dùng bộ này cho cảnh "giảng viên thêm khóa mới".
