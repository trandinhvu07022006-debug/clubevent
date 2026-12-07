# Nghiệm thu tích hợp KMG Music Coach v0.2.1

Ngày kiểm thử 2026-12-07, múi giờ Việt Nam. Branch `feature/music-coach-integration`, nền `a2b12f897d2485c81c6cb626b490d035cfac7ea4`, commit mã được kiểm thử `a628f81850d4fb292b8acca817ba2784f4f27c5d`. Phạm vi commit là 28 tệp mã tích hợp và test hồi quy. [Diff, trạng thái checkout và đối chiếu SQLite đang sử dụng](logs/git-scope.log) · [Danh sách tệp](CHANGED_FILES.md).

**Kết luận nghiệm thu nhận diện ảnh thật — FAIL.** Có 0/20 mẫu đã hiệu chỉnh trả `position_match`, 7 trả `position_difference` và 13 trả `insufficient_evidence`. Cả 20 yêu cầu hoàn tất với HTTP 200. Kết quả kỹ thuật của API, giao diện và dữ liệu được ghi trong bảng dưới đây. [Vấn đề tồn đọng](KNOWN_ISSUES.md).

## Kết quả theo yêu cầu

| Hạng mục | Trạng thái | Kết quả |
|---|---|---|
| 1. Branch, commit và Git diff | PASS | Kiểm tra tracked, untracked và index. Xác định commit nền và commit mã, kiểm tra `git diff --cached --check` trước commit. Các thay đổi SQL và Tài chính có sẵn ở checkout nằm ngoài commit tích hợp. [Log](logs/git-scope.log) |
| 2. `geometry.point()` | PASS | Gói ZIP gốc tái hiện `OverflowError` với `10**400`. Sau khi kiểm tra kiểu và phạm vi trước khi chuyển sang `float`, hàm trả `ValueError` với dữ liệu sai và endpoint trả 400. Test bao phủ số nguyên cực lớn hai dấu, NaN, Infinity hai dấu, `True`, `False`, tọa độ ngoài `[0,1]` và hai đầu mút hợp lệ. [Tái hiện](logs/overflow-repro.log) · [Unit test](logs/unit.log) |
| 3. Unit test độc lập | PASS | 31/31 test của gói ZIP và 2/2 test điểm tọa độ mới. Trình chạy tự tìm đường dẫn import. Nhóm core/catalog chạy trên mã checkout, nhóm installer chạy trên gói ZIP trong thư mục tạm. [Log](logs/unit.log) |
| 4. Test Django Music Coach | PASS | 27/27 trên SQLite và 27/27 trên MySQL 8.4.13. Bao gồm 20 ca gốc của gói, 4 ca từ giai đoạn tích hợp và 3 ca HTTP bổ sung. [SQLite](logs/django-sqlite.log) · [MySQL](logs/migrate-mysql.log) |
| 5. Migration drift và migrate | PASS | `check` sạch, `makemigrations --check --dry-run` báo `No changes detected`, SQLite và MySQL cách ly đều áp dụng `music_coach_data.0001_initial` và kiểm tra kế hoạch migration rỗng. [SQLite](logs/migrate-sqlite.log) · [MySQL](logs/migrate-mysql.log) |
| 6. Seed và idempotence | PASS | Trên mỗi hệ quản trị, dry-run ghi 0, lần apply đầu tạo 519, lần hai tạo 0 và giữ đủ 519. So khớp toàn bộ hàng ở 16 model sau hai lần apply, bao gồm 30 hợp âm, 60 thế bấm, 360 vị trí. `check_music_coach` đạt. [SQLite](logs/migrate-sqlite.log) · [MySQL](logs/migrate-mysql.log) |
| 7. Kiểm soát API | PASS | Django Client khi bật kiểm tra CSRF xác nhận 401 cho khách có CSRF hợp lệ, 403 khi thiếu CSRF, 404 khi tắt cờ tính năng, 429 ở yêu cầu thứ 7/IP và IP khác vẫn được phục vụ. Body quá lớn trả 413. Ảnh vượt số byte, số pixel hoặc dưới cạnh tối thiểu trả 400 trước khi gọi detector. Chạy bộ giới hạn thật với LocMem, giả lập kết quả CV ở nhóm test này. [SQLite](logs/django-sqlite.log) · [MySQL](logs/migrate-mysql.log) |
| 8. MediaPipe và checkpoint | PASS / BLOCKED | Runtime CV cách ly Python 3.12.16, Django 5.2.20, MediaPipe 0.10.21, NumPy 1.26.4 chạy checkpoint thật trên CPU. Python 3.14.7 của `venv` chính thiếu MediaPipe, adapter trả `DetectorUnavailable`. [Runtime CV](logs/cv-benchmark.log) · [Runtime mặc định](logs/cv-default-runtime.log) |
| 9. Nhận diện trên ảnh guitar thật | PASS / FAIL | Đã chạy 27 ảnh guitar thật gắn nhãn hợp âm, có giấy phép và SHA-256 riêng. Detector tìm một bàn tay với 21 mốc ở 16/27 ảnh. 20 ảnh có mốc hiệu chỉnh được gửi tới API, tỷ lệ trả `position_match` là 0/20. [Manifest ảnh](PHOTO_MANIFEST.json) · [Log từng ảnh](logs/cv-benchmark.log) |
| 10. Thời gian mô hình và API | PASS | Đã đo riêng khởi tạo mô hình, inference và HTTP loopback. Dữ liệu chi tiết ở bảng hiệu năng. [Log](logs/cv-benchmark.log) |
| 11. Hồi quy chatbot và KMG | PASS / FAIL | `evaluate_ai` đạt tất cả nhóm. Snapshot sạch của commit chạy 753 test trên SQLite, 732 qua và 21 skip. Checkout đang làm chạy cùng 753 test, 727 qua, 5 lỗi template Tài chính và 21 skip. [Chatbot](logs/chat-eval.log) · [Snapshot commit](logs/django-clean-commit.log) · [Checkout](logs/django-full.log) |
| 12. Desktop/mobile và sáng/tối | PASS | Chrome 158.0.8127.108, `1280×900` và `375×812`, cả sáng và tối. Kiểm tra liên kết từ chat, upload, bốn mốc, API CV thật, hiển thị kết quả, chiều rộng, lỗi JavaScript/CSP/HTTP. Ca mobile sáng còn kiểm tra mở camera giả lập, chụp và dừng stream. [Log](logs/browser.log) |

