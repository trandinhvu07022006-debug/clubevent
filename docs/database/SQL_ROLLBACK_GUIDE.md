# SQL ROLLBACK GUIDE — HƯỚNG DẪN KHÔI PHỤC & XỬ LÝ SỰ CỐ CHUYỂN ĐỔI SQLITE → MYSQL 8.4

**Phạm vi:** `SQL-TASK-01` (`deployment/sqlite_to_mysql.py`, `core/management/commands/migrate_sqlite_to_mysql.py`, `deployment/mysql_backup.py`, `deployment/backup_restore.py`).  
**Cổng liên quan:** `SQL-G6` (Rollback thực tế sau khi ghi).

---

## 1. Các tầng Bảo vệ Rollback Tự động trong `migrate_sqlite_to_mysql`

1. **Snapshot SQLite trước ghi (`SQL-MIG-01`):**
   - Bắt buộc truyền `--backup-dir` nằm **ngoài thư mục repository** (`_assert_backup_dir_outside_repo`).
   - Sao lưu bằng `sqlite3.Connection.backup()` từ kết nối nguồn **read-only** (`?mode=ro`), không bao giờ ghi hay chỉnh sửa file SQLite nguồn.
   - Chạy `PRAGMA integrity_check` và `PRAGMA foreign_key_check` trên bản snapshot, tính `SHA-256`, ghi `<stem>.<ts>.manifest.json`, và xác minh lại `SHA-256` trước khi nạp vào MySQL.
   - Nếu snapshot lỗi hoặc sai lệch hash, quy trình dừng ở `SNAPSHOT_BACKUP` — **0 byte** được ghi vào MySQL.
2. **Bảo vệ CSDL đích trước transaction (`SQL-MIG-02`):**
   - Kiểm tra alias tồn tại, vendor phải là `mysql`, phiên bản MySQL `>= 8.0`, các bảng đích đều tồn tại và dùng `InnoDB` + `utf8mb4_*`.
   - Khi `allow_nonempty=False` (mặc định), từ chối mọi DB đích có dữ liệu nghiệp vụ (`TARGET_NONEMPTY_GUARD`), chỉ chấp nhận DB mới migrate (chứa `django_content_type`, `auth_permission`, `django_migrations`, và tối đa 4 dòng bootstrap `pages_clubofficer` chưa gắn `user_id`/`department_id` khi `accounts_user` trống).
3. **Giao dịch nguyên tử `InnoDB` (`SQL-MIG-06`):**
   - Không chạy bất kỳ câu lệnh DDL gây implicit commit (`ALTER TABLE`, `TRUNCATE`, `CREATE/DROP`) bên trong transaction chuyển đổi.
   - Toàn bộ `DELETE`, `INSERT` theo batch (`executemany`), kiểm tra khóa ngoại (`_check_target_orphans`), đối soát `COUNT(*)`, tập PK & SHA-256 nội dung từng bản ghi, đối soát phân quyền/ACL/M2M, dữ liệu mã hóa nhị phân và tài chính nhiều trạng thái nằm **bên trong** `with transaction.atomic(using=target_alias):`.
   - Khôi phục giá trị `@@FOREIGN_KEY_CHECKS` gốc trong khối `finally` trước khi rời `transaction.atomic`.
   - Mọi lỗi trong quá trình ghi hoặc đối soát cuối đều ném `MigrationAbortError` (hoặc exception SQL) để MySQL InnoDB **ROLLBACK toàn bộ transaction**.
4. **Xác minh hậu Rollback (`SQL-MIG-08`):**
   - Sau khi thoát khối `transaction.atomic` bị abort, công cụ ghi nhận `failed_stage`, `error_type`, `failed_tables` (không log PII, mật khẩu, token, khóa mã hóa hoặc plaintext tin nhắn) và đối chiếu lại số dòng từng bảng trên MySQL đích với ảnh chụp trước migration (`post_rollback_verified = True` khi khớp 100%).

---

## 2. Lưu ý Kỹ thuật về `AUTO_INCREMENT` sau Rollback trên InnoDB

