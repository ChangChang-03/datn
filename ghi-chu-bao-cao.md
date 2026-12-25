# Ghi chú báo cáo StudyOnline

## 1. Cơ sở dữ liệu

### MySQL

Schema dưới đây được dựng từ [database/studyonline_db.sql](database/studyonline_db.sql) và các hàm upgrade đến revision 0027 trong [backend/alembic/versions](backend/alembic/versions). Mốc [backend/alembic/versions/0001_baseline.py](backend/alembic/versions/0001_baseline.py) không tạo thêm bảng. Đối chiếu các bảng và mặc định phía ứng dụng với [backend/app/models/__init__.py](backend/app/models/__init__.py). Các mặc định trong bảng mô tả DDL; cột “Có” ở mục NULL cho phép giá trị NULL ngay cả khi DDL không ghi tường minh DEFAULT NULL. Đây là schema theo mã nguồn, không phải kết quả truy vấn một MySQL đang chạy.

Có 27 bảng ứng dụng theo SQL và migration. Bảng theo dõi revision của Alembic là `alembic_version`, gồm `version_num VARCHAR(32) NOT NULL PRIMARY KEY`, mặc định, FK và UNIQUE riêng: không có. Nguồn cấu hình migration: [backend/alembic/env.py](backend/alembic/env.py).

### `users`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql), [backend/alembic/versions/0022_password_recovery.py](backend/alembic/versions/0022_password_recovery.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `fullname` | `VARCHAR(100)` | Không | không có | không có | không có | không có |
| `email` | `VARCHAR(100)` | Không | không có | không có | không có | `UNIQUE (email)` |
| `password` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `role` | `ENUM('student','teacher','admin')` | Có | `'student'` | không có | không có | không có |
| `avatar` | `VARCHAR(255)` | Có | `NULL` | không có | không có | không có |
| `bio` | `TEXT` | Có | `NULL` | không có | không có | không có |
| `is_active` | `TINYINT(1)` | Không | `1` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |
| `token_version` | `INTEGER` | Không | `'0'` | không có | không có | không có |

Giá trị mặc định phía ORM: `role` = `student`, `is_active` = `1`.


### `courses`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql), [backend/alembic/versions/0027_course_categories.py](backend/alembic/versions/0027_course_categories.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `teacher_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `title` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `slug` | `VARCHAR(255)` | Có | không có | không có | không có | `UNIQUE (slug)` |
| `description` | `TEXT` | Có | không có | không có | không có | không có |
| `thumbnail` | `VARCHAR(255)` | Có | không có | không có | không có | không có |
| `price` | `DECIMAL(10,2)` | Không | `0.00` | không có | không có | không có |
| `level` | `ENUM('beginner','intermediate','advanced')` | Có | `'beginner'` | không có | không có | không có |
| `status` | `ENUM('draft','published','archived')` | Có | `'draft'` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |
| `category_id` | `INTEGER` | Có | không có | không có | `course_categories.id ON DELETE RESTRICT` | không có |
| `audience` | `VARCHAR(200)` | Có | không có | không có | không có | không có |

Giá trị mặc định phía ORM: `price` = `0`, `level` = `beginner`, `status` = `draft`.


### `chapters`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `chapter_name` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `order_index` | `INT` | Không | `0` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |

Giá trị mặc định phía ORM: `order_index` = `0`.


### `lessons`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `chapter_id` | `INT` | Không | không có | không có | `chapters.id ON DELETE CASCADE` | không có |
| `title` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `description` | `TEXT` | Có | không có | không có | không có | không có |
| `video_url` | `VARCHAR(500)` | Có | không có | không có | không có | không có |
| `document_url` | `VARCHAR(500)` | Có | không có | không có | không có | không có |
| `duration` | `INT` | Không | `0` | không có | không có | không có |
| `order_index` | `INT` | Không | `0` | không có | không có | không có |
| `is_free` | `TINYINT(1)` | Không | `0` | không có | không có | không có |
| `status` | `ENUM('draft','published')` | Có | `'draft'` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |

Giá trị mặc định phía ORM: `duration` = `0`, `order_index` = `0`, `is_free` = `0`, `status` = `draft`.


### `enrollments`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | `UNIQUE KEY uq_enrollment (user_id, course_id)` |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | `UNIQUE KEY uq_enrollment (user_id, course_id)` |
| `enroll_date` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |


### `lesson_progress`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | `UNIQUE KEY uq_progress (user_id, lesson_id)` |
| `lesson_id` | `INT` | Không | không có | không có | `lessons.id ON DELETE CASCADE` | `UNIQUE KEY uq_progress (user_id, lesson_id)` |
| `is_completed` | `TINYINT(1)` | Không | `0` | không có | không có | không có |
| `watched_sec` | `INT` | Không | `0` | không có | không có | không có |
| `completed_at` | `TIMESTAMP` | Có | `NULL` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |

Giá trị mặc định phía ORM: `is_completed` = `0`, `watched_sec` = `0`.


### `quizzes`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql), [backend/alembic/versions/0006_quiz_source_lesson.py](backend/alembic/versions/0006_quiz_source_lesson.py), [backend/alembic/versions/0010_chapter_review.py](backend/alembic/versions/0010_chapter_review.py), [backend/alembic/versions/0011_quiz_settings.py](backend/alembic/versions/0011_quiz_settings.py), [backend/alembic/versions/0012_lesson_review.py](backend/alembic/versions/0012_lesson_review.py), [backend/alembic/versions/0015_quiz_grading_method.py](backend/alembic/versions/0015_quiz_grading_method.py), [backend/alembic/versions/0016_quiz_source_word.py](backend/alembic/versions/0016_quiz_source_word.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `title` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `description` | `TEXT` | Có | không có | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `lesson_id` | `INT` | Có | không có | không có | `lessons.id ON DELETE SET NULL` | không có |
| `source` | `ENUM('manual','ai','word')` | Không | `'manual'` | không có | không có | không có |
| `chapter_id` | `INT` | Có | không có | không có | `chapters.id ON DELETE SET NULL` | `CONSTRAINT uq_quiz_chapter UNIQUE (chapter_id)` |
| `duration` | `INT` | Có | không có | không có | không có | không có |
| `passing_score` | `INT` | Có | không có | không có | không có | không có |
| `max_attempts` | `INT` | Có | không có | không có | không có | không có |
| `review_lesson_id` | `INT` | Có | không có | không có | `lessons.id ON DELETE SET NULL` | `CONSTRAINT uq_quiz_review_lesson UNIQUE (review_lesson_id)` |
| `grading_method` | `VARCHAR(10)` | Không | `'highest'` | không có | không có | không có |

Cột có trong DDL nhưng chưa khai báo trong ORM: `grading_method`.

Giá trị mặc định phía ORM: `source` = `manual`.


### `questions`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql), [backend/alembic/versions/0002_analytics.py](backend/alembic/versions/0002_analytics.py), [backend/alembic/versions/0017_question_options_text.py](backend/alembic/versions/0017_question_options_text.py), [backend/alembic/versions/0020_topic_catalog.py](backend/alembic/versions/0020_topic_catalog.py), [backend/alembic/versions/0021_knowledge_scope.py](backend/alembic/versions/0021_knowledge_scope.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `quiz_id` | `INT` | Không | không có | không có | `quizzes.id ON DELETE CASCADE` | không có |
| `content` | `TEXT` | Không | không có | không có | không có | không có |
| `option_a` | `TEXT` | Không | không có | không có | không có | không có |
| `option_b` | `TEXT` | Không | không có | không có | không có | không có |
| `option_c` | `TEXT` | Không | không có | không có | không có | không có |
| `option_d` | `TEXT` | Không | không có | không có | không có | không có |
| `correct_answer` | `ENUM('A','B','C','D')` | Không | không có | không có | không có | không có |
| `order_index` | `INT` | Không | `0` | không có | không có | không có |
| `topic` | `VARCHAR(100)` | Có | không có | không có | không có | không có |
| `difficulty` | `ENUM('easy','medium','hard')` | Có | không có | không có | không có | không có |
| `explanation` | `TEXT` | Có | không có | không có | không có | không có |
| `topic_id` | `INTEGER` | Có | không có | không có | `course_topics.id ON DELETE SET NULL` | không có |
| `knowledge_chapter_id` | `INTEGER` | Có | không có | không có | `chapters.id ON DELETE SET NULL` | không có |
| `knowledge_lesson_id` | `INTEGER` | Có | không có | không có | `lessons.id ON DELETE SET NULL` | không có |

Giá trị mặc định phía ORM: `order_index` = `0`.


### `results`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql), [backend/alembic/versions/0013_result_passing_score.py](backend/alembic/versions/0013_result_passing_score.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `quiz_id` | `INT` | Không | không có | không có | `quizzes.id ON DELETE CASCADE` | không có |
| `score` | `INT` | Không | `0` | không có | không có | không có |
| `total` | `INT` | Không | `0` | không có | không có | không có |
| `submit_time` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `passing_score` | `INT` | Có | không có | không có | không có | không có |

Giá trị mặc định phía ORM: `score` = `0`, `total` = `0`.


