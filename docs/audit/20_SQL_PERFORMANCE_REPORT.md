# SQL-TASK-04 — Hiệu năng và khả năng mở rộng MySQL

Baseline `7d06ff5`, CI 4/4, 757 test. TASK 01/02 đã đóng, TASK 03 tạm hoãn ở AWAITING_DATA. Mốc kiểm thử TASK 04 `16ef603bda37117bf60b84289ebefdb2ef8653b9` trên `feature/sql-task-04-mysql-performance`. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682)

| Gate | Trạng thái | Bằng chứng |
|---|---|---|
| PERF-G0 | PASS | MySQL 8.4.13, InnoDB utf8mb4, Redis 7.4.12 loopback. [Baseline](../database/performance/PERFORMANCE_BASELINE.md) |
| PERF-G1 | PASS | Đo smoke, medium A/B và full tải đơn theo seed 2026. [Điều kiện và lệnh](../database/performance/PERFORMANCE_BASELINE.md) |
| PERF-G2 | PASS | Inbox bỏ N+1 và workspace đếm Vault theo chính sách VIEW. [A/B](../database/performance/QUERY_OPTIMIZATION_REPORT.md) |
| PERF-G3 | PASS | 112 bảng, 468 index, 255 FK và 3 giao prefix cần quan sát. [Index audit](../database/performance/INDEX_AUDIT.md) |
| PERF-G4 | PASS | Tính toàn vẹn với vé cuối, tài chính, quyền, RSVP, deadlock và timeout. [Ma trận](../database/performance/CONCURRENCY_TEST_MATRIX.md) |
| PERF-G5 | PASS medium | 10/25/50/100/200 users mô phỏng, peak 16 request thật. Full/200 Windows và staging qua proxy còn BLOCKED. [Tải](../database/performance/LOAD_TEST_REPORT.md) |
| PERF-G6 | Bằng chứng CI | Mốc `91d5a35` đạt 4/4. Mốc benchmark `16ef603` qua SQLite, MySQL + Redis và Docker. CI 766 test Django mỗi backend, SQLite skip 36 và MySQL skip 1. Coverage toàn hệ thống 80%, migration 90,72% và importer 91,57%. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682) |
| PERF-G7 | AWAITING_INDEPENDENT_REVIEW | Bàn giao ChatGPT kiểm duyệt. [Rollback](../database/performance/PERFORMANCE_ROLLBACK_GUIDE.md) |

Inbox service đạt 32 → 5 query và P95 38,26 → 13,17 ms. Workspace medium đạt 1.313 → 555 query và P95 2.370,88 → 1.080,22 ms. Workspace và chi tiết Ban tiếp tục có chi phí kiểm tra Vault theo từng tài liệu ở bộ lớn. Hai bản tối ưu dùng schema hiện hành. [Danh sách thay đổi mã và hồ sơ](https://github.com/trandinhvu07022006-debug/clubevent/compare/7d06ff5...16ef603) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/artifacts/15512462099)

## Xác minh runner

`91d5a35` đạt 4/4 và hoàn tất bài tải medium tới 200 người dùng mô phỏng. Bộ đếm digest của lượt đó trả 0 nên hồ sơ rows examined dùng phép đo `16ef603` với preflight và yêu cầu số dương. `16ef603` hoàn tất 766 test Django cho cả hai backend và benchmark, còn Playwright dừng trước kiểm thử vì apt trên Ubuntu 26.04 thiếu gói font. Bản bàn giao cố định riêng job Playwright ở Ubuntu 24.04 và dùng cùng bộ test. [CI 46683455007](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46683455007) · [Log 142786433995](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/job/142786433995) · [CI nhánh TASK 04](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fsql-task-04-mysql-performance)
