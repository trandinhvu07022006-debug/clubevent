# Gửi email và Worker của địa chỉ công khai cũ

| Tệp | Việc |
|---|---|
| `public_mail.py` | Gửi email tài khoản (OTP, đặt lại mật khẩu) khi `KMG_EMAIL_MODE=public`; `accounts` đang gọi tệp này |
| `gmail.py`, `local_mail.py` | Gửi qua Gmail trong phiên nghiệm thu và đọc mật khẩu ứng dụng đã mã hóa trên máy |
| `policy_c.py` | Chặn các thao tác không cho phép trên bản công khai |
| `worker.mjs`, `routes.json` | Worker của `https://kmg.vudz.workers.dev` |

Chế độ email mặc định là hạn chế. Chế độ `public` chỉ gửi email của lượt xác thực hoặc đặt lại mật khẩu đang chờ, và chặn thông báo thường. Không xóa sổ đếm lượt gửi khi khởi động lại.

Mật khẩu ứng dụng, khóa và danh sách hộp thư nằm ngoài Git.

Địa chỉ cũ vẫn chạy bản V7.3.6 từ thư mục mã riêng, mở bằng `trinh-dien/START_KMG_LINK_CU.bat`.
