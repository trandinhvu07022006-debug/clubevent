# Chọn đúng phiên bản khi chạy

| Loại | Mốc |
|---|---|
| Bản phát hành làm mốc đối chiếu | origin/main f4eaf32, V7.3. Chưa xác nhận điều kiện phát hành lại trong đợt này. |
| Nền có cải tiến Cloudflare | 6824e2c |
| Phát triển V7.3.1 | fix/kmg-v7.3.1-stability. Xác định SHA bàn giao bằng git rev-parse HEAD trong kmg-v731. |
| Production đang chạy | kmg-main 5352430, Waitress 127.0.0.1:8080, PID 26100 khi kiểm tra, kmg_windows_settings, MySQL. |

**Cảnh báo**. Mở cổng 8080 sẽ thấy phiên bản cũ hơn V7.3. Không thay đổi task logon KMG-Production-web, chưa có scheduler. Trình chạy Windows dùng pythonw của venv trong checkout clubevent, runtime.py và packages tại LOCALAPPDATA/KMG/production-windows, STATIC_ROOT trong runtime. Đã rà shortcut liên quan tại Desktop người dùng, Desktop chung và Startup, không tìm thấy launcher liên quan tại đó. Không suy rộng sang mọi thư mục.

chay-thu.bat dùng thư mục chứa file, có thể tạo venv và gọi runserver. chay-pilot-local.bat dùng cấu hình pilot. Các BAT 01–08 trong deployment/windows điều khiển staging Cloudflare, backup và rollback. Không dùng chúng để nhận diện bản vá. Service worker /sw.js trả no-cache, precache shell và push, không có trình xử lý fetch phục vụ bản cũ. CSS/JS đã đổi tham số phiên bản cho tài nguyên sửa. Dùng profile trình duyệt mới để xác minh.

## Staging nội bộ

Từ worktree sạch D:\clubevent\kmg-v731, dùng venv dự án kèm các package QA đã xác minh. Truyền SHA 40 ký tự của bản muốn thử từ biên bản bàn giao. Có thể chạy lệnh sau với biến $sha đặt rõ từ biên bản.

```powershell
& ..\clubevent\venv\Scripts\python.exe -B deployment/v731/staging.py --sha $sha
```

[Launcher](../../deployment/v731/staging.py) từ chối branch khác, SHA sai hoặc trạng thái Git chưa sạch. Dùng Waitress nội bộ 127.0.0.1:19881, config.settings_test, SQLite tạm, LocMem và AI mock. Chẩn đoán version, branch, SHA, thời điểm commit, working directory, interpreter, static, cổng, PID, settings và engine chỉ in ở terminal. Không có build time riêng, không pull. Dừng bằng Ctrl+C trong terminal chạy nó. Không gắn Tunnel vào server QA này.

Khi được phê duyệt riêng, chuẩn bị release bất biến theo SHA đã qua CI và review, snapshot mới, diễn tập migration trên clone và collectstatic vào thư mục release riêng. Thử health, quyền, chat và vé ở cổng cách ly, lên lịch chuyển có khả năng quay lại bản trước. Không chạy git pull tự động trên production.
