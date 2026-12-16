# Sao lưu và khôi phục MySQL 8.4

Docker Compose dùng `python -m deployment.backup_restore`. MySQL độc lập dùng `create_mysql_backup` và `restore_mysql_backup` trong `deployment/mysql_backup.py`. [Runbook Compose](deployment/DEPLOYMENT_AND_BACKUP.md) · [Ứng phó DR](database/disaster_recovery/INCIDENT_RESPONSE_RUNBOOK.md)

## Gói phục hồi v2

Gói có database.sql, media.tar.gz, private_vault.tar.gz, manifest.json và backup-state.json. Gói dùng được phải COMPLETE với checksum hợp lệ. Manifest lưu recovery point UTC sau quiescence, thời điểm hoàn thành, danh tính nguồn, phiên bản, ba fingerprint và bằng chứng đối soát. Lưu ba khóa ứng dụng, cấu hình bí mật và khóa mã hóa backup riêng. Gói v1 cần quy trình offline được duyệt. [Chính sách v1](database/disaster_recovery/BACKUP_SECURITY_AUDIT.md)

## Standalone

Chạy trên host MySQL 8.4 loopback bằng Python của dự án. Chuẩn bị storage root cấu hình với hai thư mục con media và private_vault. Xác minh `SELECT DATABASE(), @@server_uuid, VERSION()` trên đúng kết nối.

Khi gọi `create_mysql_backup`, truyền `source_server_uuid`, `storage_root`, `media_root`, `vault_root`, `key_env`, `maintenance=True`, `writers=WriterMaintenance(probe, stop, start)` và các tham số DB. Adapter probe trả tên và trạng thái của mọi writer DB/tệp, gồm cả tiến trình đang dừng. Hai callback còn lại điều khiển từng tiến trình với timeout. Công cụ xác nhận trạng thái, lấy read lock toàn instance MySQL, xuất dump, đối soát và trả lại trạng thái writer ban đầu. Chọn destination mới dưới thư mục cha riêng.

Khi gọi `restore_mysql_backup`, truyền `isolated_target=True`, UUID server mới, DB trống tên `kmg_restore_*` hoặc `test_kmg_dr_*`, và hai thư mục trống đã tạo dưới storage_root. Chọn state_dir mới ngoài nguồn và storage. Dùng đúng mã app và khóa gốc. Giữ writer dừng đến khi receipt RECONCILED và qua kiểm tra ứng dụng. Nếu FAILED, giữ đích để điều tra và thử lại trên đích mới. [Đối soát và UAT](database/disaster_recovery/RESTORE_RECONCILIATION_REPORT.md)

Chạy `python -m deployment.backup_restore check --input <gói>` để kiểm toàn vẹn và tuổi recovery point. [Diễn tập tổng hợp](database/disaster_recovery/RPO_RTO_DRILL_REPORT.md)
