# Xác định đúng website và nguồn dữ liệu

| Môi trường | Điểm nhận diện | Kết luận |
|---|---|---|
| PROD hiện hữu | 127.0.0.1 cổng 8080, mã 535243051621dced0fcb99770481b3f82486b5da | Bản đang dùng khác V7.3.3. Chỉ đọc |
| QA trước | 19832, V7.3.2 | Giữ nguyên |
| QA mới | 19833, MYSQL QA, MySQL 18932, Redis 19932/1 | Waitress loopback, AI mock, dữ liệu tổng hợp |
| REHEARSAL | Schema mới phục hồi từ backup ở 18932 | Tách QA theo schema, tách PROD theo cả UUID và datadir. Không công khai |
| DEV/test | settings_test | SQLite chỉ dùng cho suite riêng |

MySQL đang vận hành ở 3306, 8.4.13, 128 bảng InnoDB, utf8mb4, utf8mb4_0900_ai_ci, SYSTEM theo SE Asia Standard Time. Redis hiện hữu dùng cổng 16379. Nhãn Git và giao diện không đủ xác định bản đang phục vụ. Dùng kiểm tra PID, SHA, profile, migration, MySQL, Redis và tệp tĩnh của [launcher](16_WINDOWS_LAUNCHER.md). Trang danh sách chỉ lọc show sắp diễn có thể che lịch sử dù bản ghi còn nguyên. Không kết luận thiếu dữ liệu từ màn hình trống.
