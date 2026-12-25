# Sản xuất bài giảng gốc StudyOnline

[Danh mục bộ quay](bo-quay/danh-muc.csv) bao gồm 254 bài của 23 khóa đang xuất bản. Mỗi bài có kịch bản tiếng Việt và tiếng Anh, chỉ dẫn quay cho từng cảnh và 11 slide 16:9. Bản chép lời và lời giải xuất hiện sau lượt nghe hoặc lượt làm bài. Kịch bản giữ nguyên dữ kiện trong PDF để giáo viên có thể thu lại cùng nội dung học viên đang dùng.

- [Chào hỏi và động từ be](bo-quay/tieng-anh-thuc-hanh/482/kich-ban.md) sử dụng lời chào mẫu, bảng đổi dạng động từ, bài nghe và phần sửa ba lỗi trong câu.
- [Nghe hội thoại và ghi chi tiết](bo-quay/luyen-ielts/578/kich-ban.md) có ví dụ kiểm tra chữ số, đoạn nghe mã đặt chỗ và nhiệm vụ đọc mã mới.
- [Kiểm tra kế hoạch phòng ngừa](bo-quay/xu-ly-khung-hoang/814/kich-ban.md) hướng dẫn phân biệt ngày triển khai với thời điểm đo hiệu quả và cách viết kế hoạch.

## Ghi hình và dựng

1. Xác định đúng mã bài trong danh mục. Dùng kịch bản của bài và quay giáo viên theo từng cảnh. Tên tệp dùng số thứ tự từ `01.mp4` đến `11.mp4`. Giữ tiếng giáo viên rõ, đọc đúng các tên, mốc giờ và lời đính chính trong phần nghe.
2. Đặt 11 tệp của một bài trong cùng thư mục. Công cụ dựng lấy slide theo mã bài, đặt video giáo viên cạnh bảng, thêm khoảng chờ thực hành và xuất MP4. Chạy từ thư mục `backend`. Dùng FFmpeg trong `PATH` hoặc cài `imageio-ffmpeg` trong môi trường Python đang chạy.

   ```powershell
   .\.venv\Scripts\python.exe scripts/original_lectures/render.py --lesson 482 --recordings C:\tu-lieu\482 --out C:\ban-dung\482.mp4
   ```

3. Duyệt nội dung và âm thanh của bản dựng. Dùng cùng lệnh và thêm `--publish` để đưa bản đã duyệt vào đúng bài. Sau đó mở **Bài giảng StudyOnline** trên trang Học viên hoặc trong hộp xem trước của Giảng viên và Quản trị viên. Link có mốc giây của bài nghe cũ vẫn mở **Video luyện theo phiếu**.

Kịch bản và slide đã xuất. Video hoàn chỉnh cần các tệp ghi hình và tiếng giáo viên. Danh mục quay có thể xuất lại từ thư mục `backend` bằng `python scripts/original_lectures/prepare.py`.

## Minh họa cho bài 482

Ảnh [lớp học](anh-lop-hoc-482.jpg) được tạo bằng công cụ ImageGen tích hợp với mô tả sau.

> Use case: scientific-educational. Asset type: original 16:9 B-roll still for a StudyOnline English lesson about introducing yourself and asking where someone is from. Photoreal modern Vietnamese adult evening classroom. Two adult classmates at the near side of a shared desk, a Vietnamese woman and a Korean man, smiling naturally and meeting for the first time, with open notebooks, warm daylight from a tall window, other adult students softly out of focus. Both main adults visible in waist-up three-quarter view, turning toward one another with relaxed gestures. Restrained navy and warm cream palette, editorial documentary still, believable skin texture and hands. Full-bleed landscape. No text, no logos, no watermark, no writing, no presenter. This is a scenario illustration, not an instructor portrait.
