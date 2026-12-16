# SQL-TASK-05 — Disaster Recovery

**CLOSED trong phạm vi kiểm thử cách ly.** Chủ dự án phê duyệt đóng TASK 05 và DR-G9 tại `a916b4b08f31dc2acb9320d41086c589a1e1d01f`. Các điều kiện pilot và kho ngoài host được chuyển vào checklist RC. [CI 46815045662](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46815045662) · [Checklist pilot](../release/PILOT_DEPLOYMENT_CHECKLIST.md)

SQL-TASK-04 và PERF-G7 đã đóng tại 6d7e679d36d061e1b352e3de1cbbf5f8f36407a6. SQL-TASK-03 tiếp tục AWAITING_DATA. Nhánh DR là feature/sql-task-05-disaster-recovery. [CI baseline 46708997288](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46708997288)

| Cổng | Hồ sơ bằng chứng |
|---|---|
| DR-G0 | [MySQL tạm, Compose và thời gian diễn tập](../database/disaster_recovery/RPO_RTO_DRILL_REPORT.md) |
| DR-G1 | [Danh mục dữ liệu](../database/disaster_recovery/BACKUP_INVENTORY.md) |
| DR-G2 / DR-G3 | [An toàn backup và restore v2](../database/disaster_recovery/BACKUP_SECURITY_AUDIT.md) |
| DR-G4 | [Ma trận kịch bản](../database/disaster_recovery/DISASTER_TEST_MATRIX.md) |
| DR-G5 | [Đối soát nội dung và ứng dụng](../database/disaster_recovery/RESTORE_RECONCILIATION_REPORT.md) |
| DR-G6 | [RPO/RTO](../database/disaster_recovery/RPO_RTO_DRILL_REPORT.md) |
| DR-G7 | [Retention](../database/disaster_recovery/BACKUP_RETENTION_POLICY.md) · [Ứng phó](../database/disaster_recovery/INCIDENT_RESPONSE_RUNBOOK.md) · [Rollback](../database/disaster_recovery/DISASTER_RECOVERY_ROLLBACK.md) |
| DR-G8 | [CI nhánh DR](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fsql-task-05-disaster-recovery) |
| DR-G9 | CLOSED theo quyết định của Chủ dự án trong phạm vi cách ly. |

Standalone MySQL 8.4.13 đạt 112/112 bảng và 0 sai lệch ở smoke, medium và full. Smoke xác nhận DR-T01–T15, gồm hồi phục writer, lỗi giữa chừng để lại đích cách ly, từ chối gói kém toàn vẹn và RPO quá hạn. RTO standalone từ 7,37 đến 11,20 giây trong lab. Compose canary đạt RTO 31,20 giây với HTTP qua Nginx và khóa gốc. Giới hạn còn lại là pilot thật, dung lượng Media/Vault đại diện và quy trình ngoài host. [Chi tiết diễn tập](../database/disaster_recovery/RPO_RTO_DRILL_REPORT.md)

Rà soát lời gọi standalone ở harness diễn tập, unit test triển khai và MysqlBackupSecurityTests. Test Django cũ đã chuyển sang UUID khai báo, layout storage và adapter writer, giữ kiểm tra sai khóa, đích không trống, đường dẫn lồng nhau và chống ghi đè backup.
