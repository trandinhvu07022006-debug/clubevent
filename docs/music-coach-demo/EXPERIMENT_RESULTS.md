# Kết quả thực nghiệm hiện có

## Ảnh hồi quy thăm dò

Số liệu trên dashboard lấy từ bản JSON nghiên cứu đã có. 20 ảnh QA có nhãn hợp âm của nguồn và mốc hiệu chỉnh ước lượng bằng mắt. Với mỗi phương pháp, tổng số trạng thái bằng 20.

| Phương pháp | Khớp ô mẫu | Khác ô mẫu | Thiếu bằng chứng | Coverage |
|---|---:|---:|---:|---:|
| A · MediaPipe và hình học baseline | 0 | 7 | 13 | 35% |
| C · MediaPipe và hình học biến thể | 0 | 7 | 13 | 35% |

13/20 ảnh có đúng một bàn tay với đủ 21 mốc. Coverage 7/20 là tỷ lệ trả quyết định hình học. Khi kiểm tra bàn giao, 20/20 kết quả từng ảnh khớp với JSON tham chiếu sau khi bỏ trường thời gian. Bộ ảnh chưa đủ đầu ngón, tiếp xúc hoặc verdict độc lập để đo accuracy, precision/recall, F1 hay mức cải thiện trên test. B cần nhãn đầu ngón độc lập. Hai mốc trong của C chưa có trên bộ hồi quy này.

[Kết quả JSON gốc](../music-coach-research/EXPERIMENT_RESULTS.json) · [Báo cáo tái lập v0.3.1](../music-coach-research/V031_TEST_REPORT.md)

## Ảnh minh họa trong demo

Ba ảnh lấy từ bản thu nhỏ của bộ QA có sẵn. Lựa chọn theo hiện tượng muốn giải thích trên sân khấu. Mốc cần đàn đính kèm là mốc ước lượng, vẽ thành lớp phủ của Lab. Ảnh được cấp qua đường dẫn nội bộ sau xác thực và xác minh checksum. MediaPipe và hình học chạy lại khi bấm nút.

| ID | Hiện tượng để quan sát | Tác giả và giấy phép |
|---|---|---|
| 13 | Khung tay, 21 mốc và ô hình học | Mjchael · CC BY-SA 3.0 |
| 05 | Từ chối các đầu ngón thiếu bằng chứng hình học | Alexander Mikhalenko · CC BY-SA 3.0 |
| 04 | Thiếu phát hiện tay | Alexander Mikhalenko · CC BY-SA 3.0 |

[Ảnh C](https://commons.wikimedia.org/wiki/File:Chord_C.jpg) · [Ảnh Dm](https://commons.wikimedia.org/wiki/File:Accord_Dm_photo.jpg) · [Ảnh D](https://commons.wikimedia.org/wiki/File:Accord_D_photo.jpg) · [Manifest QA và checksum](../music-coach-qa/PHOTO_MANIFEST.json)

## Audio

Tín hiệu sin 440 Hz tạo nốt A4, MIDI 69. WAV mẫu `a3-220hz.wav` được nhập trên bốn cấu hình Chrome và trả YIN 220,02 Hz, A3, MIDI 57, đỉnh FFT 218,75 Hz. Tín hiệu thử có tần số cơ bản 82,4069 Hz và họa âm 164,8138 Hz mạnh hơn cho E2 qua YIN, cùng đỉnh FFT nằm gần họa âm. Im lặng, nhiễu phi tuần hoàn và header hỏng được thử riêng.

Đây là tín hiệu kiểm thử thuật toán. Kết quả guitar thật và đánh giá hợp âm đa âm vẫn chưa chạy. [Bộ mẫu](SAMPLE_DATA.md) · [Báo cáo QA](TEST_REPORT.md)
