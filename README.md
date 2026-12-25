# StudyOnline · Hồ sơ kỹ thuật cho báo cáo tốt nghiệp

**Tên đề tài đề xuất:** Xây dựng nền tảng học tập trực tuyến hỗ trợ cá nhân hóa học tập ứng dụng AI.

**Phạm vi hồ sơ:** mã nguồn trong thư mục dự án được đối chiếu ngày 25/12/2026. Các số liệu thực nghiệm bên dưới lấy từ biên bản có ngày và phạm vi riêng. Thông tin sinh viên, giảng viên hướng dẫn, trường, thời gian thực hiện và mẫu báo cáo cần bổ sung theo hồ sơ của trường.

## 1. Bài toán, mục tiêu và phạm vi

StudyOnline là hệ thống quản lý học tập trực tuyến (LMS). Học viên cần tìm khóa phù hợp, học qua video và PDF, tự kiểm tra và biết phần nào nên ôn tiếp. Giảng viên cần quản lý học liệu và biên soạn câu hỏi có căn cứ. Quản trị viên cần quản lý danh mục, người dùng, quyền học và giao dịch.

Đề tài kết hợp LMS với ba chức năng chính: trợ giảng hỏi đáp có nguồn bằng RAG, sinh bản nháp câu hỏi trắc nghiệm từ học liệu có giảng viên duyệt, và gợi ý học tập dựa trên kết quả từng câu. Bài kiểm tra tiếng Anh đầu vào và gợi ý khóa theo định hướng nghề nghiệp bổ sung hai điểm khởi đầu cho cá nhân hóa.

| Tác nhân | Ca sử dụng chính | Điều kiện nghiệp vụ |
|---|---|---|
| Khách | Xem trang chủ, danh mục, chi tiết khóa, tìm kiếm và tạo tài khoản | Đăng ký công khai cấp vai trò học viên |
| Học viên | Kiểm tra đầu vào, khám phá hoặc mua khóa, xem học liệu, lưu tiến độ, làm quiz, xem kết quả, hỏi AI và nhận gợi ý | Quyền truy cập phụ thuộc trạng thái công bố, bài xem thử và ghi danh hợp lệ |
| Giảng viên | Quản lý chương, bài, tài liệu, quiz và câu hỏi, nhập DOCX, sinh và duyệt đề, quản lý ngân hàng đầu vào, theo dõi lớp | Quản lý nội dung khóa được phân công; giảng viên do Admin cấp tài khoản |
| Quản trị viên | Quản lý người dùng, danh mục, khóa, phân công giảng viên, giá và trạng thái khóa, học viên đã mua, giao dịch, đối soát, hoàn tiền, báo cáo và CSV | Các nghiệp vụ quản trị yêu cầu vai trò Admin |

Yêu cầu phi chức năng thể hiện trong hiện trạng: kiểm tra quyền ở server, giữ lịch sử học và lượt kiểm tra, trình bày nguồn của câu trả lời AI, có chế độ dự phòng khi thiếu LLM, hiển thị trên desktop và mobile, và cho phép kiểm thử bằng dữ liệu tách biệt. Hiệu năng tải đồng thời và khả năng mở rộng cần phép đo riêng nếu đưa vào báo cáo.

## 2. Kiến trúc và công nghệ

```mermaid
flowchart LR
    U[Khách · Học viên · Giảng viên · Admin] --> F[React SPA]
    F -->|REST JSON · Bearer JWT| B[FastAPI]
    B -->|SQLAlchemy · PyMySQL| M[(MySQL 8.4)]
    B --> S[(SQLite · kiểm tra đầu vào)]
    B --> FS[(Tệp học liệu và media)]
    B --> E[fastembed · ONNX]
    B --> L[LLM tùy cấu hình]
    B --> P[VNPay Sandbox hoặc giả lập]
```

