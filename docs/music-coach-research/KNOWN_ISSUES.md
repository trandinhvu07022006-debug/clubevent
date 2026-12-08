# Vấn đề và giới hạn hiện tại

| Đầu mục | Trạng thái |
|---|---|
| Bộ pilot 144 ảnh và chất lượng độc lập | **BLOCKED**. Bộ nguồn có checksum, video và giấy phép. Thiếu ánh xạ người chơi và nhãn KMG độc lập theo từng ảnh. |
| Thực nghiệm B/C trên test có ground truth | **BLOCKED**. Đã chạy fixture và lịch sử hồi quy. Chưa có số liệu độc lập. |
| Audio | Hợp đồng và thiết kế đã bàn giao. Model audio, thu microphone và ghép modality mới ở kế hoạch. |
| Retention | Studio ẩn và loại ảnh hết hạn. Chủ bộ dữ liệu xóa bằng xác nhận. Thu gom tệp mồ côi và retention tự động theo lịch chưa có. |
| COCO Keypoints | Chờ phiên bản schema tách điểm đầu ngón/tiếp xúc và cờ visibility tương thích COCO. |
| Phiên bản nguồn/quyền | Dùng phiên bản Dataset mới khi nguồn hoặc phạm vi đồng ý thay đổi. |
| Hạ tầng | Redis, staging và production chưa chạy trong lượt này. Commit và push chờ phê duyệt. |
