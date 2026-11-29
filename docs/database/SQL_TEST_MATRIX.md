# SQL TEST MATRIX — MA TRẬN KIỂM THỬ MYSQL 8.4 (SQL-T01 .. SQL-T25)

**Bộ test thực thi:** `core/test_mysql_migration_matrix.py` + `core/test_importers_and_migration.py`  
**Môi trường xác minh:** MySQL `8.4.13` (`InnoDB`, `utf8mb4_0900_ai_ci`) tại `test_kmg_ci` qua `config.settings_test` (`KMG_TEST_DB_ENGINE=mysql`).

| ID | Kịch bản kiểm thử | Phương thức / Test case xác minh | Kết quả bắt buộc | Trạng thái |
|---|---|---|---|---|
| **SQL-T01** | Kiểm kê database đầy đủ | `RealMySqlMigrationMatrixTests.test_sql_t01_t02_inventory_and_valid_mysql_dry_run` | Không bỏ sót bảng nào (gồm 10 bảng M2M & bảng hệ thống) | **PASS** |
| **SQL-T02** | Dry-run hợp lệ trên MySQL | `test_sql_t01_t02_inventory_and_valid_mysql_dry_run` | `report.ok=True`, `mysql_schema_status="VERIFIED"`, 0 dòng ghi vào MySQL | **PASS** |
| **SQL-T03** | Migration thành công thật | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | `report.ok=True`, 100% hash nội dung/PK/FK/tài chính/ACL/crypto khớp | **PASS** |
| **SQL-T04** | Bảng nguồn không nhận diện | `test_sql_t04_unknown_source_table_blocked` | Phân loại `BLOCKED_UNKNOWN`, chặn migration (`report.ok=False`) | **PASS** |
| **SQL-T05** | MySQL đích thiếu bảng/cột | `test_sql_t05_missing_target_table_or_required_column_rejected` | Từ chối an toàn trước khi ghi | **PASS** |
| **SQL-T06** | Dữ liệu vượt độ dài cột (`VARCHAR`) | `test_sql_t06_t07_t08_t09_dry_run_catches_overflow_uniques_and_collation` | Phát hiện ở dry-run (`VARCHAR(32)`), không ghi dữ liệu lỗi | **PASS** |
| **SQL-T07** | Trùng `UNIQUE` đơn cột | `test_sql_t06_t07_t08_t09_dry_run_catches_overflow_uniques_and_collation` | Phát hiện trùng không phân biệt hoa/thường (`mig-in` vs `MIG-IN`) | **PASS** |
| **SQL-T08** | Trùng `UNIQUE` nhiều cột | `test_sql_t06_t07_t08_t09_dry_run_catches_overflow_uniques_and_collation` | Phát hiện trùng composite `(user_id, department_id)` | **PASS** |
| **SQL-T09** | Xung đột collation (`utf8mb4_0900_ai_ci`) | `test_sql_t06_t07_t08_t09_dry_run_catches_overflow_uniques_and_collation` | Phát hiện xung đột `'ĐÀO'` vs `'Dao'` trên collation thực của MySQL | **PASS** |
| **SQL-T10** | Khóa ngoại mồ côi | `test_sql_t10_orphan_fk_blocked_and_never_committed` | Chặn ở snapshot/FK check, 0 dữ liệu được commit | **PASS** |
| **SQL-T11** | `NULL` và chuỗi rỗng | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | Chuẩn hóa `"" -> NULL` trên `mssv`/`normalized_email`/`normalized_phone` | **PASS** |
| **SQL-T12** | Tiếng Việt và emoji 4-byte | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | Bảo toàn nguyên vẹn `Nguyễn Thảo My 🎸`, `🎶` trên `utf8mb4` | **PASS** |
| **SQL-T13** | ManyToMany và ACL | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | Bảo toàn M2M, `PermissionEngine.authorize`, ủy quyền/thu hồi/khóa/cố vấn | **PASS** |
| **SQL-T14** | Natural key không ánh xạ được | `test_sql_t14_unmappable_natural_key_blocks_migration` | Chặn migration khi `django_content_type` không ánh xạ được | **PASS** |
| **SQL-T15** | Decimal và tài chính | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | Khớp `compute_club_fund_summary()` đủ trạng thái + `ADJUSTMENT` + `Decimal(12,0)` | **PASS** |
| **SQL-T16** | Tin nhắn mã hóa AES-256-GCM | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | Giải mã thành công `ciphertext` + `iv_nonce` trên MySQL sau migration | **PASS** |
| **SQL-T17** | Snapshot không hợp lệ | `test_sql_t17_t18_invalid_snapshot_and_invalid_target_rejected` | Từ chối khi SHA-256 snapshot bị thay đổi, không thực hiện ghi | **PASS** |
| **SQL-T18** | Database đích không hợp lệ | `test_sql_t17_t18_invalid_snapshot_and_invalid_target_rejected` | Từ chối alias sai và DB đích đã có dữ liệu nghiệp vụ (`allow_nonempty=False`) | **PASS** |
| **SQL-T19** | Lỗi sau khi đã `INSERT` | `test_sql_t19_t20_t23_real_rollback_after_insert_preserves_pre_state` | Xác minh có ghi trong transaction -> rollback 100% -> khôi phục `FOREIGN_KEY_CHECKS=1` | **PASS** |
| **SQL-T20** | Sai lệch đối soát cuối | `test_sql_t19_t20_t23_real_rollback_after_insert_preserves_pre_state` | Phát hiện lệch tài chính trước commit -> `MigrationAbortError` -> không commit | **PASS** |
| **SQL-T21** | Chạy migration lần hai | `test_sql_t21_second_run_rejected_without_allow_nonempty` | Bị chặn ở `TARGET_NONEMPTY_GUARD`, không ghi đè hoặc nhân đôi dữ liệu | **PASS** |
| **SQL-T22** | Nhiều batch dữ liệu (`batch_size=3`) | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | `total_batches > 1`, không mất bản ghi giữa các batch | **PASS** |
| **SQL-T23** | Kiểm tra dữ liệu sau rollback | `test_sql_t19_t20_t23_real_rollback_after_insert_preserves_pre_state` | Bản ghi `CANARY-KEEP` trước migration và tổng số dòng khớp 100% sau rollback | **PASS** |
| **SQL-T24** | Bảng nguồn rỗng | `test_sql_t24_empty_source_tables_handled_cleanly` | Đồng bộ đúng `0` dòng (gồm xóa bootstrap `pages_clubofficer` nếu nguồn rỗng) | **PASS** |
| **SQL-T25** | Kiểm tra tài liệu và file | `test_sql_t03_full_real_mysql_migration_and_domain_verification` | Tệp `MEDIA_ROOT`/`PRIVATE_VAULT_ROOT`, SHA-256 và `can_access_document` hợp lệ | **PASS** |

