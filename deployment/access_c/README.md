# Django và Worker demo KMG

Thư mục này chứa mã Worker, danh sách route, chính sách truy cập, cấu hình Django, WSGI và lựa chọn runtime. Dùng Python của dự án và thêm thư mục này vào PYTHONPATH cùng với gốc checkout. Chạy serve_c.py từ gốc worktree sạch. KMG_ACCESS_C=demo, KMG_V7364_QA=1, KMG_DEMO_PROFILE=qa và KMG_RELEASE_SHA là SHA đầy đủ đã duyệt. Kiểm tra lại Git HEAD trước khi chạy.

Hồ sơ qa dùng thư mục full-demo-kmg-66-qa trong LOCALAPPDATA/KMG, origin loopback 19870, Redis 19972 và schema MySQL kmg_qa66_ trên cổng 18951. Hồ sơ online dùng full-demo-kmg-66-online, 19869, 19973 và schema kmg_demo66_. Cấp riêng thông tin xác thực DB, marker Redis, khóa ứng dụng và các thư mục media, vault, mail, static, logs theo deployment/full_demo/environment.py. Dùng Wrangler với binding FULL_APP trỏ VPC Service đã xác minh; hostname công khai là kmg.vudz.workers.dev.

Email mặc định dùng hộp thư tệp. Để bật Gmail trong phiên được phép, đặt KMG_GMAIL_ACCEPTANCE=1, KMG_GMAIL_SENDER, KMG_GMAIL_RECIPIENTS và KMG_GMAIL_APP_PASSWORD từ cấu hình riêng. Bộ đếm SQLite trong checkpoint-v7365 dùng chung giữa QA và online, tối đa năm lượt thử thực. Email tài khoản tổng hợp kết thúc bằng @example.invalid dùng hộp thư tệp. Chỉ đặt payment-recipient.json trong HOME sau khi đối chiếu QR và tên người nhận.

Khôi phục bằng phiên bản Worker và VPC Service của bản chạy đã xác minh trong biên bản triển khai. Các secret nằm ngoài Git.

