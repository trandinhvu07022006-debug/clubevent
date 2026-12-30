# V8 · Ma trận kiểm thử

Kết quả ngày 30/12/2026 trên commit `e12b9bc`. Các commit sau đó tới `e857e22` chỉ đổi tài liệu. Mọi bài chạy với dữ liệu mẫu, cơ sở dữ liệu và cổng riêng.

Đo lại trên commit `cfdbba0` (tên thật cho bản trình diễn): 1.145 bài SQLite đạt, trong đó 38 bài bỏ qua vì cần MySQL hoặc Redis; kịch bản 12 bước trên Chrome 12/12; dùng thử tính năng 126/126, 147/147 biểu mẫu. Chưa chạy lại Firefox, WebKit, quét giao diện, thao tác đồng thời và bộ kiểm thử trên MySQL.

Đo lại sau khi bật gửi thư qua Gmail (30/12/2026): 1.328 bài SQLite, 0 hỏng, 39 bỏ qua; kiểm tra Django và migration đạt; `demo check` 11/11 trên bản trên máy và bản Internet. Bài trình duyệt, MySQL và quét giao diện chưa chạy lại vì phần này không đổi trang nào.

Bốn dòng KMG AI, dòng nâng cấp và dòng phụ thuộc đo trên commit `67d334b`. Từ đó đến `e12b9bc`, phần trả lời của KMG AI, migration và `requirements.txt` không đổi.

| Nhóm | Cách chạy | Kết quả |
|---|---|---|
| Kiểm tra Django, migration thiếu | `manage.py check`, `check --deploy`, `makemigrations --check` | Đạt |
| Đơn vị và tích hợp, SQLite | `manage.py test --settings=config.settings_test` | 1310 bài: 1271 đạt, 0 hỏng, 39 bỏ qua |
| Đơn vị và tích hợp, MySQL 8.4 và Redis | Như trên, với `KMG_TEST_DB_ENGINE=mysql` và `KMG_TEST_REDIS_URL` | 1310 bài: 1307 đạt, 0 hỏng, 3 bỏ qua |
| Ma trận 21 vai trò | `organization/test_v8_actor_matrix.py` | Đạt |
| Kịch bản 12 bước | `deployment/v800/flow_audit.py` | Chrome 12/12, Firefox 12/12, WebKit 12/12 |
| Dùng thử từng tính năng | `deployment/v800/feature_audit.py` | 126/126 đạt, 0 lỗi trang, còn 0 biểu mẫu chưa gửi thử trong 147 |
| Quét giao diện sáu cỡ màn hình và WCAG 2.1 AA | `deployment/v800/ui_audit.py --axe` | Đã mở 1109 trang với 16 vai trò trong 375 giây. 0 vấn đề khác nhau, 146 biểu mẫu khác nhau. |
| Đặt vé đồng thời qua HTTP | `deployment/v800/race_audit.py` | 24 người đặt cùng lúc, 5 chỗ, đúng 5 vé |
| Tốc độ trả lời | Đo trong bài dùng thử | P50 119 ms, P95 364 ms trên 928 lượt mở trang |
| Nâng cấp từ V7.3.6.9 | `deployment/v800/upgrade_rehearsal.py` | 882 và 2023 dòng, không mất dòng, không mồ côi, quay lui khớp từng ô |
| Sao lưu, khôi phục, đặt lại, quay về bản cũ | `deployment/v800/demo.py` | Đạt trên bản diễn tập |
| Lên dây chỉnh được | `aiassist/test_v8_practice_room.py` và mở trên bản trình diễn, micro giả phát âm thanh mẫu | Báo đúng cao, thấp và đúng tông với kiểu dây chuẩn, Drop D, La 445 Hz và dây chỉnh tay |
| Music Coach trực tiếp (thử nghiệm) | `aiassist/music_coach/test_live.py` và mở trên bản trình diễn, camera giả phát video người đàn thật | Bấm La trưởng: báo đúng khi chọn A, chỉ đúng ngón lệch khi chọn Am. Không có kết nối nào ra ngoài. Đây không phải số đo độ chính xác |
| Mã QR nhận tiền | Đặt vé trên bản trình diễn rồi giải mã QR | Trang chỉ có một mã QR; ngân hàng, tài khoản, số tiền và nội dung đều khớp. Chưa quét bằng ứng dụng ngân hàng |
| Gửi OTP qua Gmail thật | Đăng ký, nhập mã sai rồi mã đúng trên bản trên máy và bản Internet, chạy trong giao dịch rồi hoàn tác; `deployment/v800/test_mail.py` | Gmail nhận thư sau khoảng 5 giây, mã sai bị từ chối, mã đúng xác minh được tài khoản |
| V8 trên Internet | `deployment/v800/online.py check`, mở trang và đăng nhập từ ngoài | Đạt tại `https://kmg-v8.vudz.workers.dev`, dữ liệu mẫu |
| KMG AI, bộ phát triển | `aiassist/test_v8_questions.py` | 215/215 |
| KMG AI, bộ giữ lại | Như trên | 202/209 |
| KMG AI, hội thoại và vai trò | `aiassist/test_v8_dialogues.py` | conversations dev 41/41; conversations holdout 41/41; actors dev 51/51; actors holdout 51/51; không lộ dữ liệu trái quyền |
| KMG AI, bộ hồi quy 411 câu | `deployment/v734/ai_gate.py` | 330/411 đúng tuyến, chưa đạt ngưỡng 370, xem B-02 |
| Phụ thuộc | `pip-audit` | 1 lỗ hổng ở Pillow, chưa có bản vá, xem B-01 |

Bài bỏ qua là bài dành riêng cho cơ sở dữ liệu còn lại hoặc cho môi trường không có trên máy.

Lượt quét giao diện chạy sau 19:30 thấy 146 biểu mẫu, không phải 147: khi đó còn dưới 24 giờ tới đêm nhạc mẫu nên nút hủy vé đã ẩn theo đúng quy định. Bài dùng thử từng tính năng vẫn hủy vé ở một sự kiện khác.

Tốc độ trả lời đo khi nhiều nhóm bài chạy cùng lúc trên một máy. Lần đo riêng trước đó, trên commit `67d334b`, cho P95 199 ms.

Sau khi gỡ tệp của các bản trước V8, mọi bài trong bảng đã chạy lại từ đầu.

Số bài kiểm thử là số bài khác nhau. Các bản trước của bảng này ghi 1327 vì tính cả 8 bài chạy hai lần do một lớp được nhập lại ở `finance/test_phase6_coverage.py`, và 24 bài của công cụ V7 đã gỡ.

## CI trên GitHub

Đạt: kiểm thử SQLite, kiểm thử MySQL và Redis, quét giao diện. Đỏ: `ai-quality-411` (B-02), `dependency-audit` (B-01), `docker-build-check` (B-03).

## Chưa thử

| Nội dung | Lý do |
|---|---|
| Hộp thư ngoài Gmail và tỷ lệ thư rơi vào mục Thư rác | Mới gửi tới một hộp thư Gmail của chủ dự án |
| Điện thoại, camera, micro, đàn thật và trình duyệt Edge | Không có thiết bị, máy không cài Edge, B-06 |
| Độ chính xác của Music Coach với người đàn thật | Mới thử 2 ảnh và 1 video người đàn thật. Cần một bộ ảnh có nhãn mới tính được tỷ lệ |
| Quét mã QR nhận tiền bằng ứng dụng ngân hàng | Mới giải mã bằng phần mềm |
| Nâng cấp trên bản sao dữ liệu thật | Cần chủ dự án cho phép |
