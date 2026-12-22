# Nhắn tin

| Hạng mục | Xử lý | Bằng chứng |
|---|---|---|
| CHAT-01 | API kiểm tra thành viên cho từng phòng. Với batch hỗn hợp chỉ gửi ROOM_CLOSED cho ID do client đưa vào. Bỏ preview và count, kể cả khi quyền đổi giữa truy vấn và giải mã. Batch toàn bộ bị từ chối giữ HTTP 403. | Test mixed/late denial và Chrome. A, B, C trước sửa cùng đóng. Sau sửa B rời qua API, còn A và C, cuộn 93px và tệp chọn được giữ. |
| CHAT-02 | Giữ nháp, file, reply ID và nonce trong bộ nhớ của trang theo actor và phòng. Khôi phục ở cùng trang, chặn gửi song song. Xóa khi gửi xong, thu quyền, thoát hoặc đổi phiên. | Chrome 390×844. A → B → A, mất phản hồi sau khi server đã ghi, gửi lại cùng nonce, một tin. Đăng xuất ở tab khác, mở cùng phòng bằng tài khoản khác, ô nhập trống. |
| CHAT-03 | Tìm tiếng Việt trong RAM, phân trang theo before tối đa 50 tin/lần. Nút tiếp tục, trước, sau, hủy, trạng thái và cuộn đến kết quả. Bỏ kết quả đến muộn sau hủy. Cập nhật tin cũ chưa tải không nhảy qua trang. | 111 tin tổng hợp, tìm hai kết quả ở trang thứ ba, có và không dấu. Kiểm tra không ghi nhận đã đọc cho truy vấn lịch sử. |
| CHAT-04 | Phân biệt lỗi giải mã từng phòng, quyền toàn cục, mất phiên và lỗi transport. Làm mới badge và ẩn nội dung thu hồi. | Kiểm thử backend, Chrome thu hồi, 500/502/503, online, thu nhỏ, đăng xuất đa tab. Mô phỏng tab ẩn ở [10](10_PERFORMANCE.md). |

[Backend](../../social/test_chat_v731.py) cùng social.test_chat_sync đạt 9/9. [Kiểm thử Chrome](../../deployment/v731/regression.py) tạo fixture mới cho mỗi lần chạy, có kiểm tra gửi lặp. Không dùng lại phòng đã có cùng nội dung từ lần thử cũ để đếm tin.

Không thêm cột, log, cache hay chỉ mục plaintext. Trình duyệt chỉ lưu ID cửa sổ, trạng thái thu nhỏ và actor trong sessionStorage như trước. Nháp biến mất khi tải lại hoặc chuyển tài liệu. Hủy tìm bỏ phản hồi trong lúc đồng bộ chung chạy. Mỗi lượt có giới hạn, số trang người dùng mở thủ công vẫn có thể tăng bộ nhớ. Chưa kiểm thử bàn phím vật lý trên điện thoại, toàn bộ thao tác file trên mọi hệ điều hành hoặc độ trễ nhiều giờ. Quyền mất khi offline chỉ được phát hiện khi đồng bộ trở lại.
