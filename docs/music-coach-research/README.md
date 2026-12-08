# Music Coach Research Lab trong AI Studio

Công cụ nghiên cứu dành cho người đã có quyền AI Studio. Từ `/troly/huan-luyen/`, mở **Nghiên cứu Music Coach** để phân tích ảnh, quản lý nhãn, xem thực nghiệm và đăng ký metadata mô hình.

## Bật trong môi trường nghiên cứu

Worktree dùng lại Python 3.12, checkpoint và venv của checkout chính. Xác nhận đang dùng database nghiên cứu trước khi chạy migration. `config.settings_test` dùng database và kho tệp tạm theo tiến trình, phù hợp kiểm thử. Để giữ dữ liệu qua các phiên làm việc, cấu hình một database nghiên cứu và private vault riêng theo quy trình của dự án.

```powershell
$researchPython = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\runtime\Scripts\python.exe'
$env:MUSIC_COACH_RESEARCH_ENABLED = '1'
$env:MUSIC_COACH_MODEL_PATH = 'D:\clubevent\clubevent\.local-pilot\venv\music-coach\hand_landmarker.task'
$env:MUSIC_COACH_RESEARCH_MODEL_VERSION = 'Hand Landmarker float16 v1'
& $researchPython manage.py check --settings=config.settings_test
& $researchPython manage.py runserver 127.0.0.1:8765 --settings=config.settings_test --noreload
```

Lệnh `runserver` ở trên dùng để kiểm tra cấu hình/đường dẫn. Để thực hành đủ luồng, có thể dùng `config.settings_local` từ worktree mới. Cấu hình này dùng SQLite, kho riêng và khóa cục bộ trong worktree. Chỉ chạy ba lệnh dưới sau khi xác minh đây là môi trường thử nghiệm tách biệt.

```powershell
& $researchPython manage.py migrate --settings=config.settings_local
& $researchPython manage.py createsuperuser --settings=config.settings_local
& $researchPython manage.py runserver 127.0.0.1:8765 --settings=config.settings_local --noreload
```

Danh mục hợp âm cần seed bằng `seed_music_coach --apply` trên DB thử nghiệm. Thêm một tài khoản AI Studio khác khi cần duyệt nhãn. Qua kiểm thử tự động, database tạm được khởi tạo và server được chạy trong cùng tiến trình.

## Đọc theo nhiệm vụ

- [Academic Research Demo v0.4](../music-coach-demo/RESEARCH_OVERVIEW.md) · [Kịch bản trình diễn 5 phút](../music-coach-demo/DEMO_GUIDE.md)
- [Báo cáo kỹ thuật v0.3.1 và giao thức nhập ảnh](V031_TECHNICAL_REPORT.md) · [Kiểm thử và bàn giao v0.3.1](V031_TEST_REPORT.md)
- [Baseline và runtime](BASELINE_REPORT.md) · [Kiến trúc](ARCHITECTURE.md)
- [CV pipeline](CV_PIPELINE.md) · [Hướng dẫn CV Debugger](DEBUGGER_GUIDE.md)
- [Dataset Lab](DATASET_GUIDE.md) · [Quy trình nhãn](ANNOTATION_PROTOCOL.md) · [Dataset Card](DATASET_CARD.md)
- [Đánh giá A/B/C](EVALUATION_PROTOCOL.md) · [Model Card](MODEL_CARD.md) · [Kết quả JSON](EXPERIMENT_RESULTS.json)
- [Kế hoạch nghiên cứu audio](AUDIO_RESEARCH_PLAN.md) · [Nguồn dữ liệu](DATA_SOURCE_INVENTORY.md) · [Thiết kế audio](AUDIO_BASELINE_DESIGN.md)
- [Kiểm thử](TEST_REPORT.md) · [Vấn đề đang mở](KNOWN_ISSUES.md) · [Thay đổi](CHANGELOG.md) · [Bàn giao và việc tiếp theo](NEXT_TASKS.md)
