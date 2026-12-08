# Hướng dẫn CV Debugger

Mở **AI Studio → Nghiên cứu Music Coach → Phân tích CV**. Chọn ảnh và đánh dấu đầu lược dây 6, đầu lược dây 1, thanh cuối ngăn 3 dây 1, thanh cuối ngăn 3 dây 6. Thanh phóng to làm thay đổi kích thước hiển thị. Vị trí nhấp được chia theo kích thước canvas hiện tại để giữ tọa độ chuẩn hóa.

- **Phát hiện tay** dùng ảnh, không yêu cầu mốc.
- **Chiếu đầu ngón** dùng mốc và đầu ra detector hoặc tọa độ JSON tự nhập. Nhập `{"8":[0.51,0.42]}` để kiểm tra phép chiếu của ngón trỏ.
- **Đối chiếu** có thể dùng các ô nhập tay như `2/1, 4/2, 5/3` để kiểm tra danh mục độc lập.
- **Chạy toàn bộ** hiển thị các mốc, khung tay, lưới trên ảnh, mặt phẳng sau chiếu, tọa độ và lý do loại. Màu xanh lá là mốc detector. Trong Dataset Lab, đầu ngón người gán nhãn có màu xanh lam và điểm tiếp xúc có dấu ×.

Endpoint POST `/troly/huan-luyen/music-coach/debug/analyze/` cần JSON với `schema_version: 1`, stage `detect`, `project`, `compare` hoặc `analyze`, và CSRF. Phản hồi có thời gian mili giây theo từng tầng. Khoảng cách tới dây dùng bề rộng mặt phẳng chuẩn hóa. HTTP 400 chỉ dữ liệu không hợp lệ, 403 thiếu quyền/CSRF và 503 thiếu runtime/checkpoint. Khi detector bỏ sót tay, phản hồi hợp lệ có lý do thiếu bằng chứng.