| Thành phần | Công nghệ và trách nhiệm | Điểm đọc mã |
|---|---|---|
| Giao diện | React 18, Vite 6, React Router 6, Axios, Tailwind CSS, Chart.js, KaTeX | [Khai báo gói](frontend/package.json) · [Điều hướng](frontend/src/routes/AppRoutes.jsx) |
| API | Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, PyMySQL, Alembic | [Điểm vào và router](backend/app/main.py) · [Phụ thuộc](backend/requirements.txt) · [Cấu hình](backend/app/core/config.py) |
| Lưu trữ | MySQL 8.4 cho LMS và RAG, SQLite cho bài đầu vào, thư mục upload cho tệp | [Schema ban đầu](database/studyonline_db.sql) · [Migration](backend/alembic/versions) · [Kho bài đầu vào](backend/app/services/placement.py) |
| AI | fastembed và NumPy cho vector, pypdf và python-docx cho tài liệu, Gemini/OpenAI tương thích REST hoặc Claude qua SDK, chế độ trích xuất dự phòng | [Bộ điều phối LLM](backend/app/ai/model_manager.py) · [Mô-đun RAG](backend/app/ai/rag) |

Tách giao diện SPA, API, lưu trữ và tích hợp ngoài để có thể trình bày rõ trách nhiệm từng thành phần. Thư mục `frontend/src/` chứa Axios, service, context, route và trang theo vai trò. `backend/app/routers/` chứa API, `services/` xử lý nghiệp vụ và `ai/` chứa truy hồi, sinh câu hỏi và gợi ý. `backend/training/` chứa bộ dữ liệu, học liệu, công cụ nạp dữ liệu và đánh giá. Swagger local tại <http://127.0.0.1:8080/docs>, kiểm tra tiến trình tại `GET /api/health`.

## 3. Thiết kế dữ liệu

| Miền | Bảng chính và quan hệ cần vẽ |
|---|---|
| Tài khoản và danh mục | `users` tham gia các vai trò; `learner_profiles` có tối đa một dòng mỗi học viên; `course_categories` 1–N `courses`; khóa phân công giảng viên |
| Nội dung | `courses` 1–N `chapters`, `chapters` 1–N `lessons`; `course_topics` quản lý chủ đề theo khóa |
| Truy cập và tiến độ | `enrollments` nối học viên với khóa, `lesson_progress` lưu tiến độ theo học viên và bài, `payments` lưu giao dịch theo học viên và khóa; bảng tác vụ hoàn tiền lưu thao tác và sự kiện |
| Kiểm tra và cá nhân hóa | `quizzes` 1–N `questions`; `quiz_attempts` lưu lượt làm, `results` lưu bài nộp và điểm, `result_answers` lưu từng câu; `learning_analytics`, `recommendations`, `study_checkpoints`, `knowledge_study_checkpoints` hỗ trợ tổng hợp, ôn tập và mốc so sánh |
| Hỏi đáp | `documents` 1–N `document_chunks` với embedding JSON và metadata nguồn; `ai_conversations` 1–N `ai_messages` để lưu lịch sử và nguồn trích |
| Đầu vào | SQLite có `bank`, `attempts`, `stage_awards`, `stage_feedback`; ID học viên liên hệ logic tới MySQL `users.id`; điểm/trình độ dùng để cập nhật hồ sơ MySQL |

Sơ đồ trên mô tả quan hệ nghiệp vụ. Khi vẽ ERD vật lý, xác minh khóa ngoại, tính tùy chọn, chỉ mục và cú pháp theo [models](backend/app/models/__init__.py), [Alembic](backend/alembic/versions) và schema của cơ sở dữ liệu demo sau migration. Mã nguồn có chuỗi Alembic từ `0001_baseline` đến `0027_course_categories`. MySQL và SQLite cần sao lưu cùng học liệu, giữ nhất quán ID và kiểm tra lại đường dẫn khi chuyển máy. [Migration tạo bảng RAG](backend/alembic/versions/0005_rag_tables.py) · [Thiết kế lưu trữ đầu vào](docs/placement-test.md).

## 4. Luồng LMS, thanh toán và phân quyền

