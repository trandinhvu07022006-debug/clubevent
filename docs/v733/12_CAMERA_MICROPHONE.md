# Music Coach, camera và microphone

**VERIFIED** cho mô phỏng. camera.log ghi kiểm tra nhiều kích thước, mở và đóng drawer, thu hình giả không lấy âm thanh, dừng track và reload. camera-node.log ghi kiểm tra mock đạt. audio.log ghi thu âm tổng hợp, phân tích, phát lại, hủy, giải phóng track và nhánh từ chối quyền. headed.log xác nhận mở Coach không tự gắn stream và điều khiển ghi sẵn sàng.

**NOT TESTED** với camera hoặc microphone phần cứng. Chưa xác nhận độ chính xác nhận diện tay, nốt, nhiễu, độ trễ thiết bị, chọn camera trước/sau, ngắt khi nhận cuộc gọi và trở lại ứng dụng. Tiêu chí kiểm tra tiếp theo là chỉ xin quyền sau thao tác, có thể từ chối, dừng track khi thoát và không rò dữ liệu sang tài khoản khác. Không dùng camera hay thu âm người thật trong đợt này.
