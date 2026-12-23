# Bảo mật ứng dụng và phụ thuộc

## FAILED • Pillow

Pillow là phụ thuộc trực tiếp từ requirements.txt (>=13.0.0), pin 13.0.0 trong requirements.lock.txt. Metadata của qrcode cũng tham chiếu Pillow khi dùng hỗ trợ ảnh. Python 3.14, Django 5.2.20 tại máy này. pip check đạt. pip-audit môi trường và pip-audit --disable-pip --no-deps -r requirements.lock.txt đều báo CVE-2026-137940. Không bỏ qua CVE, đổi hash hay cài bản ngoài luồng.

Đối chiếu [thông báo nhà phát triển](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9), [OSV](https://osv.dev/vulnerability/GHSA-rr9w-vmjp-9cg9), [PyPI](https://pypi.org/project/pillow/) và [ghi chú phát hành](https://pillow.readthedocs.io/en/stable/releasenotes/index.html). Tại thời điểm kiểm tra 24/12, chỉ mục truy vấn trả về 13.0.0, chưa có 13.1.0 để kiểm tương thích. Nguy cơ SIGFPE khi ImageMath chia hoặc lấy dư trên ảnh số nguyên mode I. Không thấy ứng dụng gọi ImageMath trực tiếp. Điều này không loại trừ rủi ro từ thư viện gián tiếp. Tránh xử lý biểu thức tùy ý, kiểm định dạng và kích thước, giới hạn tài nguyên tiến trình ảnh. Chờ bản ổn định đã vá, kiểm Python của CI và Windows, cập nhật khóa và hash, chạy lại hai audit, suite, QR và ảnh trước khi xét phát hành.

QA đã thử avatar 1024×640 xuống 400×250 và từ chối ảnh lỗi. In trang vé QR của chủ vé tổng hợp thành PDF bằng Chrome cô lập mạng ngoài, 58.237 byte. Đây là kiểm tra in trình duyệt. Poster, ảnh sự kiện, tệp chat, Coach và CV xem suite và [thiết bị](11_CAMERA_MICROPHONE.md). Chưa kiểm bất cứ wheel đã vá nào.

## Máy chủ và quyền tối thiểu

MySQL 8.4.13 mở wildcard trên 3306 và X Protocol 33060. Ba profile Windows Firewall bật. Chỉ quan sát client cục bộ tại thời điểm đọc. Chưa xác nhận khả năng kết nối từ LAN. Ứng dụng có ALL PRIVILEGES trên 5 schema. Đề nghị kiểm kê client, thu hẹp bind về loopback nếu phù hợp, tắt X Protocol nếu không dùng, kiểm lại inbound và thử từ ngoài sau phê duyệt. Giữ nguyên service, firewall, tài khoản và ACL.

| Phạm vi | Đề xuất giới hạn |
| --- | --- |
| Runtime | SELECT, INSERT, UPDATE, DELETE chỉ trên schema ứng dụng |
| Migration | Tài khoản tạm, chỉ thêm các quyền DDL và index theo plan, thu hồi sau cửa sổ |
| Backup | Đọc snapshot nhất quán, SHOW VIEW và TRIGGER khi cần, lưu EFS, giữ bản khóa phục hồi tách biệt |
| Rehearsal | SELECT cho đối soát, tách hẳn tài khoản phục hồi và DDL ở clone |
| QA | Chỉ schema tổng hợp và test, không cấp quyền sản xuất hay clone chứa bản sao thật |
| Development | Chỉ DB cá nhân, không dùng thông tin kết nối thật |

Redis sản xuất và QA dùng instance và DB khác nhau. Suite MySQL chạy Redis tạm thứ ba, không flush cache dùng chung. Kiểm tra HTTPS mô phỏng bằng khóa ngẫu nhiên trong bộ nhớ và host .invalid. check --deploy --fail-level WARNING đạt, DEBUG tắt, ALLOWED_HOSTS và CSRF theo host thử, cookie phiên Secure và HttpOnly, CSRF Secure, không tin proxy tùy ý. Đây chưa phải xác thực proxy, session hay TLS trên host thật. Kiểm tra tải media, vault, chat, nội bộ và phạm vi AI ở [ma trận](05_ROUTE_730_ACCEPTANCE.md) và [AI](06_AI_411_COMPARISON.md). Cần kiểm lại quyền sau khi thu hẹp grant và khi có origin được phê duyệt.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