- **Tài khoản.** `POST /api/auth/register` tạo học viên, đăng nhập trả JWT. Backend kiểm tra vai trò, chủ sở hữu và quyền học theo từng tài nguyên. Mật khẩu dùng bcrypt; `token_version` hỗ trợ thu hồi phiên khi đổi mật khẩu hoặc đăng xuất mọi thiết bị. Học viên và giảng viên liên hệ Admin để khôi phục mật khẩu, Admin có quy trình riêng trên máy chủ. [Xác thực](backend/app/routers/auth.py) · [Thu hồi phiên](docs/session-revocation.md) · [Khôi phục mật khẩu](docs/password-recovery.md).
- **Học và theo dõi.** Học viên mở đề cương, học bài đủ quyền, xem video/PDF, lưu tiến độ và làm bài luyện theo bài, ôn chương hoặc kiểm tra cuối khóa. Giảng viên quản lý học liệu theo khóa được phân công. [Bài học](backend/app/routers/lessons.py) · [Tiến độ](backend/app/routers/progress.py).
- **Kiểm tra.** Khi học viên bấm bắt đầu, server tạo lượt và áp dụng giới hạn thời gian nếu được cấu hình. Tiếp tục lượt đang mở dùng lại hạn nộp và thứ tự câu/phương án đã lưu. Luồng quiz thường hỗ trợ điểm cao nhất, đầu tiên, gần nhất hoặc trung bình tùy cấu hình. Khi nộp, server lưu điểm, chi tiết từng câu và thông tin để phân tích học tập. [Quiz API](backend/app/routers/quizzes.py) · [Màn hình làm bài](frontend/src/pages/QuizShow.jsx).
- **Thanh toán.** Tạo đơn `pending` → chuyển VNPay Sandbox → backend kiểm tra dữ liệu trả về/IPN → cập nhật trạng thái và cấp ghi danh khi thành công. Admin xem giao dịch, đối soát đơn chờ và hoàn tiền theo quy trình; thu hồi quyền học có thể giữ điểm và lịch sử tiến độ. IPN cần địa chỉ backend mà VNPay truy cập được. `PAYMENT_SIMULATOR=true` mở luồng demo thành công hoặc hủy, phù hợp minh họa khi thiếu kết nối hoặc cấu hình Sandbox. [Thanh toán API](backend/app/routers/payments.py) · [Kiểm tra nghiệp vụ](docs/admin-payments-audit.md).
- **Vận hành.** CORS mặc định giới hạn frontend local; tài khoản MySQL của ứng dụng dùng quyền theo nhu cầu runtime, tài khoản quản trị schema chạy import/migration. Cấu hình production có kiểm tra debug, CORS và tài khoản DB. [Cấu hình triển khai](docs/deployment-config.md).

## 5. Chức năng AI và cá nhân hóa

### 5.1. Trợ giảng RAG

Giảng viên nạp tài liệu theo phạm vi khóa/bài. Hệ thống trích xuất nội dung, chia đoạn, tạo embedding và lưu vector JSON cùng thông tin tài liệu/trang trong MySQL. Khi có câu hỏi, hệ thống kiểm tra quyền và ngữ cảnh, truy hồi các đoạn phù hợp bằng cosine và từ khóa, ghép ngữ cảnh, rồi gọi LLM. Điểm truy hồi kết hợp dùng `0,55 × cosine + 0,45 × điểm từ khóa` trong bộ truy hồi hiện tại. Giao diện hiển thị câu trả lời, nguồn mở được theo quyền và lịch sử hội thoại. Câu hỏi thiếu thông tin có thể được hỏi lại, câu ngoài phạm vi có thể bị từ chối. Khi LLM không khả dụng, hệ thống có chế độ trích xuất; demo offline cần sẵn model embedding và chỉ mục học liệu.

API tiêu biểu: `POST /api/ai/documents`, `POST /api/ai/chat`, `GET /api/ai/conversations`, `GET /api/ai/documents/{document_id}/source`. Khi giải thích kết quả, tách chất lượng truy hồi, độ đúng của câu trả lời và căn cứ thực sự trên trang được dẫn. [Luồng RAG](docs/rag.md) · [Bộ truy hồi](backend/app/ai/rag/retriever.py) · [API AI](backend/app/routers/ai.py).

### 5.2. Sinh quiz có giảng viên duyệt

