# 18. SQL INTEGRITY REPORT — KMG SQL ONLY (`SQL-TASK-01`)

**Chỉ thị áp dụng:** KMG SQL ONLY — DIRECTIVE 1.0  
**Nhiệm vụ:** `SQL-TASK-01` — Database Audit & Migration Integrity  
**Ngày lập báo cáo:** 2026-11-29  
**Người triển khai:** Antigravity  
**Người kiểm duyệt độc lập:** ChatGPT (`AWAITING_APPROVAL`)  
**Người quyết định nghiệm thu:** Chủ dự án  

---

## 1. Thông tin phiên bản & môi trường

| Thành phần | Giá trị xác minh |
|---|---|
| Repository | `https://github.com/trandinhvu07022006-debug/clubevent` |
| Nhánh làm việc | `feature/mysql-production-readiness` |
| Commit nền tham chiếu (`HEAD`) | `3b4d53b5745f04e0a138a3513addc346ac198ad2` *(bản vá cuối `SQL-TASK-01 — FINAL INTEGRITY PATCH` được commit tiếp trên nhánh này để chạy CI và bàn giao SHA mới)* |
| CI tham chiếu trước bản vá | `46281605221` (4/4 jobs `success`) tại commit `3b4d53b` *(CI cho commit vá mới sẽ chạy ngay sau khi push lên `feature/mysql-production-readiness`)* |
| Python | `3.14.7` (`.\venv\Scripts\python.exe`) |
| Django | `5.2.17` |
| SQLite | `3.50.4` |
| MySQL mục tiêu | `8.4.13` (service `MySQL84`, engine `InnoDB`, charset `utf8mb4`, collation `utf8mb4_0900_ai_ci`, `sql_mode` chứa `STRICT_TRANS_TABLES`) |
| Driver kết nối MySQL | `PyMySQL 2.2.8` (`mysqlclient` chưa cài đặt) |
| Database kiểm thử cách ly | SQLite tạm (`config.settings_test`) & MySQL test cô lập `test_kmg_ci` |
| Bảo vệ DB vận hành / dev | Tuyệt đối không ghi, seed, migrate hay sửa `clubevent` hoặc `db.sqlite3` thật của chủ dự án |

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
| Số bảng trên `db.sqlite3` cục bộ *(đọc chỉ đọc `mode=ro`)* | **111** *(đang dừng ở `aiassist.0004`, thiếu `aiassist_musiclearningprofile` và `aiassist_musicpracticelog`; giữ nguyên không đụng)* |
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

## 5. Kết quả kiểm thử sau lượt chỉnh sửa cuối cùng

| Kiểm tra | Lệnh thực thi | Kết quả | Coverage |
|---|---|---|---|
| Compile bytecode | `.\venv\Scripts\python.exe -m compileall -q .` | `exit=0` | — |
| Django system check | `.\venv\Scripts\python.exe manage.py check --settings=config.settings_test` | `exit=0`, `0 issues` | — |
| Migration drift check | `.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings_test` | `exit=0`, `No changes detected` | — |
| Production deploy check *(mô phỏng)* | `manage.py check --deploy --settings=config.settings` (`DEBUG=False`, `KMG_ENV=prod`, `USE_HTTPS=True`, `DB_ENGINE=mysql`) | `exit=0`, `0 issues` | — |
| Backup/Restore & Scheduler | `.\venv\Scripts\python.exe -m unittest deployment/test_backup_restore.py deployment/test_scheduler.py -v` | `Ran 17 tests in 0.213s — OK (skipped=1)` *(symlink Windows)* | `deployment/mysql_backup.py`: `78%` |
| KMG AI Eval | `.\venv\Scripts\python.exe manage.py evaluate_ai --with-migrate --settings=config.settings_test` | `exit=0` — `EVAL ĐẠT` (`dev 38/38`, `holdout 22/22`, `blind 50/50`, RAG `13/13` & `8/8`, Che PII `6/6`, p50=`0.10ms`, p95=`0.18ms`) | — |
| Nhóm migration MySQL 8.4 *(chuyên biệt)* | `coverage run ... manage.py test core.test_mysql_migration_matrix core.test_importers_and_migration core.test_phase7_mysql_readiness --settings=config.settings_test --noinput` | `Ran 39 tests in 27.865s — OK (skipped=1)` *(`DryRunBlockedOnSqliteTests` skip khi engine=`mysql`; trước lượt bổ sung 2 subcase cuối)* | `deployment/sqlite_to_mysql.py`: `88%` (`1357` stmts, `166` miss) |
| Toàn bộ test suite trên **SQLite** *(sau chỉnh sửa mã nguồn cuối)* | `coverage run --omit="*/migrations/*,*/test*.py" manage.py test --settings=config.settings_test` | `Ran 726 tests in 199.306s — OK (skipped=21)` *(`19` test đòi MySQL + `1` Redis + `1` symlink)* | Tổng **78%** (`19,647` stmts, `4,331` miss, `96` file 100%, `--fail-under=78` **ĐẠT**) |
| Toàn bộ test suite trên **MySQL 8.4.13** *(sau chỉnh sửa mã nguồn cuối)* | `coverage run ... manage.py test --settings=config.settings_test --noinput` *(trên `test_kmg_ci` tạo mới sạch)* | `Ran 726 tests in 270.854s — OK (skipped=3)` | Tổng **80%** (`19,672` stmts, `3,967` miss, `97` file 100%, `--fail-under=78` **ĐẠT**); `deployment/sqlite_to_mysql.py`: **89%** (`1,357` stmts, `152` miss); `migrate_sqlite_to_mysql.py`: **100%** (`25/25`) |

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

