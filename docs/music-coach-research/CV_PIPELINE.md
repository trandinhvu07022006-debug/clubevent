# Học pipeline CV qua các bước

1. **Ảnh vào.** Giải mã JPEG và kiểm tra byte, kích thước. Bộ dựng thí nghiệm giữ định hướng EXIF khi tạo khung 960 px theo cạnh dài. Tọa độ chuẩn hóa dùng tỷ lệ theo bề rộng và cao của khung.
2. **MediaPipe.** Detector tìm tối đa hai bàn tay. Mỗi tay có 21 mốc. `x,y` là tọa độ chuẩn hóa theo khung, trong đó 8, 12, 16, 20 là đầu ngón trỏ, giữa, áp út, út. Bounding box trong Debugger lấy min/max từ các mốc. [Tài liệu Google Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker)
3. **Homography.** Bốn cặp tương ứng xác định tám hệ số độc lập của ma trận 3 × 3. Với điểm ảnh chuẩn hóa `(x,y)`, tính `w=h31*x+h32*y+h33`, `u=(h11*x+h12*y+h13)/w`, `v=(h21*x+h22*y+h23)/w`. `u` chạy dọc cần và `v` chạy từ dây 6 đến dây 1. Hiệu chỉnh kiểm tra tứ giác lồi, diện tích đủ và mẫu số ổn định.
4. **Ánh xạ.** A chọn dây gần nhất trong sáu đường đều tại `v=i/5` và dùng biên thanh ngăn theo `1 - 2^(-f/12)`. C dùng thêm hai điểm đầu của mỗi thanh ngăn 1 và 2 khi có, rồi dùng ngưỡng loại trừ theo bề rộng ngăn cục bộ. Điểm ngoài cần hoặc giữa dây có thể bị loại.
5. **Đối chiếu hợp âm.** Bộ đánh giá so tập ô với thế bấm trong phạm vi tám hợp âm mở. Ô ngoài mẫu cho `position_difference`. Khi chỉ có thiếu vị trí, trạng thái là `insufficient_evidence`. Hai trạng thái không xác nhận cách người chơi thực sự tác động lên dây.

Homography giả định mặt phẳng. Bàn tay nhô ra khỏi mặt cần, phối cảnh gắt, méo ống kính và che khuất đều ảnh hưởng đến phép ánh xạ. Vị trí mốc 2D không đo được lực bấm hoặc việc dây có phát âm. Tiếp xúc dùng làm ground truth cần có bằng chứng độc lập.
