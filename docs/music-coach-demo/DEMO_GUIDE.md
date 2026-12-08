# Hướng dẫn trình diễn 5 phút

## Khởi chạy

Mở PowerShell trong worktree `D:\clubevent\kmg-academic-research-demo`. Dùng Python 3.12 đã có Django, Pillow và MediaPipe, cùng checkpoint Hand Landmarker. Trên máy dự án, các đường dẫn đã kiểm tra là

```powershell
$cvPython = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\runtime\Scripts\python.exe'
$checkpoint = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\hand_landmarker.task'
$photos = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach-qa-2026-12-07\photos-thumb'
& $cvPython deployment/music_coach_qa/run_academic_demo.py --checkpoint $checkpoint --photos $photos
```

Mở địa chỉ loopback in trong terminal, mặc định `http://127.0.0.1:8765/troly/huan-luyen/music-coach/demo/`. Đăng nhập bằng tài khoản tạm in ngay dưới địa chỉ. Dừng bằng Ctrl+C. Mỗi lần chạy tạo SQLite và kho file trong thư mục tạm của tiến trình. Studio cũ vẫn có nút CV Debugger và nút mở trình diễn. Có thể đổi cổng bằng `--port 8766`.

Trên máy chiếu, có thể dùng nút **Thu gọn** ở thanh điều hướng bên trái để dành thêm chỗ cho ảnh và đồ thị.

`--photos` nhận thư mục chứa bản QA đã lưu, gồm `13.jpg`, `05.jpg` và `04.jpg` đúng checksum trong manifest. Có thể bỏ cờ này rồi mở ảnh đã được phép sử dụng từ máy và đánh dấu bốn mốc thủ công. Tính toán audio chỉ dùng JavaScript trình duyệt. Nếu thiếu môi trường CV, đề nghị duyệt dùng runtime Python 3.12 và các phiên bản ghi ở báo cáo kiểm thử trước khi cài hoặc tải checkpoint.

## Kịch bản

| Thời gian | Thao tác | Điều cần giải thích |
|---|---|---|
| 0:00–0:30 | Mở **Tổng quan demo** | Bài toán gồm vị trí từ ảnh và cao độ từ âm thanh |
| 0:30–1:35 | Mở CV Debugger, chọn ảnh C rồi bấm **Phát hiện tay** | Chỉ vào khung tay và 21 điểm. Dùng màu để phân biệt mốc tay và mốc cần |
| 1:35–2:35 | Bấm **Chạy toàn bộ**, mở phần Homography | Chỉ bốn mốc vàng, ma trận H, lưới sau chiếu, đầu ngón được nhận hoặc loại. Đọc thời gian từng tầng |
| 2:35–3:00 | Chọn ảnh D rồi chạy toàn bộ | Chỉ trạng thái thiếu bằng chứng và nguyên nhân không thấy tay nếu đúng với lượt chạy |
| 3:00–4:00 | Mở **Phân tích WAV**, dùng **Thử La 440 Hz tổng hợp** | Nối waveform với đỉnh FFT, kết quả YIN, MIDI 69 và A4. Có thể dùng WAV nốt đơn thật đã có quyền |
| 4:00–5:00 | Về dashboard | Đọc kết quả 20 ảnh, phân biệt số trạng thái thăm dò với accuracy. Kết bằng kiến trúc hợp nhất dự kiến |

Nếu checksum ảnh lệch, Lab hiện lỗi và vẫn nhận ảnh thủ công. Nếu detector trả thiếu bằng chứng, giữ kết quả để chỉ rõ tầng dừng. Nếu WAV lỗi định dạng, dùng tín hiệu La tích hợp để trình bày thuật toán.

[Nguồn ảnh, nguồn số liệu](EXPERIMENT_RESULTS.md) · [Kiểm thử](TEST_REPORT.md)
