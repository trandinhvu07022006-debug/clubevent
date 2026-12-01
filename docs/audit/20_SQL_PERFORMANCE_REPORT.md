# SQL-TASK-04 — Hiệu năng và khả năng mở rộng MySQL

Baseline `7d06ff5`, CI 4/4, 757 test. TASK 01/02 đã đóng và TASK 03 ở AWAITING_DATA. Chạy ở nhánh `feature/sql-task-04-mysql-performance` với dữ liệu tổng hợp. [CI baseline](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46662474055)

| Gate | Trạng thái | Hồ sơ |
|---|---|---|
| PERF-G0 | Xác minh DB/Redis cách ly theo từng lượt | [Điều kiện benchmark](../database/performance/PERFORMANCE_BASELINE.md) |
| PERF-G1 | Đã đo smoke, đối chiếu medium | [Baseline và truy vấn](../database/performance/PERFORMANCE_BASELINE.md) |
| PERF-G2 | Đối chiếu hai tối ưu ORM | [Tối ưu](../database/performance/QUERY_OPTIMIZATION_REPORT.md) |
| PERF-G3 | Kiểm toán 112 bảng | [Index audit](../database/performance/INDEX_AUDIT.md) |
| PERF-G4 | Regression và InnoDB | [Concurrency](../database/performance/CONCURRENCY_TEST_MATRIX.md) |
| PERF-G5 | Tải 10/25/50/100, phân biệt worker | [Load test](../database/performance/LOAD_TEST_REPORT.md) |
| PERF-G6 | Chờ kết quả CI nhánh | [Bằng chứng regression](../database/performance/CONCURRENCY_TEST_MATRIX.md) |
| PERF-G7 | Chờ ChatGPT kiểm duyệt độc lập | [Rollback](../database/performance/PERFORMANCE_ROLLBACK_GUIDE.md) |

Các tối ưu dùng index và schema hiện có. Hồ sơ tuning ghi nhận giới hạn phạm vi đo và tiêu chí đánh giá tiếp theo. [Khuyến nghị cấu hình](../database/performance/MYSQL_TUNING_RECOMMENDATIONS.md)
