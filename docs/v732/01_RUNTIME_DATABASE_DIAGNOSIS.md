# Chẩn đoán runtime và database

| Đích | Phép kiểm tra | Kết quả |
|---|---|---|
| 8080 | PID listener, script khởi chạy, SHA checkout, Django ORM khởi tạo theo chính phần cấu hình runtime.py, SELECT DATABASE(), @@port, version(), ORM count | Waitress cục bộ, kmg-main 5352430, kmg_windows_settings, django.db.backends.mysql, clubevent:3306, 8.4.13, 128 bảng, 71 migration |
| 19881 | Bản ghi khởi chạy, PID và listener lúc 01h | 704eb19, config.settings_test, SQLite tạm, LocMem và mock. Khi kiểm tra lại buổi trưa cổng đã dừng. |
| 19832 | HTTP version, /health/, ORM và Redis ping | V7.3.2 MySQL QA, v732_qa trên 18932, Redis riêng 19932/1 |
| 18932 | Hai tài khoản clone và QA có phạm vi schema khác nhau | Một instance MySQL mới dùng datadir EFS, UUID khác production. Clone dùng tài khoản SELECT khi đọc. |

Tại thời điểm khảo sát ban đầu có 3 cổng classic MySQL đang lắng nghe (3306, 18997, 58955). 33060 là giao thức X trên cùng PID 3306. Danh sách tiến trình chứa cả tiến trình cha/con. Trong instance production thấy ba schema ứng dụng clubevent, kmg_dev, kmg_staging. Các bản preview ở 8843–8844 có script riêng. Khi kiểm tra lại buổi trưa production ở PID 16836. PID có thể đổi khi Windows khởi động lại.

Qua ORM của cấu hình production đã đếm 6 show, 4 vé, 55 tri thức, 3 tin. Redis production 7.2.16 chỉ mục 0 có PING. AI production cấu hình Gemini và có credential, chưa gửi câu hỏi thực. Music Coach bật. STATIC_ROOT là staticfiles trong runtime Windows. Media và vault trỏ về checkout dữ liệu clubevent. Các đường dẫn QA trỏ về thư mục clone riêng.

Tác vụ KMG-Production-web mở runtime cũ theo cấu hình chủ dự án đang dùng. Cổng 19881 mở bản QA tổng hợp khác hẳn dữ liệu 8080. Chưa có bằng chứng trỏ nhầm vault hay sai schema trên 8080. 11 migration còn chờ ở production. Sáu show đều quá hạn và hai show chỉ dành cho nội bộ. Một trang lọc sự kiện sắp tới hoặc tài khoản khách có thể thấy ít show hơn số dòng trong bảng. Phạm vi kiểm kê 21 SQLite có dữ liệu trong thư mục dự án và runtime KMG, đã bỏ qua profile trình duyệt và thư viện.

Hai phản hồi HTTP tại cổng 8080 cho js/experience.js và js/music_coach.js khớp từng byte với cả nguồn và static đã collect của bản Windows cũ. Tác vụ Windows sau khởi động lại vẫn chạy bản 5352430.
