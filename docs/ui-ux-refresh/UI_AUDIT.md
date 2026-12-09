# Audit giao diện KMG Experience 2.0

Ngày 09/12/2026. Repository Git dùng chung tại `D:/clubevent/clubevent/.git`. Cổng 8000 đang chạy `manage.py runserver` từ worktree `clubevent`, nhánh `feature/music-coach-integration` tại `69155f9` với thay đổi chưa commit. Worktree đang mở trong IDE và nhánh trên origin cùng ở `092898fef27b92fcc06558d0ed8ce535b4acd111`. Origin main ở `315535c`. Bản nâng cấp lấy `092898f` làm nền và dùng worktree `D:/clubevent/kmg-experience-2.0`. Baseline chạy ở cổng 8786 bằng SQLite tạm, provider AI mock, seed từ workflow repo và Research bật trong test.

| Phát hiện trước chỉnh sửa | Loại |
| --- | --- |
| AI Studio có lối vào từ chat theo PermissionEngine. Trên shell chung thiếu lối tắt trực tiếp | Khả năng tìm thấy |
| Tạo show nằm ở danh sách show. Danh sách chờ, loại vé và check-in nằm trong sự kiện cụ thể | Điều hướng theo đối tượng, route hiện có |
| Menu đầy đủ nằm trong offcanvas trên cả desktop. Dashboard có rail riêng trên màn rộng | Kiến trúc |
| `main.container` và các section landing có `overflow-x: clip`. Cần đo lại khi bỏ che | Layout |
| Chat nổi dùng z-index 1060 và vị trí cố định. Khung chat chính cao tối thiểu 500px | Layout và thao tác cảm ứng |
| Kanban legacy có select tự submit, card chưa kéo thả và thiếu nhãn riêng cho select | Tương tác |
| Music Coach và Research có flag riêng. Research bị loại ở production | Cấu hình |
| Dataset, mẫu và run phụ thuộc dữ liệu đang nạp, loại phần cứng và checkpoint | Dữ liệu và môi trường |

Lịch sử UI gần nhất gồm `092898f`, các nhánh Research Demo/Synthetic và bộ 47 KMG Soft Icons tại `01b97c5`. Shell nạp fonts → Bootstrap → Bootstrap Icons → tokens → app → site → editorial → sidebar → KMG icons → app shell. Các trang module còn có CSS/JS riêng cho AI, scan QR, chart, và Music Coach. Portal thương hiệu có template độc lập. Django phân route theo các app tại `config/urls.py`. Danh sách tính năng và bằng chứng kiểm thử có trong các tài liệu cùng thư mục.

## Dữ liệu đọc từ MySQL đang phục vụ

MySQL 8.4.13. Kiểm đếm bằng `START TRANSACTION READ ONLY` và kết thúc rollback. Phiên `config.settings` của worktree đang phục vụ cung cấp cấu hình kết nối theo cơ chế thông thường của ứng dụng. Báo cáo chỉ ghi tổng số và sự tồn tại của bảng.

| Đối tượng | Kết quả |
| --- | --- |
| Sự kiện | 4 |
| Loại vé | 1 |
| Vé | 1 |
| Danh sách chờ | 0 |
| Tri thức AI | 55 |
| `music_dataset`, `music_dataset_sample`, `music_evaluation_run` | Ba bảng chưa có trong schema này |
| Music Coach | Flag false trên cấu hình cổng 8000 |
| Research | Worktree cổng 8000 chưa có cấu hình Research của nhánh thiết kế. Research được xác minh trong môi trường test tách biệt |

## Tài sản và điểm tích hợp đã kiểm tra

| Phạm vi | Dependency đang dùng |
| --- | --- |
| Shell và public | Bootstrap bundle, CSS vendor, Be Vietnam Pro, CSS KMG và icon. Public Portal tự nạp bộ CSS tương ứng. `base.html` có theme, chống submit trùng và thanh điều hướng |
| Vé và sự kiện | QR dùng `static/js/jsQR.min.js` và `qr-scan.js`. Thống kê sự kiện và phản hồi dùng Chart.js và `charts.js`. Vé thanh toán dùng VietQR theo thông tin ngân hàng có cấu hình; SePay dùng khóa môi trường |
| AI và Music Coach | `chatbot.js` tải ở trang chat; camera luyện đàn dùng `music_coach.js`. `MUSIC_COACH_ENABLED` kiểm tra độc lập |
| Research trong Studio | `music_research.css` và `music_research.js` phục vụ CV/gán nhãn, `music_audio_demo.js` và `music_audio_dsp.js` phục vụ WAV. Route theo `research_only` và các guard truy cập dữ liệu |
| Research lab độc lập | `aiassist/music_coach/research/lab.py` phục vụ `assets/{index.html,lab.css,lab.js}` qua launcher riêng, không nhập CSS/JS vào shell Django |
| Quyền | Guard legacy `accounts/permissions.py` cho show/BTC. `organization/permissions.py` và `_has_studio_access` cho chức danh và quyền AI Studio. Data access cấp đối tượng giữ ở view và service |
