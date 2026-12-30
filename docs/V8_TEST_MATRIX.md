# V8 · Ma trận kiểm thử

Kết quả ngày 30/12/2026 trên commit `67d334b`. Các commit sau đó chỉ đổi tài liệu. Mọi bài chạy với dữ liệu mẫu, cơ sở dữ liệu và cổng riêng.

| Nhóm | Cách chạy | Kết quả |
|---|---|---|
| Kiểm tra Django, migration thiếu | `manage.py check`, `check --deploy`, `makemigrations --check` | Đạt |
| Đơn vị và tích hợp, SQLite | `manage.py test --settings=config.settings_test` | 1295 bài: 1256 đạt, 0 hỏng, 39 bỏ qua |
| Đơn vị và tích hợp, MySQL 8.4 và Redis | Như trên, với `KMG_TEST_DB_ENGINE=mysql` và `KMG_TEST_REDIS_URL` | 1295 bài: 1292 đạt, 0 hỏng, 3 bỏ qua |
| Ma trận 21 vai trò | `organization/test_v8_actor_matrix.py` | Đạt |
| Kịch bản 12 bước | `deployment/v800/flow_audit.py` | Chrome 12/12, Firefox 12/12, WebKit 12/12 |
| Dùng thử từng tính năng | `deployment/v800/feature_audit.py` | 124/124 đạt, 0 lỗi trang, còn 0 biểu mẫu chưa gửi thử trong 147 |
| Quét giao diện sáu cỡ màn hình và WCAG 2.1 AA | `deployment/v800/ui_audit.py --axe` | Đã mở 1095 trang với 16 vai trò trong 292 giây. 0 vấn đề khác nhau, 146 biểu mẫu khác nhau. |
| Đặt vé đồng thời qua HTTP | `deployment/v800/race_audit.py` | 24 người đặt cùng lúc, 5 chỗ, đúng 5 vé |
| Tốc độ trả lời | Đo trong bài dùng thử | P50 96 ms, P95 286 ms trên 925 lượt mở trang |
| Nâng cấp từ V7.3.6.9 | `deployment/v800/upgrade_rehearsal.py` | 882 và 2023 dòng, không mất dòng, không mồ côi, quay lui khớp từng ô |
| Sao lưu, khôi phục, đặt lại, quay về bản cũ | `deployment/v800/demo.py` | Đạt trên bản diễn tập |
| V8 trên Internet | `deployment/v800/online.py check`, mở trang và đăng nhập từ ngoài | Đạt tại `https://kmg-v8.vudz.workers.dev`, dữ liệu mẫu |
| KMG AI, bộ phát triển | `aiassist/test_v8_questions.py` | 215/215 |
| KMG AI, bộ giữ lại | Như trên | 202/209 |
| KMG AI, hội thoại và vai trò | `aiassist/test_v8_dialogues.py` | conversations dev 41/41; conversations holdout 41/41; actors dev 51/51; actors holdout 51/51; không lộ dữ liệu trái quyền |
| KMG AI, bộ hồi quy 411 câu | `deployment/v734/ai_gate.py` | 330/411 đúng tuyến, chưa đạt ngưỡng 370, xem B-02 |
| Phụ thuộc | `pip-audit` | 1 lỗ hổng ở Pillow, chưa có bản vá, xem B-01 |

Bài bỏ qua là bài dành riêng cho cơ sở dữ liệu còn lại hoặc cho môi trường không có trên máy.

Lượt quét giao diện chạy sau 19:30 thấy 146 biểu mẫu, không phải 147: khi đó còn dưới 24 giờ tới đêm nhạc mẫu nên nút hủy vé đã ẩn theo đúng quy định. Bài dùng thử từng tính năng vẫn hủy vé ở một sự kiện khác.

Tốc độ trả lời đo khi ba nhóm bài khác nhau chạy cùng lúc trên một máy. Khi chạy riêng, P95 là 199 ms.

Sau khi gỡ tệp của các bản trước V8, mọi bài trong bảng đã chạy lại từ đầu.

Số bài kiểm thử là số bài khác nhau. Các bản trước của bảng này ghi 1327 vì tính cả 8 bài chạy hai lần do một lớp được nhập lại ở `finance/test_phase6_coverage.py`, và 24 bài của công cụ V7 đã gỡ.

## CI trên GitHub

Đạt: kiểm thử SQLite, kiểm thử MySQL và Redis, quét giao diện. Đỏ: `ai-quality-411` (B-02), `dependency-audit` (B-01), `docker-build-check` (B-03).

## Chưa thử

| Nội dung | Lý do |
|---|---|
| OTP tới hộp thư Gmail thật | Chưa có hộp thư được phép dùng, B-05 |
| Điện thoại, camera, micro, đàn thật và trình duyệt Edge | Không có thiết bị, máy không cài Edge, B-06 |
| Ảnh người bấm đàn thật | Mới thử mô hình với 3 ảnh bàn tay người, không có đàn |
| Nâng cấp trên bản sao dữ liệu thật | Cần chủ dự án cho phép |
