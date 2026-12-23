# Nguồn dữ liệu lịch sử và quyết định nhập

Đọc lại nguồn SQLite lịch sử và so với MySQL. Bằng chứng cục bộ gồm db-evidence.json và historical-casting.json. Báo cáo kiểm toán show vé ngày 03/12 cung cấp nguồn gốc seed.

| Nhóm | Kết quả | Xử lý |
|---|---|---|
| Show | 4 tên cũ không trùng 6 tên MySQL | Tên khác không chứng minh thiếu show thật. Đối chiếu thêm mã sự kiện nếu có |
| Vé | 102 mã cũ không trùng MySQL. 73 confirmed và 29 scanned | Kiểm toán cũ phân 99 seed, 3 xác nhận sau seed trên hai lượt đặt demo. Thiếu bằng chứng thanh toán thật |
| Tài chính | Chưa xác định thanh toán thật bị rời liên kết | Cần chứng từ gốc để kết luận độc lập |
| Casting | 4 hồ sơ, 3 khớp 7 thuộc tính seed, hồ sơ thứ tư khác tên hiển thị và mã thành viên | NEEDS_OWNER_REVIEW cho hồ sơ thứ tư. Không nhập tự động |
| Thành viên và chat | Nguồn cũ có 0 membership, 0 tin | Không có bằng chứng để khôi phục thêm |
| AI | 9 mục cũ và 55 hiện tại | Đối chiếu theo nội dung và nguồn, tránh nhân bản. Xem [09](09_AI_KNOWLEDGE_REVIEW.md) |
| Tệp | 1/1 poster và 4/4 tài liệu, 0 avatar được tham chiếu | Không phát hiện tham chiếu thiếu trong các trường đã kiểm |

Chưa nhập bất kỳ dữ liệu lịch sử nào. Nếu chủ dự án xác nhận dữ liệu thật, lập bảng ánh xạ khóa trên clone, kiểm tra trùng và quan hệ, so chênh lệch trước khi xin duyệt riêng.
