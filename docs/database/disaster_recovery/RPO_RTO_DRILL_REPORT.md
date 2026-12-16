# Diễn tập RPO và RTO

SLA D-04 là RPO ≤ 24 giờ và RTO ≤ 2 giờ. RPO tính từ recovery point dưới quiescence tới sự cố giả lập. RTO tính từ sự cố tới khi ứng dụng đích qua đối soát và smoke, gồm khâu chuẩn bị đích, import, tệp và khởi động.

```sh
python -m deployment.drill_recovery --scale smoke
python -m deployment.drill_recovery --scale medium
python -m deployment.drill_recovery --scale full
```

Drill dựng hai MySQL 8.4 loopback tạm, dùng seed 2026, khóa tổng hợp và thư mục riêng. Dòng DR_PUBLIC_RESULT chứa kích cỡ, mốc thời gian và trạng thái. Loại báo cáo Compose CI là compose-drill.json. Kết quả cách ly dùng đánh giá kỹ thuật. Đo SLA trên pilot đại diện còn chờ phê duyệt và hạ tầng.

## Standalone trên Windows

Hai server MySQL 8.4.13 mới cho mỗi lần chạy, dữ liệu tổng hợp seed 2026 và Django config.settings_test trên Intel i5-12500H, 16 luồng logic và 15,71 GiB RAM. Bản full có 50.000 log do fixture tạo. Mỗi gói có 112 bảng, 255 FK, 5 tham chiếu tệp và 272 byte tệp mẫu.

| Scale | Byte gói | Vé seed | Tin nhắn seed | RPO giây | RTO giây | SQL giây | Tệp giây | Đối soát giây | App smoke giây | Đĩa trống GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| smoke | 501.230 | 120 | 200 | 0,93 | 7,37 | 6,37 | 0,016 | 0,46 | 0,42 | 90,55 |
| medium | 3.486.771 | 600 | 4.000 | 1,36 | 8,07 | 6,76 | 0,012 | 0,79 | 0,40 | 89,14 |
| full | 15.912.582 | 2.500 | 20.000 | 2,90 | 11,20 | 8,26 | 0,013 | 2,29 | 0,51 | 86,77 |

| Scale | Recovery point UTC | Backup hoàn thành UTC | Sự cố UTC | Bắt đầu restore UTC | Sẵn sàng UTC |
|---|---|---|---|---|---|
| smoke | 2026-12-02T05:05:04.957726+00:00 | 2026-12-02T05:05:05.869109+00:00 | 2026-12-02T05:05:05.891211+00:00 | 2026-12-02T05:05:05.928842+00:00 | 2026-12-02T05:05:13.265807+00:00 |
| medium | 2026-12-02T05:06:43.563670+00:00 | 2026-12-02T05:06:44.901385+00:00 | 2026-12-02T05:06:44.926359+00:00 | 2026-12-02T05:06:44.949818+00:00 | 2026-12-02T05:06:52.998460+00:00 |
| full | 2026-12-02T05:07:48.012623+00:00 | 2026-12-02T05:07:50.880222+00:00 | 2026-12-02T05:07:50.912343+00:00 | 2026-12-02T05:07:50.953923+00:00 | 2026-12-02T05:08:02.116622+00:00 |

## Docker Compose cách ly

Bài canary Compose tại 6da5951 phục hồi 112 bảng, 255 FK và 2 liên kết tệp. Gói 208.002 byte. RPO 14,07 s, RTO 31,20 s, SQL 1,82 s, tệp 1,23 s, đối soát 1,40 s và khởi động/kiểm thử ứng dụng 14,84 s. Đĩa Docker còn 84,77 GiB lúc backup.

| Recovery point UTC | Backup hoàn thành UTC | Sự cố UTC | Bắt đầu restore UTC | Sẵn sàng UTC |
|---|---|---|---|---|
| 2026-12-01T18:46:32.701026+00:00 | 2026-12-01T18:46:46.753214+00:00 | 2026-12-01T18:46:46.773931557Z | 2026-12-01T18:46:46.951787997Z | 2026-12-01T18:47:17.975178791Z |

Compose chạy qua Nginx, Django check, migrate --check, đọc chat và xác minh chữ ký. Lượt CI này qua Docker/Playwright và phát hiện test Django còn dùng chữ ký API cũ. Lượt hồi quy trên nhánh DR chạy lại toàn bộ. [Bài Compose đầu tiên](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46718401491/job/142896764046) · [CI nhánh DR](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fsql-task-05-disaster-recovery)

Phục hồi standalone đo Django Client và kiểm tra nghiệp vụ trong process. Mẫu full có nhiều dòng DB nhưng chỉ 272 byte Media/Vault. Bài tính RPO dùng sự cố chủ động ngay sau backup. Lịch hàng ngày, lưu ngoài host và SLA trên pilot thật còn BLOCKED vì cần môi trường và phê duyệt vận hành.
