# Kiểm thử Research Foundation v0.3

Worktree `feature/kmg-music-coach-research-lab`, HEAD `69155f96a1f99b17e3f328affb569598fe1e5a1b` và các thay đổi Foundation chờ duyệt. Baseline tham chiếu `66612ef594eea5a856459170cf2c6248fb4cba1a`. Bản sửa Tài chính riêng ở `60e6cc21ca5638492f2822fc7e147fc282b4a281`.

| # | Kiểm tra | Trạng thái và bằng chứng |
|---:|---|---|
| 1 | Python syntax, lint và JavaScript | **PASS**. `compileall`, Ruff selector CI `E9,F63,F7,F82`, `node --check`. |
| 2 | Django system check | **PASS**. 0 issues. |
| 3 | Migration drift | **PASS**. Một migration có chủ đích cho Dataset, `makemigrations --check --dry-run` báo no changes detected. |
| 4 | Unit CV | **PASS**. So hình học A với engine cũ, đủ 20 ảnh hồi quy. Các ca detector thiếu tay/mốc, nhiều tay, checkpoint/runtime thiếu đều chạy. |
| 5 | OverflowError | **PASS**. Kiểm tra số nguyên 400 chữ số, boolean, NaN, Infinity, góc suy biến và giao nhau. |
| 6 | Tọa độ overlay | **PASS**. Chrome giữ tọa độ đầu ngón chuẩn hóa trong sai số 0,01 khi click ở zoom 150%. |
| 7 | Validate upload | **PASS**. Tệp giả ảnh, MIME lệch, vượt số lượng, trùng, upload thật trên fixture synthetic và kiểm checksum. |
| 8 | Ownership và bảo mật | **PASS**. Guest, người khác, chủ và người duyệt được kiểm tra. FileResponse trong private vault, cache no-store. Thiếu CSRF ở API và upload bị từ chối. |
| 9 | Validate annotation | **PASS**. Trạng thái sáu dây, nhãn hỏng, version cũ, kiểu dữ liệu. |
| 10 | Luồng duyệt | **PASS**. Draft, annotated, pending, reject, sửa revision, approve độc lập. Retention ẩn ảnh quá hạn và thu hồi xóa ảnh fixture. |
| 11 | Rò rỉ nhóm | **PASS**. Cụm người chơi nối qua các phiên giữ nguyên nhóm. Seed tái lập. Ảnh trùng và corpus cũ bị cô lập. |
| 12 | Export | **PASS**. JSON, JSONL, CSV, SHA-256 và phạm vi đồng ý. Mã hồ sơ đồng ý nằm trong kho nội bộ. |
| 13 | Metrics và registry | **PASS**. Mẫu số, coverage, selective accuracy, FPR/FNR, kiểm checksum checkpoint và giữ run. CLI A/B/C chạy checkpoint thật với fixture synthetic được gán nhãn riêng. |
| 14 | Seed idempotency | **PASS**. MySQL cách ly tạo 519 dòng, lượt sau tạo 0. Snapshot cả 16 model giống nhau. SQLite cách ly cũng chạy migration và seed trong harness browser và CLI. |
| 15 | SQLite | **PASS**. Bộ Music Coach và Dataset Lab cuối lượt đạt 52/52. |
| 16 | MySQL 8.4.13 | **PASS**. Nhóm SQL, bảo mật, Accounts, Tài chính, KMG AI và Music Coach chạy 362 ca, 361 đạt và 1 skip. Chạy lại nhóm Music Coach và Dataset Lab cuối lượt đạt 52/52. |
| 17 | KMG AI | **PASS**. `evaluate_ai` đạt intent 38/38, 22/22, 50/50, RAG 13/13 và 8/8, PII 6/6, bảo mật Music/Companion 7/7. |
| 18 | Full system regression | **PASS**. SQLite trên worktree chạy 778 ca, 757 đạt và 21 skip. Lượt 52 ca xác nhận lại các thay đổi khoá split và kết quả theo ô sau hồi quy. |
| 19 | Playwright desktop/mobile | **PASS**. Chrome 390 và 1280 px. Điều hướng từ AI Studio, ảnh thật qua checkpoint, lưới và bảng trace. Upload, gán nhãn rồi duyệt qua tài khoản thứ hai với fixture synthetic. |
| 20 | Light/dark | **PASS**. Bốn tổ hợp giữa hai viewport và hai giao diện. |

- **BLOCKED** · Độ chính xác độc lập của CV. Chưa có tập nhãn duyệt đủ để đánh giá. [Báo cáo CV](CV_RESEARCH_REPORT.md)
- **NOT RUN** · Redis thật, GitHub Actions cho worktree, thiết bị camera, các bộ audio và production.

Các lượt migration và seed kiểm thử dùng DB riêng. Cơ sở dữ liệu SQLite của checkout chính giữ cùng SHA-256. Không thu log bằng token hay ảnh người tham gia cho tài liệu bàn giao.
