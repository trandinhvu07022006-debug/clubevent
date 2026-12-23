# Nhắn tin trên MySQL

| Hành vi | Bằng chứng |
|---|---|
| Bản nháp, tệp, nhiều phòng, đổi tài khoản | Chrome thực thi thao tác trên MySQL QA. Thu hồi quyền phòng B, phòng A giữ cuộn, phòng C giữ file, đăng xuất liên tab và đổi tài khoản xóa dữ liệu cục bộ. |
| Reply sau chuyển hội thoại | Client chỉ lưu ID của tin gốc khi đóng phòng. Máy chủ đọc đúng conversation và xác minh quyền trước khi trả preview. Trong lúc chờ, nút gửi bị khóa. Chrome kiểm nội dung thực được khôi phục. |
| Tin ngoài phòng, mất quyền, thu hồi | Test Django kiểm preview rỗng cho tin ngoài phòng hoặc đã thu hồi, 403 khi rời phòng. Bản cập nhật thu hồi xử lý cả tin gốc nằm ngoài trang lịch sử hiện tại. |
| Reload và chuyển trang | Native beforeunload khi còn text, tệp hoặc reply. Test Chrome quan sát sự kiện có thể bị hủy. Trình duyệt quyết định có hiện hộp thoại, nhất là trên mobile. Bản nháp chỉ ở RAM, mất sau reload được chấp nhận. |
| Lịch sử | MySQL QA qua endpoint sync thật với 51/111/500/1000 tin, lấy lần lượt 2/3/10/20 trang. So khớp toàn bộ nội dung tổng hợp, không trùng hoặc thiếu. Chrome tìm được tin trang ba, có dấu và không dấu. |
| Gửi lại và kết nối | Hai lần gửi cùng nonce sau mất phản hồi cho đúng một bong bóng. Probe 500/502/503 giữ nháp đến khi nối lại. Thu hồi cập nhật được ngay. |
| Reaction, báo cáo và playlist | Hai lần toggle tạo rồi gỡ đúng reaction. Báo cáo đúng tin, Chủ nhiệm xử lý đúng trạng thái và người xử lý. Thêm/xóa đúng item, playlist còn tồn tại sau thao tác. |
| File, ảnh và chỉ đọc | Có kiểm thử quyền và tệp trong Django, browser giữ file chờ gửi, chưa xác nhận chụp/chọn ảnh bằng điện thoại thật. |

Bằng chứng cục bộ nằm ngoài Git trong kmg-v732-qa, gồm chat.log, flows.log, long-chat.log, mobile.png và history.png với dữ liệu giả. [Test trang lịch sử](../../deployment/v732/chat_history_qa.py) · [test quyền và preview](../../social/test_chat_v731.py)
