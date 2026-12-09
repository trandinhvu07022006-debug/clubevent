# Kết quả kiểm thử

Ngày 09/12/2026. Django và preview dùng cấu hình cách ly. Các lệnh Windows dùng `PYTHONUTF8=1` để giữ đúng nội dung log tiếng Việt. Các phép thử backend không ghi vào MySQL đang phục vụ. AI dùng mock hoặc bộ đánh giá offline.

| Cổng | Kết quả |
| --- | --- |
| `manage.py check --settings=config.settings_test` | 0 vấn đề |
| `manage.py makemigrations --check --dry-run --settings=config.settings_test` | No changes detected |
| Django SQLite toàn bộ | 798 ca, 21 skip, 0 lỗi trước các sửa theo rà soát chéo |
| Django MySQL 8.4.13 toàn bộ | 798 ca, 4 skip, 0 lỗi trước các sửa theo rà soát chéo. Instance riêng cổng 3359 |
| Hồi quy sau rà soát chéo | 68 ca trên SQLite và 68 ca trên MySQL, gồm quyền AI Studio, thay đổi Kanban, xác nhận vé, nhãn đợt tuyển và UAT quy mô nhỏ. Cả hai đạt |
| Đánh giá AI offline | Ý định 38/38 dev, 22/22 holdout, 50/50 blind. RAG 13/13 dev và 8/8 holdout. Che PII 6/6, bảo mật và Music/Companion 7/7, fallback đạt |
| DSP WAV Node | 6/6, gồm FFT/YIN, định dạng PCM, nhiễu, silent clip và input sai |
| Rà soát chéo | 3 phát hiện P2 và 3 phát hiện P3. Đã xử lý tính tương thích Web Audio, bảng thanh toán từ snapshot máy chủ, thứ tự và thao tác Xóa Kanban, focus modal và phạm vi khóa file |
| Playwright CI UI audit, chạy local | 440 lượt, 0 lỗi nghiêm trọng, 0 tràn ngang >2px, 0 SVG kích thước 0. Xác minh đăng nhập của từng vai trò trước khi chạy ma trận |
| Chromium đổi viewport và theme | 836 lượt trên 8 nhóm vai trò, gồm 22 lượt kiểm lại Bảng tin. 0 HTTP ngoài 200, 0 JS/static lỗi, 0 tràn ngang >2px |
| Research CV/WAV | Cả trước và sau qua 390px Light và 1366px Dark với MediaPipe 0.10.21 đã có sẵn. 21 mốc trên ảnh QA, dashboard synthetic PASS và WAV 220 Hz → A3. 28 mẫu tương phản Research đạt tối thiểu 4,93:1 |
| Contrast chữ trên ảnh/gradient | 7 cảnh báo heuristic được đo lại bằng pixel nền, tỷ lệ thấp nhất 8,378 so với ngưỡng chữ lớn 3:1 |
| Kiểm tra cú pháp | Python compileall, Node --check và Git diff --check |

## Luồng xác minh bằng Playwright/Chromium

- Touch ở viewport 390px, offcanvas mở/đóng bằng nút và Escape, các link phân quyền, Light/Dark, rail desktop thu gọn và đường dẫn nghiên cứu từ chối thành viên thường.
- Web Audio mặc định tắt. Dùng AudioContext thật để đo số nốt bắt đầu khi bật và nghe thử. Tùy chọn nhóm, âm lượng và reduced motion được giữ qua refresh. Đã thử môi trường không có AudioContext, mô phỏng autoplay bị từ chối và `document.hidden`.
- Kanban di chuyển bằng bàn phím/kéo thả, cập nhật tiến độ từ kết quả server và trả select về trạng thái đã biết khi offline. Xác nhận giao dịch bằng POST trên SQLite fixture chỉ phát cue sau xác nhận. Check-in nhập tay phản hồi vé hợp lệ và đã sử dụng. Camera Chromium dùng media stream giả lập để xác minh tạm ngắt âm, không yêu cầu track microphone và trả stream khi tắt.
- Chat KMG AI kết thúc stream mock, báo ngoại tuyến khi mất mạng. Trang Music Coach và trang WAV giữ im lặng khi đã bật âm thanh chung.

## Giới hạn

- Firefox/WebKit và thiết bị iOS/Android thật chưa được chạy trong phiên Windows này. Kiểm thử trình đọc màn hình tập trung vào semantics, thứ tự tab, focus và thông báo trạng thái qua trình duyệt; chưa chạy NVDA hoặc VoiceOver.
- Quy trình Redis trong CI thiếu dịch vụ Redis/Docker ở máy này. Hai lượt suite dùng cache cách ly `LocMemCache`; kết quả MySQL chỉ xác minh backend MySQL.
- SePay được xác minh bằng fixture webhook và service của repo. Chưa có giao dịch ngân hàng hoặc webhook live trong phạm vi kiểm thử.
- Kết quả localhost chưa xác nhận Core Web Vitals và trải nghiệm âm thanh trên phần cứng/loa thật. [Đo lab](PERFORMANCE_COMPARISON.md)