Giảng viên chọn nguồn tài liệu và số câu theo mức độ. Pipeline sinh bản nháp có câu hỏi, phương án, đáp án, giải thích và căn cứ, kiểm tra cấu trúc, rồi bổ sung nhận xét giải lại hoặc cảnh báo khi khả dụng. Giao diện có luồng nhận bản nháp theo từng nhóm. Giảng viên rà soát, sửa và duyệt trước khi lưu cho học viên. Mức dễ/trung bình/khó là mức tư duy dự kiến. Chế độ offline tạo câu điền chỗ trống mức dễ bằng quy tắc. Luồng nhập DOCX là một cách nhập đề độc lập.

API tiêu biểu: `POST /api/ai/generate-quiz/stream` và `POST /api/ai/quiz/approve`. LoRA/QLoRA nằm trong bộ công cụ nghiên cứu và huấn luyện riêng trên Colab. Luồng gọi LLM đang dùng trong API chưa nạp adapter LoRA. [Bộ sinh quiz](backend/app/ai/quiz_generator.py) · [Đánh giá chất lượng câu hỏi](docs/quiz-ai-evaluation.md) · [Công cụ fine-tuning](backend/training/README.md).

### 5.3. Gợi ý ôn tập sau kiểm tra

Ba nguồn bằng chứng là luyện theo bài, ôn chương và kiểm tra cuối khóa. Câu trả lời được nối với chương, bài và chủ đề khi đủ dữ liệu ánh xạ. Hệ thống tổng hợp câu đúng/sai, xử lý câu trùng để hạn chế đếm lặp và dùng kết quả mới theo phạm vi đánh giá. Quy tắc hiện tại cần tối thiểu **5 câu** để kết luận, dưới **70%** thì gợi ý ôn. Có câu sai nhưng thiếu bằng chứng thì hiển thị cần kiểm tra thêm. Ví dụ 2/3 là chưa đủ căn cứ, 3/5 là nên ôn, 7/10 đạt ngưỡng. Gợi ý dẫn tới học liệu hoặc bài luyện, lưu mốc để so sánh trước/sau khi có đủ bằng chứng bổ sung. Sự thay đổi điểm theo mốc là kết quả quan sát trên các lượt làm.

API tiêu biểu: `GET /api/analytics/topics`, `GET /api/recommendations`, `POST /api/recommendations/study`, `GET /api/recommendations/progress`. [Quy tắc và ví dụ](docs/recommendation.md) · [Tổng hợp bằng chứng](backend/app/services/knowledge.py) · [Mốc tiến độ](backend/app/services/study_progress.py).

### 5.4. Đánh giá tiếng Anh đầu vào và xếp hạng khóa học

- **Đầu vào tiếng Anh.** Học viên chọn mục tiêu và thời lượng học, kiểm tra âm thanh, rồi bắt đầu bài 40 phút. Đề có 40 câu thuộc từ vựng, ngữ pháp, đọc và nghe, mỗi phần 10 câu. Đúng được 2,5 điểm, tổng 100. Dưới 40 là Beginner, từ 40 đến dưới 70 là Intermediate, từ 70 là Advanced. Đây là phân loại nội bộ. Server giữ lượt và hạn, chấm phần đã lưu trước hạn và lưu lịch sử. Học viên có thể thi lại sau 30 ngày. Lộ trình dùng kết quả và mục tiêu, có nhận xét từ LLM khi cấu hình cho phép hoặc dùng quy tắc dự phòng. Giảng viên duyệt câu hỏi ngân hàng trước khi dùng. [Thiết kế và API đầu vào](docs/placement-test.md) · [Router](backend/app/routers/placement.py).
- **Gợi ý khóa theo nghề.** Hệ thống xếp hạng khóa đã công bố theo độ tương đồng giữa mô tả mục tiêu nghề với khóa và bài học, điều chỉnh theo trình độ và loại khóa đã ghi danh hợp lệ. Có chế độ so từ khóa dự phòng khi embedding không khả dụng. Gợi ý dẫn đến danh mục và tuân theo quyền học. [Thuật toán xếp hạng](backend/app/ai/course_recommender.py) · [API gợi ý khóa](backend/app/routers/recommendations.py).

## 6. Học liệu, dữ liệu và bằng chứng gốc

