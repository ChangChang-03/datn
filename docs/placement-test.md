# Thiết kế Placement Test cho StudyOnline

## Luồng người dùng

Sinh viên đăng ký, đăng nhập và thấy thông báo trên Dashboard. Cờ learner_profiles.skipped = -1 giữ tài khoản mới ở bước này cho đến khi có bài được chấm. Tài khoản cũ có thể tự bắt đầu từ mục Trình độ và lộ trình cá nhân. Dashboard và trang thi dùng chung menu học viên. Tài khoản giảng viên vào /teacher/placement để quản lý đề.

1. Sinh viên chọn mục tiêu học ở trường và ôn thi, củng cố nền tảng hoặc tiếng Anh công việc, chọn 5–240 phút mỗi ngày và thử loa. Chỉ nút bắt đầu mới mở lượt thi.
2. Backend tạo một lượt duy nhất cho mỗi sinh viên đang thi. Tải lại trang trả về bộ câu hỏi, thứ tự phương án, thời gian còn lại và đáp án đã lưu. Mỗi lần chọn gửi bản trả lời qua hàng đợi tuần tự. Nếu kết nối lỗi, trang cho phép thử lưu lại. Đồng hồ vẫn chạy khi mất mạng.
3. Hết 2.400 giây, máy chủ chỉ chấm dữ liệu đã nhận trước hạn. Trình duyệt chủ động gửi yêu cầu nộp. Tác vụ nền quét cả các lượt đã đóng tab. Tải trang cũng kiểm tra hạn. Khi máy chủ dừng, việc chấm diễn ra sau khi khởi động lại, mốc hết hạn giữ nguyên.
4. Mỗi phần có 3 câu dễ, 4 trung bình, 3 khó. Đúng được 2,5 điểm, sai hoặc bỏ trống được 0. Mỗi phần tối đa 25 điểm. Tổng dưới 40 là Beginner, từ 40 đến dưới 70 là Intermediate, từ 70 là Advanced. Đây là phân loại nội bộ, không cấp chứng chỉ CEFR.
5. Kết quả gồm biểu đồ 4 phần, các câu đã trả lời, đáp án, giải thích và lộ trình. Sau 30 ngày kể từ lần nộp gần nhất có thể thi lại. Lần mới thay thế trình độ và lộ trình mặc định, giữ các lần cũ để đối chiếu. Thay đổi RETEST trong backend/app/services/placement.py để chỉnh thời hạn.

## Lưu trữ

MySQL tiếp tục quản lý users, learner_profiles, lessons, chapters và courses. Tài khoản chạy ứng dụng không có quyền tạo bảng. Mô-đun dùng SQLite tại backend/data/placement.sqlite3, tự khởi tạo khi chạy. Tệp nằm ngoài thư mục phục vụ nội dung công khai. Cần sao lưu đồng thời với MySQL, giữ nguyên định danh người dùng giữa hai kho và giới hạn quyền đọc vì tệp chứa đáp án đề.

| Bảng | Thuộc tính và ràng buộc |
| --- | --- |
| bank | id tự tăng, content JSON, origin seed/teacher/ai, state draft/approved/deleted, editor là ID người sửa gần nhất |
| attempts | id, uid tham chiếu logic tới users.id, goal, minutes, started, deadline, paper JSON bất biến, answers JSON theo ID, finished, result JSON, synced, analysis JSON, claimed |
| learner_profiles | user_id, goal, level và skipped được cập nhật khi chấm. Thời lượng học theo phút gắn với từng lượt thi. |

Chỉ mục duy nhất trên uid khi finished còn trống ngăn hai bài đang thi. Chỉ mục (uid,id) hỗ trợ lịch sử. Giao dịch BEGIN IMMEDIATE bảo vệ tạo lượt, lưu và nộp đồng thời. Bản đề giữ nguyên nội dung từng câu kể cả khi bị xóa mềm. Mỗi câu có skill, difficulty, topic, prompt, choices, answer là chỉ số 0–3, explanation và source chứa đoạn đọc hoặc lời phát âm. TTS chạy ở trình duyệt nên dữ liệu lời đọc có trong lưu lượng mạng. Trang thi không hiển thị lời đọc. Kỳ thi có giám sát nên chuyển sang âm thanh dựng ở máy chủ.