- Theo cơ chế chuẩn của **MySQL 8.4 InnoDB**, khi một `INSERT` tường minh giá trị `id` bên trong transaction bị rollback, dữ liệu nghiệp vụ được hoàn tác **100%** (0 dòng ghi dở), nhưng bộ đếm `AUTO_INCREMENT` nội bộ trong bộ nhớ/redo của bảng có thể giữ mốc cao hơn trước đó và **không quay ngược**.
- Đây là hành vi chuẩn của InnoDB nhằm bảo toàn tính đồng thời; bộ đếm `AUTO_INCREMENT` không chứa dữ liệu nghiệp vụ và không làm mất hay lệch bất kỳ bản ghi nào. Không sử dụng `ALTER TABLE ... AUTO_INCREMENT = ...` bên trong transaction chuyển đổi vì DDL sẽ gây implicit commit trên MySQL.

---

## 3. Quy trình Xử lý Sự cố & Rollback Thủ công (Manual Recovery)

### Trường hợp A — Chuyển đổi thất bại giữa chừng hoặc sai lệch đối soát
1. Kiểm tra file báo cáo JSON (`--report-json`): xác nhận `"ok": false`, kiểm tra `"failed_stage"`, `"error_type"`, `"failed_tables"`, `"post_rollback_verified": true`.
2. **Không** chạy lại bằng `--allow-nonempty` để ghi đè mù quáng.
3. Kiểm tra lại DB nguồn từ bản snapshot đã lưu tại `--backup-dir` (nguồn SQLite gốc vẫn nguyên vẹn 100%).
4. Sửa nguyên nhân gốc (ví dụ collation collision, độ dài cột, dữ liệu thiếu, natural key) rồi chạy lại `--dry-run` trên MySQL tới khi `ok: true` trước khi chạy `--execute` trên DB đích sạch.

### Trường hợp B — Phát hiện vấn đề nghiệp vụ SAU khi đã commit cutover
1. Chuyển ứng dụng về chế độ bảo trì / dừng dịch vụ ghi (`web`, `scheduler`).
2. Nếu chưa ghi thêm dữ liệu mới trên MySQL hoặc cần quay về bản backup MySQL trước cutover:
   - Khôi phục bản sao lưu MySQL + `media/` + `private_vault/` trước cutover bằng `deployment/mysql_backup.py` (`restore_mysql_backup`) hoặc `deployment/backup_restore.py` vào CSDL mới/trống (công cụ tự kiểm tra dấu vân tay khóa `SECRET_KEY`, `CERT_SIGNING_KEY`, `CHAT_MASTER_KEK` và từ chối ghi đè DB/thư mục không trống).
3. Nếu cần quay lại vận hành tạm trên SQLite trước khi xử lý tiếp:
   - Bản SQLite gốc và bản snapshot trong `--backup-dir` (kèm `.manifest.json` SHA-256) không bị sửa đổi trong suốt quá trình migration, có thể xác minh SHA-256 bằng `verify_sqlite_snapshot()` trước khi dùng lại.

---

## 4. Bằng chứng Kiểm chứng Rollback Thực tế trên MySQL 8.4.13

- **Test `SQL-T19` & `SQL-T23`** (`core/test_mysql_migration_matrix.py::test_sql_t19_t20_t23_real_rollback_after_insert_preserves_pre_state`):
  1. Ghi nhận trạng thái tiền migration trên MySQL (`FundCategory(code="CANARY-KEEP")`, `User=0`, `Ticket=0`).
  2. Chạy `run_sqlite_to_mysql_migration(..., dry_run=False)`.
  3. Xác minh bên trong transaction đang mở đã ghi thật vào MySQL (`accounts_user > 5`, `registrations_ticket > 0`).
  4. Kích hoạt lỗi có chủ đích sau `INSERT` (`_post_write_verification_hook`) -> transaction rollback.
  5. Truy vấn độc lập trên MySQL sau rollback: `User=0`, `Ticket=0`, `FundCategory(code="CANARY-KEEP")` nguyên vẹn, `@@FOREIGN_KEY_CHECKS = 1`, `post_rollback_verified = True`.
- **Test `SQL-T20`:** Bơm sai lệch đối soát tài chính ở bước cuối trước commit -> buộc `MigrationAbortError` và rollback sạch toàn bộ bản ghi đã ghi.