- SQL ban đầu và [dữ liệu mẫu](database/sample_data.sql) phục vụ dựng demo. Danh mục, học liệu, lịch sử và tài khoản ở một máy đã cập nhật có thể khác bản seed. Trong báo cáo, ghi rõ snapshot, số đối tượng, ngày lấy và cách lọc khóa xuất bản.
- Đợt cập nhật học liệu ngày 21/12/2026 ghi nhận **23 khóa đã xuất bản, 123 chương, 254 bài**, 276 câu hỏi mới và đối chiếu chỉ mục 304 tài liệu. Đây là thống kê của đợt cập nhật cục bộ. [Báo cáo học liệu 21/12](docs/hoc-lieu-2026-12-21.md).
- Danh mục sản xuất bài giảng gốc có kịch bản Việt–Anh và slide cho 254 bài. Video giảng viên hoàn chỉnh cần các cảnh ghi hình đã duyệt. Các báo cáo video trình chiếu và danh mục video nguồn lịch sử mô tả các đợt khác nhau. [Bộ quay và quy trình xuất bản](docs/bai-giang-goc/README.md) · [Danh mục video nguồn lịch sử](docs/video-giang-vien-2026-12-22.md).
- Tệp PDF có thể được dựng lại từ nguồn Markdown. Các lần bổ sung ngày 29/10 và 31/10 có danh mục, cách nạp và kiểm chứng riêng. [Học liệu và phụ lục 29/10](docs/hoan-thien-tai-lieu-2026-10-29.md) · [Bộ khóa bổ sung 31/10](docs/course-release-20261031.md).

## 7. Kiểm thử và cách trích số liệu

| Ngày và phạm vi | Kết quả có bằng chứng | Giới hạn cần nêu |
|---|---|---|
| 30/10/2026 · AI Tutor | 45/50 câu kiến thức đúng và đủ (90%); 44/50 (88%) nếu đồng thời yêu cầu trang nguồn hỗ trợ ý chính; 10/10 câu ngoài phạm vi được từ chối phù hợp; 8/8 câu thiếu thông tin được hỏi lại | Bộ 50 câu thuộc 10 khóa, chấm theo rubric, chưa có giảng viên kiểm định độc lập. Các ca hỏi lại và ngoài phạm vi có mẫu riêng. [Báo cáo phép đo](docs/ai-accuracy-current-2026-10-30.md) |
| 12/10/2026 · Sinh quiz | Một lần sinh 6/6 bản nháp đúng cấu trúc; 2/6 được AI giải lại xác nhận trong lượt đo. Rà soát thấy một câu cần sửa giải thích và một câu cần viết lại | Một bài học và một lượt sinh. Tài liệu có đợt đánh giá lại ngày 13/10. [Báo cáo đánh giá quiz](docs/quiz-ai-evaluation.md) |
| 18/12/2026 · Kiểm thử hệ thống | Pytest nguyên bản 328/362 đạt. Hai nhóm trên fixture SQLite được bổ sung đạt 53/53. Frontend 30/30, Vite build thành công. Bộ thanh toán admin và giả lập 34/34 | Báo cáo ghi lỗi xuất bản bài mới và thiếu nút nộp quiz ở chiều rộng 390 px tại thời điểm đo. Điểm kiểm tra lại dùng fixture khác và cần báo riêng. Nghiệp vụ thanh toán dùng phản hồi mô phỏng. [Báo cáo toàn hệ thống](docs/kiem-thu-toan-he-thong-2026-12-18.md) |
| 21/12/2026 · Học liệu | 254 video được kiểm tra, 254 PDF trả đầu tệp hợp lệ qua HTTP 206, 304 tài liệu đối chiếu trạng thái/số đoạn chỉ mục. 35 ca backend và 5 ca frontend liên quan đạt | Phạm vi học liệu cập nhật, thử giao diện theo độ rộng mô phỏng. [Báo cáo học liệu](docs/hoc-lieu-2026-12-21.md) |

Ảnh minh chứng và ca kiểm thử khi hoàn thiện báo cáo nên đi từ điều kiện đầu vào tới kết quả quan sát: vai trò, khóa và trạng thái, phiên bản, thao tác, kỳ vọng, thực tế, ngày đo, ảnh/log. Với hai lỗi ghi nhận ngày 18/12, chạy lại hai ca trên bản demo trước khi ghi trạng thái hiện hành. Lưu riêng kết quả học liệu, kiểm thử API, UI, AI Tutor, sinh quiz, thanh toán giả lập và Sandbox.

