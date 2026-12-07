# Phân tích lỗi · Hồi quy 20 ảnh

| Tầng | Quan sát ở A | Kiểm chứng tiếp theo |
|---|---|---|
| Phát hiện bàn tay | 7/20 ảnh không tìm được tay. Cùng 7 ảnh thiếu bằng chứng ở C do hai phương pháp dùng chung detector. | Xem bbox và 21 mốc. Ghi mức che khuất, kích thước tay và góc chụp từ nhãn độc lập. |
| Ánh xạ dây/ngăn | Trên 13 ảnh có tay, 25/52 đầu ngón được chấp nhận. 13 đầu ngón ngoài vùng, 12 nằm giữa dây và 2 gần thanh ngăn. Một ảnh có tay nhưng cả bốn vị trí bị loại. | So A và B để tách lỗi tọa độ detector khỏi lỗi chiếu. Dùng mốc được đo để kiểm tra C và ghi nhận các điểm bị loại bên cạnh điểm đúng. |
| So thế bấm | 7 ảnh có ô ngoài mẫu và 5 ảnh thiếu một phần ô cần thiết. Không có ảnh nào khớp đầy đủ. | Đối chiếu thế bấm mục tiêu, biến thể thực tế và trạng thái tiếp xúc thật độc lập với mốc tay. |
| Hiệu chỉnh C | Với bốn mốc cũ, tập ô được chấp nhận và phân bố kết quả giống A trên cả 20 ảnh. Một điểm bị loại đổi lý do từ gần thanh ngăn sang giữa dây. | Cần mốc thanh ngăn đo độc lập và nhãn tiếp xúc để xác định thay đổi nào thực sự sửa lỗi. |

Ở tập thăm dò, lý do trả thiếu bằng chứng chia thành 7 ca không có tay, 1 ca không có điểm được chấp nhận và 5 ca thiếu vị trí của thế bấm. 20 ảnh chỉ có nhãn hợp âm tác giả. Chưa phân biệt được ô ngoài mẫu do nhầm vị trí, ngón đang thả, mốc hiệu chỉnh lệch hay thế bấm khác. Không quy 7 cảnh báo thành 7 lỗi người chơi. [Kết quả từng ảnh](EXPERIMENT_RESULTS.json)

Ưu tiên gán nhãn hai mốc thanh ngăn, mức che khuất và điểm tiếp xúc tách khỏi đầu ngón. Trên tập validation, phân tích tầng có lỗi bằng A/B/C trước khi đổi tham số. Trên test độc lập, đối chiếu sai số đầu ngón, accuracy từng trục, Exact Match, F1, tỷ lệ thiếu bằng chứng và cảnh báo sai theo người chơi/phiên.
