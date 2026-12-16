# 18. SQL INTEGRITY REPORT — KMG SQL ONLY (`SQL-TASK-01`)

**Chỉ thị áp dụng:** KMG SQL ONLY — DIRECTIVE 1.0
**Nhiệm vụ:** `SQL-TASK-01` — Database Audit & Migration Integrity
**Cập nhật:** 2026-11-30
**Triển khai:** Antigravity (kiểm kê ban đầu) và Codex (FINAL SAFETY GATE, FINAL ACCEPTANCE)
**Kiểm duyệt độc lập:** ChatGPT đã nghiệm thu kỹ thuật commit `6149c2a`.
**Nghiệm thu SQL-G8:** Chủ dự án phê duyệt ngày 2026-11-30 trong phạm vi kiểm thử cách ly.

---

## 1. Thông tin phiên bản và môi trường

| Thành phần | Giá trị xác minh |
|---|---|
| Repository | `trandinhvu07022006-debug/clubevent` |
| Nhánh | `feature/codex-sql-final-safety-gate` |
| Commit bổ sung bộ test | `78676cfd6485e7e17f6801a888da7ba1db5f05ff` |
| Commit nghiệm thu | `6149c2a351dab141865896f0d3418402435fc82b` |
| CI nghiệm thu | [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111) (4/4 job tại `6149c2a`) |
| Nền đã được kiểm duyệt | `3208527`, [CI 46357192543](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46357192543) |
| Môi trường kiểm thử | `config.settings_test`, SQLite tạm, MySQL 8.4.13 (InnoDB, `utf8mb4_0900_ai_ci`) và Redis 7 trong CI. Dữ liệu tổng hợp. |

---

## 2. Kết quả kiểm kê cơ sở dữ liệu (4 nguồn đối chiếu)

