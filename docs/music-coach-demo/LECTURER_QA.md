# Câu hỏi phản biện dự kiến

## Đóng góp mới của đồ án là gì?

Demo ghép bộ phát hiện mốc có sẵn với hình học cần đàn, cho quan sát từng tầng và lập giao thức đối chứng. FFT và YIN cung cấp đường baseline âm thanh có thể giải thích. Đóng góp hiện tại nằm ở cách kiểm chứng và biểu diễn đầu ra.

## Tại sao chọn Homography và cần đúng bốn điểm?

Trong mô hình mặt phẳng, ma trận 3 × 3 có tám bậc tự do sau khi cố định hệ số tỉ lệ. Mỗi cặp điểm cho hai phương trình. Bốn cặp không suy biến đủ để xác định phép chiếu. Mốc sai và phối cảnh cực đoan vẫn có thể gây sai số lớn.

## 21 mốc có chứng minh ngón đã chạm dây?

Chúng là dự đoán hình thái bàn tay. Homography chiếu từ ảnh lên mặt phẳng giả định của dây, vì thế cho ứng viên dây/ngăn. Tiếp xúc cần nhãn quan sát độc lập hoặc thêm góc chụp.

## 0 ảnh khớp nghĩa là accuracy bằng 0%?

Đó là số lần khớp mẫu hình học trên 20 ảnh thăm dò. Bộ này thiếu nhãn tiếp xúc và đầu ngón được duyệt. Có 7 trường hợp khác mẫu và 13 thiếu bằng chứng ở cả hai phương pháp. Việc báo accuracy cần định nghĩa đối tượng đúng/sai và test độc lập.

## Tại sao chọn riêng ba ảnh để chiếu?

Ba ảnh có nguồn rõ và minh họa khác biệt giữa thấy mốc tay, loại đầu ngón, và thiếu tay. Phân tích chạy trực tiếp khi trình diễn. Bảng 20 ảnh được báo riêng với mục đích hồi quy.

## 144 ảnh có đủ để huấn luyện hoặc kiểm tra?

Hiện 144 ảnh đã đối chiếu polygon cần đàn. Chưa có căn cứ gộp nhãn tablature hoặc tách người chơi và phiên thật. Để đánh giá cần dữ liệu có nhóm độc lập, có quyền dùng và được gán nhãn chuyên môn.

## Đỉnh FFT và pitch YIN khác nhau thì tin số nào?

FFT chỉ nơi có biên độ lớn nhất. YIN tìm chu kỳ lặp và do đó có thể gần tần số cơ bản hơn trong âm có họa âm. Cả hai có thể sai trong tiếng nhiễu, khi nốt quá ngắn hoặc hợp âm đa âm.

Trong WAV mẫu 220 Hz, YIN trả 220,02 Hz còn đỉnh FFT ở 218,75 Hz. FFT hiển thị vị trí bin có biên độ cao nhất. YIN nội suy quanh cực tiểu của độ trễ. Đây là kiểm chứng luồng trên tín hiệu tổng hợp có tần số biết trước. [Kết quả](EXPERIMENT_RESULTS.md)

## Tại sao chưa chạy hợp âm và hợp nhất CV/audio?

Một pitch toàn khung không đủ biểu diễn đa âm. Bước kế tiếp cần bản ghi được gán nhãn, căn thời gian với ảnh, chốt bài toán tham chiếu và đo từng nguồn trước khi hợp nhất. Chroma nằm trong thiết kế cho bước đó.

## Nếu mô hình không chắc, demo làm gì?

CV giữ các lý do như ngoài cần đàn, gần ranh ngăn, giữa hai dây và không thấy tay. Audio giữ waveform/phổ, bỏ tên nốt khi tín hiệu quá nhỏ hoặc thiếu chu kỳ. Khả năng từ chối cần được đánh giá kèm coverage.

## Đã đạt giới hạn nào về quyền riêng tư và triển khai?

Demo dùng máy cục bộ, quyền AI Studio và SQLite tạm. Ảnh mẫu được truy cập có xác thực và khớp manifest. Audio phân tích trong trình duyệt. Mô hình tổng hợp đang ở mức kiến trúc đề xuất.

## Giảng viên có thể chạy lại bản demo không?

Có thể clone đúng nhánh, dùng runtime và checkpoint đã đối chiếu SHA-256. Bộ mẫu có ba ảnh công khai được ghi công và hai tín hiệu WAV tạo bằng Python chuẩn. Ảnh mẫu có mốc gần đúng để trình diễn. Lần chạy hồi quy kiểm tra riêng 20 ảnh và ghi lại đầu ra từng ảnh. [Hướng dẫn triển khai cục bộ](DEMO_GUIDE.md) · [Bộ mẫu](SAMPLE_DATA.md)