## 8. Chạy và kiểm thử demo trên Windows

Đợt kiểm thử 18/12 dùng MySQL 8.4.8, Python 3.12.6 và Node.js 24.22.3. Mặc định frontend `http://localhost:5173`, backend `http://127.0.0.1:8080`, MySQL cổng `3306`. Script khởi động giả định môi trường Python `backend/.venv` và cơ sở dữ liệu đã khởi tạo.

1. **MySQL demo mới.** Bật MySQL 8.4. Từ thư mục gốc mở `mysql -u root -p`, nhập `SOURCE database/studyonline_db.sql;` rồi `SOURCE database/sample_data.sql;`. Tệp schema chứa `DROP DATABASE IF EXISTS studyonline_db`, chỉ import vào instance demo trên đó có thể khởi tạo lại database cùng tên. `0001_baseline` đánh dấu schema ban đầu, vì vậy cần schema trước `alembic upgrade head`. Với database đã có dữ liệu, dùng kết nối và migration phù hợp.
2. **Backend.** Từ `backend`, chạy `python -m venv .venv` và `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Sao chép [`.env.example`](backend/.env.example) thành `.env` khi máy chưa có cấu hình. Chạy `.\.venv\Scripts\python.exe scripts/generate_jwt_secret.py`. Thiết lập kết nối MySQL bằng tài khoản có quyền migration, chạy `.\.venv\Scripts\python.exe -m alembic upgrade head`, rồi chuyển sang quyền runtime theo [hướng dẫn triển khai](docs/deployment-config.md).
3. **Frontend.** Từ `frontend`, chạy `npm ci` và đặt `VITE_API_BASE_URL=http://127.0.0.1:8080` trong cấu hình frontend local. Giữ `FRONTEND_URL` đúng origin của trình duyệt để quay lại từ thanh toán.
4. **Khởi động.** Từ thư mục gốc chạy `powershell -ExecutionPolicy Bypass -File .\start-dev.ps1`. Có thể chạy riêng `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --reload` trong `backend` và `npm run dev` trong `frontend`. Dừng tiến trình ở cửa sổ đang chạy bằng `Ctrl+C`.
5. **Tùy chọn demo.** Thiết lập `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY` và `LLM_BASE_URL` khi nhà cung cấp yêu cầu. Với RAG cần nạp tài liệu và chuẩn bị embedding, xem [cách nạp](docs/rag.md). Dùng `VNPAY_TMN_CODE` và `VNPAY_HASH_SECRET` cho Sandbox hoặc `PAYMENT_SIMULATOR=true` để minh họa. Khởi động lại backend sau khi đổi cấu hình. Mẫu production ở [backend/.env.production.example](backend/.env.production.example).

Tài khoản mẫu sau khi import SQL dùng mật khẩu demo `123456`. Admin `admin@gmail.com`, giảng viên `an.nguyen@studyonline.vn`, học viên `phuong.vu@gmail.com`. Dùng dữ liệu mẫu để quay demo và che thông tin truy cập trong ảnh nộp báo cáo.

```powershell
# Trong backend, trỏ tới MySQL demo riêng vì một số test ghi dữ liệu.
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe tests/smoke_writes.py
.\.venv\Scripts\python.exe training/rag_eval/evaluate_rag.py

# Trong frontend.
node --test src/utils/*.test.js tests/*.test.mjs
npm run build
```

Nếu dựng danh mục mở rộng, dùng bản sao MySQL và học liệu tương ứng hoặc nạp lại theo từng hướng dẫn trong mục 6. Bản ghi tài liệu có thể chứa đường dẫn tuyệt đối. Chỉ chạy script seed, điều chỉnh dữ liệu báo cáo hoặc import trên cơ sở dữ liệu demo. [Backend README](backend/README.md) · [Bộ ca backend](backend/tests) · [Postman collection](StudyOnline.postman_collection.json).

## 9. Khung viết báo cáo và minh chứng cần chuẩn bị

