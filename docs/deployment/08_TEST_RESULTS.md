# Kết quả kiểm thử ngày 22/12/2026

| Hạng mục | Trạng thái | Bằng chứng | Ghi chú |
|---|---|---|---|
| Django, migration, pip check | PASS | System check, makemigrations --check --dry-run và pip check thành công | Dùng venv dự án |
| Django check --deploy | PASS | Không cảnh báo với cấu hình production giả lập | Chưa áp dụng vào runtime |
| SQLite | PASS | 882 test, 38 skip | DB/cache cách ly |
| MySQL 8.4.13 và Redis riêng | PASS | 882 test, 3 skip | Instance dùng riêng cho suite |
| AI | PASS | 38/38 dev, 22/22 holdout, 50/50 blind, RAG 13/13 và 8/8, PII 6/6 | Mock |
| Worker | PASS | 7 test Node, multipart, cookie kép, lỗi HTTP, redirect, IP, bảo trì và mất kết nối | Chỉ gọi origin một lần cho từng POST/PUT/PATCH/DELETE |
| Chromium V7.3 local | PASS | 440 quan sát trước, 440 sau, 0 hard failure, 0 overflow trên 2px | Đã kiểm tra audio 18 mẫu. Log CI cũ tái hiện 39px ở hai theme. Máy này chưa thấy lỗi trước sửa |
| Trang offline HTTPS | PASS | 320×640, 360×800, 390×844, 430×932, 1366×768, 1440×900, 1920×1080 | Context mới, 503, chiều rộng tràn 0px |
| Lockfile audit | FAIL | Trước sửa 58 phát hiện trên 2 package. Sau sửa còn CVE-2026-137940 | Giữ pip-audit bật |

| Tình huống | Trạng thái | Bằng chứng | Phạm vi |
|---|---|---|---|
| TEST-01, 04–07, 17, 19 | PASS | HTTPS 200, offline HTML và JSON 503 khi dừng fixture hoặc connector, cùng URL sau restart | Staging |
| TEST-02, 03, 08–13 | NOT TESTED | Chưa khóa, tắt màn hình, đổi mạng, reboot hoặc tắt laptop thật trong đợt này | 4G/5G tới fixture online đã được chủ dự án xác nhận |
| TEST-14 | PASS | Qua Worker và Tunnel, ngắt Django thử ngay sau commit. DB tạm ghi 1 POST, 1 vé. Client nhận JSON 503 outcome_unknown | Giao dịch giả lập, chưa thử đầy đủ nghiệp vụ thanh toán của KMG |
| TEST-15 | PASS | Nhiều lần restart connector, URL giữ nguyên, readiness về 200 | Staging, chưa reboot Windows |
| TEST-16 | PASS | 128 bảng khớp trước/sau | Không ghi nghiệp vụ thật |
| TEST-18, 20 | NOT TESTED | Luồng phân quyền có test local, đường dẫn fixture qua proxy đã thử | Chưa chạy V7.3 đầy đủ xuyên Tunnel |

| Nhóm chức năng V7.3 | Trước | Sau | Giới hạn |
|---|---|---|---|
| Tài khoản và CLB | Audit local | Audit local | Đăng nhập nhiều vai trò và điều hướng được kiểm, quên mật khẩu qua edge chưa thử |
| Sự kiện, vé, tài chính, casting | Suite và audit hiện hữu | Suite và audit hiện hữu | Thanh toán giả lập gián đoạn, email và file thu qua VPC chưa thử |
| Nhắn tin, AI | DB và bộ dữ liệu gốc | Đối soát DB, giải mã và AI mock | Chat polling được đo ở mạng local, chưa kiểm session thật qua edge |
| Camera, micro, phòng luyện đàn | Giao diện V7.3 | 18 preview audio đã kiểm | Camera trước/sau và micro điện thoại vật lý chưa thử |
| UI | 440 quan sát | 440 quan sát | Sửa phạm vi nhóm nút RSVP, desktop giữ nguyên bố cục |

## Kiểm tra xuyên Tunnel

Origin Django thử nghiệm dùng Waitress, route giới hạn cho kiểm thử, session ký bằng khóa ngẫu nhiên và dữ liệu tạm. Playwright nhận hai cookie Secure, Host và HTTPS đúng, query lặp được bảo toàn. IP giả trong X-Forwarded-For bị thay thế. POST thiếu CSRF trả 403. POST có CSRF, session, Authorization và tệp multipart hợp lệ trả 201. Client urllib mặc định nhận 403 từ edge, chưa xác định nguyên nhân riêng cho client này. Đã đưa fixture ban đầu trở lại sau kiểm thử.

Trong Chromium mới, điều hướng tới đường dẫn sự kiện giả lập trả 503. Khi bỏ bảo trì, GET /health/ trả 200, trình duyệt tự mở lại đúng đường dẫn và query, nhận 200. Chuỗi gồm ba GET. Khi dừng có chủ đích, gọi Boot thủ công vẫn giữ trạng thái Offline. Sau hai lệnh bật và một lệnh khởi động lại, chỉ có một listener trên mỗi cổng 19873 và 19874.

## GitHub Actions

[Lượt chạy trên 08849da](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/51025415101) xác nhận sửa lỗi tràn 39px mà [CI trên f4eaf32](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/51006093867) ghi nhận ở cả hai tùy chọn theme. Playwright đạt 440 lượt, 0 tràn ngang trên 2px. Docker build và SQLite đạt, SQLite chạy 882 test, bỏ qua 37. Job MySQL/Redis dừng tại pip-audit với duy nhất CVE-2026-137940.

Ảnh và log thực tế được lưu ngoài repository trong thư mục QA trên máy chủ dự án.
