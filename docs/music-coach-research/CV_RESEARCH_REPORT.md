# KMG Music Coach v0.3 · Baseline nghiên cứu CV

Ngày chạy 07/12/2026. Baseline được chỉ định là `66612ef`. CV Debug Mode và Dataset Lab chạy trên loopback với Python 3.12. Ứng dụng Django vẫn dùng engine và giao diện pilot hiện có.

## Kết quả trên 20 ảnh hồi quy đã khóa

| Phương án | Khớp vị trí | Khác mẫu | Thiếu bằng chứng |
|---|---:|---:|---:|
| A · MediaPipe và hình học hiện tại | 0/20 | 7/20 | 13/20 |
| C · MediaPipe và ánh xạ ứng viên, bốn mốc cũ | 0/20 | 7/20 | 13/20 |

- MediaPipe tìm được một bàn tay với đủ 21 mốc trên 13/20 ảnh. Trong lượt Research Foundation, thời gian bộ phát hiện, gồm nạp mô hình mỗi ảnh, có P50 **79,337 ms** và P95 **100,648 ms**. Thời gian ánh xạ và đối chiếu trong runner có P50/P95 **0,166/0,274 ms** cho A và **0,106/0,161 ms** cho C. Hai phương án dùng cùng đầu ra MediaPipe và chạy tuần tự với A trước.
- A khớp toàn bộ trạng thái và tập dây/ngăn ứng viên của engine hiện tại trên 20 ảnh. C dùng ngưỡng theo chiều rộng ngăn cục bộ. Bộ hồi quy thiếu mốc độc lập ở thanh ngăn 1 và 2, nên nhánh hiệu chỉnh theo hai thanh đo được chỉ kiểm tra bằng fixture hình học. Kết quả hồi quy chưa chứng minh cải thiện.
- B đã có runner sử dụng đầu ngón gán nhãn độc lập với hình học A. Điểm số B và đối chứng A/B/C trên tập độc lập chờ nhãn đã duyệt. D chưa chạy. Phân tích nguồn tham khảo và giới hạn nằm trong model card. [Số đo và kết quả từng ảnh](EXPERIMENT_RESULTS.json) · [Model card](MODEL_CARD.md)

## Chạy lại

Từ thư mục gốc repo, dùng môi trường 3.12 đã cài trên máy này. Có thể dựng lại môi trường Windows x64 từ [danh sách phiên bản](requirements-cv312.txt). Checkpoint chính thức được giữ ngoài Git, SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`. [Checkpoint Hand Landmarker do Google công bố](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/web/vision/README.md)

```powershell
$cvPython = '.\.local-pilot\venv\music-coach\runtime\Scripts\python.exe'
$checkpoint = '.local-pilot/venv/music-coach/hand_landmarker.task'
$regression = '.local-pilot/venv/music-coach-qa-2026-12-07/photos-thumb'
& $cvPython -m aiassist.music_coach.research.lab --model $checkpoint
& $cvPython -m aiassist.music_coach.research.experiment --model $checkpoint --regression-media $regression --out .local-pilot/venv/music-coach-research/repeat.json
```

Ứng dụng mở ở `http://127.0.0.1:8765`. Chọn ảnh, đánh dấu bốn góc theo thứ tự trên màn hình, rồi chạy từng bước phát hiện tay, chiếu đầu ngón và đối chiếu thế bấm. Ảnh chỉ được gửi vào bước phát hiện qua loopback. Bước chiếu cũng nhận nhãn đầu ngón nhập tay từ Dataset Lab. Trường khoảng cách từng dây trong bảng dùng phần trăm bề rộng cần đàn sau phép chiếu.

Thêm `--reviewed-manifest` và `--private-media` để đánh giá tập đã duyệt. Dùng validation để quyết định phương án, cố định cấu hình rồi mới chạy `--split test`. Runner kiểm tra người chơi, phiên và checksum trước khi chọn tập. Tập 20 ảnh luôn là phép kiểm hồi quy thăm dò. [Quy trình chuẩn bị manifest](DATASET_CARD.md)

## Cách tính chỉ số

| Chỉ số | Mẫu số và cách tính |
|---|---|
| Tỷ lệ phát hiện tay | Tỷ lệ ảnh có đúng một tay đủ 21 mốc. Khi có nhãn, báo thêm recall trên ảnh chuyên môn ghi nhận đúng một tay. |
| Sai số đầu ngón | Khoảng cách Euclid theo pixel sau EXIF và thu nhỏ cạnh dài tối đa 960 px. Báo trung bình, trung vị và số cặp ghép được trên bốn ngón của baseline. |
| Accuracy dây/ngăn | Đếm đúng từng trường trên các điểm tiếp xúc được xác nhận. Dự đoán bị loại tính là sai. |
| Exact Match | So tập vị trí dây/ngăn trên ảnh có đủ trạng thái bốn ngón. Trường hợp hỏng khâu phát hiện hoặc hiệu chỉnh tính là không khớp. |
| Precision, Recall, F1 | Cảnh báo là `position_difference`. Nhãn thật là đúng/sai do chuyên môn xác nhận. Báo TP, FP, FN, TN và để trống khi mẫu số bằng 0. |
| Thiếu bằng chứng và cảnh báo sai | Thiếu bằng chứng chia số ảnh. Cảnh báo sai là FP chia số ảnh được xác nhận đúng. |
| Latency P50/P95 | Đo theo từng ảnh, tách bộ phát hiện gồm khởi tạo khỏi bước ánh xạ/đối chiếu. P95 lấy hạng gần nhất. |

**Trạng thái nghiệm thu CV** · Chưa đạt tiêu chí. Đã có dữ liệu thô cho pilot, công cụ phân tích và runner tái lập. Chưa có ground truth độc lập được duyệt, tập kiểm tra theo người chơi hoặc bằng chứng C tốt hơn A.
