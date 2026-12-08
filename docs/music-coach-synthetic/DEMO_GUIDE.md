# Trình diễn 5 phút

Worktree v0.4.1 trên máy dự án ở `D:\clubevent\kmg-synthetic-dataset-evaluation`. ZIP đã giải nén ở `D:\clubevent\KMG_Synthetic_Test_Kit_v1`. Dùng runtime CV Python 3.12 sẵn có và Node 24.

```powershell
Set-Location 'D:\clubevent\kmg-synthetic-dataset-evaluation'
$py = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\runtime\Scripts\python.exe'
$kit = 'D:\clubevent\KMG_Synthetic_Test_Kit_v1'
$model = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\hand_landmarker.task'
$photos = 'D:\clubevent\kmg-academic-research-demo\.local-pilot\academic-demo-kit\photos'
& $py -m aiassist.music_coach.research.synthetic_runner --dataset $kit --out-dir .local-pilot/synthetic-runs --mysqld 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe'
& $py deployment/music_coach_qa/run_academic_demo.py --checkpoint $model --photos $photos --synthetic-kit $kit --synthetic-reports .local-pilot/synthetic-runs --port 8767
```

Runner ghi báo cáo riêng sau mỗi lượt. Bỏ `--mysqld` để chỉ thử SQLite. Thêm `--full-mysql` để chạy full regression MySQL. Launcher in URL và thông tin đăng nhập tạm. Mở `http://127.0.0.1:8767/troly/huan-luyen/music-coach/demo/` trên máy đang chạy.

| Thời gian | Thao tác |
|---|---|
| 0:00–1:00 | Mở **Dữ liệu mô phỏng và kiểm thử**. Nêu phạm vi 96 ảnh, 100 WAV và mục đích kiểm tra thuật toán. |
| 1:00–2:00 | Mở sơ đồ C rồi ca `no_hand`. Chỉ mốc hiệu chỉnh, ô kỳ vọng và bảng A/B/C. |
| 2:00–3:10 | Chọn `sine-220hz` và bấm **Phân tích mẫu**. Chỉ waveform, phổ FFT và A3/MIDI 57. |
| 3:10–4:00 | Xem biểu đồ sai số cents và SQL hai backend. Giải thích seed 519 và rollback. |
| 4:00–5:00 | Mở CV Debugger với ảnh guitar thật để giới thiệu MediaPipe. Kết bằng quy trình chuyển sang bộ thật có consent và nhãn đã duyệt. |

[Kết quả](EXPERIMENT_RESULTS.md) · [Quy trình](EXPERIMENT_PROTOCOL.md)
