# Kiểm tra học liệu StudyOnline ngày 19/12/2026

Phạm vi gồm 12 khóa đang xuất bản. Mỗi bài có một video và một PDF. Mỗi khóa có một giáo trình riêng. Thời lượng tính theo dữ liệu bài học sau khi đối chiếu với MP4, không bao gồm thời gian đọc, tự luyện và làm quiz.

| Mã | Khóa | Bài có đủ MP4 và PDF | Thời lượng video | Giáo trình (trang) |
|---|---|---:|---:|---:|
|1465|Tiếng Anh thực hành|18/18|29 phút 52 giây|166|
|1466|Giao tiếp cơ bản|4/4|2 phút 23 giây|24|
|1467|Giao tiếp hằng ngày|4/4|2 phút 25 giây|24|
|1468|Giao tiếp nâng cao|4/4|2 phút 23 giây|24|
|1472|Tiếng Anh công sở|4/4|2 phút 22 giây|24|
|1476|TOEIC 4 kỹ năng|8/8|6 phút 04 giây|52|
|1477|IELTS 4 kỹ năng|8/8|6 phút 32 giây|54|
|1488|Tiếng Anh chuyên ngành|6/6|4 phút 02 giây|40|
|1646|Nhập môn ôn thi tiếng Anh đại học|4/4|3 phút 04 giây|9|
|1647|Tiếng Anh ứng tuyển thực tập|4/4|3 phút 23 giây|9|
|1648|Đọc và viết học thuật cho sinh viên|4/4|3 phút 27 giây|9|
|1649|Đàm phán và quản lý dự án bằng tiếng Anh|4/4|3 phút 25 giây|9|

## Thay đổi và kết quả

- Bổ sung 16 video MP4 720p, dùng giọng đọc tổng hợp tiếng Anh của Windows, kèm câu hỏi, khoảng dừng và lời giải. Giữ nguyên 56 video đã có.
- Bổ sung bốn giáo trình có mục lục, phần đọc theo, phiếu luyện từng bài và bài tập tổng hợp. Cả 84 tài liệu có trạng thái đã lập chỉ mục, tổng cộng 1.650 đoạn dữ liệu cho AI Tutor.
- FFmpeg giải mã toàn bộ 72 video H.264/AAC. Không phát hiện lỗi giải mã, lệch thời lượng trên một giây hay mức âm trung bình ngoài khoảng kiểm tra từ −36 đến −10 dB. Chrome trên máy tính phát và tua đến 60% từng tệp.
- Đọc văn bản của 72 PDF bài học và đối chiếu tên bài. Xác nhận 12 giáo trình có thể tải qua API. Kiểm tra phản hồi HTTP 206 cho đầu tệp PDF và đầu, cuối tệp video. Dùng sinh viên thử cho khóa miễn phí và mô phỏng quyền giảng viên cho khóa trả phí. Đã hoàn tác dữ liệu thử.
- Có thể chạy lại công cụ scripts/audit_student_media.py từ thư mục backend với biến môi trường FFMPEG trỏ đến tệp thực thi.

## Giới hạn

Đây là kiểm tra kỹ thuật và đối chiếu học liệu. Chưa có giảng viên nghe và chấm chất lượng phát âm của từng đoạn, chưa đánh giá độ khó bằng kết quả học thật. Chưa xác minh trên thiết bị di động thật. Tổng video dài 69 phút 22 giây, từng video từ 22 đến 107 giây. Nên giới thiệu đây là các bài luyện ngắn và công bố riêng thời lượng video với thời gian tự học. Với TOEIC và IELTS, nên bổ sung đề luyện trọn bộ có thời gian làm bài trước khi quảng bá như chương trình luyện thi toàn diện.