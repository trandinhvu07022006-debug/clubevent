# Backup và rollback

Đã thực hiện backup qua mysqldump với single-transaction, quick, hex-blob, routines, triggers, no-tablespaces và set-gtid-purged=OFF, theo cơ chế DB độc lập của dự án. Thư mục ACL giới hạn ngoài Git là %LOCALAPPDATA%/KMG/ai-task-11-20261215. Bản kiểm kê từng ID và trạng thái có timestamp, giữ riêng tại cùng thư mục. Thời gian tên backup theo UTC.

| Tệp | Byte | SHA-256 |
| --- | --- | --- |
| 20261215T025818Z-clubevent.sql | 361679 | 3e393262172405c8c2b8940f3a681c01466b0cc9c892e01cf2cc5c5382371ebe |
| 20261215T025818Z-ai.sql | 48387 | 1e1e02b6adc5fc93606dbf3a57cf3abee11a7a3e33b0b3168156a980a14d9257 |

Restore qua mysql vào datadir mới, bind loopback port **49615**, khác instance website. Đối chiếu đủ DDL, số dòng và checksum nội dung **112 bảng, 1260 dòng**. Bản AI riêng restore đủ **5 bảng**. Drift giữa hai snapshot nguồn **0**, sai khác restore toàn bộ **0**, sai khác restore AI **0**. Instance restore đã được dừng. Bản restore thật dùng cho đối soát, benchmark dùng instance tổng hợp tách riêng.

**Rollback theo bản ghi.** Khi có danh sách chính thức, giữ snapshot trước ghi gồm version, trạng thái, cờ active, visibility, nội dung, revision và timestamp. So lại nguồn trong transaction và khóa đúng ID. Nếu rollback, kiểm khớp trạng thái sau ghi trước khi trả trường cũ, bảo toàn chỉnh sửa mới, ghi audit riêng. Không có bản ghi nào trên website cần rollback trong lần này. [Công cụ dự án](../../../deployment/mysql_backup.py)
