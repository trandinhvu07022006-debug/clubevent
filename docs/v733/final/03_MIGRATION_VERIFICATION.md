# Diễn tập 11 migration

Đích duy nhất là clone phục hồi, MySQL 18932. Đã chạy check, showmigrations, migrate --plan, makemigrations --check --dry-run, migrate --noinput và kiểm tra lại kế hoạch. Từ 71 lên 82, không còn pending. Đã đối chiếu tập tên migration thực với chênh lệch trong bảng lịch sử.

| Migration theo thứ tự | Tác động | Clone | Production |
| --- | --- | --- | --- |
| evaluations.0003_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| finance.0004_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| finance.0005_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| notifications.0007_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| organization.0002_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| operations.0003_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| operations.0004_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| organization.0003_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| programs.0002_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| programs.0003_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| social.0002_chat_delivery | Thêm 2 cột nullable và 1 unique index | VERIFIED | WAITING FOR APPROVAL |


social_chatmessage giữ nguyên khóa, người gửi, conversation và ciphertext của ba tin cũ. client_nonce và edited_at đều NULL ở 3/3. Không tự tạo nonce lịch sử. chat_send_once duy nhất theo thứ tự sender_id, conversation_id, client_nonce. Chỉ tin mới mang cùng nonce trong cùng phạm vi được chống trùng bằng ràng buộc này. Kiểm thử gửi lại trên QA riêng. Không cần xoay khóa.

Đã chạy kiểm tra hình dạng schema QA và test chặn DDL thiếu thành phần. Chưa cố ý cắt điện khi DDL đang chạy. Nếu phiên migration đứt, đóng ghi, so schema vật lý với django_migrations và bản diễn tập. Không chạy tiếp mù, không đánh dấu giả đã áp dụng. Dừng khi lệch, giữ hiện trạng để đối chiếu rồi khôi phục bản song song theo [16_CUTOVER_AND_ROLLBACK](16_CUTOVER_AND_ROLLBACK.md).

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
