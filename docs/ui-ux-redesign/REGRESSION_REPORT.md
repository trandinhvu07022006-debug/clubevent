# Hồi quy và bàn giao

Worktree `D:\clubevent\kmg-ui-simplification`, nhánh `feature/kmg-ui-simplification`. Baseline `98bc2f0f7e2a44cb6e8d4d7f0500758c13d4f59a` đối chiếu trên origin. Bộ kiểm thử chạy bằng cấu hình test hoặc instance MySQL tạm riêng.

| Cổng kiểm thử | Kết quả | Phạm vi |
|---|---|---|
| Django system check, migration drift | PASS | 0 vấn đề, 0 migration mới |
| Full SQLite | PASS | 795 ca, 774 đạt, 21 skip theo cấu hình backend, 300,096 giây |
| Cổng MySQL 8.4.13 cách ly | PASS | 69 ca, 68 đạt và 1 skip. Kiểm FK/schema, 16 bảng, 8 thế bấm, seed 519 và rollback dữ liệu synthetic |
| Kiểm thử UI và nghiên cứu tập trung | PASS | 99 ca. Thêm 5 ca xác nhận biểu mẫu Studio, quyền và lối ứng tuyển |
| KMG AI `evaluate_ai` | PASS | Ý định 38/38 dev, 22/22 holdout, 50/50 blind. RAG 13/13 và 8/8. Che PII 6/6. Bảo mật và Music/Companion 7/7 |
| DSP Node | PASS | 6 ca, gồm WAV lỗi, im lặng và nhiễu |
| Playwright UI audit của repo | PASS | 312 lượt, 0 lỗi nghiêm trọng, 0 tràn, 0 SVG kích thước 0. Rà lại 7 cảnh báo nền gradient/ảnh bằng phép đo trên pixel đã render |
| Ma trận UI 8 vai trò | PASS | 264 lượt, 6 viewport, 2 theme, 0 lỗi JavaScript/assets và 0 tràn ngang |
| Luồng nghiên cứu | PASS | Ảnh QA số 13 giữ 21 mốc, kết quả phép chiếu render, fixture WAV 220 Hz ra A3, ca synthetic `no_hand` giữ 3 PASS |
| Kiểm tra truy cập URL trực tiếp | PASS | Qua 12 ca đối chiếu trước/sau, khách chưa đăng nhập nhận 302 và ứng viên, thành viên, cố vấn nhận 403 ở URL Studio và Research. Ứng viên mở Tin nhắn trực tiếp nhận 403 |
| Benchmark guitar thật | BLOCKED | Dữ liệu nhãn độc lập vẫn cần chuyên môn duyệt |
| GitHub Actions của nhánh mới | NOT RUN | Commit đang chờ phê duyệt push |
| Cú pháp Python và JavaScript | PASS | Python biên dịch các tệp thay đổi, Node kiểm cú pháp. Ruff chưa chạy do môi trường thiếu gói |

Bộ hồi quy bao gồm AI Knowledge, RAG, Show, Ticketing, Finance, Workspace và Chat. Giới hạn và nội dung kiểm thử trình duyệt được ghi riêng. Mọi thao tác ghi trong các lượt kiểm thử chỉ diễn ra trên SQLite hoặc MySQL cách ly. [Responsive](RESPONSIVE_TEST_REPORT.md) · [Tiếp cận và truy vấn](ACCESSIBILITY_REPORT.md) · [Ảnh trước/sau](BEFORE_AFTER.md)

## Cách xem preview

Máy dự án mở `http://127.0.0.1:8775/tong-quan/`. Tệp `.local-pilot/ui-redesign/tai-khoan-demo.txt` ghi tài khoản QA của Thành viên, Ứng viên và Admin. Muốn kiểm tra Studio, đăng nhập Admin rồi mở **KMG AI → AI Studio → Mở nghiên cứu Music Coach**.

Để chạy lại trên máy hiện tại, dùng Python CV 3.12 và launcher cục bộ `.local-pilot/ui-redesign/serve.py` với một cổng loopback trống. Launcher chạy migrate và seed fixture trong một thư mục SQLite tạm do `config.settings_test` tạo, đặt đường dẫn bộ mẫu, rồi phục vụ bằng `runserver`. Có thể dùng `deployment/music_coach_qa/run_academic_demo.py` đã có trong repo để mở riêng Research theo hướng dẫn v0.4.1.

## Git

Commit triển khai ở nhánh riêng. Ảnh, dataset, tài khoản QA, cấu hình thử nghiệm và báo cáo thô nằm cục bộ. Lệnh push đề xuất chờ chủ dự án phê duyệt.

```powershell
git push -u origin feature/kmg-ui-simplification
```