Chi tiết đầy đủ tại:
- [00_SQL_BASELINE.md](file:///D:/clubevent/clubevent/docs/database/00_SQL_BASELINE.md)
- [DATABASE_INVENTORY.md](file:///D:/clubevent/clubevent/docs/database/DATABASE_INVENTORY.md)
- [DATA_DICTIONARY.md](file:///D:/clubevent/clubevent/docs/database/DATA_DICTIONARY.md)
- [DATABASE_ERD.md](file:///D:/clubevent/clubevent/docs/database/DATABASE_ERD.md)
- [SCHEMA_COMPATIBILITY_REPORT.md](file:///D:/clubevent/clubevent/docs/database/SCHEMA_COMPATIBILITY_REPORT.md)
- [database_inventory.json](file:///D:/clubevent/clubevent/docs/database/database_inventory.json) & [database_inventory.csv](file:///D:/clubevent/clubevent/docs/database/database_inventory.csv)

| Chỉ số kiểm kê | Giá trị |
|---|---|
| Số Django model tường minh (`include_auto_created=False`) | **101** |
| Số Django model gồm cả M2M tự sinh (`include_auto_created=True`) | **111** (`10` bảng M2M tự sinh) |
| Số bảng SQLite sạch sau `migrate` (`config.settings_test`) | **113** (`111` bảng model + `django_migrations` + `sqlite_sequence`) |
| Số bảng MySQL `8.4.13` sạch sau `migrate` (`test_kmg_ci`) | **112** (`111` bảng model + `django_migrations`, 100% `InnoDB` & `utf8mb4_0900_ai_ci`) |
| Bảng chưa xác định chức năng | **0** |
| Ràng buộc `UNIQUE` đã rà soát | **42** đơn cột + **34** nhiều cột |
| Trường đặc biệt đã rà soát | `14` `JSONField` (đều có callable default), `1` `DecimalField` (`programs_departmentproposal.estimated_budget` `decimal(12,0)`), `2` `BinaryField` (`social_chatmessage.ciphertext`, `iv_nonce` `longblob`), `1` `CheckConstraint` nghiệp vụ (`fin_confirmed_independent_checker`) |
| Bảng loại trừ / xử lý đặc biệt | `sqlite_sequence` (bỏ qua — nội bộ SQLite), `django_migrations` (`REGENERATE` ở đích), `django_content_type` & `auth_permission` (`REMAP` qua natural key), `django_session` (tùy chọn chuyển hoặc buộc đăng nhập lại) |

---

## 3. Kết quả kiểm thử chuyển đổi SQLite -> MySQL 8.4 & Hiệu năng

Chi tiết đầy đủ tại [MIGRATION_VALIDATION.md](file:///D:/clubevent/clubevent/docs/database/MIGRATION_VALIDATION.md) và [SQL_TEST_MATRIX.md](file:///D:/clubevent/clubevent/docs/database/SQL_TEST_MATRIX.md):

- **Kiểm chứng 18 miền nghiệp vụ tổng hợp (`SQL-T03`, 113 bảng nguồn -> `test_kmg_ci`):**
  - `report.ok = True`, `mysql_schema_status = "VERIFIED"`, `fk_orphans = {}` (`0` khóa ngoại mồ côi).
  - **Đối soát nội dung từng dòng (`_reconcile_table_contents`):** `pk_set_match = True` và `content_match = True` (`SHA-256` chuẩn hóa từng bản ghi) trên **100%** bảng dữ liệu đã nạp (không dừng ở `COUNT(*)` hay `MIN/MAX/SUM(id)`).
  - **Tài chính (`compute_club_fund_summary()`):** `confirmed_income = 530,000`, `confirmed_expense = 130,000`, `net_club_balance = 400,000`, `pending_count = 1`, `rejected_count = 1`, `confirmed_count = 4`, `legacy_expense_locked_count = 1`; `DepartmentProposal.estimated_budget = Decimal("12345678")`.
  - **Phân quyền & ACL (`PermissionEngine.authorize`, `auth_group_permissions`, `accounts_user_user_permissions`):** bảo toàn đúng trạng thái ủy quyền, thu hồi, khóa tài khoản, Cố vấn Read-Only và khách vãng lai.
  - **Mã hóa & Tài liệu:** giải mã thành công tin nhắn AES-256-GCM tiếng Việt + emoji 4-byte (`🎶`), kiểm tra `can_access_document`, `SHA-256` tệp `MEDIA_ROOT` / `PRIVATE_VAULT_ROOT`, `missing_referenced_files = []`.
- **Hiệu năng cơ bản (Giai đoạn 6 — `seed_kmg` + `seed_staging --scale smoke`):**
  - Nguồn SQLite: `2,609,152` bytes, `2,289` dòng (`1,784` dòng nghiệp vụ/M2M + `505` dòng natural-key system).
  - Dry-run MySQL: `593.71 ms` (`ok=True`).
  - Execute toàn phần (kèm snapshot + đối soát nội dung/FK/tài chính/ACL/crypto): `1,788.81 ms`; transaction nguyên tử: `988.94 ms` (`71` batch với `batch_size=500`), bộ nhớ đỉnh `tracemalloc`: `3.25 MB`.
  - Số khóa ngoại thiếu leading index trên toàn bộ 112 bảng MySQL: `0`; `innodb_lock_wait_timeout = 50s`, `innodb_deadlock_detect = 1`, `0` deadlock / timeout.

---

## 4. Kết quả kiểm thử Rollback

Chi tiết quy trình tại [SQL_ROLLBACK_GUIDE.md](file:///D:/clubevent/clubevent/docs/database/SQL_ROLLBACK_GUIDE.md):

- **Rollback nguyên tử trên InnoDB (`SQL-T19`, `SQL-T20`, `SQL-T23` và `test_real_mysql_dry_run_and_execute_rollback_on_mismatch`, `test_legacy_sqlite_missing_json_default_cols_and_reconcile_mismatch_branches`):**
  - Ghi thực tế nhiều bảng trong transaction trên `test_kmg_ci`, tiêm lỗi sau khi `INSERT` (và mô phỏng sai lệch đối soát `RECONCILE_FINANCE` / `RECONCILE_CONTENT_HASH`).
  - Kết quả: Transaction rollback **100%**, bản ghi canaries trước migration (`CANARY-KEEP`) và tổng số dòng mọi bảng giữ nguyên, `@@FOREIGN_KEY_CHECKS` được khôi phục về `1` trong `finally`, `report.post_rollback_verified = True`, log không rò rỉ PII hay khóa mã hóa.
- **Snapshot nguồn (`SQL-MIG-01`):**
  - Đọc SQLite chỉ đọc (`?mode=ro`), sao lưu bằng `sqlite3.Connection.backup()` ra ngoài repo, kiểm tra `PRAGMA integrity_check` & `PRAGMA foreign_key_check`, ghi manifest `SHA-256` và tái xác minh qua `verify_sqlite_snapshot()`.

---

## 5. Kết quả kiểm thử FINAL ACCEPTANCE

GitHub Actions đạt **4/4 job** tại commit `6149c2a`. SQLite chạy 735 test (27 skip). MySQL 8.4.13 + Redis chạy 735 test (1 skip), coverage toàn hệ thống **80%** và coverage `deployment/sqlite_to_mysql.py` **90,72%** (1.271/1.401 dòng). Docker và Playwright đều đạt. [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111)

Commit test `78676cf` đạt 735 test cục bộ trên SQLite (28 skip, coverage tổng 78%) và MySQL 8.4.13 (3 skip, coverage tổng 80%). Coverage `deployment/sqlite_to_mysql.py` đạt **90,72%** (1.271/1.401 dòng, 130 chưa được test).

| Kiểm tra cục bộ | Kết quả |
|---|---|
| Django system check | 0 vấn đề |
| Test chuyên biệt | 48 test mỗi hệ quản trị, SQLite 26 skip và MySQL 1 skip |
| Ngưỡng coverage mô-đun | 90,72%, đạt yêu cầu tối thiểu 90% |
| CI xác minh bộ test nghiệm thu | [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111) đạt 4/4 tại `6149c2a` |

---

## 6. Lỗ hổng & sai lệch đã phát hiện và khắc phục

| Mã | Vấn đề phát hiện trong kiểm toán | Biện pháp khắc phục (`deployment/sqlite_to_mysql.py`, `core/management/commands/migrate_sqlite_to_mysql.py`) |
|---|---|---|
| `MIG-GAP-01` | Công cụ cũ dùng kết nối đọc ghi mặc định và không có `verify_sqlite_snapshot()` kiểm tra hash/integrity trước migrate. | Đọc SQLite chỉ đọc (`?mode=ro`), sao lưu ra ngoài repo, kiểm tra `PRAGMA integrity_check` & `foreign_key_check`, ghi và tái xác minh manifest SHA-256 (`SQL-MIG-01`). |
| `MIG-GAP-02` | Không phân biệt bảng bootstrap với bảng nghiệp vụ (nhất là 4 dòng bootstrap `pages_clubofficer`), và chỉ kiểm `COUNT(*)`. | Bổ sung `_is_bootstrap_only_target()` và đối soát PK + SHA-256 chuẩn hóa từng bản ghi (`_reconcile_table_contents`) (`SQL-MIG-02`, `SQL-MIG-07`). |
| `MIG-GAP-03` | Dry-run không kiểm tra collation `utf8mb4_0900_ai_ci` (phân biệt `đ`/`Đ` ↔ `d`/`D`, dấu tiếng Việt) và bỏ qua 34 `UNIQUE` nhiều cột. | Bổ sung `_collation_fold_key()` + `_mysql_collation_equals()`, kiểm tra toàn bộ **42** `UNIQUE` đơn cột & **34** `UNIQUE` nhiều cột, độ dài `VARCHAR`, kiểu số/JSON/DateTime/CHECK/crypto (`SQL-MIG-03`). |
| `MIG-GAP-04` | Có nguy cơ giữ lại ID cũ khi ánh xạ `django_content_type` / `auth_permission` không khớp natural key. | Bắt buộc khớp 1-1 theo `(app_label, model)` & `(content_type_id, codename)`; thiếu hoặc mơ hồ sẽ chặn migration (`SQL-MIG-05`). |
| `MIG-GAP-05` | Chuyển đổi tắt `FOREIGN_KEY_CHECKS` nhưng thiếu cơ chế xóa sạch bảng đích đang rỗng ở nguồn (như `pages_clubofficer` bootstrap) và thiếu khôi phục chắc chắn trong `finally`. | Lưu và khôi phục `@@FOREIGN_KEY_CHECKS` trong `finally`, xử lý chuẩn hóa `JSONField`, UTC `datetime(6)`, `Decimal`, `bytes`, và xóa bootstrap dư khi nguồn rỗng (`SQL-MIG-06`). |
| `MIG-GAP-06` | `db.sqlite3` có bảng thiếu cột `JSONField` mới chưa đồng bộ schema hoặc có chuỗi DATETIME ISO `Z`. | Chuẩn hóa DATETIME UTC sang định dạng MySQL `STRICT_TRANS_TABLES`, lấy model default cho cột có `default=`, và vẫn **fail-closed** nếu thiếu cột bắt buộc không có model default (`aiassist_clubknowledge.source_note`). |
| `MIG-GAP-07` | Chạy ở SQLite có thể gây hiểu nhầm rằng schema MySQL đã được kiểm chứng. | Gắn rõ `mysql_schema_status = "BLOCKED_NO_MYSQL"` và `mysql_checks_blocked_reason` khi backend đích không phải MySQL (`SQL-MIG-03`). |
| `MIG-GAP-08` | Báo cáo lỗi/rollback chưa chỉ rõ giai đoạn hỏng, bảng hỏng và trạng thái sau rollback. | Chuẩn hóa `failed_stage`, `error_type`, `failed_tables`, `post_rollback_verified` và lọc thông tin nhạy cảm (`SQL-MIG-08`). |

---

## 7. Phạm vi nghiệm thu

Ngày 2026-11-30, ChatGPT nghiệm thu kỹ thuật commit `6149c2a`. Chủ dự án phê duyệt đóng `SQL-TASK-01` và `SQL-G8` trong phạm vi kiểm thử cách ly.

Phạm vi `SQL-TASK-01` được khóa tại commit đã nghiệm thu. Việc merge `main`, deploy production và chuyển đổi cơ sở dữ liệu vận hành cần phê duyệt riêng. Công việc SQL tiếp theo chờ chỉ thị `SQL-TASK-02` từ ChatGPT.

Diễn tập pilot, `UAT-05` và quyết định `REL-04` được theo dõi trong [hồ sơ trạng thái](../AI_DEVELOPMENT_STATE.md).

---

## 8. Tổng hợp trạng thái cổng nghiệm thu (`SQL-G0` .. `SQL-G8`)

| Gate | Tên cổng | Trạng thái | Commit kiểm thử | Môi trường | Bằng chứng chính | Ghi chú & Người xác nhận |
|---|---|---|---|---|---|---|
| `SQL-G0` | Baseline & an toàn môi trường | **VERIFIED** | `0b5f68a` | Windows + SQLite + MySQL `8.4.13` (`test_kmg_ci`) | [00_SQL_BASELINE.md](file:///D:/clubevent/clubevent/docs/database/00_SQL_BASELINE.md) | Antigravity xác nhận cách ly tuyệt đối khỏi `clubevent` |
| `SQL-G1` | Kiểm kê 100% DB | **VERIFIED** | `78676cf` | 4 nguồn đối chiếu | [DATABASE_INVENTORY.md](file:///D:/clubevent/clubevent/docs/database/DATABASE_INVENTORY.md), [DATA_DICTIONARY.md](file:///D:/clubevent/clubevent/docs/database/DATA_DICTIONARY.md), [DATABASE_ERD.md](file:///D:/clubevent/clubevent/docs/database/DATABASE_ERD.md) | `101` model tường minh / `111` gồm M2M / `113` SQLite / `112` MySQL, `0` bảng lạ |
| `SQL-G2` | Kiểm toán schema MySQL | **VERIFIED** | `78676cf` | MySQL `8.4.13` (`InnoDB`, `utf8mb4_0900_ai_ci`) | [SCHEMA_COMPATIBILITY_REPORT.md](file:///D:/clubevent/clubevent/docs/database/SCHEMA_COMPATIBILITY_REPORT.md) | Đã audit kiểu dữ liệu, collation `đ`/`d`, 42+34 `UNIQUE`, `CHECK`, `Decimal`, `JSON`, `BLOB` |
| `SQL-G3` | Dry-run thực tế đạt | **VERIFIED** | `78676cf` | MySQL `8.4.13` (`test_kmg_ci`) | [MIGRATION_VALIDATION.md](file:///D:/clubevent/clubevent/docs/database/MIGRATION_VALIDATION.md) | `mysql_schema_status="VERIFIED"` trên MySQL, `"BLOCKED_NO_MYSQL"` trên SQLite |
| `SQL-G4` | Migration thành công trên MySQL cách ly | **VERIFIED** | `78676cf` | MySQL `8.4.13` (`test_kmg_ci`) | [core/test_mysql_migration_matrix.py](file:///D:/clubevent/clubevent/core/test_mysql_migration_matrix.py) | `SQL-T01`..`SQL-T25` đạt toàn phần |
| `SQL-G5` | Đối soát nội dung & phân quyền đạt | **VERIFIED** | `78676cf` | MySQL `8.4.13` (`test_kmg_ci`) | [deployment/sqlite_to_mysql.py](file:///D:/clubevent/clubevent/deployment/sqlite_to_mysql.py) | Khớp 100% SHA-256 từng bản ghi, FK orphan = 0, tài chính, ACL, crypto, file |
| `SQL-G6` | Rollback thật được kiểm chứng | **VERIFIED** | `78676cf` | MySQL `8.4.13` (`test_kmg_ci`) | [SQL_ROLLBACK_GUIDE.md](file:///D:/clubevent/clubevent/docs/database/SQL_ROLLBACK_GUIDE.md) | `SQL-T19`/`T20`/`T23` rollback sau `INSERT`, giữ nguyên dữ liệu trước migration |
| `SQL-G7` | Suite và coverage đạt yêu cầu | **VERIFIED** | `6149c2a` | SQLite và MySQL cách ly trong CI | [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111) | 735 test trên mỗi hệ quản trị. Coverage migration 90,72%. |
| `SQL-G8` | Nghiệm thu cuối | **ACCEPTED** | `6149c2a` | SQLite và MySQL cách ly trong CI | [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111) | ChatGPT nghiệm thu kỹ thuật. Chủ dự án phê duyệt ngày 2026-11-30. |

Kết quả `SQL-G0` đến `SQL-G7` được bảo toàn theo bằng chứng nghiệm thu. `SQL-G8` đã được Chủ dự án phê duyệt và `SQL-TASK-01` đã đóng.

---

## 9. Bằng chứng bàn giao SQL-G8

- Commit test `78676cfd6485e7e17f6801a888da7ba1db5f05ff` nằm trong commit nghiệm thu `6149c2a` trên `feature/codex-sql-final-safety-gate`. [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111)
- Hai tệp test bổ sung là [core/test_mysql_migration_matrix.py](../../core/test_mysql_migration_matrix.py) và [core/test_importers_and_migration.py](../../core/test_importers_and_migration.py).
- SQLite và MySQL chạy trên môi trường kiểm thử cô lập. Khác biệt một bảng trong kiểm kê schema sạch là `sqlite_sequence`, bảng hệ thống riêng của SQLite.
- [Hồ sơ trạng thái](../AI_DEVELOPMENT_STATE.md) · [Ma trận SQL](../database/SQL_TEST_MATRIX.md)

---

## 10. Bản vá toàn vẹn cuối (`SQL-TASK-01 — FINAL INTEGRITY PATCH`, sau `3b4d53b`)

Các lỗ hổng được phát hiện trong vòng kiểm duyệt sau `3b4d53b` đã được vá triệt để trong [deployment/sqlite_to_mysql.py](file:///D:/clubevent/clubevent/deployment/sqlite_to_mysql.py) và kiểm chứng bằng regression test tại [core/test_mysql_migration_matrix.py](file:///D:/clubevent/clubevent/core/test_mysql_migration_matrix.py):

1. **`SQL-ERR-01` — Không bỏ qua cột nguồn có dữ liệu khi thiếu ở đích:**
   - Bổ sung `_resolve_source_to_target_columns()` dùng chung cho cả dry-run và execute cùng bảng chính sách tường minh `APPROVED_EXTRA_SOURCE_COLUMN_POLICIES` (`EXCLUDE` / `REMAP`).
   - Nếu cột nguồn không tồn tại ở MySQL đích, không có chính sách duyệt và có `>= 1` dòng `IS NOT NULL` -> chặn fail-closed ở cả dry-run và execute (`UnmappedSourceColumnWithData`).
2. **`SQL-ERR-02` — Chuẩn hóa SHA-256 không nhập nhằng ranh giới & kiểu dữ liệu:**
   - Thay cơ chế nối chuỗi `"|".join(...)` bằng `_canonical_cell_tuple()` (`[col, type_tag, normalized_value]`), `_canonical_row_bytes()` (JSON tuần tự hóa `sort_keys=True, ensure_ascii=False`) và `_update_row_sha256()` (khung độ dài big-endian 8 byte).
   - Xác minh hai bản ghi `("a|S:b", "c")` và `("a", "b|S:c")` (lẫn cặp `int`/`str`, `None`/`"NULL"`, chuỗi chứa `\n`) cho digest SHA-256 khác biệt hoàn toàn trên cả SQLite và MySQL `8.4.13`.
3. **`SQL-ERR-03` — Kiểm tra toàn bộ bảng nghiệp vụ đích & chặn tạo database lai:**
   - Bổ sung `_all_target_business_tables()` và `_find_hybrid_nonempty_tables()` rà soát mọi bảng trên đích, kể cả bảng không tồn tại trong SQLite nguồn (`STATUS_REGENERATE`).
   - Nếu bảng đích thiếu ở nguồn mà có dữ liệu nghiệp vụ (ngoài bootstrap hợp lệ và ngoài `APPROVED_HYBRID_REGENERATE_TABLES`), chặn cả `allow_nonempty=False` lẫn `allow_nonempty=True` (`HYBRID_TARGET_GUARD` / `HybridTargetDatabaseBlocked`).
4. **Hàng rào xác minh danh tính & môi trường DB đích trước `EXECUTE`:**
   - Trước cả khi mở cursor/truy vấn DB đích khi `EXECUTE`, `_validate_target_environment()` kiểm tra ngữ cảnh kiểm thử (`_is_test_execution_context()`) và chặn mọi DB không bắt đầu bằng `test_` hoặc nằm trong `PROTECTED_REAL_DATABASE_NAMES` / `NON_TEST_DATABASE_NAMES` (gồm `clubevent`, `kmg_prod`, `kmg_dev`, `kmg_staging`) và kiểm tra khớp `SELECT DATABASE() == NAME`.
   - `allow_nonempty=True` tuyệt đối không thể vượt qua hàng rào `TARGET_ENVIRONMENT_GUARD`.
5. **Xác minh hậu rollback sâu (`_snapshot_target_state` / `_verify_post_rollback_state`):**
   - Trước transaction chụp đủ số dòng, hash nội dung từng bản ghi chuẩn hóa SHA-256 (`content_hashes`), `fk_orphans`, `finance_totals` và `@@FOREIGN_KEY_CHECKS` trên toàn bộ bảng đích; sau rollback đối chiếu toàn bộ các chiều này vào `report.rollback_verification` và `report.post_rollback_verified`.
   - Test `SQL-T19`/`T20`/`T23` xác minh bản ghi `FundCategory` (`CANARY-KEEP`) + `User` + `DepartmentMembership` kèm khóa ngoại `user`/`department` và `@@FOREIGN_KEY_CHECKS=1` được bảo toàn nguyên vẹn 100% sau rollback.

## 11. SQL-TASK-01 — FINAL SAFETY GATE (2026-11-30)

- **Nguồn và đích:** SQLite được mở qua URI chỉ đọc, kể cả tên tệp có ký tự dành riêng trong URI. MySQL ghi chỉ sau khi xác minh danh tính đích, môi trường cách ly và `FOREIGN_KEY_CHECKS=1`.
- **Kho tệp:** Dry-run và EXECUTE chặn tham chiếu thiếu, không truy cập được hoặc nằm ngoài kho. Kết quả lỗi có mã `SOURCE_FILE_REFERENCES`, bảng/cột và số lượng. Hồi quy kiểm tra lệnh quản trị trả lỗi và đích giữ 0 bản ghi người dùng.
- **Rollback:** Đối soát vẫn kiểm tra số dòng, hash nội dung, FK mồ côi, số liệu tài chính và trạng thái `FOREIGN_KEY_CHECKS` trước/sau. Test tích hợp mới xác minh phiên bắt đầu với FK đang tắt bị từ chối trước khi ghi.
- **Kết quả FINAL SAFETY GATE:** [CI 46357192543](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46357192543) đạt 4/4 job tại `3208527`.
- **Kiểm duyệt:** ChatGPT đã chấp nhận các bản sửa ở commit `3208527`.

## 12. SQL-TASK-01 — FINAL ACCEPTANCE (2026-11-30)

| Hồi quy | Kết quả |
|---|---|
| `test_target_identity_query_fails_closed` | Lỗi driver, không có dòng, dòng thiếu cột, tên NULL hoặc tên rỗng chặn dry-run và EXECUTE trước khi ghi. |
| `test_execute_rejects_missing_and_unisolated_target_names` | Tên đích trống hoặc đích chưa cách ly bị chặn trước khi gửi truy vấn MySQL. |
| `test_dry_run_reports_unsupported_mysql_version_and_session_mode` | Metadata MySQL cũ bị chặn. Phiên bản 8.0 và thiếu SQL strict hiện cảnh báo theo hợp đồng hiện hành. |
| `test_execute_fails_safely_when_foreign_key_state_cannot_be_read_before_writes` | Lỗi đọc FK trước hoặc ngay trong transaction chặn ghi, phân biệt nhánh chưa có transaction với rollback đã xác minh. |
| `test_rollback_restores_data_but_reports_unverified_when_fk_query_is_unavailable` | Tiêm lỗi sau INSERT. Dữ liệu đích trở lại trạng thái trước ghi khi đọc FK hậu rollback bị lỗi hoặc trả NULL. Báo cáo đánh dấu chưa xác minh và truy vấn độc lập xác nhận FK = 1. |
| `test_dry_run_reports_unreadable_source_and_sqlite_fk_violations` | Dry-run báo lỗi khi SQLite chỉ đọc không mở được hoặc `foreign_key_check` thất bại. |

Commit test `78676cf` đạt 735 test cục bộ trên SQLite (28 skip, coverage tổng 78%) và MySQL 8.4.13 (3 skip, coverage tổng 80%). Coverage `deployment/sqlite_to_mysql.py` đạt **90,72%** (1.271/1.401 dòng, 130 chưa được test).
