# Vấn đề tồn đọng của KMG Music Coach v0.2.1

Phạm vi từ commit tích hợp `a628f81850d4fb292b8acca817ba2784f4f27c5d` trên `feature/music-coach-integration`. [Báo cáo nghiệm thu](TEST_REPORT.md).

| Mục | Trạng thái | Quan sát và ảnh hưởng |
|---|---|---|
| MC-QA-01 · Khớp thế bấm trên ảnh thật | FAIL | 0/20 ảnh đã hiệu chỉnh trả `position_match`, 7 trả `position_difference`, 13 trả `insufficient_evidence`. Detector tìm một tay ở 16/27 ảnh. Mức độ khớp này chưa đủ để nghiệm thu tính năng chấm thế bấm. Mốc 2D ước lượng, sự che khuất và biến thể thế bấm có thể ảnh hưởng đến kết quả. [Log](logs/cv-benchmark.log) · [Manifest](PHOTO_MANIFEST.json) |
| MC-QA-02 · Runtime mặc định | BLOCKED | `venv` của checkout chạy Python 3.14.7 và thiếu MediaPipe. Khi checkpoint đọc được nhưng gói thiếu, adapter báo `DetectorUnavailable` và API có nhánh 503. Runtime cách ly Python 3.12.16 + MediaPipe 0.10.21 đã chạy cùng checkpoint thật. [Runtime mặc định](logs/cv-default-runtime.log) · [CV cách ly](logs/cv-benchmark.log) |
| MC-QA-03 · Hồi quy Tài chính trong checkout | FAIL | Năm lỗi full suite của checkout phát sinh từ `TemplateSyntaxError` trong `templates/finance/hub.html:237`, tệp đang có thay đổi cục bộ trước QA. Các luồng liên quan gồm Tài chính, phạm vi phòng ban, phân quyền cố vấn và hành trình theo vai trò. Cả năm ca qua trên snapshot sạch của commit. [Checkout](logs/django-full.log) · [Snapshot commit](logs/django-clean-commit.log) |
| MC-QA-04 · Bộ nhãn độc lập | BLOCKED | Cần bộ ảnh KMG có quyền sử dụng, ghi nhãn theo từng đầu ngón và vị trí dây/phím, có mẫu đúng, sai và che khuất, cùng mốc hiệu chỉnh đo độc lập. Corpus Wikimedia dùng nhãn hợp âm của tác giả và cho phép kiểm thử thăm dò theo ảnh. [Manifest](PHOTO_MANIFEST.json) |
| MC-QA-05 · Tải và thiết bị | NOT RUN | Hiện có phép đo HTTP loopback tuần tự và kiểm tra Chrome desktop/mobile giả lập. Tải đồng thời kéo dài, Redis/HTTPS thật, camera vật lý và các trình duyệt khác nằm ngoài bằng chứng lần chạy này. [Hiệu năng](logs/cv-benchmark.log) · [Giao diện](logs/browser.log) |
