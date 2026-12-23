# KMG WEB V7.3.3 FINAL REPORT

1. **COMPLETED** • Nhánh fix/kmg-v7.3.3-final-production. Mã trước commit tài liệu 4accbf23214bd1b7731146e44e8689a65cc59a15. HEAD bàn giao lưu trong pin ngoài Git. [Baseline](00_BASELINE.md).
2. **VERIFIED** • Phân nhóm show, lọc lịch sử đúng chủ, giảm truy vấn, cải thiện định tuyến và chặn truy cập chẩn đoán ở Worker local. [Show và vé](06_EVENT_TICKET_ACCEPTANCE.md).
3. **BLOCKED** • Audit, CI, 37 route, chất lượng AI, thiết bị thật và một lần đăng ký QA trả 400 chưa rõ nguyên nhân.
4. **VERIFIED** • [MySQL](01_RUNTIME_DIAGNOSIS.md) nguồn chỉ đọc. QA và clone cùng instance cách ly, khác schema.
5. **VERIFIED** • [11 migration](04_MIGRATION_READINESS.md) trên clone, còn 0 pending. Chưa áp dụng trên PROD.
6. **VERIFIED** • [Backup](02_BACKUP_VERIFICATION.md) phục hồi thành công. [128 bảng](03_MYSQL_RECONCILIATION.md) chỉ tăng 11 dòng migration.
7. **WAITING FOR APPROVAL** • [Lịch sử](05_HISTORICAL_DATA.md) cần xác nhận 1 hồ sơ casting và nguồn của 3 vé. Không import.
8. **VERIFIED** theo phạm vi • Vé, thanh toán giả, check-in, [chat](10_CHAT_ACCEPTANCE.md) và sidebar.
9. **NOT TESTED** còn 37 ID. [730 route](07_FULL_FEATURE_MATRIX.md) gồm 584 có bằng chứng cũ, 108 bổ sung và 1 không áp dụng.
10. **FAILED** • [411 câu AI](08_AI_411_EVALUATION.md) có 6 đạt, 186 lỗi, 43 một phần và 176 cần rà.
11. **WAITING FOR APPROVAL** • [46 tri thức](09_AI_KNOWLEDGE_REVIEW.md) gồm 31 đề nghị duyệt, 14 cần sửa và 1 trùng.
12. **VERIFIED** • [Giao diện](11_DESKTOP_MOBILE_QA.md) đạt 440 kiểm tra và 552 lượt hiển thị.
13. **NOT TESTED** • Chưa có điện thoại thật kết nối ADB hay iOS.
14. **VERIFIED** cho mô phỏng, **NOT TESTED** phần cứng [camera và mic](12_CAMERA_MICROPHONE.md).
15. **VERIFIED** • [Workspace](14_PERFORMANCE.md) giảm 84 xuống 42 truy vấn, P95 giảm 110,82 xuống 81,08 ms.
16. **FAILED** • [Audit Pillow](13_SECURITY_DEPENDENCIES.md). Chưa thay quyền DB hoặc firewall.
17. **VERIFIED** • [Django](17_AUTOMATED_TESTS.md) 898 đạt trên MySQL và 863 trên SQLite. Worker 8/8. Chưa build Docker.
18. **WAITING FOR APPROVAL** • Chưa push hoặc chạy GitHub Actions V7.3.3. [Cloudflare](15_CLOUDFLARE.md) chỉ thử fixture.
19. **VERIFIED** • [QA](16_WINDOWS_LAUNCHER.md) ở http://127.0.0.1:19833/. Bản vận hành chưa đổi.
20. **WAITING FOR APPROVAL** • Duyệt riêng push, merge, migration, import, AI, Windows, mạng và [chuyển bản](18_PRODUCTION_CUTOVER.md). [Rollback](19_ROLLBACK.md) chưa thực hiện trên hệ thống thật.

**BLOCKED**
