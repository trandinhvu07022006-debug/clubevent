# Hướng dẫn trình diễn 5 phút

## Khởi chạy

Mở PowerShell trong worktree `D:\clubevent\kmg-academic-research-demo`. Khi cần lấy mã trên máy khác, clone nhánh demo.

```powershell
git clone --single-branch --branch feature/kmg-academic-research-demo https://github.com/trandinhvu07022006-debug/clubevent.git kmg-academic-research-demo
Set-Location kmg-academic-research-demo
```

Dùng Python 3.12 đã có Django, Pillow và MediaPipe, cùng checkpoint Hand Landmarker. Trên máy bàn giao đã chuẩn bị bộ ảnh và WAV trong `.local-pilot/academic-demo-kit`.

```powershell
$cvPython = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\runtime\Scripts\python.exe'
$checkpoint = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\hand_landmarker.task'
$photos = (Resolve-Path -LiteralPath '.local-pilot/academic-demo-kit/photos').Path
& $cvPython deployment/music_coach_qa/run_academic_demo.py --checkpoint $checkpoint --photos $photos
```

Mở địa chỉ loopback in trong terminal, mặc định `http://127.0.0.1:8765/troly/huan-luyen/music-coach/demo/`. Đăng nhập bằng tài khoản tạm in ngay dưới địa chỉ. Dừng bằng Ctrl+C. Mỗi lần chạy tạo SQLite và kho file trong thư mục tạm của tiến trình. Studio cũ vẫn có nút CV Debugger và nút mở trình diễn. Có thể đổi cổng bằng `--port 8766`.

Trên máy khác, thay `$cvPython` và `$checkpoint` bằng đường dẫn môi trường CV của máy đó. Mở thư mục ảnh mẫu theo hướng dẫn ở dưới.

Trên máy chiếu, có thể dùng nút **Thu gọn** ở thanh điều hướng bên trái để dành thêm chỗ cho ảnh và đồ thị.

`--photos` nhận thư mục chứa `13.jpg`, `05.jpg` và `04.jpg` đúng checksum. Nếu máy mới chưa có bản QA, xem cách chuẩn bị bộ mẫu. Có thể bỏ `--photos` rồi mở ảnh được phép sử dụng từ máy và đánh dấu bốn mốc thủ công. Đối chiếu phiên bản Python và SHA-256 của checkpoint với báo cáo kiểm thử trước buổi trình bày. Tính toán audio chạy ngay trong trình duyệt. [Chuẩn bị mẫu](SAMPLE_DATA.md) · [Môi trường và checksum](TEST_REPORT.md)

## Kịch bản

| Thời gian | Thao tác | Điều cần giải thích |
|---|---|---|
| 0:00–0:30 | Mở **Tổng quan demo** | Bài toán gồm vị trí từ ảnh và cao độ từ âm thanh |
| 0:30–1:35 | Mở CV Debugger, chọn ảnh C rồi bấm **Phát hiện tay** | Chỉ vào khung tay và 21 điểm. Dùng màu để phân biệt mốc tay và mốc cần |
| 1:35–2:35 | Bấm **Chạy toàn bộ**, mở phần Homography | Chỉ bốn mốc vàng, ma trận H, lưới sau chiếu, đầu ngón được nhận hoặc loại. Đọc thời gian từng tầng |
| 2:35–3:00 | Chọn ảnh D rồi chạy toàn bộ | Chỉ trạng thái thiếu bằng chứng và nguyên nhân không thấy tay nếu đúng với lượt chạy |
| 3:00–4:00 | Mở **Phân tích WAV**, chọn `a3-220hz.wav` hoặc bấm **Thử La 440 Hz tổng hợp** | Nối waveform với đỉnh FFT, pitch YIN và MIDI. WAV mẫu cho A3, MIDI 57. Tín hiệu tích hợp cho A4, MIDI 69. Dùng `silence.wav` nếu muốn minh họa từ chối. |
| 4:00–5:00 | Về dashboard | Đọc kết quả 20 ảnh, phân biệt số trạng thái thăm dò với accuracy. Kết bằng kiến trúc hợp nhất dự kiến |

Nếu checksum ảnh lệch, Lab hiện lỗi và vẫn nhận ảnh thủ công. Nếu detector trả thiếu bằng chứng, giữ kết quả để chỉ rõ tầng dừng. Nếu WAV lỗi định dạng, dùng tín hiệu La tích hợp để trình bày thuật toán.

[Nguồn ảnh, nguồn số liệu](EXPERIMENT_RESULTS.md) · [Mẫu dùng khi trình bày](SAMPLE_DATA.md) · [Kiểm thử](TEST_REPORT.md)
