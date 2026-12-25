"""Cấu hình ứng dụng — đọc từ backend/.env (tương đương config/*.php của bản PHP)."""
from urllib.parse import quote_plus, urlsplit

from pydantic import model_validator

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Đọc biến môi trường từ file .env; tên biến không phân biệt hoa/thường, biến lạ thì bỏ qua
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False, hide_input_in_errors=True
    )

    # App: APP_DEBUG=true thì lỗi 500 trả kèm chi tiết (chỉ dùng khi phát triển)
    app_env: str = "local"
    app_debug: bool = False
    app_url: str = "http://localhost:8080"

    # Database: thông tin kết nối MySQL
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_name: str = "studyonline_db"
    db_user: str = "studyonline_app"
    db_pass: str = ""

    # JWT: khóa bí mật ký token đăng nhập và thời hạn token
    jwt_secret: str = ""
    jwt_expire: int = 604800  # 7 ngày (giây)

    # HTTP / upload: domain frontend được phép gọi API, thư mục lưu file, địa chỉ public của API
    frontend_origin: str = "http://localhost:5173,http://127.0.0.1:5173"
    upload_dir: str = "./uploads"
    public_base_url: str = "http://127.0.0.1:8080"

    # Thanh toán VNPay Sandbox: mã website (TMN code) + chuỗi bí mật do VNPay cấp khi đăng ký sandbox.
    # vnpay_return_url: VNPay chuyển trình duyệt về đây (API backend) sau khi thanh toán;
    # frontend_url: backend chuyển tiếp học viên về trang kết quả trên giao diện.
    vnpay_tmn_code: str = ""
    vnpay_hash_secret: str = ""
    vnpay_payment_url: str = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
    # API truy vấn / hoàn tiền (querydr, refund) của VNPay
    vnpay_api_url: str = "https://sandbox.vnpayment.vn/merchant_webapi/api/transaction"
    vnpay_return_url: str = "http://127.0.0.1:8080/api/payments/vnpay/return"
    frontend_url: str = "http://localhost:5173"
    # Thanh toán giả lập (PAYMENT_SIMULATOR=true): chỉ để demo khi VNPay sandbox không dùng được.
    # Mặc định tắt; bật thì học viên được chuyển tới trang giả lập thay vì VNPay, không có tiền thật.
    payment_simulator: bool = False
    # Chu kỳ (giây) tự đối soát đơn VNPay đang chờ đã quá hạn; 0 = tắt
    payment_reconcile_interval: int = 300

    # AI (dùng từ Phase 6): nhà cung cấp LLM, model embedding và ngưỡng của RAG AI Tutor
    llm_provider: str = "gemini"
    llm_model: str = ""
    llm_api_key: str = ""
    # Địa chỉ API chuẩn OpenAI khác (Ollama, Groq, DeepSeek, OpenRouter...) khi LLM_PROVIDER=openai; trống = OpenAI
    llm_base_url: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    vector_db_path: str = "./data/chroma"
    base_model: str = "Qwen/Qwen2.5-1.5B-Instruct"
    lora_adapter_path: str = ""
    ai_max_context_chunks: int = 5
    rag_similarity_threshold: float = 0.55
    # Khi có LLM: chỉ từ chối ngay nếu đoạn tốt nhất dưới ngưỡng thấp này; từ ngưỡng này trở lên để LLM đọc
    # tài liệu rồi tự quyết định trả lời hay nói "không tìm thấy" (ngưỡng 0.55 ở trên dùng cho chế độ offline)
    rag_llm_min_similarity: float = 0.30
    # ...hoặc đoạn tốt nhất trùng từ 50% "trọng lượng" từ khoá hiếm của câu hỏi (IDF) — vẫn để LLM quyết định cuối cùng
    rag_llm_min_lexical: float = 0.50
    # Mở rộng ngữ cảnh khi có LLM: ghép mỗi đoạn tìm được với đoạn liền trước / liền sau trong cùng tài liệu
    # (đoạn ~380 ký tự hay cắt ngang danh sách, định nghĩa dài); tổng ngữ cảnh tối đa rag_max_context_chars ký tự
    rag_neighbor_before: int = 1
    rag_neighbor_after: int = 3
    rag_max_context_chars: int = 9000
    rag_max_question_length: int = 2000

    @model_validator(mode="after")
    def validate_deployment(self):
        if len(self.jwt_secret.encode('utf-8')) < 32 or self.jwt_secret in ('studyonline_super_secret_key_2026', 'replace_with_your_private_jwt_secret'):
            raise ValueError("JWT_SECRET phải là khóa riêng ít nhất 32 byte; không dùng giá trị mẫu")
        origins = self.cors_origins
        for origin in origins:
            if origin == "*":
                continue
            parsed = urlsplit(origin)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
                raise ValueError("FRONTEND_ORIGIN phải gồm các origin http/https, không có đường dẫn, cách nhau bằng dấu phẩy")
        if not origins:
            raise ValueError("FRONTEND_ORIGIN không được để trống")
        if self.app_env.lower() in ("production", "prod"):
            if self.app_debug:
                raise ValueError("Production yêu cầu APP_DEBUG=false")
            if self.payment_simulator:
                raise ValueError("Production yêu cầu PAYMENT_SIMULATOR=false")
            if "*" in origins:
                raise ValueError("Production yêu cầu FRONTEND_ORIGIN cụ thể")
            if self.db_user.lower() == "root" or not self.db_pass:
                raise ValueError("Production yêu cầu tài khoản MySQL riêng có mật khẩu")
        return self

    # Chuỗi kết nối SQLAlchemy tới MySQL (mật khẩu được mã hóa URL để không vỡ ký tự đặc biệt)
    @property
    def database_url(self) -> str:
        pw = quote_plus(self.db_pass) if self.db_pass else ""
        return (
            f"mysql+pymysql://{self.db_user}:{pw}@{self.db_host}:{self.db_port}"
            f"/{self.db_name}?charset=utf8mb4"
        )

    # Danh sách domain được phép gọi API (CORS): "*" = mọi nơi, hoặc nhiều domain cách nhau dấu phẩy
    @property
    def cors_origins(self) -> list[str]:
        if self.frontend_origin.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.frontend_origin.split(",") if o.strip()]


# Đối tượng cấu hình dùng chung cho toàn bộ backend
settings = Settings()
