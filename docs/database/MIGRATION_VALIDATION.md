# MIGRATION VALIDATION — QUY TRÌNH KIỂM CHỨNG & ĐỐI SOÁT CHUYỂN ĐỔI SQLITE → MYSQL 8.4

**Công cụ:** `deployment/sqlite_to_mysql.py` (`python manage.py migrate_sqlite_to_mysql`)  
**Cổng nghiệm thu liên quan:** `SQL-G3` (Dry-run thực tế), `SQL-G4` (Migration thành công trên MySQL thật), `SQL-G5` (Đối soát nội dung & phân quyền).

---

## 1. Kiến trúc Chuyển đổi & Đối soát 10 Bước (`SQL-MIG-01`..`SQL-MIG-08`)

1. **Snapshot nguồn bắt buộc (`SQL-MIG-01`):**
   - Mở SQLite nguồn ở chế độ read-only (`?mode=ro`), dùng `sqlite3.Connection.backup()` sao lưu ra thư mục `--backup-dir` nằm ngoài repository (`_assert_backup_dir_outside_repo`).
   - Chạy `PRAGMA integrity_check` và `PRAGMA foreign_key_check` trực tiếp trên snapshot, tính SHA-256 và xuất `<stem>.<ts>.manifest.json` (`0o700`/`0o600`).
   - Trước khi đọc dữ liệu để migrate, `verify_sqlite_snapshot()` xác minh lại `SHA-256`, `integrity_check` và `foreign_key_check`.
2. **Kiểm tra đích trước ghi (`SQL-MIG-02`):**
   - Kiểm tra alias đích, vendor (`mysql`), phiên bản MySQL (`>= 8.0`, mục tiêu `8.4`), `sql_mode` (`STRICT_TRANS_TABLES`), charset/collation (`utf8mb4` / `utf8mb4_0900_ai_ci`), engine `InnoDB`.
   - Phân biệt dữ liệu bootstrap hợp lệ (`django_content_type`, `auth_permission`, `django_migrations`, tối đa 4 dòng `pages_clubofficer` chưa gắn `user_id`/`department_id` khi `accounts_user` trống) với dữ liệu nghiệp vụ hiện có.
3. **Kiểm kê & Phân loại 100% bảng (`SQL-MIG-04`):**
   - Mọi bảng thuộc một trong 5 trạng thái: `MIGRATE`, `REMAP`, `REGENERATE`, `EXCLUDED_APPROVED`, `BLOCKED_UNKNOWN`.
   - Nếu tồn tại bất kỳ bảng `BLOCKED_UNKNOWN` nào, công cụ chặn chuyển đổi ngay lập tức.
4. **Dry-run thực sự (`SQL-MIG-03`):**
   - Kiểm tra cấu trúc bảng/cột, kiểu dữ liệu (`VARCHAR(N)`, `INT`/`BIGINT`/`SMALLINT` signed & unsigned, `DECIMAL(M,D)`, `JSON`, `DATE`/`DATETIME`, `BLOB`), `NOT NULL`, `CHECK` nghiệp vụ (`fin_confirmed_independent_checker`), **34 ràng buộc UNIQUE nhiều cột** và **42 ràng buộc UNIQUE đơn cột** theo collation thực tế trên MySQL (`utf8mb4_0900_ai_ci` — phát hiện xung đột chữ hoa/thường và dấu tiếng Việt, bao gồm `đ`/`Đ` ↔ `d`/`D`), dữ liệu mã hóa nhị phân và ánh xạ natural key.
   - Khi chạy ở môi trường không có MySQL thật (`conn.vendor != "mysql"`), báo cáo dry-run ghi rõ `mysql_schema_status = "BLOCKED_NO_MYSQL"` và không bao giờ báo schema MySQL đã đạt.
5. **Ánh xạ Natural Key (`SQL-MIG-05`):**
   - Ánh xạ `django_content_type` theo `(app_label, model)` và `auth_permission` theo `(mapped_content_type_id, codename)`.
   - Ánh xạ lại `content_type_id` trên `django_admin_log` và `permission_id` trên `auth_group_permissions`, `accounts_user_user_permissions`.
   - Nếu thiếu bản ghi đích hoặc ánh xạ mơ hồ: **chặn migration (`MigrationAbortError`)**, tuyệt đối không giữ ID cũ tùy tiện.
6. **Chuyển đổi nguyên tử (`SQL-MIG-06`):**
   - Thực thi toàn bộ trong `transaction.atomic(using=target_alias)` trên InnoDB, không chạy DDL gây implicit commit.
   - Lưu và khôi phục nguyên trạng `@@FOREIGN_KEY_CHECKS` trong khối `finally`.
   - Chuẩn hóa dữ liệu giữa SQLite và MySQL khi nạp (`JSONField` -> chuỗi JSON chuẩn, `DateTimeField` -> UTC naive `YYYY-MM-DD HH:MM:SS.ffffff`, `DecimalField` -> chuỗi `Decimal` chính xác, `BinaryField` -> `bytes`, chuỗi rỗng trên `NULLABLE_UNIQUE_CLEANUP` -> `NULL`).
