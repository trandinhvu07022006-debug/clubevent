# Chuyển động và âm thanh

- Nút hỗ trợ nhấn khoảng 2,5%. Hover nhẹ 1px chỉ ở thiết bị có con trỏ. Active dùng nét, icon và chữ, không chỉ đổi màu. Drawer, dropdown và modal dùng trạng thái Bootstrap để giữ phím Escape và focus.
- Cảm xúc bài viết hỗ trợ click hoặc double-click trên nội dung. Trạng thái chờ ngăn gửi lặp. Sau phản hồi, giao diện đọc nút và bộ đếm từ HTML do chính endpoint POST hiện hành trả về. Khi mất kết nối, giao diện khôi phục lựa chọn, báo rằng chưa xác nhận và không tự gửi lại. Cảm xúc đã xác nhận nảy nhẹ và có hạt trong 340ms.
- Tin nhắn văn bản chỉ phản hồi thành công khi nhận redirect cùng hội thoại. Khi thất bại, giữ bản nháp. Tin nhắn đến dùng API polling sẵn có. Tệp đính kèm và tìm kiếm giữ form điều hướng gốc.
- Âm hoàn tất việc phát sau khi Kanban nhận trạng thái `DONE`. QR, nhận vé và AI tiếp tục dùng tín hiệu sau khi backend xác nhận. Vinh danh có hiệu ứng 560ms khi quyết định duyệt thành công. Sau một điều hướng toàn trang, âm chỉ phát nếu trình duyệt cho phép và AudioContext đã được kích hoạt. Có nút nghe thử cho vinh danh trong thiết lập.
- KMG dùng Web Audio tổng hợp tiếng gảy, tiếng chạm và hợp âm nhẹ. Giao diện mặc định tắt, có âm lượng và công tắc từng nhóm, ghi nhớ trong `localStorage`. Không tự phát nền, hover không phát âm. Chỉ phát sau thao tác thật của người dùng và khi tab hoạt động. Mỗi thời điểm chỉ phát một hiệu ứng. Phản hồi xác nhận có thể ngắt tiếng điều hướng ngắn. Giữ cơ chế nhường phòng luyện đàn và phần phát media.
- Tôn trọng `prefers-reduced-motion` và tuỳ chọn trong app. Ở chế độ giảm chuyển động, hạt được ẩn và thao tác còn đủ nhãn, ô trạng thái, focus và nội dung thông báo.

[Thiết kế hệ thống](DESIGN_SYSTEM.md) · [Kiểm thử](TEST_RESULTS.md)
