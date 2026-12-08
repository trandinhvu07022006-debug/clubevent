# Model Card · MediaPipe và hình học cần đàn

Runtime thử nghiệm dùng Python 3.12.16, MediaPipe 0.10.21 và checkpoint Hand Landmarker float16 v1 của Google. Đầu ra là mốc 2D, ứng viên dây/ngăn và trạng thái đối chiếu thế bấm mở. Bounding box debug là hình chữ nhật bao các mốc đã thấy. Model và CV Debug Mode xử lý ảnh cục bộ. [Tài liệu mô hình](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker)

| Phương án | Cấu hình và tình trạng |
|---|---|
| A | Detector hiện tại, biến đổi phối cảnh bốn mốc cần đàn, vị trí thanh ngăn theo công thức dây đàn và khớp tập ô theo thế bấm. Đã chạy hồi quy. |
| B | Tọa độ đầu ngón được duyệt thay detector, cùng hình học và đối chiếu của A. Đã thử luồng bằng fixture. Chờ nhãn độc lập để đo sai lệch trên ảnh thật. |
| C | Dùng cùng đầu ra detector với A. Giữ biến đổi phối cảnh từ bốn mốc. Hai cặp điểm đo ở thanh ngăn 1 và 2 hiệu chỉnh đường biên ngăn trên mặt phẳng. Vùng từ chối sát thanh tỷ lệ với chiều rộng ngăn. Tham số cố định trước lần đo. Đã chạy chế độ bốn mốc trên hồi quy và kiểm tra nhánh mốc đầy đủ bằng fixture. |
| D | GuiFiR tham khảo kiến trúc ước lượng bàn tay cùng cần đàn. Dữ liệu công bố gồm mẫu tổng hợp và video thật với tablature có mức giám sát khác nhau. Chưa có checkpoint phù hợp và tập độc lập đủ quyền để so sánh. [Bài báo](https://ieeexplore.ieee.org/abstract/document/11611142) · [Điều khoản dữ liệu](https://github.com/kmu-ee-ailab/guifir_dataset/blob/main/DATASET_TERMS.md) |

Ứng viên C cần đánh dấu bổ sung để thử hiệu chỉnh thanh ngăn, nên báo thêm chế độ bốn mốc khi so chi phí thu thập. Cả hai phương pháp hiện phụ thuộc vào hình học phẳng, hướng đánh dấu string 6→1 và một bàn tay có đủ mốc. Ống kính méo, cần đàn bị che và góc chụp xiên làm tăng sai số. Tọa độ ảnh đơn chưa xác nhận được tiếp xúc vật lý, lực bấm hoặc âm thanh. Chưa đủ điều kiện triển khai chấm đàn.

Danh mục trong AI Studio giữ mã, phiên bản, adapter và SHA-256 checkpoint. Runner xác minh checksum trước và sau khi chạy. Dùng code/version mới khi thay checkpoint và xem [giao thức đánh giá](EVALUATION_PROTOCOL.md) để tách đánh giá Validation khỏi Test.