Hai kho không có giao dịch chung. Kết quả ghi trước, tác vụ đồng bộ MySQL có thể chạy lại nếu synced = 0. Trạng thái claimed giúp tránh gọi AI trùng, được phép thử lại sau 5 phút khi tiến trình gián đoạn. Khi triển khai nhiều máy, nên chuyển bank và attempts sang MySQL bằng migration có quyền DDL, khóa dòng theo sinh viên, dùng hàng đợi nền và thêm khóa ngoại. Với phiên bản đồ án nên chạy một máy chủ có ổ đĩa bền vững.

## API

Tất cả đường dẫn bên dưới bắt đầu bằng /api/placement và dùng Bearer token. Máy chủ lấy ID từ phiên xác thực. Swagger cục bộ ở /docs khi bật trong cấu hình FastAPI.

| Phương thức và đường dẫn | Dữ liệu và tác dụng |
| --- | --- |
| GET /api/placement | Lượt đang thi, lịch sử, kết quả gần nhất, thời điểm thi lại |
| POST /start | goal, minutes. Trả đề đã đảo phương án, không trả đáp án và giải thích |
| POST /attempts/{id} | answers ánh xạ ID câu sang chỉ số 0–3. submit=true để nộp. Gửi lại bài đã nộp chỉ nhận kết quả đã lưu |
| GET /results/{id} | Chỉ chủ bài được xem sau khi nộp. Giao diện tải lại khi chờ AI |
| GET /bank | Giảng viên hoặc quản trị xem danh sách. Tìm kiếm và lọc tại trình duyệt |
| POST /bank | Tạo hoặc sửa theo id, state. Xóa mềm với deleted. Không cho giảm số câu đã duyệt xuống dưới định mức |
| POST /generate | skill, topic, difficulty. Trả bản nháp AI để giảng viên chỉnh sửa rồi duyệt |

## AI và kiểm soát chất lượng

Dùng model_manager và cấu hình LLM_PROVIDER, LLM_API_KEY của backend. Không đặt khóa ở frontend. Sau khi chấm, gửi điểm, bốn điểm phần, trình độ, mục tiêu, số phút học, từng câu với ID, lựa chọn, đáp án, đúng/sai, chủ đề và độ khó, cùng danh mục bài đã xuất bản. Không gửi tên, email, mật khẩu hoặc JWT. Khi triển khai thật cần thông báo về xử lý dữ liệu học tập và cấu hình nhà cung cấp phù hợp.

Backend chỉ nhận nhận xét, thứ tự bốn kỹ năng và danh sách ID bài. Máy chủ tra lại tiêu đề và khóa học từ danh mục cho phép, loại ID sai và trùng lặp. Các gợi ý dẫn tới đề cương và không tự cấp quyền học khóa trả phí. Nếu AI lỗi hoặc sai định dạng, giao diện ghi rõ đang dùng gợi ý theo quy tắc. Việc sinh câu AI luôn tạo bản nháp, giảng viên kiểm tra tính chính xác, độ khó, ngữ liệu và tính duy nhất của đáp án trước khi duyệt.

40 câu mẫu đủ cho một đề. Đảo phương án và thứ tự câu không thay thế mở rộng ngân hàng. Nên bổ sung ít nhất hai bộ câu tương đương, hiệu chỉnh độ khó bằng dữ liệu sinh viên, theo dõi độ phân biệt của câu và cải thiện phân trang ngân hàng trước khi triển khai đông người.

## Kiểm thử

Chạy từ backend bằng lệnh .venv/Scripts/python.exe -m pytest tests/test_session_revocation.py -q. Bộ kiểm thử dùng kho tạm và mô phỏng phản hồi AI. Kiểm tra đăng ký và phân quyền, cấu trúc đề, tính điểm biên, tự lưu, chặn truy cập chéo, nộp trùng, hết hạn, lịch sử, thi lại, kiểm duyệt và loại ID bài giả. Từ frontend chạy npm run build và node --test src/utils/*.test.js.
