# Kết quả thực nghiệm v0.4.1

Run `20261208T145943Z-8da3a946` hoàn thành trên Python 3.12.16, Node 24.20.0 và MySQL 8.4.13. Báo cáo ghi đúng Git HEAD `0ec9eb1` và trạng thái worktree có thay đổi tại thời điểm đo. SHA-256 của pipeline, DSP và manifest có trong JSON bàn giao. [Kết quả JSON](EXPERIMENT_RESULTS.json)

## Kiểm tra toàn vẹn

**PASS.** Đã kiểm SHA-256 cho 196/196 media. Kit gồm 96 PNG và 100 WAV. Ca WAV cố ý hỏng giữ nguyên và được decoder từ chối đúng kỳ vọng. [Dataset Card](DATASET_CARD.md)

## Hình học tổng hợp

| Phương pháp | PASS / lượt | Khớp | Khác | Thiếu bằng chứng | P50 / P95 (ms) |
|---|---:|---:|---:|---:|---:|
| A · Tọa độ fixture + baseline | 96/96 | 24 | 24 | 48 | 0,104 / 0,128 |
| B · Tọa độ tham chiếu + baseline | 96/96 | 24 | 24 | 48 | 0,103 / 0,118 |
| C · Tọa độ fixture + hai thanh ngăn trong | 96/96 | 24 | 24 | 48 | 0,108 / 0,130 |

Cả 288 lượt đạt kiểm tra Homography, phép chiếu đầu ngón, dây/ngăn, ô thiếu/thừa và trạng thái. Kit v1 dùng chung tọa độ cho A và B trong 96 mẫu. P50/P95 tính cho toàn bộ lượt hình học, gồm các tình huống thiếu bằng chứng. [Giao thức](EXPERIMENT_PROTOCOL.md)

## Audio tổng hợp

| Nhóm | Xử lý | PASS | FAIL | NOT RUN |
|---|---:|---:|---:|---:|
| Nốt đơn | 78 | 78 | 0 | 0 |
| Nốt lệch cao độ | 6 | 6 | 0 | 0 |
| Sin tham chiếu | 2 | 2 | 0 | 0 |
| Ca biên | 6 | 6 | 0 | 0 |
| Đa âm thăm dò | 8 | — | — | 8 |
| Tổng | 100 | 92 | 0 | 8 |

Tám mẫu đa âm đều được giải mã và phân tích. Cột NOT RUN chỉ áp dụng cho chấm tên hợp âm. 86/86 mẫu có tham chiếu cao độ cho ra đúng MIDI và tên nốt. Sai số tuyệt đối trung vị **0,593 cents**, trung bình **0,686 cents**, lớn nhất **1,698 cents**. Có 73 mẫu ≤1 cent và 13 mẫu trong khoảng (1, 5] cents. P50/P95 giải mã và DSP là **1,503/2,807 ms** trên 100 ca. Ngưỡng giữ theo manifest, 35 cents cho nốt gảy hoặc lệch và 10 cents cho sin tham chiếu.

## Hồi quy trên ảnh guitar thật

**PASS cho hồi quy thăm dò.** MediaPipe trên 20 ảnh QA giữ nguyên kết quả từng ảnh so với baseline khi bỏ thời gian khỏi phép so sánh. 13/20 ảnh có đúng một bàn tay đủ 21 mốc. A và C đều trả 0 khớp, 7 khác và 13 thiếu bằng chứng. P50/P95 phát hiện kèm khởi tạo là 91,480/127,929 ms. Nhãn hợp âm nguồn và mốc cần đàn ước lượng có sẵn cho mục đích hồi quy. **BLOCKED** cho định lượng trên guitar thật do thiếu nhãn độc lập về đầu ngón, tiếp xúc và thế bấm. [Giới hạn](LIMITATIONS.md)

## SQL và báo cáo từng mẫu

SQLite và MySQL cách ly đều **PASS**. Mỗi backend xác minh 16 bảng, 8 thế bấm, 519 dòng seed, lượt hai tạo 0 dòng và rollback metadata synthetic. 196 media giữ trong manifest độc lập. JSON và Markdown từng lượt nằm trong `.local-pilot/synthetic-runs/<run-id>/`. Lượt trên có 288 bản ghi geometry, 100 bản ghi audio và hai log SQL. [SQL Integrity](SQL_INTEGRITY_REPORT.md) · [Kiểm thử](TEST_REPORT.md)