### `payments`
Nguồn: [database/studyonline_db.sql](database/studyonline_db.sql), [backend/alembic/versions/0007_vnpay_payments.py](backend/alembic/versions/0007_vnpay_payments.py), [backend/alembic/versions/0008_vnpay_create_date.py](backend/alembic/versions/0008_vnpay_create_date.py), [backend/alembic/versions/0009_payment_refund.py](backend/alembic/versions/0009_payment_refund.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `amount` | `DECIMAL(10,2)` | Không | `0.00` | không có | không có | không có |
| `method` | `ENUM('card','bank_transfer','momo','zalopay','vnpay')` | Có | `'card'` | không có | không có | không có |
| `status` | `ENUM('pending','completed','failed','refunded')` | Có | `'pending'` | không có | không có | không có |
| `transaction_ref` | `VARCHAR(100)` | Có | `NULL` | không có | không có | `UNIQUE KEY uq_payment_ref (transaction_ref)` |
| `note` | `TEXT` | Có | `NULL` | không có | không có | không có |
| `paid_at` | `TIMESTAMP` | Có | `NULL` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |
| `gateway_txn_no` | `VARCHAR(50)` | Có | không có | không có | không có | không có |
| `bank_code` | `VARCHAR(20)` | Có | không có | không có | không có | không có |
| `response_code` | `VARCHAR(10)` | Có | không có | không có | không có | không có |
| `vnp_create_date` | `CHAR(14)` | Có | không có | không có | không có | không có |
| `refunded_at` | `TIMESTAMP` | Có | không có | không có | không có | không có |
| `refunded_by` | `INT` | Có | không có | không có | `users.id ON DELETE SET NULL` | không có |
| `refund_reason` | `VARCHAR(255)` | Có | không có | không có | không có | không có |
| `refund_txn_no` | `VARCHAR(50)` | Có | không có | không có | không có | không có |

Cột có trong DDL nhưng chưa khai báo trong ORM: `vnp_create_date`.

Giá trị mặc định phía ORM: `amount` = `0`, `method` = `card`, `status` = `pending`.


### `learning_analytics`
Nguồn: [backend/alembic/versions/0002_analytics.py](backend/alembic/versions/0002_analytics.py), [backend/alembic/versions/0019_content_recommendations.py](backend/alembic/versions/0019_content_recommendations.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | `UNIQUE KEY uq_la (user_id, course_id)` |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | `UNIQUE KEY uq_la (user_id, course_id)` |
| `avg_quiz_score` | `DECIMAL(5,2)` | Có | không có | không có | không có | không có |
| `completion_pct` | `DECIMAL(5,2)` | Không | `0` | không có | không có | không có |
| `completed_lessons` | `INT` | Không | `0` | không có | không có | không có |
| `total_lessons` | `INT` | Không | `0` | không có | không có | không có |
| `total_time_sec` | `INT` | Không | `0` | không có | không có | không có |
| `quiz_attempts` | `INT` | Không | `0` | không có | không có | không có |
| `weak_topics` | `JSON` | Có | không có | không có | không có | không có |
| `strong_topics` | `JSON` | Có | không có | không có | không có | không có |
| `computed_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |

Giá trị mặc định phía ORM: `completion_pct` = `0`, `completed_lessons` = `0`, `total_lessons` = `0`, `total_time_sec` = `0`, `quiz_attempts` = `0`.


### `result_answers`
Nguồn: [backend/alembic/versions/0003_result_answers.py](backend/alembic/versions/0003_result_answers.py), [backend/alembic/versions/0020_topic_catalog.py](backend/alembic/versions/0020_topic_catalog.py), [backend/alembic/versions/0021_knowledge_scope.py](backend/alembic/versions/0021_knowledge_scope.py), [backend/alembic/versions/0024_question_evidence.py](backend/alembic/versions/0024_question_evidence.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `result_id` | `INT` | Không | không có | không có | `results.id ON DELETE CASCADE` | không có |
| `question_id` | `INT` | Không | không có | không có | `questions.id ON DELETE CASCADE` | không có |
| `chosen` | `VARCHAR(1)` | Có | không có | không có | không có | không có |
| `is_correct` | `TINYINT(1)` | Không | `0` | không có | không có | không có |
| `topic_id` | `INTEGER` | Có | không có | không có | không có | không có |
| `topic_name` | `VARCHAR(100)` | Có | không có | không có | không có | không có |
| `classification_version` | `INTEGER` | Không | `'0'` | không có | không có | không có |
| `knowledge_chapter_id` | `INTEGER` | Có | không có | không có | không có | không có |
| `knowledge_lesson_id` | `INTEGER` | Có | không có | không có | không có | không có |
| `knowledge_chapter_name` | `VARCHAR(255)` | Có | không có | không có | không có | không có |
| `knowledge_lesson_name` | `VARCHAR(255)` | Có | không có | không có | không có | không có |
| `knowledge_version` | `INTEGER` | Không | `'0'` | không có | không có | không có |
| `question_fingerprint` | `VARCHAR(64)` | Có | không có | không có | không có | không có |

Giá trị mặc định phía ORM: `is_correct` = `0`.


### `recommendations`
Nguồn: [backend/alembic/versions/0004_recommendations.py](backend/alembic/versions/0004_recommendations.py), [backend/alembic/versions/0019_content_recommendations.py](backend/alembic/versions/0019_content_recommendations.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `course_id` | `INT` | Có | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `level` | `ENUM('Weak','Average','Good','Excellent','Insufficient','ContentBased')` | Không | không có | không có | không có | không có |
| `summary` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `items` | `JSON` | Không | không có | không có | không có | không có |
| `based_on` | `JSON` | Có | không có | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |


### `documents`
Nguồn: [backend/alembic/versions/0005_rag_tables.py](backend/alembic/versions/0005_rag_tables.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `lesson_id` | `INT` | Có | không có | không có | `lessons.id ON DELETE SET NULL` | không có |
| `uploaded_by` | `INT` | Có | không có | không có | `users.id ON DELETE SET NULL` | không có |
| `title` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `filename` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `file_path` | `VARCHAR(500)` | Không | không có | không có | không có | không có |
| `file_type` | `ENUM('pdf','docx','txt')` | Không | không có | không có | không có | không có |
| `status` | `ENUM('pending','indexed','failed')` | Không | `'pending'` | không có | không có | không có |
| `pages` | `INT` | Có | không có | không có | không có | không có |
| `chunk_count` | `INT` | Không | `0` | không có | không có | không có |
| `error` | `VARCHAR(500)` | Có | không có | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |

Khai báo ORM: không có.


### `document_chunks`
Nguồn: [backend/alembic/versions/0005_rag_tables.py](backend/alembic/versions/0005_rag_tables.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `document_id` | `INT` | Không | không có | không có | `documents.id ON DELETE CASCADE` | không có |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `lesson_id` | `INT` | Có | không có | không có | không có | không có |
| `chunk_index` | `INT` | Không | không có | không có | không có | không có |
| `page` | `INT` | Có | không có | không có | không có | không có |
| `content` | `TEXT` | Không | không có | không có | không có | không có |
| `embedding` | `JSON` | Không | không có | không có | không có | không có |
| `token_count` | `INT` | Không | `0` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |

Khai báo ORM: không có.


### `ai_conversations`
Nguồn: [backend/alembic/versions/0005_rag_tables.py](backend/alembic/versions/0005_rag_tables.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `course_id` | `INT` | Có | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `lesson_id` | `INT` | Có | không có | không có | không có | không có |
| `title` | `VARCHAR(255)` | Không | `'Cuộc trò chuyện mới'` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP` | không có | không có | không có |

Khai báo ORM: không có.


### `ai_messages`
Nguồn: [backend/alembic/versions/0005_rag_tables.py](backend/alembic/versions/0005_rag_tables.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `conversation_id` | `INT` | Không | không có | không có | `ai_conversations.id ON DELETE CASCADE` | không có |
| `role` | `ENUM('user','assistant')` | Không | không có | không có | không có | không có |
| `content` | `TEXT` | Không | không có | không có | không có | không có |
| `sources` | `JSON` | Có | không có | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `CURRENT_TIMESTAMP` | không có | không có | không có |

Khai báo ORM: không có.


### `quiz_attempts`
Nguồn: [backend/alembic/versions/0014_quiz_attempts.py](backend/alembic/versions/0014_quiz_attempts.py), [backend/alembic/versions/0018_attempt_shuffle.py](backend/alembic/versions/0018_attempt_shuffle.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `quiz_id` | `INT` | Không | không có | không có | `quizzes.id ON DELETE CASCADE` | không có |
| `started_ts` | `INT` | Không | không có | không có | không có | không có |
| `finished_ts` | `INT` | Có | không có | không có | không có | không có |
| `result_id` | `INT` | Có | không có | không có | `results.id ON DELETE SET NULL` | không có |
| `shuffle_version` | `INTEGER` | Không | `'0'` | không có | không có | không có |


### `course_topics`
Nguồn: [backend/alembic/versions/0020_topic_catalog.py](backend/alembic/versions/0020_topic_catalog.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `course_id` | `INT` | Không | không có | không có | `courses.id ON DELETE CASCADE` | `UNIQUE KEY uq_course_topic (course_id,normalized_name)` |
| `name` | `VARCHAR(100)` | Không | không có | không có | không có | không có |
| `normalized_name` | `VARCHAR(200)` | Không | không có | không có | không có | `UNIQUE KEY uq_course_topic (course_id,normalized_name)` |
| `lesson_id` | `INT` | Có | không có | không có | `lessons.id ON DELETE SET NULL` | không có |
| `practice_quiz_id` | `INT` | Có | không có | không có | `quizzes.id ON DELETE SET NULL` | không có |
| `confirmed` | `TINYINT` | Không | `0` | không có | không có | không có |


### `study_checkpoints`
Nguồn: [backend/alembic/versions/0020_topic_catalog.py](backend/alembic/versions/0020_topic_catalog.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INT` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INT` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `topic_id` | `INT` | Không | không có | không có | `course_topics.id ON DELETE CASCADE` | không có |
| `baseline` | `JSON` | Không | không có | không có | không có | không có |
| `baseline_result_id` | `INT` | Không | không có | không có | không có | không có |
| `started_at` | `TIMESTAMP` | Không | `CURRENT_TIMESTAMP` | không có | không có | không có |


### `knowledge_study_checkpoints`
Nguồn: [backend/alembic/versions/0021_knowledge_scope.py](backend/alembic/versions/0021_knowledge_scope.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `user_id` | `INTEGER` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `course_id` | `INTEGER` | Không | không có | không có | `courses.id ON DELETE CASCADE` | không có |
| `unit_kind` | `VARCHAR(10)` | Không | không có | không có | không có | không có |
| `unit_id` | `INTEGER` | Không | không có | không có | không có | không có |
| `baseline` | `JSON` | Không | không có | không có | không có | không có |
| `baseline_result_id` | `INTEGER` | Không | không có | không có | không có | không có |
| `started_at` | `TIMESTAMP` | Không | `now()` | không có | không có | không có |


### `password_reset_tokens`
Nguồn: [backend/alembic/versions/0022_password_recovery.py](backend/alembic/versions/0022_password_recovery.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `token_hash` | `VARCHAR(64)` | Không | không có | Có | không có | không có |
| `user_id` | `INTEGER` | Không | không có | không có | `users.id ON DELETE CASCADE` | không có |
| `fingerprint` | `VARCHAR(64)` | Không | không có | không có | không có | không có |
| `created_at` | `BIGINT` | Không | không có | không có | không có | không có |
| `expires_at` | `BIGINT` | Không | không có | không có | không có | không có |
| `used_at` | `BIGINT` | Có | không có | không có | không có | không có |


### `password_reset_limits`
Nguồn: [backend/alembic/versions/0022_password_recovery.py](backend/alembic/versions/0022_password_recovery.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `key_hash` | `VARCHAR(64)` | Không | không có | Có | không có | không có |
| `window_start` | `BIGINT` | Không | không có | không có | không có | không có |
| `request_count` | `INTEGER` | Không | không có | không có | không có | không có |
| `last_request` | `BIGINT` | Không | không có | không có | không có | không có |


### `payment_refund_operations`
Nguồn: [backend/alembic/versions/0023_refund_safety.py](backend/alembic/versions/0023_refund_safety.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `payment_id` | `INTEGER` | Không | không có | Có | `payments.id ON DELETE CASCADE` | không có |
| `request_id` | `VARCHAR(64)` | Không | không có | không có | không có | không có |
| `state` | `VARCHAR(30)` | Không | không có | không có | không có | không có |
| `reason` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `admin_id` | `INTEGER` | Có | không có | không có | `users.id ON DELETE SET NULL` | không có |
| `revoke_access` | `BOOL` | Không | không có | không có | không có | không có |
| `gateway_txn_no` | `VARCHAR(50)` | Có | không có | không có | không có | không có |
| `gateway_code` | `VARCHAR(10)` | Có | không có | không có | không có | không có |
| `message` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `created_at` | `DATETIME` | Không | `now()` | không có | không có | không có |
| `updated_at` | `DATETIME` | Không | `now()` | không có | không có | không có |


### `payment_refund_operation_events`
Nguồn: [backend/alembic/versions/0023_refund_safety.py](backend/alembic/versions/0023_refund_safety.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `payment_id` | `INTEGER` | Không | không có | không có | `payment_refund_operations.payment_id ON DELETE CASCADE` | không có |
| `actor_id` | `INTEGER` | Có | không có | không có | `users.id ON DELETE SET NULL` | không có |
| `state` | `VARCHAR(30)` | Không | không có | không có | không có | không có |
| `message` | `VARCHAR(255)` | Không | không có | không có | không có | không có |
| `created_at` | `DATETIME` | Không | `now()` | không có | không có | không có |


### `learner_profiles`
Nguồn: [backend/alembic/versions/0025_learner_profiles.py](backend/alembic/versions/0025_learner_profiles.py), [backend/alembic/versions/0026_learner_career_goal.py](backend/alembic/versions/0026_learner_career_goal.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `user_id` | `INTEGER` | Không | không có | Có | `users.id ON DELETE CASCADE` | không có |
| `goal` | `ENUM('foundation','exam','career')` | Có | không có | không có | không có | không có |
| `level` | `ENUM('beginner','intermediate','advanced')` | Có | không có | không có | không có | không có |
| `weekly_hours` | `ENUM('lt2','2to5','gt5')` | Có | không có | không có | không có | không có |
| `skipped` | `INTEGER` | Không | `'0'` | không có | không có | không có |
| `created_at` | `TIMESTAMP` | Có | `now()` | không có | không có | không có |
| `updated_at` | `TIMESTAMP` | Có | `now()` | không có | không có | không có |
| `career_goal` | `VARCHAR(160)` | Có | không có | không có | không có | không có |

Khai báo ORM: không có.


### `course_categories`
Nguồn: [backend/alembic/versions/0027_course_categories.py](backend/alembic/versions/0027_course_categories.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | Không | `AUTO_INCREMENT` | Có | không có | không có |
| `name` | `VARCHAR(120)` | Không | không có | không có | không có | `CONSTRAINT uq_course_categories_name UNIQUE (name)` |
| `slug` | `VARCHAR(120)` | Không | không có | không có | không có | `CONSTRAINT uq_course_categories_slug UNIQUE (slug)` |
| `description` | `TEXT` | Không | không có | không có | không có | không có |


### SQLite của bài kiểm tra đầu vào

Tệp do mã tạo là `backend/data/placement.sqlite3`. DDL SQLite được đọc từ mã, không đọc dữ liệu trong tệp. SQLite cho phép NULL với khóa chính TEXT thông thường nếu không khai báo NOT NULL; ID INTEGER PRIMARY KEY tự cấp giá trị.

### `bank`
Nguồn: [backend/app/services/placement.py](backend/app/services/placement.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | Không | `AUTOINCREMENT` | Có | không có | không có |
| `content` | `TEXT` | Không | không có | không có | không có | không có |
| `origin` | `TEXT` | Không | không có | không có | không có | không có |
| `state` | `TEXT` | Không | không có | không có | không có | không có |
| `editor` | `INTEGER` | Có | không có | không có | không có | không có |


### `attempts`
Nguồn: [backend/app/services/placement.py](backend/app/services/placement.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | Không | `AUTOINCREMENT` | Có | không có | không có |
| `uid` | `INTEGER` | Không | không có | không có | không có | không có |
| `goal` | `TEXT` | Không | không có | không có | không có | không có |
| `minutes` | `INTEGER` | Không | không có | không có | không có | không có |
| `started` | `INTEGER` | Không | không có | không có | không có | không có |
| `deadline` | `INTEGER` | Không | không có | không có | không có | không có |
| `paper` | `TEXT` | Không | không có | không có | không có | không có |
| `answers` | `TEXT` | Có | `'{}'` | không có | không có | không có |
| `finished` | `INTEGER` | Có | không có | không có | không có | không có |
| `result` | `TEXT` | Có | không có | không có | không có | không có |
| `synced` | `INTEGER` | Có | `0` | không có | không có | không có |
| `analysis` | `TEXT` | Có | không có | không có | không có | không có |
| `claimed` | `INTEGER` | Có | `0` | không có | không có | không có |


### `stage_awards`
Nguồn: [backend/app/services/placement.py](backend/app/services/placement.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `attempt_id` | `INTEGER` | Không | không có | Có | không có | không có |
| `stage` | `TEXT` | Không | không có | Có | không có | không có |
| `assessment` | `TEXT` | Không | không có | không có | không có | không có |


### `stage_feedback`
Nguồn: [backend/app/services/placement.py](backend/app/services/placement.py).

| Cột | Kiểu | Cho phép NULL | Mặc định / tự sinh | PK | FK | Duy nhất |
| --- | --- | --- | --- | --- | --- | --- |
| `fingerprint` | `TEXT` | Có | không có | Có | không có | không có |
| `summary` | `TEXT` | Có | không có | không có | không có | không có |
| `claimed` | `INTEGER` | Có | không có | không có | không có | không có |


Bảng `attempts` có chỉ mục duy nhất có điều kiện `one_active(uid) WHERE finished IS NULL`, nên mỗi người chỉ có một lượt chưa hoàn thành. `stage_awards` dùng khóa chính ghép `(attempt_id, stage)`. FK khai báo ở cả bốn bảng: không có. SQLite còn tự quản lý `sqlite_sequence` cho AUTOINCREMENT. [backend/app/services/placement.py:27](backend/app/services/placement.py#L27)

## 2. Chức năng và API theo vai trò

Khách xem danh mục và nội dung được công bố, đăng ký và đăng nhập. Học viên học, ghi danh, thanh toán, làm quiz, hỏi AI, xem tiến độ và gợi ý, làm bài đầu vào. Giảng viên quản lý khóa phụ trách, nội dung, quiz, học liệu, ngân hàng đầu vào và xem thống kê theo phạm vi. Quản trị viên quản lý toàn hệ thống, danh mục, người dùng, báo cáo và giao dịch, đồng thời sử dụng được khu vực giảng viên. Bảng dưới ghi quyền tại API; khi API dùng `get_current_user`, học viên còn chờ bài đầu vào có thể bị chặn theo dependency. Nguồn: [backend/app/core/dependencies.py](backend/app/core/dependencies.py) và [backend/app/routers/_common.py](backend/app/routers/_common.py).

### `/api/ai`

Trạng thái AI, nguồn và nội dung học liệu, quản lý tài liệu, hỏi đáp/lịch sử, sinh và duyệt quiz.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/ai/documents/{document_id}/source` | `document_source` | Đăng nhập và có quyền khóa của tài liệu | [backend/app/routers/ai.py:52](backend/app/routers/ai.py#L52) |
| GET | `/api/ai/documents/{document_id}/content` | `document_content` | Đăng nhập và có quyền khóa của tài liệu | [backend/app/routers/ai.py:62](backend/app/routers/ai.py#L62) |
| GET | `/api/ai/status` | `status` | Đăng nhập | [backend/app/routers/ai.py:76](backend/app/routers/ai.py#L76) |
| POST | `/api/ai/documents` | `upload_document` | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/ai.py:84](backend/app/routers/ai.py#L84) |
| GET | `/api/ai/documents` | `list_documents` | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/ai.py:144](backend/app/routers/ai.py#L144) |
| DELETE | `/api/ai/documents` | `delete_document` | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/ai.py:173](backend/app/routers/ai.py#L173) |
| POST | `/api/ai/chat` | Hỏi trợ giảng | Đăng nhập và có quyền khóa; bài học phải thuộc khóa | [backend/app/routers/ai.py:204](backend/app/routers/ai.py#L204) |
| GET | `/api/ai/conversations` | `conversations` | Đăng nhập | [backend/app/routers/ai.py:252](backend/app/routers/ai.py#L252) |
| GET | `/api/ai/conversations/{cid}` | `conversation_messages` | Đăng nhập | [backend/app/routers/ai.py:265](backend/app/routers/ai.py#L265) |
| DELETE | `/api/ai/conversations/{cid}` | `delete_conversation` | Đăng nhập | [backend/app/routers/ai.py:278](backend/app/routers/ai.py#L278) |
| POST | `/api/ai/generate-quiz` | Sinh đề | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/ai.py:292](backend/app/routers/ai.py#L292) |
| POST | `/api/ai/generate-quiz/stream` | Sinh đề có tiến độ | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/ai.py:337](backend/app/routers/ai.py#L337) |
| POST | `/api/ai/quiz/approve` | Duyệt và lưu quiz | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/ai.py:397](backend/app/routers/ai.py#L397) |

### `/api/analytics`

Tổng quan, thống kê theo chủ đề và tiến trình quiz.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/analytics/overview` | `overview` | Đăng nhập | [backend/app/routers/analytics.py:14](backend/app/routers/analytics.py#L14) |
| GET | `/api/analytics/topics` | `topics` | Đăng nhập | [backend/app/routers/analytics.py:24](backend/app/routers/analytics.py#L24) |
| GET | `/api/analytics/quiz-progress` | `quiz_progress` | Đăng nhập | [backend/app/routers/analytics.py:38](backend/app/routers/analytics.py#L38) |

### `/api/auth`

Đăng nhập; đăng ký; phiên hiện tại; đăng xuất; đổi mật khẩu.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| POST | `/api/auth/login` | Đăng nhập | Công khai | [backend/app/routers/auth.py:41](backend/app/routers/auth.py#L41) |
| POST | `/api/auth/register` | Đăng ký | Công khai | [backend/app/routers/auth.py:62](backend/app/routers/auth.py#L62) |
| GET | `/api/auth/me` | Xem phiên hiện tại | Đăng nhập | [backend/app/routers/auth.py:96](backend/app/routers/auth.py#L96) |
| POST | `/api/auth/logout` | Đăng xuất | Đăng nhập | [backend/app/routers/auth.py:102](backend/app/routers/auth.py#L102) |
| POST | `/api/auth/change-password` | Đổi mật khẩu | Đăng nhập | [backend/app/routers/auth.py:110](backend/app/routers/auth.py#L110) |

### `/api/chapters`

Xem chương; tạo đề ôn chương; tạo/sửa/xóa chương.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/chapters` | Danh sách/chi tiết | Khách hoặc đã đăng nhập; áp dụng hiển thị khóa | [backend/app/routers/chapters.py:27](backend/app/routers/chapters.py#L27) |
| POST | `/api/chapters/review` | Mở đề ôn tập | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/chapters.py:70](backend/app/routers/chapters.py#L70) |
| POST | `/api/chapters` | Tạo | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/chapters.py:84](backend/app/routers/chapters.py#L84) |
| PUT | `/api/chapters` | Cập nhật | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/chapters.py:107](backend/app/routers/chapters.py#L107) |
| DELETE | `/api/chapters` | Xóa | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/chapters.py:132](backend/app/routers/chapters.py#L132) |

### `/api/course-categories`

Xem, tạo, sửa, xóa danh mục.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/course-categories` | Danh sách/chi tiết | Công khai | [backend/app/routers/course_categories.py:18](backend/app/routers/course_categories.py#L18) |
| POST | `/api/course-categories` | Tạo | admin | [backend/app/routers/course_categories.py:33](backend/app/routers/course_categories.py#L33) |
| PUT | `/api/course-categories` | Cập nhật | admin | [backend/app/routers/course_categories.py:49](backend/app/routers/course_categories.py#L49) |
| DELETE | `/api/course-categories` | Xóa | admin | [backend/app/routers/course_categories.py:64](backend/app/routers/course_categories.py#L64) |

### `/api/courses`

Danh mục/chi tiết khóa; tạo/sửa/xóa khóa; học liệu; thông báo thay đổi danh mục.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/courses/materials` | `materials` | Đăng nhập; giảng viên theo khóa phụ trách | [backend/app/routers/courses.py:47](backend/app/routers/courses.py#L47) |
| GET | `/api/courses/revisions` | `revisions` | Khách hoặc đã đăng nhập; phạm vi theo vai trò | [backend/app/routers/courses.py:65](backend/app/routers/courses.py#L65) |
| GET | `/api/courses` | Danh sách/chi tiết | Khách hoặc đã đăng nhập; danh mục lọc theo quyền và trạng thái công bố | [backend/app/routers/courses.py:188](backend/app/routers/courses.py#L188) |
| POST | `/api/courses` | Tạo | admin, teacher | [backend/app/routers/courses.py:227](backend/app/routers/courses.py#L227) |
| PUT | `/api/courses` | Cập nhật | admin, teacher | [backend/app/routers/courses.py:262](backend/app/routers/courses.py#L262) |
| DELETE | `/api/courses` | Xóa | admin, teacher | [backend/app/routers/courses.py:297](backend/app/routers/courses.py#L297) |

### `/api/enrollments`

Xem, ghi danh, hủy ghi danh.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/enrollments` | Danh sách/chi tiết | Đăng nhập; học viên xem của mình, giảng viên theo khóa, admin xem rộng | [backend/app/routers/enrollments.py:49](backend/app/routers/enrollments.py#L49) |
| POST | `/api/enrollments` | Tạo | Đăng nhập; kiểm tra khóa, trạng thái và quyền học/mua | [backend/app/routers/enrollments.py:90](backend/app/routers/enrollments.py#L90) |
| DELETE | `/api/enrollments` | Xóa | Đăng nhập; hủy ghi danh của tài khoản hiện tại | [backend/app/routers/enrollments.py:125](backend/app/routers/enrollments.py#L125) |

### `/api/lessons`

Xem bài học; tạo đề ôn bài; xem media; tạo/sửa/xóa bài.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/lessons` | Danh sách/chi tiết | Khách hoặc đã đăng nhập; trạng thái, sở hữu và quyền học quyết định dữ liệu trả về | [backend/app/routers/lessons.py:95](backend/app/routers/lessons.py#L95) |
| POST | `/api/lessons/review` | Mở đề ôn tập | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/lessons.py:164](backend/app/routers/lessons.py#L164) |
| GET | `/api/lessons/media` | Đọc media | URL media có chữ ký hợp lệ; kiểm tra trạng thái và quyền học/xem | [backend/app/routers/lessons.py:178](backend/app/routers/lessons.py#L178) |
| POST | `/api/lessons` | Tạo | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/lessons.py:220](backend/app/routers/lessons.py#L220) |
| PUT | `/api/lessons` | Cập nhật | admin, teacher | [backend/app/routers/lessons.py:249](backend/app/routers/lessons.py#L249) |
| DELETE | `/api/lessons` | Xóa | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/lessons.py:284](backend/app/routers/lessons.py#L284) |

### `/api/payments`

Xem giao dịch, ghi danh miễn phí, kiểm tra quyền mua, tạo đơn VNPay, callback, xem kết quả, xác nhận giả lập, quản trị giao dịch, đối soát và hoàn tiền.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/payments` | Danh sách/chi tiết | Đăng nhập; dữ liệu theo bản thân/khóa phụ trách/toàn hệ thống | [backend/app/routers/payments.py:79](backend/app/routers/payments.py#L79) |
| POST | `/api/payments` | Tạo | Học viên; chỉ ghi danh theo nhánh miễn phí | [backend/app/routers/payments.py:110](backend/app/routers/payments.py#L110) |
| GET | `/api/payments/check` | `check` | Đăng nhập; kiểm tra của tài khoản hiện tại | [backend/app/routers/payments.py:135](backend/app/routers/payments.py#L135) |
| POST | `/api/payments/vnpay/create` | Tạo đơn VNPay | Học viên; khóa mở đăng ký và chưa ghi danh | [backend/app/routers/payments.py:152](backend/app/routers/payments.py#L152) |
| GET | `/api/payments/vnpay/return` | Nhận chuyển về từ VNPay | Callback công khai; xác minh kết quả VNPay | [backend/app/routers/payments.py:304](backend/app/routers/payments.py#L304) |
| GET | `/api/payments/vnpay/ipn` | Nhận thông báo VNPay | Callback công khai; xác minh kết quả VNPay | [backend/app/routers/payments.py:322](backend/app/routers/payments.py#L322) |
| GET | `/api/payments/status` | `payment_status` | Chủ đơn hoặc admin | [backend/app/routers/payments.py:339](backend/app/routers/payments.py#L339) |
| POST | `/api/payments/simulator/confirm` | Xác nhận giả lập | Chủ đơn giả lập; chế độ giả lập bật | [backend/app/routers/payments.py:367](backend/app/routers/payments.py#L367) |
| GET | `/api/payments/manage` | `manage` | Admin | [backend/app/routers/payments.py:440](backend/app/routers/payments.py#L440) |
| POST | `/api/payments/reconcile` | `reconcile_one` | Admin | [backend/app/routers/payments.py:602](backend/app/routers/payments.py#L602) |
| POST | `/api/payments/reconcile-pending` | `reconcile_all` | Admin | [backend/app/routers/payments.py:624](backend/app/routers/payments.py#L624) |
| GET | `/api/payments/detail` | `payment_detail` | Admin | [backend/app/routers/payments.py:648](backend/app/routers/payments.py#L648) |
| POST | `/api/payments/refund` | `refund` | Admin | [backend/app/routers/payments.py:663](backend/app/routers/payments.py#L663) |
| POST | `/api/payments/refund-reconcile` | `reconcile_refund` | Admin | [backend/app/routers/payments.py:673](backend/app/routers/payments.py#L673) |

### `/api/placement`

Bài đầu vào, kết quả, khóa gợi ý, dashboard, ngân hàng và tạo câu hỏi.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/placement` | `status` | Học viên đăng nhập | [backend/app/routers/placement.py:33](backend/app/routers/placement.py#L33) |
| POST | `/api/placement/start` | Bắt đầu bài | Học viên đăng nhập | [backend/app/routers/placement.py:49](backend/app/routers/placement.py#L49) |
| GET | `/api/placement/results/{key}` | Xem kết quả | Học viên đăng nhập | [backend/app/routers/placement.py:77](backend/app/routers/placement.py#L77) |
| GET | `/api/placement/results/{key}/courses` | `recommended_courses` | Học viên đăng nhập | [backend/app/routers/placement.py:86](backend/app/routers/placement.py#L86) |
| GET | `/api/placement/dashboard` | `dashboard` | Học viên đăng nhập | [backend/app/routers/placement.py:96](backend/app/routers/placement.py#L96) |
| POST | `/api/placement/attempts/{key}` | Lưu đáp án hoặc nộp bài | Học viên đăng nhập | [backend/app/routers/placement.py:108](backend/app/routers/placement.py#L108) |
| GET | `/api/placement/bank` | Xem ngân hàng | Giảng viên hoặc admin | [backend/app/routers/placement.py:130](backend/app/routers/placement.py#L130) |
| POST | `/api/placement/generate` | Sinh câu hỏi đầu vào | Giảng viên hoặc admin | [backend/app/routers/placement.py:136](backend/app/routers/placement.py#L136) |
| POST | `/api/placement/bank` | Sửa/duyệt/xóa câu trong ngân hàng | Giảng viên hoặc admin | [backend/app/routers/placement.py:156](backend/app/routers/placement.py#L156) |

### `/api/progress`

Xem và lưu tiến độ bài học.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/progress` | Danh sách/chi tiết | Đăng nhập | [backend/app/routers/progress.py:18](backend/app/routers/progress.py#L18) |
| POST | `/api/progress` | Cập nhật | Đăng nhập; kiểm tra quyền truy cập bài học | [backend/app/routers/progress.py:129](backend/app/routers/progress.py#L129) |

### `/api/quizzes`

Xem quiz, bắt đầu/tiếp tục lượt; quản lý quiz/câu hỏi; khung kiến thức; nộp bài; xem kết quả; đọc Word và tải mẫu.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/quizzes` | Danh sách/chi tiết | Danh sách có thể truy cập theo course_id và điều kiện khóa; xem chi tiết/bắt đầu đề cần quyền khóa | [backend/app/routers/quizzes.py:285](backend/app/routers/quizzes.py#L285) |
| POST | `/api/quizzes` | Tạo | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:375](backend/app/routers/quizzes.py#L375) |
| PUT | `/api/quizzes` | Cập nhật | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:403](backend/app/routers/quizzes.py#L403) |
| DELETE | `/api/quizzes` | Xóa | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:448](backend/app/routers/quizzes.py#L448) |
| GET | `/api/quizzes/knowledge-outline` | `knowledge_outline` | teacher, admin; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:526](backend/app/routers/quizzes.py#L526) |
| GET | `/api/quizzes/questions` | Lấy câu hỏi | Đăng nhập, có quyền khóa; giảng viên sở hữu; học viên bị ẩn đáp án | [backend/app/routers/quizzes.py:533](backend/app/routers/quizzes.py#L533) |
| POST | `/api/quizzes/questions` | `create_question` | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:571](backend/app/routers/quizzes.py#L571) |
| PUT | `/api/quizzes/questions` | `update_question` | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:603](backend/app/routers/quizzes.py#L603) |
| DELETE | `/api/quizzes/questions` | `delete_question` | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/quizzes.py:633](backend/app/routers/quizzes.py#L633) |
| POST | `/api/quizzes/submit` | Nộp quiz | Đăng nhập, có quyền làm quiz; áp dụng điều kiện lượt và token | [backend/app/routers/quizzes.py:656](backend/app/routers/quizzes.py#L656) |
| GET | `/api/quizzes/results` | Xem kết quả quiz | Đăng nhập; kết quả bản thân hoặc quyền quản lý chi tiết theo khóa | [backend/app/routers/quizzes.py:815](backend/app/routers/quizzes.py#L815) |
| POST | `/api/quizzes/import-word` | `import_word` | admin, teacher | [backend/app/routers/quizzes.py:925](backend/app/routers/quizzes.py#L925) |
| GET | `/api/quizzes/import-word/template` | `import_word_template` | admin, teacher | [backend/app/routers/quizzes.py:949](backend/app/routers/quizzes.py#L949) |

### `/api/recommendations`

Gợi ý ôn tập, lịch sử, mốc bắt đầu ôn, cập nhật gợi ý, gợi ý khóa theo nghề và lưu hồ sơ mục tiêu.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| POST | `/api/recommendations/study` | Ghi mốc ôn | Đăng nhập; service kiểm tra phạm vi chủ đề/phần kiến thức | [backend/app/routers/recommendations.py:17](backend/app/routers/recommendations.py#L17) |
| GET | `/api/recommendations/progress` | Lịch sử ôn tập | Đăng nhập; nếu chọn khóa, cần quyền vào khóa | [backend/app/routers/recommendations.py:32](backend/app/routers/recommendations.py#L32) |
| GET | `/api/recommendations` | Xem gợi ý ôn tập | Đăng nhập; nếu chọn khóa, cần quyền vào khóa | [backend/app/routers/recommendations.py:40](backend/app/routers/recommendations.py#L40) |
| POST | `/api/recommendations/refresh` | Tính lại gợi ý | Đăng nhập; nếu chọn khóa, cần quyền vào khóa | [backend/app/routers/recommendations.py:60](backend/app/routers/recommendations.py#L60) |
| GET | `/api/recommendations/courses` | `course_recommendations` | Đăng nhập | [backend/app/routers/recommendations.py:106](backend/app/routers/recommendations.py#L106) |
| PUT | `/api/recommendations/profile` | `save_career_profile` | Đăng nhập | [backend/app/routers/recommendations.py:125](backend/app/routers/recommendations.py#L125) |

### `/api/reports`

Thống kê học tập, xuất CSV và tổng quan.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/reports/learning` | Báo cáo học tập | Admin | [backend/app/routers/reports.py:163](backend/app/routers/reports.py#L163) |
| GET | `/api/reports/export` | Xuất CSV | Admin | [backend/app/routers/reports.py:229](backend/app/routers/reports.py#L229) |
| GET | `/api/reports/summary` | Báo cáo tổng quan | Admin | [backend/app/routers/reports.py:262](backend/app/routers/reports.py#L262) |

### `/api/topics`

Xem, tạo, sửa chủ đề.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/topics` | Danh sách/chi tiết | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/topics.py:14](backend/app/routers/topics.py#L14) |
| POST | `/api/topics` | Tạo | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/topics.py:22](backend/app/routers/topics.py#L22) |
| PUT | `/api/topics` | Cập nhật | admin, teacher; giảng viên theo khóa phụ trách | [backend/app/routers/topics.py:38](backend/app/routers/topics.py#L38) |

### `/api`

Tải tệp lên.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| POST | `/api/upload` | `upload` | teacher, admin | [backend/app/routers/uploads.py:41](backend/app/routers/uploads.py#L41) |

### `/api/users`

Danh sách/tạo/sửa/xóa người dùng, cập nhật trạng thái và avatar.

| HTTP | Đường dẫn | Chức năng/hàm | Quyền | Nguồn |
| --- | --- | --- | --- | --- |
| GET | `/api/users` | Danh sách/chi tiết | Admin hoặc giảng viên; giới hạn theo danh tính/phạm vi | [backend/app/routers/users.py:35](backend/app/routers/users.py#L35) |
| POST | `/api/users` | Tạo | admin | [backend/app/routers/users.py:68](backend/app/routers/users.py#L68) |
| PUT | `/api/users` | Cập nhật | Admin hoặc chính chủ; chính chủ không tự đổi vai trò | [backend/app/routers/users.py:105](backend/app/routers/users.py#L105) |
| POST | `/api/users/me/avatar` | `upload_avatar` | student | [backend/app/routers/users.py:191](backend/app/routers/users.py#L191) |
| DELETE | `/api/users/me/avatar` | `delete_avatar` | student | [backend/app/routers/users.py:201](backend/app/routers/users.py#L201) |
| DELETE | `/api/users` | Xóa | admin | [backend/app/routers/users.py:207](backend/app/routers/users.py#L207) |
| PUT | `/api/users/status` | `set_status` | admin | [backend/app/routers/users.py:244](backend/app/routers/users.py#L244) |

Khách cũng gọi được `GET /` và `GET /api/health`. API gửi yêu cầu khôi phục/đặt lại từ các trang tương ứng: không có trong router đăng ký tại [backend/app/main.py:118](backend/app/main.py#L118).

## 3. Luồng xử lý

### 3.1. Đăng nhập

1. [Login.jsx](frontend/src/pages/Login.jsx) gửi email và thông tin xác thực qua [authService.js](frontend/src/services/authService.js) đến `POST /api/auth/login`.
2. [auth.py](backend/app/routers/auth.py#L41) truy vấn `users` theo email và gọi hàm xác minh ở [security.py](backend/app/core/security.py). Đăng nhập đọc tài khoản, cấp JWT và trả thông tin người dùng kèm cờ yêu cầu bài đầu vào. Tài khoản không tồn tại hoặc xác thực sai cùng nhận 401. Trường trống bị từ chối, tài khoản bị khóa nhận 403.
3. [AuthContext.jsx](frontend/src/context/AuthContext.jsx) lưu phiên trong localStorage. Giao diện điều hướng theo vai trò, mục tiêu mua khóa nếu có hoặc dashboard học viên khi cần làm bài đầu vào. [dependencies.py](backend/app/core/dependencies.py) đối chiếu tài khoản, trạng thái và phiên khi nhận các yêu cầu tiếp theo. Đăng xuất tăng `users.token_version`.

### 3.2. Mua khóa và thanh toán

1. Giao diện khóa mở luồng mua qua [paymentService.js](frontend/src/services/paymentService.js). Backend kiểm tra người mua là học viên, khóa tồn tại và đã công bố, người mua chưa ghi danh. Khóa miễn phí ghi danh, khóa có phí đi qua `POST /api/payments/vnpay/create`. Nguồn: [PublicCourses.jsx](frontend/src/pages/PublicCourses.jsx), [payments.py](backend/app/routers/payments.py#L65), [enrollments.py](backend/app/routers/enrollments.py#L90).
2. Backend kiểm tra giá hiện tại và đơn chờ, tạo hoặc dùng lại giao dịch phù hợp. Bảng `payments` giữ số tiền, tham chiếu và trạng thái `pending`. [vnpay.py](backend/app/services/vnpay.py) tạo URL ký cho cổng. Thiếu cấu hình cổng khi giả lập tắt trả 503, sai giá hoặc đơn trước cần đối soát trả 409.
3. `GET /api/payments/vnpay/return` và `GET /api/payments/vnpay/ipn` kiểm tra chữ ký, tham chiếu và số tiền. Chuyển trạng thái có điều kiện từ `pending` để tránh ghi nhận lặp. Thành công cập nhật `payments` và ghi `enrollments` trong cùng giao dịch. Kết quả thất bại không cấp quyền học. Nguồn: [payments.py](backend/app/routers/payments.py#L241).
4. [PaymentResult.jsx](frontend/src/pages/student/PaymentResult.jsx) dùng API trạng thái theo mã đơn cho chủ đơn hoặc admin, hiển thị riêng đơn chờ, thất bại, hoàn tiền và lỗi xác minh. Nếu bật giả lập, [PaymentSimulator.jsx](frontend/src/pages/student/PaymentSimulator.jsx) gọi `POST /api/payments/simulator/confirm`; đơn khác chủ trả 404, đã xử lý trả 409, hết hạn trả 410. Đối soát định kỳ được gọi từ [main.py](backend/app/main.py#L158), hoàn tiền qua [refund_operations.py](backend/app/services/refund_operations.py).

### 3.3. Làm và nộp quiz

1. [Quiz.jsx](frontend/src/pages/Quiz.jsx) và [QuizShow.jsx](frontend/src/pages/QuizShow.jsx) lấy thông tin quiz từ `GET /api/quizzes`. [quizService.js](frontend/src/services/quizService.js) gửi tham số bắt đầu/tiếp tục. Backend kiểm tra quyền khóa, số lượt và thời gian. Lượt theo dõi ghi `quiz_attempts`, trả token lượt làm và trạng thái thời gian. Không tìm thấy quiz trả 404, thiếu quyền hoặc hết lượt trả 403.
2. `GET /api/quizzes/questions` đọc `questions`, bỏ đáp án/giải thích đối với học viên và xáo thứ tự theo lượt có hỗ trợ xáo. Giao diện giữ lựa chọn và gửi `POST /api/quizzes/submit` với ID quiz, câu đã chọn và token khi cần. Nguồn: [quizzes.py](backend/app/routers/quizzes.py#L534).
3. Backend kiểm tra chữ ký/token, trạng thái lượt và hạn giờ, ánh xạ lựa chọn đã xáo về phương án gốc rồi so khớp đáp án. Token thiếu hoặc sai trả 400; lượt đóng/hết hạn trả 403. Với lượt chính thức ghi `results` và từng dòng `result_answers` gồm lựa chọn và phân loại kiến thức/chủ đề, đóng lượt đã ghi. API tính phần trăm theo số đúng/tổng câu, dùng ngưỡng đạt nếu được đặt và hỗ trợ điểm chính thức `highest`, `latest`, `first`, `average`. Nguồn: [quizzes.py](backend/app/routers/quizzes.py#L219), [quizzes.py](backend/app/routers/quizzes.py#L656).
4. [QuizResult.jsx](frontend/src/pages/student/QuizResult.jsx) hiển thị kết quả và dùng `GET /api/quizzes/results`; backend kiểm tra chủ lượt/quyền quản lý và điều kiện hiện đáp án.

### 3.4. Hỏi trợ giảng AI

1. [AiTutor.jsx](frontend/src/pages/student/AiTutor.jsx) và [aiService.js](frontend/src/services/aiService.js) gửi khóa, câu hỏi và nếu có bài hoặc hội thoại đến `POST /api/ai/chat`. [ai.py](backend/app/routers/ai.py#L204) từ chối dữ liệu thiếu/quá dài, bài ngoài khóa (400), hoặc không có quyền vào khóa (403).
2. [tutor.py](backend/app/ai/tutor.py) lấy lịch sử theo tài khoản/khóa và gọi [rag_pipeline.py](backend/app/ai/rag/rag_pipeline.py). RAG có thể hỏi lại để làm rõ, viết lại câu nối tiếp, truy hồi từ `documents` và `document_chunks` theo phạm vi khóa/bài, sau đó trả lời và dẫn nguồn hoặc trả thông báo thiếu căn cứ.
3. Hội thoại và tin nhắn dùng `ai_conversations`, `ai_messages`. Khi LLM lỗi mà truy hồi đủ điểm, trả trích xuất dự phòng; không có trích xuất dùng được thì API trả 503, giao diện có thể thử lại. Xem nguồn qua `GET /api/ai/documents/{document_id}/source` và `/content`, được kiểm tra quyền khóa và tệp.

### 3.5. Sinh và duyệt câu hỏi quiz

1. Tab AI ở [Quizzes.jsx](frontend/src/pages/teacher/Quizzes.jsx) gửi khóa, phạm vi, chủ đề và số câu mỗi độ khó qua [aiService.js](frontend/src/services/aiService.js) và [quizStream.js](frontend/src/services/quizStream.js). Backend cho giảng viên phụ trách/admin gọi `POST /api/ai/generate-quiz` hoặc `POST /api/ai/generate-quiz/stream`.
2. [quiz_generator.py](backend/app/ai/quiz_generator.py) lấy ngữ liệu của phạm vi, lập kế hoạch theo độ khó, gọi LLM hoặc bộ sinh heuristic offline, kiểm tra cấu trúc, trùng lặp và căn cứ rồi trả bản nháp. Offline chỉ sinh câu dễ; yêu cầu riêng mức trung bình/khó báo lỗi. Lỗi sinh dự kiến qua API thường trả 422, API stream có sự kiện lỗi. Nguồn: [ai.py](backend/app/routers/ai.py#L292).
3. Người soạn chỉnh/chọn câu rồi gọi `POST /api/ai/quiz/approve`. Backend xác thực quyền, tiêu đề, câu hỏi và phạm vi; khóa/bài/chương không tồn tại hoặc sai phạm vi bị từ chối. Khi duyệt, backend ghi `quizzes`, `questions` và thông tin chủ đề/kiến thức; logic phạm vi ở [knowledge.py](backend/app/services/knowledge.py). Nguồn: [ai.py](backend/app/routers/ai.py#L397).

### 3.6. Gợi ý ôn tập

1. [Recommendations.jsx](frontend/src/pages/student/Recommendations.jsx) dùng [recommendationService.js](frontend/src/services/recommendationService.js) tải `GET /api/recommendations`, gửi `POST /api/recommendations/refresh` khi cập nhật và lấy tiến độ ôn qua `GET /api/recommendations/progress`. Với khóa cụ thể, router kiểm tra quyền (403 nếu thiếu) và kiểm tra mã khóa đầu vào.
2. [recommendation.py](backend/app/ai/recommendation.py) đọc dữ liệu ghi danh, bài học, lượt làm và câu trả lời; chọn bài tiếp theo, vùng kiến thức cần ôn hoặc quiz nên làm lại khi còn lượt và có thể cải thiện. [analytics_service.py](backend/app/services/analytics_service.py) dùng tối thiểu 5 câu ở phân tích chủ đề và ngưỡng ôn 70%. Khi thiếu dữ liệu có thể dùng gợi ý dựa trên nội dung.
3. [study_advisor.py](backend/app/ai/study_advisor.py) gắn giải thích AI khi có thể, tái dùng lời giải thích còn khớp với dữ liệu. Offline hoặc LLM lỗi vẫn giữ kết quả luật. Lịch sử lấy tối đa 10 lần; ghi gợi ý vào `recommendations`, thống kê vào `learning_analytics` theo phạm vi. `POST /api/recommendations/study` ghi mốc chủ đề hoặc phần kiến thức vào `study_checkpoints` hoặc `knowledge_study_checkpoints`. Nguồn: [recommendations.py](backend/app/routers/recommendations.py), [study_progress.py](backend/app/services/study_progress.py).
4. Gợi ý khóa chưa ghi danh theo nghề là luồng riêng qua `GET /api/recommendations/courses`. Hồ sơ dùng `learner_profiles`; [course_recommender.py](backend/app/ai/course_recommender.py) xếp hạng liên quan và điều chỉnh theo trình độ, có dự phòng từ khóa.

### 3.7. Kiểm tra đầu vào

1. [Placement.jsx](frontend/src/pages/student/Placement.jsx) dùng [placement.js](frontend/src/services/placement.js) để đọc trạng thái và gọi `POST /api/placement/start`. [placement.py](backend/app/routers/placement.py#L49) chỉ cho học viên, nhận mục tiêu và thời lượng học dự kiến từ 5 đến 240 phút; thời gian làm bài cố định 40 phút. Lượt đang hoạt động được tiếp tục; lần đã hoàn thành hoặc vừa hết giờ trả 409 theo nhánh tương ứng.
2. [Service placement](backend/app/services/placement.py) rút 40 câu đã duyệt từ SQLite `bank`, 10 câu cho mỗi kỹ năng từ vựng, ngữ pháp, đọc, nghe; mỗi kỹ năng lấy 3 dễ, 4 trung bình, 3 khó và xáo lựa chọn. Thiếu hạn ngạch trả 409. SQLite `attempts` lưu đề, hạn và lựa chọn, API ẩn đáp án trước khi nộp.
3. `POST /api/placement/attempts/{key}` kiểm tra chủ lượt (404 nếu không thấy), hợp nhất đáp án hợp lệ và lưu; nộp bài hoặc hết giờ thì chấm từ dữ liệu đã lưu. Câu đúng cộng 2,5, dưới 40 là cơ bản, từ 40 đến dưới 70 là trung cấp, từ 70 là nâng cao. Kết quả lưu SQLite, đồng bộ hồ sơ sang MySQL và xử lý phân tích/gợi ý nền. API kết quả hoặc khóa gợi ý trả 409 nếu chưa nộp. Nguồn: [placement.py](backend/app/routers/placement.py#L77), [placement service](backend/app/services/placement.py#L95).
4. [PlacementBank.jsx](frontend/src/pages/teacher/PlacementBank.jsx) cho giảng viên/admin xem, chỉnh và duyệt ngân hàng qua `GET/POST /api/placement/bank`, sinh câu qua `POST /api/placement/generate`. Khi AI không tạo được câu hợp lệ, trả 503 và có thể nhập thủ công.

## 4. AI

### Embedding và truy hồi

- [config.py](backend/app/core/config.py#L58) khai báo mặc định `sentence-transformers/all-MiniLM-L6-v2`. [embeddings.py](backend/app/ai/rag/embeddings.py) dùng FastEmbed/ONNX, nạp lười; tên ngoài danh sách hỗ trợ rơi về `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. API trạng thái khai báo metadata 384 chiều; hàm sinh vector lấy kích thước từ đầu ra mô hình. Mô hình runtime của một lần triển khai cụ thể: không có bằng chứng trong phạm vi đọc mã này.
- [document_loader.py](backend/app/ai/rag/document_loader.py), [text_splitter.py](backend/app/ai/rag/text_splitter.py) và [ingest.py](backend/app/ai/rag/ingest.py) đọc PDF, DOCX, TXT, giữ thông tin số trang khi có, nhóm các câu theo đoạn khoảng 380 ký tự, chồng 60 ký tự; với câu quá dài dùng cửa sổ trường hợp đặc biệt bước 320. Vector và đoạn ghi MySQL, nhập lỗi đánh dấu tài liệu `failed`.
- [retriever.py](backend/app/ai/rag/retriever.py) và [vector_store.py](backend/app/ai/rag/vector_store.py) lấy ứng viên theo cosine trong phạm vi khóa/bài và theo từ khóa. Mặc định k = 5; lấy tối đa max(3k, 8) ứng viên cosine và k ứng viên từ khóa trước khi hợp nhất và chọn k đoạn. Cosine là tích vô hướng chia tích hai chuẩn vector. Điểm từ khóa bằng tổng IDF của từ truy vấn trùng chia tổng IDF truy vấn; IDF = ln((N+1)/(df+1)) + 1. Điểm lai = 0,55 × cosine + 0,45 × điểm từ khóa, làm tròn 4 chữ số.
- [rag_pipeline.py](backend/app/ai/rag/rag_pipeline.py#L136) dùng cosine tốt nhất ≥ 0,55 khi offline. Khi có LLM, xét cosine ≥ 0,30 hoặc từ khóa ≥ 0,50. Có thể mở rộng một đoạn trước và ba đoạn sau, tổng ngữ cảnh tối đa 9.000 ký tự theo cấu hình. Trả tối đa ba nguồn phân biệt theo tài liệu/trang; từ nguồn thứ hai yêu cầu cosine ≥ 0,40.
- [extractive.py](backend/app/ai/rag/extractive.py#L49) xếp hạng câu trích xuất theo 0,4 × cosine + 0,6 × tỷ lệ từ truy vấn trùng. Khi LLM lỗi, trợ giảng chỉ chuyển sang trích xuất nếu cosine đủ ngưỡng offline. Nếu trích xuất không thành, báo dịch vụ tạm gián đoạn, 503 và cho phép thử lại. Câu lạc phạm vi hoặc không đủ căn cứ trả thông báo không tìm thấy nội dung, không dẫn nguồn. Lệnh sinh trả lời chính đặt timeout 20 giây. Nguồn: [model_manager.py](backend/app/ai/model_manager.py), [rag_pipeline.py](backend/app/ai/rag/rag_pipeline.py#L182).


## 5. Màn hình

Đường dẫn và quyền dưới đây là guard ở frontend. Các API vẫn kiểm tra quyền riêng. Nguồn: [frontend/src/routes/AppRoutes.jsx](frontend/src/routes/AppRoutes.jsx), [frontend/src/routes/ProtectedRoute.jsx](frontend/src/routes/ProtectedRoute.jsx), [frontend/src/routes/PublicOnlyRoute.jsx](frontend/src/routes/PublicOnlyRoute.jsx).

| URL | Quyền theo route | Nội dung | Nguồn |
| --- | --- | --- | --- |
| `/preview/ai-recommendations` | Chỉ DEV | Xem trước giao diện gợi ý ở môi trường phát triển | [frontend/src/pages/RecommendationPreview.jsx](frontend/src/pages/RecommendationPreview.jsx) |
| `/` | Công khai | Trang chủ | [frontend/src/pages/Home.jsx](frontend/src/pages/Home.jsx) |
| `/courses` | Công khai | Điều hướng danh mục theo phiên và vai trò | [frontend/src/routes/CoursesRedirect.jsx](frontend/src/routes/CoursesRedirect.jsx) |
| `/courses/:courseId` | Công khai | Danh mục và chi tiết khóa, thao tác tham gia khóa | [frontend/src/pages/PublicCourses.jsx](frontend/src/pages/PublicCourses.jsx) |
| `/help` | Công khai | Trợ giúp | [frontend/src/pages/Help.jsx](frontend/src/pages/Help.jsx) |
| `/forgot-password` | Công khai | Hướng dẫn liên hệ quản trị viên để khôi phục tài khoản | [frontend/src/pages/PasswordRecovery.jsx](frontend/src/pages/PasswordRecovery.jsx) |
| `/reset-password` | Công khai | Hướng dẫn liên hệ quản trị viên để khôi phục tài khoản | [frontend/src/pages/PasswordRecovery.jsx](frontend/src/pages/PasswordRecovery.jsx) |
| `/login` | Khách | Đăng nhập | [frontend/src/pages/Login.jsx](frontend/src/pages/Login.jsx) |
| `/register` | Khách | Đăng ký | [frontend/src/pages/Register.jsx](frontend/src/pages/Register.jsx) |
| `/student/onboarding` | Công khai | Chuyển đến `/student/dashboard` | [frontend/src/routes/AppRoutes.jsx:106](frontend/src/routes/AppRoutes.jsx#L106) |
| `/chapters` | Mọi vai trò đã đăng nhập | Danh sách chương và bài học | [frontend/src/pages/Chapters.jsx](frontend/src/pages/Chapters.jsx) |
| `/lesson` | Mọi vai trò đã đăng nhập | Học bài, xem media/học liệu và đánh dấu tiến độ | [frontend/src/pages/Lesson.jsx](frontend/src/pages/Lesson.jsx) |
| `/ai-source` | Mọi vai trò đã đăng nhập | Xem tài liệu nguồn của trợ giảng | [frontend/src/pages/AiSource.jsx](frontend/src/pages/AiSource.jsx) |
| `/quiz` | Mọi vai trò đã đăng nhập | Danh sách và thông tin quiz | [frontend/src/pages/Quiz.jsx](frontend/src/pages/Quiz.jsx) |
| `/quiz-show` | Mọi vai trò đã đăng nhập | Làm và nộp quiz | [frontend/src/pages/QuizShow.jsx](frontend/src/pages/QuizShow.jsx) |
| `/student/placement` | Học viên | Bài kiểm tra đầu vào và kết quả | [frontend/src/pages/student/Placement.jsx](frontend/src/pages/student/Placement.jsx) |
| `/student/dashboard` | Mọi vai trò đã đăng nhập | Tổng quan học tập | [frontend/src/pages/student/Dashboard.jsx](frontend/src/pages/student/Dashboard.jsx) |
| `/student/courses` | Mọi vai trò đã đăng nhập | Khám phá khóa học | [frontend/src/pages/student/Courses.jsx](frontend/src/pages/student/Courses.jsx) |
| `/student/learning-profile` | Mọi vai trò đã đăng nhập | Chuyển đến `/student/courses` | [frontend/src/routes/AppRoutes.jsx:124](frontend/src/routes/AppRoutes.jsx#L124) |
| `/student/my-courses` | Mọi vai trò đã đăng nhập | Các khóa đã ghi danh | [frontend/src/pages/student/MyCourses.jsx](frontend/src/pages/student/MyCourses.jsx) |
| `/student/profile` | Mọi vai trò đã đăng nhập | Hồ sơ cá nhân | [frontend/src/pages/student/Profile.jsx](frontend/src/pages/student/Profile.jsx) |
| `/student/progress` | Mọi vai trò đã đăng nhập | Tiến độ học tập | [frontend/src/pages/student/Progress.jsx](frontend/src/pages/student/Progress.jsx) |
| `/student/recommendations` | Mọi vai trò đã đăng nhập | Gợi ý ôn tập | [frontend/src/pages/student/Recommendations.jsx](frontend/src/pages/student/Recommendations.jsx) |
| `/student/quiz-result` | Mọi vai trò đã đăng nhập | Kết quả lượt quiz | [frontend/src/pages/student/QuizResult.jsx](frontend/src/pages/student/QuizResult.jsx) |
| `/student/quiz-history` | Mọi vai trò đã đăng nhập | Chuyển đến `/quiz` | [frontend/src/routes/AppRoutes.jsx:130](frontend/src/routes/AppRoutes.jsx#L130) |
| `/student/ai-tutor` | Mọi vai trò đã đăng nhập | Hỏi đáp và lịch sử AI | [frontend/src/pages/student/AiTutor.jsx](frontend/src/pages/student/AiTutor.jsx) |
| `/student/payment-result` | Mọi vai trò đã đăng nhập | Trạng thái thanh toán | [frontend/src/pages/student/PaymentResult.jsx](frontend/src/pages/student/PaymentResult.jsx) |
| `/student/payment-simulator` | Mọi vai trò đã đăng nhập | Thanh toán mô phỏng | [frontend/src/pages/student/PaymentSimulator.jsx](frontend/src/pages/student/PaymentSimulator.jsx) |
| `/admin` | Admin | Tổng quan quản trị | [frontend/src/pages/admin/Overview.jsx](frontend/src/pages/admin/Overview.jsx) |
| `/admin/users` | Admin | Danh sách và quản lý người dùng, tùy bộ lọc giảng viên/học viên | [frontend/src/pages/admin/Users.jsx](frontend/src/pages/admin/Users.jsx) |
| `/admin/users/teachers` | Admin | Danh sách và quản lý người dùng, tùy bộ lọc giảng viên/học viên | [frontend/src/pages/admin/Users.jsx](frontend/src/pages/admin/Users.jsx) |
| `/admin/users/students` | Admin | Danh sách và quản lý người dùng, tùy bộ lọc giảng viên/học viên | [frontend/src/pages/admin/Users.jsx](frontend/src/pages/admin/Users.jsx) |
| `/admin/teachers` | Admin | Chuyển đến `/admin/users/teachers` | [frontend/src/routes/AppRoutes.jsx:152](frontend/src/routes/AppRoutes.jsx#L152) |
| `/admin/students` | Admin | Chuyển đến `/admin/users/students` | [frontend/src/routes/AppRoutes.jsx:153](frontend/src/routes/AppRoutes.jsx#L153) |
| `/admin/courses` | Admin | Quản lý khóa | [frontend/src/pages/admin/Courses.jsx](frontend/src/pages/admin/Courses.jsx) |
| `/admin/courses/chapters` | Admin | Quản lý chương; ở khu admin dùng chế độ chỉ đọc | [frontend/src/pages/teacher/Chapters.jsx](frontend/src/pages/teacher/Chapters.jsx) |
| `/admin/course-categories` | Admin | Quản lý danh mục | [frontend/src/pages/admin/CourseCategories.jsx](frontend/src/pages/admin/CourseCategories.jsx) |
| `/admin/payments` | Admin | Tra cứu, đối soát và hoàn tiền | [frontend/src/pages/admin/Payments.jsx](frontend/src/pages/admin/Payments.jsx) |
| `/admin/reports` | Admin | Báo cáo quản trị và xuất dữ liệu | [frontend/src/pages/admin/Reports.jsx](frontend/src/pages/admin/Reports.jsx) |
| `/teacher` | Giảng viên hoặc admin | Tổng quan giảng viên | [frontend/src/pages/teacher/Overview.jsx](frontend/src/pages/teacher/Overview.jsx) |
| `/teacher/placement` | Giảng viên hoặc admin | Ngân hàng câu hỏi bài đầu vào | [frontend/src/pages/teacher/PlacementBank.jsx](frontend/src/pages/teacher/PlacementBank.jsx) |
| `/teacher/courses` | Giảng viên hoặc admin | Quản lý khóa | [frontend/src/pages/teacher/Courses.jsx](frontend/src/pages/teacher/Courses.jsx) |
| `/teacher/chapters` | Giảng viên hoặc admin | Quản lý chương; ở khu admin dùng chế độ chỉ đọc | [frontend/src/pages/teacher/Chapters.jsx](frontend/src/pages/teacher/Chapters.jsx) |
| `/teacher/lessons` | Giảng viên hoặc admin | Quản lý bài | [frontend/src/pages/teacher/Lessons.jsx](frontend/src/pages/teacher/Lessons.jsx) |
| `/teacher/quizzes` | Giảng viên hoặc admin | Quản lý quiz, nhập Word và sinh quiz AI | [frontend/src/pages/teacher/Quizzes.jsx](frontend/src/pages/teacher/Quizzes.jsx) |
| `/teacher/quizzes/:quizId/questions` | Giảng viên hoặc admin | Quản lý câu hỏi của một quiz | [frontend/src/pages/teacher/QuizQuestions.jsx](frontend/src/pages/teacher/QuizQuestions.jsx) |
| `/teacher/reports` | Giảng viên hoặc admin | Chuyển đến `/teacher`, giữ query/hash | [frontend/src/routes/AppRoutes.jsx:181](frontend/src/routes/AppRoutes.jsx#L181) |
| `/teacher/students` | Giảng viên hoặc admin | Chuyển đến `/teacher`, giữ query/hash | [frontend/src/routes/AppRoutes.jsx:183](frontend/src/routes/AppRoutes.jsx#L183) |
| `/teacher/stats` | Giảng viên hoặc admin | Chuyển đến `/teacher`, giữ query/hash | [frontend/src/routes/AppRoutes.jsx:184](frontend/src/routes/AppRoutes.jsx#L184) |
| `/teacher/profile` | Giảng viên hoặc admin | Hồ sơ giảng viên | [frontend/src/pages/teacher/Profile.jsx](frontend/src/pages/teacher/Profile.jsx) |
| `/teacher/documents` | Giảng viên hoặc admin | Quản lý tài liệu | [frontend/src/pages/teacher/Documents.jsx](frontend/src/pages/teacher/Documents.jsx) |
| `/teacher/topics` | Giảng viên hoặc admin | Chuyển đến `/teacher/quizzes` | [frontend/src/routes/AppRoutes.jsx:187](frontend/src/routes/AppRoutes.jsx#L187) |
| `/teacher/ai-quiz` | Giảng viên hoặc admin | Chuyển đến `/teacher/quizzes?tab=ai`, giữ tham số khác | [frontend/src/routes/AppRoutes.jsx:189](frontend/src/routes/AppRoutes.jsx#L189) |
| `*` | Công khai | Chuyển đến `/` | [frontend/src/routes/AppRoutes.jsx:193](frontend/src/routes/AppRoutes.jsx#L193) |

## 6. Công nghệ

### Backend

Nguồn: [backend/requirements.txt](backend/requirements.txt).

| Thư viện | Phiên bản/ràng buộc |
| --- | --- |
| `fastapi` | `==0.115.6` |
| `uvicorn[standard]` | `==0.34.0` |
| `sqlalchemy` | `==2.0.36` |
| `pymysql` | `==1.1.1` |
| `alembic` | `==1.14.0` |
| `pydantic` | `==2.10.4` |
| `pydantic-settings` | `==2.7.0` |
| `python-jose[cryptography]` | `==3.3.0` |
| `bcrypt` | `==4.2.1` |
| `python-multipart` | `==0.0.20` |
| `Pillow` | `==11.3.0` |
| `python-dotenv` | `==1.0.1` |
| `email-validator` | `==2.2.0` |
| `httpx` | `==0.28.1` |
| `pytest` | `==8.3.4` |
| `fastembed` | `>=0.5,<0.8` |
| `numpy` | `>=1.26` |
| `pypdf` | `==5.1.0` |
| `python-docx` | `==1.1.2` |
| `anthropic` | `==1.6.0` |

### Frontend

Nguồn: [frontend/package.json](frontend/package.json). Phiên bản dưới đây là ràng buộc trong manifest.

| Nhóm | Thư viện | Phiên bản |
| --- | --- | --- |
| dependencies | `axios` | `^1.7.9` |
| dependencies | `chart.js` | `^4.4.7` |
| dependencies | `katex` | `^0.16.47` |
| dependencies | `react` | `^18.3.1` |
| dependencies | `react-chartjs-2` | `^5.2.0` |
| dependencies | `react-dom` | `^18.3.1` |
| dependencies | `react-markdown` | `^10.1.0` |
| dependencies | `react-router-dom` | `^6.28.0` |
| dependencies | `remark-gfm` | `^4.0.1` |
| devDependencies | `@tailwindcss/vite` | `^4.3.2` |
| devDependencies | `@vitejs/plugin-react` | `^4.3.4` |
| devDependencies | `tailwindcss` | `^4.3.2` |
| devDependencies | `vite` | `^6.0.5` |

## 7. Kiểm thử

Các số bên dưới đây là kết quả có ngày trong tài liệu, không suy ra từ số hàm test. Không chạy lại suite trong lượt lập tài liệu này.

| Ngày | Kết quả được ghi nhận | Nguồn |
| --- | --- | --- |
| 22/10/2026 | Pytest 106 đạt, 5 lỗi trong 111 ca. | [Báo cáo](docs/functional-audit-20261022.md), [log](docs/audit-final-pytest.log) |
| 29/10/2026 | Pytest 129 đạt, 5 lỗi. | [Báo cáo](docs/web-check-2026-10-29.md), [log](docs/web-check-pytest.log) |
| 30/10/2026 | Pytest 184 đạt, 5 lỗi, 2 không được chọn. | [Báo cáo](docs/web-audit-2026-10-30.md), [log](docs/web-audit-2026-10-30-pytest.log) |
| 01/11/2026 | Backend 268/268 (loại hai tệp fixture cũ); frontend 23/23; API đọc MySQL 60/60; luồng MySQL 58/58; UI/API-client giả lập 142 xác nhận; build thành công. | [Báo cáo](docs/test-verification-20261101.md) |
| 18/12/2026 | Backend nguyên bản 328 đạt, 34 lỗi trong 362 ca. Sau sửa fixture trên bản sao, riêng hai nhóm gợi ý và kiến thức đạt 53/53. Frontend 30/30 và build đạt. Chrome 72 lượt tuyến/trang; 25/26 tình huống bổ sung đạt. Nhóm thanh toán admin/giả lập 34/34. | [Báo cáo](docs/kiem-thu-toan-he-thong-2026-12-18.md) |

Ngày 18/12, 24 lỗi liên quan fixture thiếu bảng/cột; 10 ca còn lại gồm 2 ca bài mới ở trạng thái nháp, 3 ca dùng ID khóa cũ và 5 ca thiếu quyền vào quiz. Smoke test dừng HTTP 403 khi khách mở chi tiết quiz sau 10 yêu cầu thành công. Hai lỗi sản phẩm được ghi nhận ngày đó là không xuất bản được bài mới và thiếu nút nộp quiz ở 390 px. Mã hiện tại xử lý trường trạng thái bài; nút nộp của quiz thông thường được dựng trong thanh bên. Kết quả chạy lại hai lỗi trên bản mã đang đọc: không có. Kết quả xác minh LLM thực, VNPay/ngân hàng thực trong lần chạy 18/12: không có. [Báo cáo](docs/kiem-thu-toan-he-thong-2026-12-18.md), [trạng thái bài](backend/app/routers/lessons.py), [giao diện quiz](frontend/src/pages/QuizShow.jsx).

### Nhóm test trong mã hiện tại

Số backend là số hàm hoặc phương thức tên bắt đầu bằng `test_` trong từng tệp, chưa nhân theo tham số pytest và chưa quy đổi thành kết quả chạy. Số frontend là số lời gọi `test(...)` trong từng tệp.

| Bộ | Nhóm | Số khai báo | Nguồn |
| --- | --- | --- | --- |
| Backend | `admin_payment_safety` | 14 | [backend/tests/test_admin_payment_safety.py](backend/tests/test_admin_payment_safety.py) |
| Backend | `ai_sources` | 6 | [backend/tests/test_ai_sources.py](backend/tests/test_ai_sources.py) |
| Backend | `api` | 43 | [backend/tests/test_api.py](backend/tests/test_api.py) |
| Backend | `career_profile` | 2 | [backend/tests/test_career_profile.py](backend/tests/test_career_profile.py) |
| Backend | `course_recommender` | 8 | [backend/tests/test_course_recommender.py](backend/tests/test_course_recommender.py) |
| Backend | `course_release` | 5 | [backend/tests/test_course_release.py](backend/tests/test_course_release.py) |
| Backend | `deployment_config` | 6 | [backend/tests/test_deployment_config.py](backend/tests/test_deployment_config.py) |
| Backend | `enrollment_published_progress` | 1 | [backend/tests/test_enrollment_published_progress.py](backend/tests/test_enrollment_published_progress.py) |
| Backend | `knowledge` | 24 | [backend/tests/test_knowledge.py](backend/tests/test_knowledge.py) |
| Backend | `material_names` | 4 | [backend/tests/test_material_names.py](backend/tests/test_material_names.py) |
| Backend | `normalize_material_names` | 2 | [backend/tests/test_normalize_material_names.py](backend/tests/test_normalize_material_names.py) |
| Backend | `paid_course_access` | 4 | [backend/tests/test_paid_course_access.py](backend/tests/test_paid_course_access.py) |
| Backend | `password_recovery` | 3 | [backend/tests/test_password_recovery.py](backend/tests/test_password_recovery.py) |
| Backend | `payment_simulator` | 7 | [backend/tests/test_payment_simulator.py](backend/tests/test_payment_simulator.py) |
| Backend | `question_evidence` | 9 | [backend/tests/test_question_evidence.py](backend/tests/test_question_evidence.py) |
| Backend | `quiz_difficulty` | 8 | [backend/tests/test_quiz_difficulty.py](backend/tests/test_quiz_difficulty.py) |
| Backend | `quiz_shuffle` | 3 | [backend/tests/test_quiz_shuffle.py](backend/tests/test_quiz_shuffle.py) |
| Backend | `quiz_stream` | 3 | [backend/tests/test_quiz_stream.py](backend/tests/test_quiz_stream.py) |
| Backend | `recommendations` | 26 | [backend/tests/test_recommendations.py](backend/tests/test_recommendations.py) |
| Backend | `security_hardening` | 5 | [backend/tests/test_security_hardening.py](backend/tests/test_security_hardening.py) |
| Backend | `session_revocation` | 10 | [backend/tests/test_session_revocation.py](backend/tests/test_session_revocation.py) |
| Backend | `skill_profile` | 3 | [backend/tests/test_skill_profile.py](backend/tests/test_skill_profile.py) |
| Backend | `stage_progress` | 6 | [backend/tests/test_stage_progress.py](backend/tests/test_stage_progress.py) |
| Backend | `student_tracks` | 3 | [backend/tests/test_student_tracks.py](backend/tests/test_student_tracks.py) |
| Backend | `tutor_clarification` | 17 | [backend/tests/test_tutor_clarification.py](backend/tests/test_tutor_clarification.py) |
| Backend | `word_import` | 25 | [backend/tests/test_word_import.py](backend/tests/test_word_import.py) |
| Frontend | `dashboardOverview` | 8 | [frontend/src/utils/dashboardOverview.test.js](frontend/src/utils/dashboardOverview.test.js) |
| Frontend | `studyRecommendations` | 15 | [frontend/src/utils/studyRecommendations.test.js](frontend/src/utils/studyRecommendations.test.js) |
| Frontend | `teacherDashboard` | 4 | [frontend/src/utils/teacherDashboard.test.js](frontend/src/utils/teacherDashboard.test.js) |
| Frontend | `quizStream` | 3 | [frontend/tests/quizStream.test.mjs](frontend/tests/quizStream.test.mjs) |
| Frontend | `videoDuration` | 2 | [frontend/tests/videoDuration.test.mjs](frontend/tests/videoDuration.test.mjs) |

Kết quả đạt/không đạt có ngày cho từng tệp trong danh sách hiện tại: không có báo cáo đầy đủ đến cấp tệp. Tệp `smoke_writes.py` là kịch bản ghi dữ liệu, có kết quả riêng ngày 18/12 ở trên. [backend/tests/smoke_writes.py](backend/tests/smoke_writes.py).