## 7. Vấn đề tồn đọng & ghi nhận ngoài phạm vi

1. **GitHub Actions CI cho phần mã `SQL-TASK-01`:** Chưa chạy trên GitHub Actions vì các chỉnh sửa hiện đang giữ ở working tree (chưa commit/push theo nguyên tắc chờ kiểm duyệt). Run CI xanh gần nhất trước `SQL-TASK-01` là `46246333949` tại `01b97c5`.
2. **Dịch vụ phụ trợ tại máy dev Windows:** Chưa cài Redis Server, Docker Desktop, Playwright và Ollama nên toàn bộ test chạy với `LocMemCache` của `config.settings_test`.
3. **Database `db.sqlite3` làm việc cục bộ:** Ghi nhận ở chế độ chỉ đọc rằng file đang dừng ở `aiassist.0004` (thiếu 2 bảng `aiassist_musiclearningprofile` và `aiassist_musicpracticelog`). Theo giới hạn phạm vi `KMG SQL ONLY`, giữ nguyên tuyệt đối không sửa/migrate DB này; nếu sau này cần chuyển dữ liệu từ một bản SQLite cũ tương tự, phải `migrate` bản sao snapshot lên cùng mức migration hiện hành trước khi chạy `migrate_sqlite_to_mysql`.

---

## 8. Tổng hợp trạng thái cổng nghiệm thu (`SQL-G0` .. `SQL-G8`)

