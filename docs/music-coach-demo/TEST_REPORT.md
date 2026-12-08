# Báo cáo kiểm thử Academic Research Demo v0.4

Thử nghiệm tại worktree `feature/kmg-academic-research-demo` ngày 08/12/2026. Trước triển khai, tham chiếu từ xa và HEAD của `feature/kmg-music-coach-research-lab` đều là `69155f96a1f99b17e3f328affb569598fe1e5a1b`. Nhánh demo gồm snapshot Research Lab v0.3.1 `e2ddad462254c13428d254870914a72d3387a73c`, commit tính năng demo và cập nhật bàn giao. Worktree nghiên cứu gốc giữ nguyên trạng thái Git.

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Django check | PASS | 0 issues trên `config.settings_test` |
| Regression Music Coach và Data Foundation | PASS | 61 ca với Python 3.12.16 và SQLite cô lập |
| Regression Django toàn repository | PASS | 787 ca, 21 skip, 241,294 giây. SQLite cô lập trên venv của repository. |
| Kiểm định KMG AI | PASS | Ý định 38/38 dev, 22/22 holdout, 50/50 blind. Tri thức 13/13 dev và 8/8 holdout. Che PII 6/6, bảo mật/Music/Companion 7/7. |
| WAV và DSP | PASS | 6 ca Node 24.20.0. Xác minh PCM 8/16/24/32 bit, FFT, pitch, MIDI, họa âm, im lặng, nhiễu và đầu vào hỏng |
| Chrome/Playwright qua launcher | PASS | 4 tổ hợp 1366/390 px và sáng/tối. Đăng nhập tạm, dashboard, CV thật, Homography, hai đồ thị audio, WAV hợp lệ, im lặng và WAV hỏng. Không tràn ngang, lỗi JavaScript hoặc POST khi phân tích WAV. |
| Hồi quy CV trên 20 ảnh thật | PASS | So từng trường của 20 cặp sau khi bỏ thời gian. Các đầu ra A/C trùng bản JSON nghiên cứu. |
| Quyền và toàn vẹn ảnh | PASS | Kiểm tra quyền AI Studio, khóa production, checksum, danh sách ảnh cố định và chống cache trên ảnh mẫu |
| Đánh giá CV độc lập | BLOCKED | Chờ dữ liệu có nhóm người/phiên và nhãn tiếp xúc đã duyệt |
| Bản ghi guitar thật cho prototype audio | NOT RUN | Chưa tìm thấy tệp audio guitar có sẵn trong workspace và ZIP bàn giao |
| MySQL trên máy bàn giao | NOT RUN | Demo dùng SQLite tạm và kiểm thử cục bộ. Theo dõi CI của nhánh đã xuất bản trên GitHub Actions. |

Lượt regression đầu phát hiện liên kết CV Debugger trực tiếp bị mất khi thêm dashboard. Đã khôi phục cả hai lối vào trong AI Studio và chạy lại suite đầy đủ. Ruff và kiểm tra cú pháp JavaScript đều đạt.

## Kiểm chứng khi bàn giao

- Worktree demo sạch trước khi cập nhật tài liệu, đúng nhánh `feature/kmg-academic-research-demo`. Phần đang chỉnh ở worktree `feature/kmg-music-coach-research-lab` giữ riêng.
- Regression SQLite toàn repository đạt 787 ca, 21 skip, trong 204,583 giây. Django check, 61 ca Music Coach/Data Foundation, 6 ca Node, Ruff và 4 cấu hình Chrome cũng đạt khi chạy lại.
- Chrome dùng đúng ba ảnh và hai WAV trong thư mục mẫu bàn giao. Đối chiếu CV từng ảnh khớp 20/20 bản ghi ngoài thời gian.
- Quét tên tệp và nội dung các blob sẽ được đẩy, gồm snapshot Research Lab. Rà mẫu secret, định danh cá nhân, ảnh, audio, dataset thô, checkpoint, file DB và tệp môi trường. Media trình chiếu và checkpoint giữ ở máy cục bộ. Metadata Git của các commit chưa xuất bản dùng địa chỉ GitHub noreply.

## Kết quả quan sát

- Trên trình duyệt, ảnh C `13` có 21 mốc và một ô ứng viên khác mẫu. Ảnh Dm `05` có 21 mốc nhưng không có đầu ngón được chấp nhận. Ảnh D `04` trả thiếu bằng chứng do không phát hiện tay. Các ảnh đều ghi nguồn và giấy phép trực tiếp trên UI. [Nguồn ảnh](EXPERIMENT_RESULTS.md)
- Với WAV sin 220 Hz nhập từ máy, trình duyệt trả YIN 220,02 Hz, A3, MIDI 57 và đỉnh FFT 218,75 Hz. Độ lệch đỉnh FFT phản ánh bước tần số của bin. Tín hiệu tổng hợp tích hợp cho A4 và MIDI 69.
- Trong lần chạy hồi quy có các tiến trình kiểm thử đồng thời, detector gồm khởi tạo có P50 163,876 ms và P95 193,240 ms. Dashboard Debugger hiển thị thời gian của yêu cầu hiện tại. Các số này phụ thuộc máy, tải và cách mã hóa ảnh.
- SQLite vận hành có SHA-256 `9040ccfbde95c10564c5d4eeb713bfc3ee1817b731df389effb6f33f17386b38` trước và sau thử nghiệm. Launcher đặt DB là SQLite tạm qua `config.settings_test`.

## Cách chạy lại

```powershell
node --test deployment/music_coach_qa/test_audio_demo.mjs
python manage.py check --settings=config.settings_test
python manage.py test aiassist.music_coach music_coach_data --settings=config.settings_test --noinput
python manage.py test --settings=config.settings_test --noinput
python manage.py evaluate_ai --with-migrate --settings=config.settings_test
```

Với CV, dùng Python 3.12.16, MediaPipe 0.10.21, Pillow 13.0.0 và NumPy 1.26.4 đã có. Checkpoint SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`. Từ worktree demo, chạy `python -m aiassist.music_coach.research.experiment --model CHECKPOINT --regression-media QA_PHOTOS --out NEW_REPORT.json` để tái lập tập 20 ảnh. Mở launcher theo hướng dẫn để chạy lại kịch bản trình duyệt. [Trình diễn](DEMO_GUIDE.md)
