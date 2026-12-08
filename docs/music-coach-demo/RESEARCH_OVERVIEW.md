# KMG AI · Academic Research Demo v0.4

## Câu hỏi nghiên cứu

Một ảnh tĩnh có thể cho biết đầu ngón nằm gần dây và ngăn nào đến mức nào? Một đoạn âm thanh có thể gợi ý nốt cơ bản nào? Hai tín hiệu có thể bổ sung bằng chứng cho nhau khi ảnh bị che và khi phổ âm có nhiều họa âm.

| Phần trình diễn | Mức sẵn sàng | Đầu vào và đầu ra |
|---|---|---|
| CV Debugger | Hoạt động trên ảnh thật | Ảnh và bốn mốc thủ công → mốc MediaPipe, lưới dây/ngăn, tọa độ và lý do nhận hoặc loại |
| Audio Intelligence | Prototype chạy cục bộ | WAV PCM hoặc tín hiệu thử → waveform, phổ FFT và ước lượng nốt đơn bằng YIN |
| Dataset và kết quả | Bằng chứng nghiên cứu hiện có | 144 ảnh pilot khớp polygon nguồn, 20 ảnh hồi quy có mốc gần đúng |
| Multimodal AI | Kiến trúc đề xuất | Đồng bộ ảnh và audio rồi kết hợp mức tin cậy để đưa phản hồi hoặc từ chối |

## Kiến trúc thực thi

Trình duyệt dùng AI Studio để mở CV Debugger. Django kiểm tra quyền và gọi MediaPipe cục bộ. Bộ chiếu Homography đưa tọa độ đầu ngón qua bộ gán dây/ngăn rồi trả bằng chứng từng bước. Trang audio dùng JavaScript trong trình duyệt để đọc header RIFF, giải mã PCM, vẽ đồ thị và tính FFT/YIN. Hai luồng chỉ chia sẻ giao diện trình diễn.

Đóng góp của v0.4 là đóng gói luồng tái lập và giải thích đầu ra của các phương pháp đã biết, đưa cả các ca thiếu bằng chứng lên giao diện. Hệ thống đa phương thức và kết luận tổng quát về độ chính xác vẫn thuộc chương trình nghiên cứu.

[Thuật toán](ALGORITHM_EXPLANATION.md) · [Trình diễn 5 phút](DEMO_GUIDE.md) · [Bộ mẫu cục bộ](SAMPLE_DATA.md) · [Thực nghiệm](EXPERIMENT_RESULTS.md) · [Câu hỏi phản biện](LECTURER_QA.md)