## Kiểm thử Bổ trợ Bổ sung
- `test_dry_run_catches_bad_json_decimal_int_datetime_check_and_iv`: Xác nhận dry-run bắt lỗi cú pháp JSON, vượt `DECIMAL(12,0)`, số âm ở cột unsigned, định dạng DateTime sai, vi phạm `CHECK fin_confirmed_independent_checker`, và `iv_nonce` < 12 byte.
- `test_cli_migrate_sqlite_to_mysql_command_dry_run_execute_and_error`: Xác nhận lệnh CLI `manage.py migrate_sqlite_to_mysql` xuất JSON report và trả `CommandError` khi lỗi.
- `test_legacy_sqlite_missing_json_default_cols_and_reconcile_mismatch_branches`: Xác nhận từ chối fail-closed nếu thiếu cột bắt buộc không có model default (`aiassist_clubknowledge.source_note`), nạp thành công nếu chỉ thiếu cột có model default (kể cả `JSONField`), và kích hoạt rollback ở `RECONCILE_CONTENT_HASH` khi nội dung đích bị biến đổi trước commit.
- `DryRunBlockedOnSqliteTests.test_dry_run_on_non_mysql_marks_blocked_no_mysql`: Xác nhận trên SQLite không báo sai rằng schema MySQL đã đạt (`BLOCKED_NO_MYSQL`).

## Tổng hợp kết quả thực thi sau chỉnh sửa cuối
- Bộ test SQLite (`config.settings_test`): `721` tests OK (`skipped=17` bài test đòi MySQL thật), coverage tổng `78%`.
- Bộ test MySQL `8.4.13` (`test_kmg_ci`, tạo mới sạch không `--keepdb`): `721` tests OK (`skipped=3`), coverage tổng `80%`, `deployment/sqlite_to_mysql.py` đạt `90%`, `core/management/commands/migrate_sqlite_to_mysql.py` đạt `100%`.