## Ảnh và cách đo

- 27 ảnh từ Wikimedia Commons của Alexander Mikhalenko, Mjchael, Sameer Kale, Elenaf và DracoRoboter, theo CC BY-SA 3.0. Manifest lưu tên tác giả, trang nguồn, giấy phép, URL thumbnail, SHA-256, nhãn nguồn và mốc hiệu chỉnh. Các bản dùng suy luận được chuyển RGB, thu gọn với cạnh dài tối đa 960 px và mã hóa JPEG chất lượng 90. [Nguồn ảnh và ghi công đầy đủ](PHOTO_MANIFEST.json).
- Tám nhãn nguồn là A, Am, C, D, Dm, E, Em, G. Hai mươi ảnh được đánh dấu bốn mốc theo dây và thanh phím trước khi chạy mô hình. Một số giao điểm bị che được ước lượng bằng đường dây và phím nhìn thấy. Bảy ảnh còn lại chỉ chạy detector vì nhòe, mốc bị che hoặc nằm ngoài khung. Nhãn tham chiếu là tên hợp âm từ nguồn, còn mục tiêu ấy được truyền vào API như trong giao diện. Kết quả đo là mức khớp vị trí 2D với hợp âm đã chọn.
- Detector tìm được một bàn tay trên 13/20 ảnh có hiệu chỉnh. Trong 13 kết quả `insufficient_evidence`, 7 ảnh thiếu bàn tay và 6 ảnh có bàn tay với bằng chứng vị trí còn thiếu. Bảy ảnh `position_difference` đều có một bàn tay được nhận diện. Nguyên nhân ở từng ảnh còn cần nhãn đầu ngón, thế bấm và các mốc được đo độc lập. Các ảnh cùng tác giả có thể chung người chơi hoặc điều kiện chụp.

| Phép đo CPU tuần tự | n | p50 (ms) | p95 (ms) | Tối đa (ms) |
|---|---:|---:|---:|---:|
| Tạo `HandLandmarker` | 27 | 62,56 | 73,53 | 74,50 |
| `HandLandmarker.detect()` | 27 | 51,85 | 58,68 | 61,71 |
| HTTP POST loopback đến khi đọc hết phản hồi | 20 | 137,75 | 156,89 | 166,22 |

