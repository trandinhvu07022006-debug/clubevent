# Nghiệm thu chat trên dữ liệu tổng hợp

| Luồng | Bằng chứng | Giới hạn |
|---|---|---|
| Nháp A → B → A, trả lời, cảnh báo rời trang | chat-final.log, mobile draft restored, reply preview and unload PASS | Nháp nằm trong bộ nhớ, reload có thể mất nếu bỏ qua cảnh báo |
| Thu hồi và thử lại | HTTP 500/502/503, kết nối lại, hủy, thử lại một lần đều đạt | Không kiểm thử trên mạng di động thật |
| Lịch sử, đã đọc | test_bounded_history_never_marks_read xác minh phân trang 50+2 giữ bộ đếm, test_read_only_after_ack đạt | Chưa chứng minh mọi tình huống nhiều tab ngủ rồi thức |
| Ba phòng, cuộn, tệp, đổi tài khoản, đăng xuất | chat-final.log ghi PASS | Chưa xác nhận bàn phím ảo thật, tiêu thụ pin nền hoặc lưu lâu dài |
| Chống lặp | MySQL clone có unique index chat_send_once, suite chat và tải 200/200 | Cần áp dụng migration có duyệt trước khi dùng trên hệ thống thật |

Không lưu nháp plaintext dài hạn vào localStorage. Giữ cảnh báo rời trang. Bằng chứng đưa vào Git chỉ chứa kết quả tổng hợp, không gồm tin nhắn, phiên hay mã người dùng.
