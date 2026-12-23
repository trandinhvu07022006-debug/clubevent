# Rollback và bảo toàn dữ liệu phát sinh

Ghi mốc cuối cùng còn đúng và thời điểm mở lại chức năng ghi. Duy trì hai đích độc lập để so sánh. Mọi thao tác ở production cần chủ dự án phê duyệt. Có sẵn bản diễn tập phục hồi sang schema thứ hai với 128 bảng và 3 tin đọc được.

| Tình huống | Hành động trong cửa sổ được duyệt | Bằng chứng trước khi mở lại |
|---|---|---|
| DDL dừng giữa chừng | Tạm ngừng ghi, chụp snapshot cả đích lỗi và recorder. Đọc SHOW CREATE TABLE/SHOW INDEX, xác định ALTER đã áp dụng. Diễn tập sửa tiếp hoặc chuyển sang clone đã phục hồi. | Graph, schema, FK/index và nội dung từng bảng khớp. Tránh fake migration, reverse xóa nonce hoặc dựa vào rollback transaction cho DDL. |
| Waitress không chạy, sai commit/static | Trả launcher và static về immutable release còn tốt. Giữ hai cột nullable và index mới nếu tương thích khi chạy code cũ. | Đúng version và byte static, health, đăng nhập, session, cookie, CSRF. |
| Sai DB, mất quyền hoặc không đăng nhập | Dừng đúng listener mới, giữ nguyên dữ liệu, xác định lại UUID/schema, cache index, keys và permission. | So tài khoản và quyền ở clone, cả đường cho phép lẫn từ chối. |
| Chat lỗi hoặc giải mã thất bại | Bảo vệ bản mã, khóa, version và backup EFS. Kiểm unwrap/decrypt trong vùng riêng và so sender/room/nonce. | Đủ số tin, dữ liệu đọc được và retry tạo một tin. |
| Mất show/vé, sai số tiền | Khóa thao tác liên quan theo phê duyệt. Snapshot trạng thái lỗi. So khóa nghiệp vụ, hủy/giữ/scan, thanh toán, giao dịch, file. | Có bảng chênh lệch và đại diện nghiệp vụ ký nhận. |
| Public edge không tới được | Xem health của origin và Tunnel, hiện trang offline, giữ query. | GET nối lại đúng URL. Không phát lại POST hoặc tạo thêm vé. |

Nếu đã cho phép ghi sau cutover, giữ snapshot tại thời điểm sự cố. Phục hồi backup cũ sang schema mới, xác định delta phát sinh theo khóa nghiệp vụ, PK/FK, thời gian, trạng thái và đối soát số tiền. Diễn tập áp dụng delta trên clone bằng thao tác idempotent, xác minh khóa chat và media mới. Chỉ đổi đích khi kết quả được chủ dữ liệu duyệt. Không khôi phục đè bản cũ lên dữ liệu mới. RPO/RTO toàn hệ thống vẫn cần đo trong điều kiện vận hành.