Máy kiểm thử Windows, CPU Intel Core i5-12500H và delegate XNNPACK. Import MediaPipe trước các mẫu mất 834,38 ms trong tiến trình đo. Lần đầu gọi API mất 151,14 ms sau import, gồm 74,50 ms tạo mô hình và 52,26 ms inference. Phần tạo mô hình lặp lại ở từng frame theo adapter hiện tại. HTTP chạy qua Django WSGI loopback với session và CSRF thật. Cache thử nghiệm được xóa giữa các mẫu đã hiệu chỉnh để phép đo đi qua detector. p95 dùng nearest rank. [Log hiệu năng](logs/cv-benchmark.log).

## Hồi quy và dữ liệu vận hành

- Chatbot qua intent 38/38 dev, 22/22 holdout, 50/50 blind, truy xuất tri thức 13/13 dev và 8/8 holdout, che PII 6/6, kiểm tra fallback và Security/Music/Companion 7/7. Providers dùng cấu hình kiểm thử. [Log](logs/chat-eval.log).
- Checkout đang làm báo cùng `TemplateSyntaxError` tại `templates/finance/hub.html:237` trong năm test Tài chính, phân quyền và hành trình theo vai trò. Bản trích xuất bằng `git archive` từ chính commit mã chạy qua cả năm ca này và kết thúc `OK (skipped=21)` sau 237,111 giây. [Checkout](logs/django-full.log) · [Snapshot commit](logs/django-clean-commit.log).
- Toàn bộ thao tác migration và seed chạy bằng `config.settings_test` trên SQLite tạm hoặc instance MySQL 8.4.13 với datadir riêng và cổng loopback động. `db.sqlite3` đang sử dụng giữ nguyên dung lượng 2.363.392 byte và SHA-256 `9040ccfbde95c10564c5d4eeb713bfc3ee1817b731df389effb6f33f17386b38` trước/sau. [Đối chiếu DB](logs/git-scope.log).

## Phạm vi còn lại

| Trạng thái | Hạng mục |
|---|---|
| BLOCKED | Nghiệm thu độ chính xác theo từng vị trí ngón trên bộ KMG có nhãn độc lập, có mốc hiệu chỉnh đo được và nhãn đúng/sai. |
| BLOCKED | Chạy detector bằng runtime Python 3.14.7 mặc định của checkout, nơi gói MediaPipe chưa có. |
| NOT RUN | Tải đồng thời kéo dài, Redis thật, HTTPS reverse proxy thật hoặc kiểm thử production. |
| NOT RUN | Camera phần cứng, Safari/Firefox và thiết bị di động vật lý. |

## Chạy lại

Từ checkout trên Windows, truyền đường dẫn gói ZIP v0.2.1 tin cậy vào runner. Trình chạy chỉ dùng Python, Pillow và các tệp test đã có trong ZIP cho nhóm độc lập.

```powershell
$env:KMG_TEST_DB_ENGINE = 'sqlite'
$env:PYTHONUTF8 = '1'
.\venv\Scripts\python.exe deployment/music_coach_qa/run_unit_tests.py "$env:USERPROFILE\Downloads\KMG_Music_Coach_Integration_v0.2.1.zip"
.\venv\Scripts\python.exe manage.py test aiassist.music_coach music_coach_data --settings=config.settings_test --keepdb -v 2
.\venv\Scripts\python.exe deployment/music_coach_qa/check_databases.py sqlite
.\venv\Scripts\python.exe deployment/music_coach_qa/check_databases.py mysql --mysqld 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe'
.\venv\Scripts\python.exe manage.py evaluate_ai --with-migrate --settings=config.settings_test
.\venv\Scripts\python.exe manage.py test --settings=config.settings_test --keepdb --noinput -v 2
```

Chạy `measure_cv.py` và `browser_check.py` bằng runtime CV 3.12 đã cài MediaPipe. `measure_cv.py` lấy mẫu theo manifest và xác minh checksum thumbnail, đồng thời tái dùng các tệp `{id}.jpg` đã có trong thư mục `--photos`. `browser_check.py --help` liệt kê tham số Chrome và Python/Playwright cho trình duyệt. Kết quả của lần chạy này dùng mẫu `13` và ảnh chụp của bốn tổ hợp được lưu trong `.local-pilot/venv/music-coach-qa-2026-12-07/screenshots/`.

```powershell
.\.local-pilot\venv\music-coach\runtime\Scripts\python.exe deployment/music_coach_qa/measure_cv.py --manifest docs/music-coach-qa/PHOTO_MANIFEST.json --photos .local-pilot/venv/music-coach-qa-2026-12-07/photos-thumb --model .local-pilot/venv/music-coach/hand_landmarker.task
```
