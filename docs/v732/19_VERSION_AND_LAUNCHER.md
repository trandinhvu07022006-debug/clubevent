# Mở đúng V7.3.2 trên máy Windows

Dùng bộ lệnh dưới đây trong `D:\clubevent\kmg-v732\deployment\v732`. URL QA là http://127.0.0.1:19832/. URL xác minh là http://127.0.0.1:19832/__kmg_version__/.

| Tệp | Tác dụng |
|---|---|
| [01-KHOI-DONG-KMG-QA.bat](../../deployment/v732/01-KHOI-DONG-KMG-QA.bat) | Bật dịch vụ MySQL và Redis QA còn thiếu, kiểm tra branch, SHA đã chọn và Git sạch, truy vấn database, kiểm tra migration, thu thập và so byte static, xác nhận Waitress và health. |
| [02-MO-KMG-QA.bat](../../deployment/v732/02-MO-KMG-QA.bat) | Xác minh danh tính listener và health rồi mở đúng URL QA trên trình duyệt. |
| [03-KIEM-TRA-PHIEN-BAN.bat](../../deployment/v732/03-KIEM-TRA-PHIEN-BAN.bat) | In profile, SHA, PID, port, AI, trạng thái static và health. |
| [04-KIEM-TRA-MYSQL.bat](../../deployment/v732/04-KIEM-TRA-MYSQL.bat) | Kiểm tra MySQL/Redis thật qua Django và migration graph. |
| [05-DUNG-KMG-QA.bat](../../deployment/v732/05-DUNG-KMG-QA.bat) | Dừng Waitress khi PID, command line, SHA và phản hồi HTTP đúng. DB và Redis tiếp tục ở loopback để giữ môi trường đối soát. |

File `D:\clubevent\kmg-v732-qa\release.sha` chứa SHA 40 ký tự được chọn, backup.txt chọn vùng EFS của instance. Hai tệp này được chuẩn bị ngoài Git trên máy bàn giao. Launcher không pull. Để chủ động chọn SHA khác sau review, dừng QA bằng pin cũ, đối chiếu checkout sạch và đặt pin bằng SHA đầy đủ đã duyệt rồi mới khởi động. Chỉ lấy SHA từ nhánh nghiệm thu đã xác minh.

Đã dừng và khởi động lại QA theo PID của launcher. Kiểm chứng 250 tài nguyên static với finder của Django, JS chat đối chiếu checksum tại runtime, /health/ đọc DB và ghi/đọc/xóa probe trên Redis riêng. Đã thử các profile sai đường dẫn media, vault, cache prefix và AI đều bị từ chối. Cổng 8080 thuộc runtime production 5352430. Cổng 19881 là staging SQLite V7.3.1. Khi chuyển máy, cần chuẩn bị lại các dependency Windows, instance và chứng chỉ EFS trước khi dùng đường dẫn này.
