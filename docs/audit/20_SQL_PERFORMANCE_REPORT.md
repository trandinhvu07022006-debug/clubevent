# SQL-TASK-04 — Hiệu năng và khả năng mở rộng MySQL

Baseline ban đầu `7d06ff5` đạt CI 4/4 với 757 test. Baseline bản vá PERF-ERR-01 là `ed22e044d0982a44ad88240d21c14661ce8e77c9`, đạt 4/4 với 766 test. Mã bản vá `4507d436e646dc15e4d78af9a9fad4fd4e660cdb` nằm trên `feature/sql-task-04-mysql-performance`. TASK 01/02 đã đóng, TASK 03 tạm hoãn ở AWAITING_DATA. [CI baseline 46693164994](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46693164994)

| Gate | Trạng thái | Bằng chứng |
|---|---|---|
| PERF-G0 | PASS | MySQL 8.4.13, InnoDB utf8mb4, Redis 7.4.12 loopback. [Baseline](../database/performance/PERFORMANCE_BASELINE.md) |
| PERF-G1 | PASS | Đo smoke, medium A/B và full tải đơn theo seed 2026. [Điều kiện và lệnh](../database/performance/PERFORMANCE_BASELINE.md) |
| PERF-G2 | PASS | Inbox bỏ N+1 theo mốc đã kiểm duyệt. PERF-ERR-01 đo Workspace medium 555 → 86 truy vấn trong cả hai cặp A/B CI, cùng 30 ID. [A/B](../database/performance/QUERY_OPTIMIZATION_REPORT.md) |
| PERF-G3 | PASS | 112 bảng, 468 index, 255 FK và 3 giao prefix cần quan sát. [Index audit](../database/performance/INDEX_AUDIT.md) |
| PERF-G4 | PASS | Tính toàn vẹn với vé cuối, tài chính, quyền, RSVP, deadlock và timeout. [Ma trận](../database/performance/CONCURRENCY_TEST_MATRIX.md) |
| PERF-G5 | PASS medium | 10/25/50/100/200 request mô phỏng, peak 16 request đồng thời và các session của cùng tài khoản tổng hợp. Full/200 Windows và staging qua proxy còn BLOCKED. [Tải](../database/performance/LOAD_TEST_REPORT.md) |
| PERF-G6 | PASS | `af48c49` đạt 4/4, 768 test Django trên mỗi backend. SQLite skip 36 và MySQL skip 1. Coverage 81%, migration 90,72% và importer 91,57%. Budget UAT 30/45/4 và các kiểm tra bảo mật đều đạt. [CI 46704332588](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46704332588) |
| PERF-G7 | CLOSED | Chủ dự án phê duyệt đóng TASK 04 tại `6d7e679` với CI 4/4. [CI nghiệm thu](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46708997288) · [Rollback](../database/performance/PERFORMANCE_ROLLBACK_GUIDE.md) |

Workspace nạp dữ liệu quyền trong lượt đếm, dùng cùng chính sách VIEW với kiểm tra theo tài liệu. Service đếm Vault giảm 475 → 6 truy vấn. Bộ fixture 5/45/150 tài liệu giữ 7 truy vấn mỗi lượt trên cả SQLite và MySQL. Trong CI, hai cặp đo xác nhận Workspace P95 1.043,50 → 262,66 ms và 1.066,73 → 253,96 ms. Bản vá dùng schema và index hiện hành. Trang chi tiết Ban thuộc quy trình Vault riêng và nằm ngoài phạm vi bản vá. [Profile ACL, lệnh đo và đối chứng](../database/performance/QUERY_OPTIMIZATION_REPORT.md) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46704332588/artifacts/15517643827)

Rollback bản vá bằng revert commit mã trên nhánh tính năng, rồi chạy lại đối chiếu ACL, budget UAT và bộ hồi quy. [Hướng dẫn rollback](../database/performance/PERFORMANCE_ROLLBACK_GUIDE.md)
