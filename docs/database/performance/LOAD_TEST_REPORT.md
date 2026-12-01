# Kiểm thử tải

Đo 10, 25, 50 và 100 virtual users trên Django request inbox. Dùng tối đa 16 worker thật, mỗi worker mở kết nối theo vòng đời request. Virtual users chia sẻ một tài khoản fixture thành viên để đọc cùng workload. Ba lượt cho mỗi mức, warm-up từng worker và barrier đồng bộ trước khi đo, timeout DB/HTTP theo cấu hình thử nghiệm. Thống kê theo từng lượt giữ riêng trong artifact CI.

HTTP loopback chỉ phát request tuần tự tới trang sự kiện để kiểm tra lớp mạng. Service và Django request đo nội bộ với bộ đếm SQL. Hạ tầng staging riêng qua reverse proxy và mức 200 cần một lượt đo chuyên dụng đủ tài nguyên.
