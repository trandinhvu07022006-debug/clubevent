# Tối ưu truy vấn

1. **Hộp thư.** Lấy mã tin cuối và mã người gửi bằng hai truy vấn con giới hạn một dòng theo hội thoại trong truy vấn membership. Giữ cùng thứ tự theo conversation, phạm vi membership, người gửi và quy tắc last_read_message_id. Đối chiếu hash của danh sách kết quả và query count giữa baseline và candidate.
2. **workspace_home.** Đếm tài liệu chưa lưu trữ bằng cùng kiểm tra VIEW của Vault. Truy vấn chỉ đọc cột phục vụ đếm, bỏ dựng dữ liệu phiên bản/kỹ năng và đánh giá quyền DOWNLOAD/MANAGE vốn dành cho màn hình danh sách. Test so sánh số đếm với danh sách Vault cho Chủ nhiệm, thành viên và Cố vấn.

Bằng chứng định lượng medium lấy từ phép đối chiếu trước/sau. [Kết quả tải](LOAD_TEST_REPORT.md)
