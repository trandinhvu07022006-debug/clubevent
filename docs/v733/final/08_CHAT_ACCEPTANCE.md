# Tin nhắn và thanh điều hướng

Dữ liệu tự tạo trên QA loopback. Không sử dụng hội thoại thật. Kết quả lấy từ chat.log, giao diện Playwright và test social.

| Ca | Quan sát | Phạm vi |
| --- | --- | --- |
| Ba cửa sổ và quyền | Mở 3 phòng, rời 1, còn 2. Hai nháp, khay tệp và vị trí cuộn được giữ ở phòng còn quyền | VERIFIED |
| Bong bóng và 2 tab | Thu nhỏ, mở lại qua bong bóng, mở rộng, Back, Forward, mở lại rồi đóng phòng. Tab thứ hai vẫn đọc được | VERIFIED |
| Nháp A → B → A | Trả lời, kiểm lại preview, cảnh báo beforeunload, xóa trả lời | VERIFIED |
| Tìm tiếng Việt | Lịch sử 1.011 tin tổng hợp, tìm không dấu, tải thêm đến vùng tin cũ. Kiểm hủy tìm và thử lại | VERIFIED |
| Mất mạng | Mô phỏng HTTP 500, 502, 503 và online, thu hồi và retry một lần. test_retry_posts_once và test_updates_reactions_and_recalls | VERIFIED |
| Tệp và ảnh | Gửi ảnh PNG tổng hợp 72×42 và tệp văn bản, đọc đúng kích thước và byte tải, tab thứ hai tải lại thấy đủ hai tệp | VERIFIED |
| Phân quyền | Từ chối muộn loại preview và bộ đếm, tải tệp so byte và từ chối người ngoài phòng. Có kiểm tra logout và chuyển tài khoản | VERIFIED |
| Đã đọc | Lịch sử phân trang và xác nhận riêng qua test_bounded_history_never_marks_read và test_read_only_after_ack | VERIFIED |
| Sidebar | Ctrl + K tìm không dấu, Escape, nhóm mở qua module, cuộn sau reload, mobile drawer, nhấn bên ngoài, RSVP và quyền cố vấn | VERIFIED |
| Tình huống khác | Hai tab ngủ qua đêm, xung đột đồng thời khi đổi quyền, bàn phím thật, gửi ảnh trực tiếp từ camera điện thoại | NOT TESTED |

Sau Back từ trang mở rộng không còn cửa sổ nổi tự mở trong lượt thử. Đã chọn lại phòng trước khi đóng. Không khẳng định tự khôi phục cửa sổ trong mọi lịch sử trình duyệt. Bản nháp giữ trong bộ nhớ, không lưu văn bản riêng dài hạn vào localStorage. Nếu bỏ qua cảnh báo rồi tải lại có thể mất nháp. Gửi lại có nonce phụ thuộc migration trên DB đích.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
