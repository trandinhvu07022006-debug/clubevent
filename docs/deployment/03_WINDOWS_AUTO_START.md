# Khởi động Windows

Tác vụ KMG-Production-web hiện kích hoạt bằng LogonTrigger. Launcher có khóa theo thành phần để tránh trùng và thử khởi động lại có giới hạn. Chủ dự án yêu cầu giữ Windows hiện tại, chờ CI trước khi đổi auto-start. Startup, sleep, Firewall, Defender, Update và BIOS giữ cấu hình đang vận hành.

Sau khi duyệt cutover, chuẩn bị launcher trỏ tới một release bất biến đã kiểm SHA, file cấu hình riêng, tài khoản Windows tối thiểu có quyền đọc ứng dụng, EFS và credential được cấp cho đúng identity. Xuất XML tác vụ cũ và powercfg /query trước thay đổi. Dùng trigger AtStartup, chạy kể cả khi chưa login, một instance, phục hồi có backoff và cờ dừng chủ động. Kiểm Redis/MySQL, chạy web, xác nhận readiness, rồi mới khởi chạy scheduler và connector. Không đưa migrate, seed hay git pull vào startup.

Với staging, control.ps1 -Action Boot đọc cờ dừng/bảo trì. Trước khi gắn vào tác vụ cần kiểm tra Windows Credential Manager/DPAPI và quyền file dưới chính identity chạy tác vụ. Mất điện, đóng nắp, sleep, khóa màn hình và tắt màn hình là các ca độc lập. Chỉ đổi sleep khi cắm sạc nếu được duyệt, giữ chế độ pin và giới hạn nhiệt.