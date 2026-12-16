# Rollback lô nhập liệu kiểm thử

1. Đọc mã lỗi, số dòng và trường trong báo cáo. Dòng 0 chỉ lỗi toàn lô hoặc cấu hình, dòng 1 chỉ lỗi header.
2. Nếu lỗi xảy ra khi thực thi, kiểm tra `created=0` và `updated=0`, cùng `attempted` và `rolled_back`. `rolled_back` đếm các dòng đã ghi xong trước lỗi. Dòng lỗi có thể đã ghi dở và cũng bị rollback trong cùng transaction.
3. Đối chiếu nội dung với fingerprint môi trường kiểm thử trước khi làm lại. Khoảng trống AUTO_INCREMENT trên MySQL có thể xuất hiện khi rollback.
4. Sửa nguồn tổng hợp hoặc cấu hình đích theo lỗi đã xác định, chạy dry-run và duyệt token mới. Đích, schema hoặc nguồn thay đổi yêu cầu phê duyệt lại.

Bài diễn tập phục hồi trên DB riêng dùng snapshot/backup hiện có của SQL-TASK-01 khi cần kiểm tra sự cố hạ tầng. [Hướng dẫn phục hồi SQL](../SQL_ROLLBACK_GUIDE.md)
