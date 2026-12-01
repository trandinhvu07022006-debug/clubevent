# Khuyến nghị cấu hình MySQL và cache

- Tách ngân sách connection theo worker thật và tiến trình chạy nền. Với cấu hình đo `CONN_MAX_AGE=0`, ứng dụng ngắt kết nối theo vòng đời request. Theo dõi `Threads_connected`, `Max_used_connections`, lỗi mở kết nối và CPU trước khi thay đổi số worker hoặc thời gian giữ kết nối.
- Dùng `performance_schema.events_statements_summary_by_digest` để theo dõi rows examined, sort và temporary table. Đối chiếu `Innodb_row_lock_waits`, `Innodb_row_lock_time` và `Innodb_deadlocks` trước/sau. Theo dõi phân phối P95/P99 song song với throughput để phát hiện bão hòa. [MySQL Performance Schema](https://dev.mysql.com/doc/refman/8.4/en/monitor-innodb-mutex-waits-performance-schema.html)
- Giữ charset utf8mb4 và trần chất lượng hiện hành. Đo tỷ lệ buffer pool hit và peak RSS trên dữ liệu staging phù hợp trước khi đổi cỡ buffer pool. Duyệt thay đổi connection, pool hoặc cache bằng phép thử riêng với cùng seed.
- Redis DB và key prefix dành cho thử nghiệm. Xác minh cache round-trip, latency cache và timeout độc lập. Phân quyền Vault, thu hồi grant và bất biến maker-checker tiếp tục kiểm tra trực tiếp ở tầng nghiệp vụ.
