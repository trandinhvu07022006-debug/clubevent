# Giới hạn và cách đọc kết quả

- **Ảnh tĩnh.** Đầu ngón chiếu xuống mặt phẳng chứa dây chỉ là một ứng viên hình học. Khoảng cách theo chiều sâu, đệm ngón, tiếp xúc thực và lực bấm cần quan sát bổ sung. Che khuất, biến dạng ống kính và sai mốc thủ công có thể làm kết quả lệch sang ô bên cạnh.
- **Phạm vi cần đàn.** Demo dùng sáu dây và ba ngăn. A giả định khoảng cách dây đều sau chiếu. C dùng cùng mặt phẳng và chỉ thêm thông tin thanh ngăn nếu được đánh dấu đủ.
- **Số liệu.** Bộ 20 ảnh là corpus hồi quy thăm dò. Ba ảnh demo được chọn để nói rõ một hiện tượng. 144 ảnh pilot mới xác minh polygon. Chia tập theo người chơi và phiên cần metadata từ nguồn hoặc hồ sơ đồng ý trực tiếp.
- **Khả năng tổng quát.** Coverage 7/20 chỉ đếm ảnh có quyết định hình học trong bộ thăm dò. Cần tách theo người chơi và phiên, duyệt nhãn trước khi đánh giá, đồng thời báo accuracy trên phần có quyết định cùng tỷ lệ thiếu bằng chứng. Nhiều ảnh của cùng người hoặc cùng phiên có thể che khuất lỗi tổng quát.
- **Audio.** Một khung có năng lượng nổi bật có thể bỏ qua nốt xảy ra ở đoạn khác. YIN dễ nhầm octave, nhất là khi họa âm mạnh. Trộn stereo có thể triệt tiêu tín hiệu lệch pha. Prototype cần WAV PCM nguyên, trong giới hạn 8 MiB và 20 giây. Chroma, nhận diện hợp âm và benchmark bản ghi thật còn mở.
- **Bằng chứng audio.** Sin 220 Hz và im lặng chỉ đối chiếu luồng đọc WAV và quyết định của thuật toán trên tín hiệu có đặc tính đã biết. Cần bản ghi guitar tham chiếu để kiểm tra nốt bị rè, độ vang phòng, nhiễu và họa âm biến thiên theo cách gảy.
- **Kết hợp nguồn.** Demo chạy hai đường riêng. Cơ chế đồng bộ timestamp, ước lượng độ tin cậy và phản hồi đa phương thức đang ở mức thiết kế.
