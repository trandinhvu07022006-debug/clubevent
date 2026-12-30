# AGENTS.md — Quy trình cộng tác KMG giữa ChatGPT và Codex (`clubevent`)

## 1. Khi bắt đầu nhiệm vụ

Đọc `AGENTS.md`, `docs/AI_DEVELOPMENT_STATE.md` và các tài liệu liên quan. Tự xác định tiến độ, phạm vi và tiêu chí hoàn thành từ hồ sơ dự án. Chỉ hỏi Chủ dự án về thông tin hoặc quyết định còn thiếu.

## 2. Phân công vai trò

- **Codex** triển khai chính, tự kiểm thử và sửa lỗi trong phạm vi được giao.
- **ChatGPT** lập kế hoạch và kiểm duyệt độc lập dựa trên bản bàn giao.
- **Chủ dự án** phê duyệt cuối cùng.

## 3. Single-Writer

1. Mỗi working tree chỉ có một AI được ghi. Khi checkout hiện tại có công việc đang diễn ra, Codex dùng worktree riêng.
2. Trước khi sửa, ghi danh sách tệp, AI phụ trách và nhánh vào bảng khóa trong `docs/AI_DEVELOPMENT_STATE.md`.
3. Sau khi kiểm thử và cập nhật bàn giao, giải phóng khóa thuộc nhiệm vụ.

## 4. Triển khai, kiểm thử và bàn giao

1. Giữ đúng phạm vi được giao và làm việc trên nhánh riêng. Việc merge `main`, deploy production, thao tác dữ liệu thật hoặc mở rộng quyền cần phê duyệt của Chủ dự án.
2. Giữ bí mật trong `.env` và `.env.production*`. Codex xác thực bằng tài khoản ChatGPT chính thức và giữ thông tin đăng nhập ngoài nội dung bàn giao.
3. Chạy `manage.py check --settings=config.settings_test` và các test liên quan với DB/cache cách ly. Nếu thay đổi `aiassist`, chạy thêm `manage.py evaluate_ai` ở cấu hình test.
4. Cập nhật `docs/AI_DEVELOPMENT_STATE.md` và báo cáo kiểm thử. Bàn giao commit SHA, CI, danh sách thay đổi, kết quả test, lỗi tồn đọng và vấn đề cần phê duyệt cho ChatGPT kiểm duyệt độc lập.

## 5. Bất biến kỹ thuật của Clubevent & KMG AI cần bảo toàn
- **Môi trường Python:** Luôn dùng `.\venv\Scripts\python.exe` tại `D:\clubevent\clubevent`.
- **Bảo mật & Secrets:** Giữ nguyên cơ chế fail-closed khi `DEBUG=False` cho `SECRET_KEY`, `CERT_SIGNING_KEY`, `CHAT_MASTER_KEK`, cùng lớp throttle đăng nhập web + `/admin/login/`.
- **Quyền riêng tư (PII):** Dữ liệu gửi ra AI ngoài phải đi qua bộ che PII (`aiassist/privacy.py`); không gửi thông tin cá nhân nhạy cảm (MSSV, email, SĐT, mã vé riêng) qua tầng AI hoặc vào log.
- **Tôn trọng dữ liệu & mã nguồn hiện có:** Không tự ý reset DB local/demo hoặc ghi đè file chưa được bàn giao.

## 6. Quy chuẩn kỹ thuật & an toàn bổ sung (hợp nhất từ `AGENTS_PROPOSED.md`)
- **Kiến trúc & phạm vi:** Duy trì Django modular monolith, MySQL, SOLID/DRY/KISS và tương thích ngược. Không đổi app label, schema bảng hoặc URL contract khi chưa có phân tích và kế hoạch migration được duyệt.
- **Ranh giới tin cậy AI:** Mọi thông tin quyền (`user_id`, `club_id`, `permissions`) lấy từ backend đã xác thực; đầu ra của model là dữ liệu không đáng tin cậy. Tool ghi dữ liệu chỉ được mở khi có kiểm tra quyền theo đối tượng, xác nhận người dùng, validation, idempotency và audit log.
- **Môi trường kiểm thử & ngôn ngữ:** Chỉ kiểm thử trên `config.settings_test`, DB/cache cách ly và provider mock; không tạo dữ liệu demo trên DB thật; báo cáo đầy đủ kết quả thực (gồm fail/skip/blocker). Tên hàm, lớp, tham số, cột dữ liệu và URL dùng tiếng Anh; biến cục bộ trong các module nghiệp vụ dùng tiếng Việt không dấu; mô tả hàm, chú thích, tài liệu và báo cáo dùng tiếng Việt. Xem `docs/QUY_UOC_DAT_TEN.md`. Không coi kế hoạch hoặc mục tiêu là kết quả đã đạt.

## 7. Chọn release và môi trường vận hành

Codex và Antigravity đối chiếu status, worktree, remote, SHA đã duyệt và quan hệ tổ tiên trước khi sửa. Chọn checkout theo SHA bàn giao. Giữ riêng DEV, QA tổng hợp, REHEARSAL phục hồi và PROD. Production dùng MySQL, Redis, kho dữ liệu, khóa hiện hữu và release đã duyệt. Cấm reset, seed hoặc fallback SQLite trên dữ liệu thật. Diễn tập restore, migration, quyền AI và tích hợp Cloudflare trước khi chuyển. Chạy regression cho thay đổi, ghi rõ phép thử mô phỏng và thiết bị thật. Chỉ push khi chủ dự án duyệt đúng nhánh, sau đó đối chiếu SHA bằng git ls-remote. Việc chuyển launcher hoặc production cần phê duyệt riêng.
