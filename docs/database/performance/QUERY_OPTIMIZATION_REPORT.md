# Tối ưu truy vấn

1. **Hộp thư.** Gom MAX(id) theo các hội thoại còn membership và lấy người gửi theo khóa chính của mỗi tin cuối. MySQL dùng covering index skip scan trên idx_chat_msg_conv_id. Giữ cùng thứ tự theo conversation, phạm vi membership, người gửi và quy tắc last_read_message_id. Đối chiếu hash của danh sách kết quả và query count giữa baseline và candidate.
2. **workspace_home.** Đếm tài liệu chưa lưu trữ bằng cùng kiểm tra VIEW của Vault. Truy vấn chỉ đọc cột phục vụ đếm, bỏ dựng dữ liệu phiên bản/kỹ năng và đánh giá quyền DOWNLOAD/MANAGE vốn dành cho màn hình danh sách. Test so sánh số đếm với danh sách Vault cho Chủ nhiệm, thành viên và Cố vấn.

Trên phép đo service medium Windows gồm 29 hội thoại, có một hội thoại 4.000 tin, bản cuối giảm 32 xuống 5 truy vấn và P95 27,72 xuống 10,36 ms. Tổng rows examined trong 24 mẫu là 10.111 và 10.118. Bản thử subquery tương quan trước đó đọc hơn 40 lần số dòng nên đã thay thế. CI giữ ngưỡng rows examined cho cùng phép đo. [Kết quả tải](LOAD_TEST_REPORT.md)
