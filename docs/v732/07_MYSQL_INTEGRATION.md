# MySQL staging

| Profile | Quyền và kho dữ liệu | Phép thử thực tế |
|---|---|---|
| MYSQL REHEARSAL | Bản phục hồi trên EFS, account v732_read chỉ SELECT trên schema clone. Tài khoản migrate riêng có quyền trong đúng schema. | Qua ORM đã đọc đủ 6 sự kiện, 55 tri thức, 3 tin sau migration. |
| MYSQL QA | Schema v732_qa, bộ seed smoke tổng hợp. Tài khoản QA chỉ có quyền trên QA và DB đánh giá tổng hợp. | Ghi, đọc lại, hủy vé, kiểm tra chat và Waitress /health/. |
| AI evaluation | kmg_ai11_eval trên cùng instance cách ly. Bộ đánh giá bọc transaction rồi rollback. | Sau mỗi cấu hình còn 0 user và 0 knowledge. |

Hai profile có media, private_vault và static dưới thư mục schema, Redis riêng dùng port 19932, DB 1, tiền tố cache gắn schema. Bí mật QA và khóa dữ liệu clone nằm ở EFS ngoài Git. Các phép kiểm kết hợp engine, tên schema thực, UUID, @@port, @@bind_address, @@datadir, đường dẫn storage, Redis PING và tcp_port. Khi bật web chỉ nhận profile QA. Launcher ghim phiên bản và venv trước khi phục vụ HTTP.

Loopback HTTP phục vụ thiết bị trên máy. Cookie phiên và CSRF có tên dành riêng cho QA. Email locmem, SMS console, AI mock, chức năng thanh toán chỉ kiểm tra bằng dữ liệu tổng hợp. Không có launcher scheduler trong profile này. Staging SQLite, nhiệm vụ Windows production và Tunnel fixture vẫn thuộc các quy trình riêng. [Settings](../../config/settings_v732_mysql_staging.py) · [kiểm tra runtime](../../deployment/v732/check_runtime.py)
