# Hiện trạng ngày 22/12/2026

| Hạng mục | Trạng thái | Bằng chứng | Ghi chú |
|---|---|---|---|
| Mã V7.3 được duyệt | PASS | origin/main tại f4eaf32abc870b60f5cd400b2a3751d702334068 sau fetch | Checkout release sạch |
| Runtime Windows | FAIL | PID nghe loopback 8080 chạy runtime.py web, release_config.CODE trỏ kmg-main, HEAD 5352430 | Bản snapshot V7.3 nằm riêng. Tác vụ logon vẫn khởi động bản cũ |
| Dữ liệu | PASS | MySQL 8.4.13, schema clubevent, cổng 3306, 128 bảng | Danh sách COUNT từng bảng nằm trong bản sao EFS ngoài Git |
| Cache | PASS | Redis PING thành công tại loopback 16379 | Redis được runtime quản lý riêng |
| Web nội bộ | PASS | Waitress, /health/ trả 200 | Cổng 8843 và 8844 thuộc tiến trình preview riêng |
| Scheduler | FAIL | Không thấy tác vụ hoặc tiến trình runtime.py scheduler | Phải duyệt trước khi bật lên vì có công việc nghiệp vụ thật |

Git worktree triển khai tách riêng khỏi checkout phát triển có thay đổi chưa commit. Python venv 3.14.7, Django trong venv cơ sở 5.2.17, lớp packages của runtime cung cấp Django 5.2.20, Waitress 3.0.2 và Pillow 13.0.0. MySQL nghe trên địa chỉ wildcard ở cổng 3306 và 33060. Cần xác nhận phạm vi mạng thực tế và khách hàng MySQL khác trước khi thay binding.

Máy i5-12500H. Mẫu đầu có 3.039.020 KiB RAM trống, CPU 59%, ổ C còn khoảng 95,9 GiB và D còn 165,8 GiB. Mẫu sau có 4.244.648 KiB RAM trống, CPU 38%. GPU NVIDIA ở hai lần đo là 2% và 13%. Đây là số toàn máy trong phiên làm việc, chưa đo chi phí tăng thêm riêng của KMG.