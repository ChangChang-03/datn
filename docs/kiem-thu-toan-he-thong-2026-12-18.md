<!--  --># Báo cáo kiểm thử StudyOnline ngày 18/12/2026

Phát hiện **hai lỗi chặn luồng học**. Học viên đã thanh toán không mở được bài học mới do bài luôn ở trạng thái bản nháp. Học viên ở màn hình rộng 390 px làm được quiz nhưng không thấy nút nộp bài.

## Lỗi sản phẩm đã tái hiện

| Mức độ | Lỗi | Cách tái hiện và kết quả |
| --- | --- | --- |
| Cao | Bài học mới không xuất bản được qua giao diện/API hiện tại | Admin xuất bản khóa có phí và giao cho giảng viên. Giảng viên tạo rồi sửa bài học, với `status: published` trong các yêu cầu API. Cả hai thao tác trả HTTP 200, nhưng giảng viên đọc lại vẫn thấy `draft`. Học viên đã thanh toán giả lập mở bài hoặc lưu tiến độ đều nhận HTTP 404. Kiểm tra giao diện giảng viên thấy thao tác lưu, xem trước, sửa và xóa bài học. [Tạo và sửa bài học](../backend/app/routers/lessons.py#L193) · [Kiểm tra quyền xem bài](../backend/app/routers/lessons.py#L85) · [Lưu tiến độ](../backend/app/routers/progress.py#L145) |
| Cao | Quiz trên màn hình nhỏ thiếu nút nộp bài | Đăng nhập học viên, mở quiz, bắt đầu và chọn đáp án ở chiều rộng 390 px. Nút nộp bài nằm trong thanh bên desktop, bị CSS ẩn ở chiều rộng tối đa 1024 px. Màn hình đang làm bài không hiển thị nút mở bảng câu hỏi dành cho mobile. Đổi cùng lượt làm sang 1440 px thì nộp thành công, chấm đúng 1/1 và tải lại được kết quả. [Nút nộp bài](../frontend/src/pages/QuizShow.jsx#L570) · [Thanh bên](../frontend/src/pages/QuizShow.jsx#L693) · [CSS responsive](../frontend/src/assets/css/quiz-taking.css#L1042) |

## Kết quả kiểm thử

| Bộ kiểm thử | Kết quả |
| --- | --- |
| Backend pytest nguyên bản | 362 ca, 328 đạt và 34 thất bại. |
| Gợi ý học tập và kiến thức | 24 trong 34 ca ban đầu dừng do fixture SQLite thiếu bảng/cột. Chạy lại cả hai nhóm trên bản sao tạm của fixture, bổ sung dữ liệu mà truy vấn cần, đạt **53/53**. Kết quả nguyên bản phía trên vẫn được giữ để đối chiếu. |
| Frontend | **30/30** ca Node.js đạt. Vite build thành công. |
| Chrome headless | 72 lượt kiểm tra định tuyến và tải trang theo vai trò, gồm 55 desktop và 17 mobile. Trong 26 kiểm tra tình huống và API bổ sung, **25 đạt**, 1 thất bại do nút nộp quiz bị ẩn trên mobile. Luồng tạo bài mới được tái hiện riêng qua API. |
| Smoke test ghi dữ liệu có sẵn | Dừng ở bước đọc chi tiết quiz với HTTP 403 vì script gọi bằng khách, sau khi đã thực hiện thành công 10 yêu cầu đầu. Kiểm tra bổ sung xác nhận giảng viên sở hữu và học viên đã mua mở được quiz. [Smoke test](../backend/tests/smoke_writes.py#L90) |

Mười ca pytest thất bại còn lại gồm hai ca liên quan bài mới ở trạng thái nháp, ba ca dùng ID khóa học cũ không còn trong dữ liệu hiện tại và năm ca đọc thông tin quiz mà chưa có quyền truy cập khóa học. Các ca đọc quiz được đối chiếu với yêu cầu có quyền và kiểm tra bổ sung quy trình nhập Word, tạo quiz ôn tập theo bài và chương. [Bộ ca tích hợp](../backend/tests/test_api.py) · [Ca nhập Word](../backend/tests/test_word_import.py#L285)

## Phạm vi theo chức năng

| Nhóm chức năng | Nội dung đã kiểm tra |
| --- | --- |
| Công khai và tài khoản | Trang chủ, danh mục và chi tiết khóa, tìm kiếm, trợ giúp và trang khôi phục mật khẩu. Đăng ký, đăng nhập theo ba vai trò, đổi mật khẩu, thu hồi phiên và giới hạn quyền qua bộ ca tự động. |
| Học viên | Dashboard, khám phá, khóa đã học, hồ sơ, tiến độ và gợi ý. Học viên mới thanh toán giả lập, mở bài đã xuất bản, đánh dấu hoàn thành và tải lại vẫn giữ tiến độ. Làm quiz, chấm điểm và tải lại kết quả trên desktop. |
| Giảng viên | Dashboard, điều hướng quản lý khóa/chương/bài/quiz/tài liệu, ghi dữ liệu qua API, tạo quiz ôn theo chương/bài, nhập DOCX và lưu quiz đã duyệt. Tạo hoặc sửa bài mới còn lỗi xuất bản như mô tả phía trên. |
| Admin | Dashboard, danh sách người dùng, khóa học, tạo danh mục bằng Chrome, báo cáo, tải CSV và phân quyền xem giao dịch. |
| AI và gợi ý | AI Tutor ngoại tuyến trả lời kèm ba nguồn, mở lại được lịch sử. API metadata và tải PDF của nguồn trả HTTP 200. API sinh ba câu mức dễ rồi duyệt và lưu đủ ba câu. Các ca gợi ý, phân loại bằng chứng và theo dõi tiến bộ được chạy lại với fixture cập nhật. |
| Thanh toán | Cổng giả lập chạy cả nhánh hủy/thất bại và thành công. Chỉ nhánh thành công cấp quyền học. Bộ ca thanh toán admin và giả lập đạt 34/34, gồm đối soát và hoàn tiền dùng phản hồi mô phỏng. |

Môi trường kiểm thử dùng MySQL 8.4.8, Python 3.12.6, Node.js 24.22.3 và Chrome headless trên Windows. Các thao tác ghi chạy trên bản sao 28 bảng và thư mục upload riêng. Thiết bị di động được kiểm tra bằng kích thước màn hình mô phỏng. Các lượt gọi trực tiếp tới nhà cung cấp LLM và cổng VNPay, giao dịch hoặc hoàn tiền qua ngân hàng, và phát video từ dịch vụ bên ngoài chưa được xác minh trong đợt này.