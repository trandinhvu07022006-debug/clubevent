# Django và Worker demo KMG

Thư mục này chứa mã Worker, danh sách route, chính sách truy cập, cấu hình Django, WSGI và lựa chọn runtime. Dùng Python của dự án và thêm thư mục này vào PYTHONPATH cùng với gốc checkout. Chạy serve_c.py từ gốc worktree sạch. KMG_ACCESS_C=demo, KMG_V7364_QA=1, KMG_DEMO_PROFILE=qa và KMG_RELEASE_SHA là SHA đầy đủ đã duyệt. Kiểm tra lại Git HEAD trước khi chạy.

Hồ sơ qa dùng thư mục full-demo-kmg-67-qa trong LOCALAPPDATA/KMG, origin loopback 19871, Redis 19974 và schema MySQL kmg_qa67_ trên cổng 18951. Hồ sơ online dùng full-demo-kmg-c, 19867, 19969 và schema kmg_qa64_c_. Cấp riêng thông tin xác thực DB, marker Redis, khóa ứng dụng và các thư mục media, vault, mail, static, logs theo deployment/full_demo/environment.py. Dùng Wrangler với binding FULL_APP trỏ VPC Service đã xác minh; hostname công khai là kmg.vudz.workers.dev.

Email mặc định dùng hộp thư tệp. Để bật Gmail trong phiên được phép, đặt KMG_GMAIL_ACCEPTANCE=1, KMG_GMAIL_SENDER, KMG_GMAIL_RECIPIENTS và KMG_GMAIL_APP_PASSWORD từ cấu hình riêng. Bộ đếm SQLite trong checkpoint-v7365 dùng chung giữa QA và online, tối đa năm lượt thử thực. Email tài khoản tổng hợp kết thúc bằng @example.invalid dùng hộp thư tệp. Chỉ đặt payment-recipient.json trong HOME sau khi đối chiếu QR và tên người nhận.

Khôi phục bằng phiên bản Worker và VPC Service của bản chạy đã xác minh trong biên bản triển khai. Các secret nằm ngoài Git.


V7.3.6.6 dùng lại dữ liệu demo C khi đặt KMG_DEMO_PROFILE=online. Kiểm tra marker KMG_C_DEMO và SHA trước khi chuyển. Khôi phục bằng cách dừng đúng tiến trình 19867, mở MO_KMG_ONLINE.cmd của V7364 và khôi phục phiên bản Worker đã ghi trước khi chuyển. Không cần thay đổi schema.

## V7368

KMG_EMAIL_MODE defaults to restricted. The former five-message acceptance ledger is only used in restricted mode.
Set mock for synthetic local QA. Public requires the online profile and validated DPAPI. Account mail uses only
the active challenge or a Django recovery token. Generic notifications are blocked. The independent SQLite
rolling ledger is private to the demo host. Creating public-mail.paused in the online runtime suspends delivery.
Do not remove the ledger on restart. Back up the existing runtime before changing versions.