| Phần đề xuất | Nội dung và hiện vật |
|---|---|
| Mở đầu và cơ sở lý thuyết | Lý do chọn đề tài, mục tiêu và phạm vi; LMS, SPA/REST, JWT, embedding, cosine, RAG, sinh trắc nghiệm có kiểm duyệt và Learning Analytics. Bổ sung tài liệu tham khảo có thật theo mẫu trường |
| Phân tích yêu cầu | Tác nhân, chức năng, phân quyền và yêu cầu phi chức năng. Vẽ use case tổng thể và mô tả luồng học, tác giả đề, quản trị giao dịch |
| Thiết kế | Sơ đồ kiến trúc, ERD MySQL và quan hệ logic với SQLite. Vẽ sequence cho mua khóa và cấp ghi danh, nộp quiz và gợi ý, RAG hỏi đáp, sinh đề và duyệt, kiểm tra đầu vào |
| Hiện thực | Chụp màn hình danh mục, đề cương, bài học, kết quả có gợi ý trước/sau, AI Tutor có nguồn, giảng viên duyệt quiz, ngân hàng đầu vào, Admin giao dịch và báo cáo. Ghi đường dẫn API hoặc file tương ứng |
| Kiểm thử và đánh giá | Bảng ca kiểm thử theo vai trò, cả luồng thành công, hủy và thiếu quyền. Tách chất lượng AI, độ đúng nguồn, chất lượng câu hỏi, xử lý thời hạn và hành vi gợi ý. Dẫn ngày, cỡ mẫu và giới hạn theo mục 7 |
| Kết luận và hướng phát triển | Tổng kết chức năng đã triển khai và giới hạn phép đo. Hướng mở rộng có thể trình bày: thẩm định học liệu và đề bởi giảng viên, đo hiệu quả học trên người dùng thật, mở rộng ngân hàng đề và đánh giá tải |
| Phụ lục | Hướng dẫn cài, danh mục API, ERD, mẫu đề, prompt/rubric dùng trong phép thử, log và ảnh kiểm thử đã bỏ định danh |

Phần người viết cần điền: họ tên/MSSV, trường/khoa/ngành, GVHD, tên đề tài đã duyệt, thời gian và phân công, phạm vi triển khai thực tế, ảnh mới chụp, ngày chốt thống kê và tài liệu tham khảo. Chỉ đưa vào phụ lục các mẫu cấu hình đã bỏ giá trị bí mật và dữ liệu demo đã được phép chia sẻ.

## 10. Prompt có thể gửi cho AI viết báo cáo

> Dựa trên README StudyOnline này và các tệp liên kết được cung cấp, soạn báo cáo tốt nghiệp bằng tiếng Việt theo mẫu của trường. Giữ ba trọng tâm là trợ giảng RAG có nguồn, sinh quiz có giảng viên duyệt và gợi ý ôn theo kết quả. Trình bày Placement Test tiếng Anh và gợi ý khóa theo nghề như chức năng bổ sung. Viết rõ tác nhân, luồng nghiệp vụ, kiến trúc, quan hệ dữ liệu, API tiêu biểu, thuật toán, kiểm thử, hạn chế và hướng phát triển. Đề xuất sơ đồ và vị trí chèn ảnh có chú thích. Ưu tiên mã nguồn và migration cho mô tả triển khai, biên bản có ngày cho kết quả kiểm thử. Ghi ngay ngày, mẫu số và phạm vi khi trích số liệu. Với thông tin, hình ảnh hoặc nguồn trích dẫn chưa được cung cấp, để `[CẦN BỔ SUNG]`. Giữ LoRA/QLoRA ở phần công cụ nghiên cứu, gọi rõ VNPay Sandbox và thanh toán giả lập, và mô tả 90% là kết quả trên tập 50 câu của ngày 30/10/2026.

`docs/architecture.md` và `docs/api.md` là tài liệu tham khảo cho các giai đoạn trước. Khi có khác biệt về vai trò, Alembic, endpoint, thanh toán hoặc AI, dùng mã nguồn hiện tại và Swagger local để đối chiếu. [Tài liệu kiến trúc](docs/architecture.md) · [Tài liệu API](docs/api.md) · [Danh mục tài liệu dự án](docs).