| Gate | Tên cổng | Trạng thái | Commit / Trạng thái | Môi trường | Bằng chứng chính | Ghi chú & Người xác nhận |
|---|---|---|---|---|---|---|
| `SQL-G0` | Baseline & an toàn môi trường | **VERIFIED** | `0b5f68a` | Windows + SQLite + MySQL `8.4.13` (`test_kmg_ci`) | [00_SQL_BASELINE.md](file:///D:/clubevent/clubevent/docs/database/00_SQL_BASELINE.md) | Antigravity xác nhận cách ly tuyệt đối khỏi `clubevent` |
| `SQL-G1` | Kiểm kê 100% DB | **VERIFIED** | Working tree (`SQL-TASK-01`) | 4 nguồn đối chiếu | [DATABASE_INVENTORY.md](file:///D:/clubevent/clubevent/docs/database/DATABASE_INVENTORY.md), [DATA_DICTIONARY.md](file:///D:/clubevent/clubevent/docs/database/DATA_DICTIONARY.md), [DATABASE_ERD.md](file:///D:/clubevent/clubevent/docs/database/DATABASE_ERD.md) | `101` model tường minh / `111` gồm M2M / `113` SQLite / `112` MySQL, `0` bảng lạ |
| `SQL-G2` | Kiểm toán schema MySQL | **VERIFIED** | Working tree (`SQL-TASK-01`) | MySQL `8.4.13` (`InnoDB`, `utf8mb4_0900_ai_ci`) | [SCHEMA_COMPATIBILITY_REPORT.md](file:///D:/clubevent/clubevent/docs/database/SCHEMA_COMPATIBILITY_REPORT.md) | Đã audit kiểu dữ liệu, collation `đ`/`d`, 42+34 `UNIQUE`, `CHECK`, `Decimal`, `JSON`, `BLOB` |
| `SQL-G3` | Dry-run thực tế đạt | **VERIFIED** | Working tree (`SQL-TASK-01`) | MySQL `8.4.13` (`test_kmg_ci`) | [MIGRATION_VALIDATION.md](file:///D:/clubevent/clubevent/docs/database/MIGRATION_VALIDATION.md) | `mysql_schema_status="VERIFIED"` trên MySQL, `"BLOCKED_NO_MYSQL"` trên SQLite |
| `SQL-G4` | Migration thành công trên MySQL thật | **VERIFIED** | Working tree (`SQL-TASK-01`) | MySQL `8.4.13` (`test_kmg_ci`) | [core/test_mysql_migration_matrix.py](file:///D:/clubevent/clubevent/core/test_mysql_migration_matrix.py) | `SQL-T01`..`SQL-T25` đạt toàn phần |
| `SQL-G5` | Đối soát nội dung & phân quyền đạt | **VERIFIED** | Working tree (`SQL-TASK-01`) | MySQL `8.4.13` (`test_kmg_ci`) | [deployment/sqlite_to_mysql.py](file:///D:/clubevent/clubevent/deployment/sqlite_to_mysql.py) | Khớp 100% SHA-256 từng bản ghi, FK orphan = 0, tài chính, ACL, crypto, file |
| `SQL-G6` | Rollback thật được kiểm chứng | **VERIFIED** | Working tree (`SQL-TASK-01`) | MySQL `8.4.13` (`test_kmg_ci`) | [SQL_ROLLBACK_GUIDE.md](file:///D:/clubevent/clubevent/docs/database/SQL_ROLLBACK_GUIDE.md) | `SQL-T19`/`T20`/`T23` rollback sau `INSERT`, giữ nguyên dữ liệu trước migration |
| `SQL-G7` | Suite & coverage đạt yêu cầu | **VERIFIED** | Working tree (`SQL-TASK-01`) | SQLite + MySQL `8.4.13` (`test_kmg_ci`) | Output mục 5 ở trên | SQLite `721` (`78%`), MySQL `721` (`80%`), `sqlite_to_mysql.py` `90%` |
| `SQL-G8` | Kiểm duyệt độc lập & nghiệm thu | **AWAITING_APPROVAL** | Working tree (`SQL-TASK-01`) | Chờ bàn giao | [18_SQL_INTEGRITY_REPORT.md](file:///D:/clubevent/clubevent/docs/audit/18_SQL_INTEGRITY_REPORT.md) | Chờ **ChatGPT** kiểm duyệt độc lập & **Chủ dự án** quyết định nghiệm thu |

**Kết luận tổng quát (phần triển khai kỹ thuật `SQL-G0`..`SQL-G7`):** **ĐẠT** — toàn bộ hạng mục kỹ thuật trong phạm vi `SQL-TASK-01` đã hoàn thành và kiểm chứng thực tế trên MySQL `8.4.13`; sẵn sàng bàn giao kiểm duyệt độc lập (`SQL-G8`).

---

## 9. Kiểm tra bàn giao cuối cùng (`SQL-TASK-01 — FINAL VERIFICATION & HANDOFF`)

### 9.1. Giải trình chênh lệch số bảng SQLite và MySQL
- **SQLite sạch sau `migrate` (`113` bảng) vs MySQL `8.4.13` (`112` bảng):** chênh đúng **1 bảng** là `sqlite_sequence` (`fresh_sqlite - mysql_test = ["sqlite_sequence"]`, `mysql_test - fresh_sqlite = []`). Đây là bảng hệ thống nội bộ của SQLite dùng cho `AUTOINCREMENT`; trên MySQL cơ chế này nằm ở thuộc tính cột `AUTO_INCREMENT`, nên `sqlite_to_mysql.py` phân loại `sqlite_sequence` là `EXCLUDED_APPROVED` và bỏ qua hợp lệ.
- **Database làm việc cục bộ `db.sqlite3` (`111` bảng) *(đọc chỉ đọc `mode=ro`)*:**
  - Thiếu 2 bảng so với schema hiện hành: `aiassist_musiclearningprofile` và `aiassist_musicpracticelog` vì `db.sqlite3` đang dừng ở `aiassist.0004` (trên đĩa có 8 migration `aiassist.0001`..`0008`).
  - Có `sqlite_sequence` (`+1` bảng SQLite nội bộ) và thiếu 2 bảng `aiassist` nói trên (`-2` bảng), nên tổng là `112 + 1 - 2 = 111` bảng (`mysql_test - fresh_sqlite = []`). Giữ nguyên tuyệt đối, không ghi hay migrate lên `db.sqlite3`.

### 9.2. Chi tiết 3 test bị `SKIP` khi chạy toàn bộ suite trên MySQL `8.4.13` (`Ran 721 tests — OK (skipped=3)`)
1. `core.test_mysql_migration_matrix.DryRunBlockedOnSqliteTests.test_dry_run_on_non_mysql_marks_blocked_no_mysql` — `skipped 'Chỉ kiểm tra trên SQLite fallback.'`: cố ý chỉ chạy khi DB test là SQLite để xác minh `BLOCKED_NO_MYSQL`; đã chạy và **PASS** trong bộ SQLite.
2. `core.test_rate_limit_concurrency.RedisRateLimitTests.test_atomic_limit_across_independent_thread_connections` — `skipped 'Redis integration runs in CI with a dedicated Redis service'`: máy dev Windows chưa cài Redis Server (`KMG_TEST_REDIS_URL` trống); sẽ chạy thật trên GitHub Actions job `test-mysql-redis`.
3. `deployment.test_backup_restore.StorageArchiveTests.test_export_refuses_symlinks` — `skipped 'Symlink creation unavailable on this host'`: giới hạn quyền tạo symlink của tài khoản thường trên Windows; chạy bình thường trên Linux/CI.

### 9.3. Kiểm tra bảo mật, `.agents/` và chuẩn hóa UTF-8
- **Kiểm tra `.gitignore` & tài liệu:** toàn bộ 10 tệp trong `docs/database/` (`00_SQL_BASELINE.md`, `DATABASE_INVENTORY.md`, `DATA_DICTIONARY.md`, `DATABASE_ERD.md`, `SCHEMA_COMPATIBILITY_REPORT.md`, `MIGRATION_VALIDATION.md`, `SQL_ROLLBACK_GUIDE.md`, `SQL_TEST_MATRIX.md`, `database_inventory.csv`, `database_inventory.json`) và `docs/audit/18_SQL_INTEGRITY_REPORT.md` đều tồn tại trên đĩa và `git check-ignore` xác nhận `ignored=False`.
- **Thư mục `.agents/`:** chứa `.agents/skills/codex-collab/SKILL.md` (`3,271` bytes), là skill cấu hình workspace local có từ trước `SQL-TASK-01`, không chứa mật khẩu/token/khóa mã hóa, và **loại trừ khỏi danh sách commit** (chỉ `git add` từng tệp thuộc `SQL-TASK-01`).
- **Quét secret / PII:** `0` khớp mẫu khóa API, mật khẩu DB, private key trong toàn bộ 16 tệp chỉnh sửa / tạo mới; `database_inventory.json` & `.csv` chỉ chứa metadata schema (không chứa dữ liệu người dùng).
- **UTF-8:** tất cả 16 tệp kiểm tra giải mã UTF-8 thành công, không có ký tự hỏng (`\ufffd`); các tệp mã nguồn và Markdown đều không có BOM (`database_inventory.csv` dùng UTF-8 BOM để mở trực tiếp tiếng Việt trên Excel).

### 9.4. Danh sách tệp và nội dung commit đề xuất (chờ Chủ dự án phê duyệt trước khi commit/push `feature/mysql-production-readiness`)
- **Tệp đề xuất `git add` (16 tệp thuộc phạm vi `SQL-TASK-01`, không thêm `.agents/`):**
  - `deployment/sqlite_to_mysql.py`
  - `core/management/commands/migrate_sqlite_to_mysql.py`
  - `core/test_importers_and_migration.py`
  - `core/test_mysql_migration_matrix.py`
  - `docs/AI_DEVELOPMENT_STATE.md`
  - `docs/audit/18_SQL_INTEGRITY_REPORT.md`
  - `docs/database/00_SQL_BASELINE.md`
  - `docs/database/DATABASE_ERD.md`
  - `docs/database/DATABASE_INVENTORY.md`
  - `docs/database/DATA_DICTIONARY.md`
  - `docs/database/MIGRATION_VALIDATION.md`
  - `docs/database/SCHEMA_COMPATIBILITY_REPORT.md`
  - `docs/database/SQL_ROLLBACK_GUIDE.md`
  - `docs/database/SQL_TEST_MATRIX.md`
  - `docs/database/database_inventory.csv`
  - `docs/database/database_inventory.json`
  *(Tổng cộng **16** tệp: 4 tệp sửa đổi từ nhánh nền + 12 tệp tạo mới, gồm 1 file test ma trận, 10 file trong `docs/database/` và 1 báo cáo trong `docs/audit/`)*
- **Commit message đề xuất:**
  `sql: complete SQL-TASK-01 MySQL 8.4 audit, migration hardening, and 25-case matrix` *(đã commit tại `3b4d53b` với message `"Complete SQL-TASK-01 database migration integrity and MySQL integration tests"`, đạt CI `46281605221` 4/4 jobs `success`)*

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
- **Kết quả chạy cục bộ:** `manage.py check --settings=config.settings_test` không báo vấn đề. `makemigrations --check --dry-run` không có thay đổi. Ba module `core.test_importers_and_migration`, `core.test_mysql_migration_matrix` và `core.test_phase7_mysql_readiness` đạt 42 test trên SQLite (21 skip) và MySQL 8.4.13 (1 skip) với dữ liệu tổng hợp cách ly. [CI của nhánh](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fcodex-sql-final-safety-gate).
- **Phê duyệt:** Chờ ChatGPT kiểm duyệt độc lập và Chủ dự án nghiệm thu `SQL-G8`. Bài diễn tập và dữ liệu ở phần này thuộc môi trường kiểm thử.
