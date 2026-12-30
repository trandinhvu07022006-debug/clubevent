# V8 · Ma trận kiểm thử

Kết quả ngày 30/12/2026 trên commit `e8dcdc8`. Mọi bài chạy với dữ liệu mẫu, cơ sở dữ liệu và cổng riêng.

| Nhóm | Cách chạy | Kết quả |
|---|---|---|
| Kiểm tra Django, migration thiếu | `manage.py check`, `check --deploy`, `makemigrations --check` | Đạt |
| Đơn vị và tích hợp, SQLite | `manage.py test --settings=config.settings_test` | 1294 bài: 1255 đạt, 0 hỏng, 39 bỏ qua |
| Đơn vị và tích hợp, MySQL 8.4 và Redis | Như trên, với `KMG_TEST_DB_ENGINE=mysql` và `KMG_TEST_REDIS_URL` | 1294 bài: 1291 đạt, 0 hỏng, 3 bỏ qua |
| Ma trận 21 vai trò | `organization/test_v8_actor_matrix.py` | Đạt |
| Kịch bản 12 bước | `deployment/v800/flow_audit.py` | Chrome 12/12, Firefox 12/12, WebKit 12/12 |
| Dùng thử từng tính năng | `deployment/v800/feature_audit.py` | 121/121 đạt, 0 lỗi trang, còn 0 biểu mẫu chưa gửi thử trong 140 |
| Quét giao diện sáu cỡ màn hình và WCAG 2.1 AA | `deployment/v800/ui_audit.py --axe` | Đã mở 1077 trang với 16 vai trò trong 271 giây. 0 vấn đề khác nhau, 140 biểu mẫu khác nhau. |
| Đặt vé đồng thời qua HTTP | `deployment/v800/race_audit.py` | 24 người đặt cùng lúc, 5 chỗ, đúng 5 vé |
| Tốc độ trả lời | Đo trong bài dùng thử | P50 64 ms, P95 165 ms trên 889 lượt mở trang |
| Nâng cấp từ V7.3.6.9 | `deployment/v800/upgrade_rehearsal.py` | 882 và 2023 dòng, không mất dòng, không mồ côi, quay lui khớp từng ô |
| Sao lưu, khôi phục, đặt lại | `deployment/v800/demo.py` | Đạt trên bản diễn tập |
| KMG AI, bộ phát triển | `aiassist/test_v8_questions.py` | 215/215 |
| KMG AI, bộ giữ lại | Như trên | 202/209 |
| KMG AI, hội thoại và vai trò | `aiassist/test_v8_dialogues.py` | conversations dev 41/41; conversations holdout 41/41; actors dev 51/51; actors holdout 51/51; không lộ dữ liệu trái quyền |
| KMG AI, bộ hồi quy 411 câu | `deployment/v734/ai_gate.py` | 330/411 đúng tuyến, chưa đạt ngưỡng 370, xem B-02 |
| Phụ thuộc | `pip-audit` | 1 lỗ hổng ở Pillow, chưa có bản vá, xem B-01 |

Bài bỏ qua là bài dành riêng cho cơ sở dữ liệu còn lại hoặc cho môi trường không có trên máy.

## CI trên GitHub

Đạt: kiểm thử SQLite, kiểm thử MySQL và Redis, quét giao diện. Đỏ: `ai-quality-411` (B-02), `dependency-audit` (B-01), `docker-build-check` (B-03).

## Chưa thử

| Nội dung | Lý do |
|---|---|
| OTP tới hộp thư Gmail thật | Chưa có hộp thư được phép dùng, B-05 |
| Điện thoại, camera, micro, đàn thật và trình duyệt Edge | Không có thiết bị, máy không cài Edge, B-06 |
| Ảnh người bấm đàn thật | Mới thử mô hình với 3 ảnh bàn tay người, không có đàn |
| Nâng cấp trên bản sao dữ liệu thật | Cần chủ dự án cho phép |
| V8 trên Cloudflare | Chưa đưa lên |
