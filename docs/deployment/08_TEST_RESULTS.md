# Kết quả kiểm thử ngày 22/12/2026

| Hạng mục | Trạng thái | Bằng chứng | Ghi chú |
|---|---|---|---|
| Django, migration, pip check | PASS | System check, makemigrations --check --dry-run và pip check thành công | Dùng venv dự án |
| Django check --deploy | PASS | Không cảnh báo với cấu hình production giả lập | Chưa áp dụng vào runtime |
| SQLite | PASS | 882 test, 38 skip | DB/cache cách ly |
| MySQL 8.4.13 và Redis riêng | PASS | 882 test, 3 skip | Instance dùng riêng cho suite |
| AI | PASS | 38/38 dev, 22/22 holdout, 50/50 blind, RAG 13/13 và 8/8, PII 6/6 | Mock |
| Worker | PASS | 5 test Node, multipart, cookie kép, HTTP errors, redirects, mất kết nối, POST | Không tự gửi lại thao tác ghi |
| Chromium V7.3 local | PASS | 440 quan sát trước, 440 sau, 0 hard failure, 0 overflow trên 2px | Đã kiểm tra audio 18 mẫu. Log CI cũ tái hiện 39px ở hai theme. Máy này chưa thấy lỗi trước sửa |
| Trang offline HTTPS | PASS | 320×640, 360×800, 390×844, 430×932, 1366×768, 1440×900, 1920×1080 | Context mới, 503, chiều rộng tràn 0px |
| Lockfile audit | FAIL | Trước sửa 58 phát hiện trên 2 package. Sau sửa còn CVE-2026-137940 | Giữ pip-audit bật |

| Tình huống | Trạng thái | Bằng chứng | Phạm vi |
|---|---|---|---|
| TEST-01, 04–07, 17, 19 | PASS | HTTPS 200, offline HTML và JSON 503 khi dừng fixture hoặc connector, cùng URL sau restart | Staging |
| TEST-02, 03, 08–13, 15 | NOT TESTED | Chưa khóa, tắt màn hình, đổi mạng, reboot hoặc tắt laptop thật trong đợt này | 4G/5G tới fixture online đã được chủ dự án xác nhận |
| TEST-14 | NOT TESTED | Unit test đếm một lần gọi POST khi mất kết nối | Chưa diễn tập commit vé/thanh toán thật trên DB staging xuyên Tunnel |
| TEST-16 | PASS | 128 bảng khớp trước/sau | Không ghi nghiệp vụ thật |
| TEST-18, 20 | NOT TESTED | Luồng phân quyền có test local, đường dẫn fixture qua proxy đã thử | Chưa chạy V7.3 đầy đủ xuyên Tunnel |

| Nhóm chức năng V7.3 | Trước | Sau | Giới hạn |
|---|---|---|---|
| Tài khoản và CLB | Audit local | Audit local | Đăng nhập nhiều vai trò và điều hướng được kiểm, quên mật khẩu qua edge chưa thử |
| Sự kiện, vé, tài chính, casting | Suite và audit hiện hữu | Suite và audit hiện hữu | Thanh toán giả lập gián đoạn, email và file thu qua VPC chưa thử |
| Nhắn tin, AI | DB và bộ dữ liệu gốc | Đối soát DB, giải mã và AI mock | Chat polling được đo ở mạng local, chưa kiểm session thật qua edge |
| Camera, micro, phòng luyện đàn | Giao diện V7.3 | 18 preview audio đã kiểm | Camera trước/sau và micro điện thoại vật lý chưa thử |
| UI | 440 quan sát | 440 quan sát | Sửa phạm vi nhóm nút RSVP, desktop giữ nguyên bố cục |

Ảnh và log thực tế được lưu ngoài repository trong thư mục QA trên máy chủ dự án.