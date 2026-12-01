# Diễn tập RPO và RTO

SLA D-04 là RPO ≤ 24 giờ và RTO ≤ 2 giờ. RPO tính từ recovery point dưới quiescence tới sự cố giả lập. RTO tính từ sự cố tới khi ứng dụng đích qua đối soát và smoke, gồm khâu chuẩn bị đích, import, tệp và khởi động.

```sh
python -m deployment.drill_recovery --scale smoke
python -m deployment.drill_recovery --scale medium
python -m deployment.drill_recovery --scale full
```

Drill dựng hai MySQL 8.4 loopback tạm, dùng seed 2026, khóa tổng hợp và thư mục riêng. Dòng DR_PUBLIC_RESULT chứa kích cỡ, mốc thời gian và trạng thái. Loại báo cáo Compose CI là compose-drill.json. Kết quả cách ly dùng đánh giá kỹ thuật. Đo SLA trên pilot đại diện còn chờ phê duyệt và hạ tầng.