7. **Đối soát nội dung thực sự (`SQL-MIG-07`):**
   - Không chỉ dùng `COUNT(*)`, `MIN/MAX/SUM(id)`.
   - Đối chiếu **tập khóa chính thực tế** và **SHA-256 từng bản ghi đã chuẩn hóa** (`_reconcile_table_contents`) cho mọi bảng dữ liệu đã nạp (chuẩn hóa `NULL`, `bool`, `int`, `Decimal`, `DATE`, `DATETIME` UTC, `JSON` `sort_keys=True`, `BLOB` SHA-256).
   - Đối chiếu khóa ngoại sau ánh xạ (`_check_target_orphans` = `0`).
   - Đối chiếu sổ cái tài chính đầy đủ mọi trạng thái (`CONFIRMED`, `PENDING_APPROVAL`, `REJECTED`), loại giao dịch (`INCOME`, `EXPENSE`, `ADJUSTMENT`), hướng điều chỉnh (`CREDIT`, `DEBIT`) và số dư ròng (`net_balance`).
   - Đối chiếu phân quyền / M2M / ACL (`_reconcile_acl_and_permissions`).
   - Đối chiếu dữ liệu mã hóa nhị phân (`_reconcile_crypto_records`: `encrypted_dek`, `ciphertext`, `iv_nonce`).
   - Kiểm tra tham chiếu tệp `MEDIA_ROOT` & `PRIVATE_VAULT_ROOT` (`_collect_file_references`).
8. **Xử lý lỗi & Rollback (`SQL-MIG-08`):**
   - Ghi nhận `failed_stage`, `error_type`, `failed_tables`, xác minh trạng thái đích sau rollback (`post_rollback_verified`) mà không rò rỉ PII, mật khẩu, token hay khóa mã hóa vào log.

---

## 2. Kết quả Diễn tập & Kiểm chứng Thực tế trên MySQL 8.4.13 (`test_kmg_ci`)

### 2.1. Kết quả Chuyển đổi Dữ liệu Tổng hợp Đa miền (`SQL-T03`)
- **Nguồn:** SQLite đầy đủ 113 bảng được tạo bằng Django ORM + services cho đủ 18 nhóm nghiệp vụ (tài khoản, tổ chức, ủy quyền/thu hồi/khóa/cố vấn, sự kiện, vé, chuyển nhượng vé, tài chính đủ trạng thái + `ADJUSTMENT` `CREDIT`/`DEBIT` + `Decimal`, tin nhắn mã hóa AES-256-GCM, tài liệu Private Vault + ACL, đào tạo, đánh giá, M2M, `django_admin_log`, `django_session`).
- **Kết quả chạy trên MySQL 8.4.13:**
  - `report.ok`: `True`
  - `mysql_schema_status`: `"VERIFIED"`
  - `fk_orphans`: `{}` (`0` khóa ngoại mồ côi)
  - `content_reconciliation`: `content_match = True` và `pk_set_match = True` trên 100% bảng đã nạp.
  - **Tài chính (`compute_club_fund_summary()`):** `confirmed_income = 530,000`, `confirmed_expense = 130,000`, `net_club_balance = 400,000`, `pending_count = 1`, `rejected_count = 1`, `confirmed_count = 4`, `legacy_expense_locked_count = 1`; `DepartmentProposal.estimated_budget = Decimal("12345678")`.
  - **Phân quyền (`PermissionEngine.authorize` & Django auth):** Phó ban được ủy quyền giữ quyền (`True`), Phó ban bị thu hồi (`False`), Tài khoản bị khóa (`False`), Cố vấn Read-Only (`False`), Khách (`False`), `events.view_event` qua `auth_group_permissions` + `accounts_user_user_permissions` bảo toàn chính xác (`True` cho member, `False` cho guest).
  - **Tài liệu & File (`PrivateVaultStorage`):** `can_access_document` cho phép đúng người có ACL và từ chối người không có quyền; SHA-256 file khớp; `missing_referenced_files = []`.
  - **Tin nhắn mã hóa AES-256-GCM:** `unwrap_dek` + `decrypt_message_text` giải mã thành công `"Tin nhắn mật KMG 🎶 Tiếng Việt có dấu"` trên MySQL 8.4.
  - **`AUTO_INCREMENT` sau nạp PK:** Tạo mới `FundCategory` bằng ORM ngay sau migration thành công, không xung đột PK.

### 2.2. Kết quả Hiệu năng Cơ bản (Giai đoạn 6 — `seed_kmg` + `seed_staging --scale smoke`)
- **Kích thước nguồn SQLite:** `2,609,152` bytes (~2.49 MB)
- **Tổng số bản ghi nguồn:** `2,289` dòng (`1,784` dòng nghiệp vụ/M2M nạp trực tiếp + `505` dòng `django_content_type`/`auth_permission` đối chiếu natural key)
- **Thời gian Dry-run trên MySQL 8.4:** `593.71 ms` (`ok=True`)
- **Thời gian Execute toàn phần (kèm snapshot + đối soát nội dung/FK/tài chính/ACL/crypto):** `1,788.81 ms`
- **Thời gian Transaction nguyên tử:** `988.94 ms` (`71` batch với `batch_size=500`)
- **Bộ nhớ đỉnh Python (`tracemalloc`):** `3.25 MB`
- **Các bảng tốn thời gian nhất (ms):** `notifications_notification` (`31.20 ms`), `accounts_auditlog` (`30.82 ms`), `aiassist_aiinteractionlog` (`29.07 ms`), `social_chatmessage` (`24.54 ms`), `accounts_user` (`20.81 ms`).
- **Kiểm tra Index & `EXPLAIN`:**
  - Số khóa ngoại thiếu leading index trên toàn bộ 112 bảng MySQL: `0` (`fk_without_leading_index = []`).
  - `EXPLAIN` truy vấn kiểm tra FK orphan (`registrations_ticket` LEFT JOIN `accounts_user`): dùng `Using index` + `eq_ref` (`PRIMARY`) + `Not exists; Using index` (`0.825 ms`).
  - `EXPLAIN` truy vấn tin nhắn theo hội thoại (`social_chatmessage`): dùng index `idx_chat_msg_conv_id` (`type=ref`, `0.311 ms`).
  - `innodb_lock_wait_timeout = 50s`, `innodb_deadlock_detect = 1`, `0` deadlock / lock timeout.
