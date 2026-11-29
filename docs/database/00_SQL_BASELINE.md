# 00 — SQL BASELINE & AN TOÀN MÔI TRƯỜNG (SQL-TASK-01)

**Ngày ghi nhận:** 2026-11-29  
**Chế độ:** KMG SQL ONLY — Directive 1.0 (`SQL-TASK-01: Database Audit & Migration Integrity`)  
**Cổng nghiệm thu:** `SQL-G0` — **VERIFIED** *(sau khi hoàn tất đối chiếu môi trường cách ly và baseline test)*

---

## 1. Thông tin Git & Working Tree

| Hạng mục | Giá trị thực tế quan sát |
|---|---|
| **Nhánh làm việc** | `feature/mysql-production-readiness` (đồng bộ `origin/feature/mysql-production-readiness`) |
| **Baseline Commit SHA** | `0b5f68a5afe025c83b854ff98ea519fb5f8c9af2` (`docs: record D-04 SLA, BUS-05 sign-off, and CI run 46246333949`) |
| **Commit tham chiếu CI** | `01b97c5` — GitHub Actions CI run `46246333949` |
| **Working tree** | Sạch trên toàn bộ file được theo dõi; chỉ có thư mục công cụ cục bộ `.agents/` chưa track |
| **Nhánh `main`** | Không chạm tới, không merge trong phạm vi `SQL-TASK-01` |

---

## 2. Phiên bản Runtime, Framework, Database & Driver

| Thành phần | Phiên bản / Trạng thái |
|---|---|
| **Python** | `3.14.7` (`D:\clubevent\clubevent\venv\Scripts\python.exe`) |
| **Django** | `5.2.17` |
| **SQLite** | `3.50.4` |
| **MySQL Server** | `8.4.13` (Windows service `MySQL84` — `Running`) |
| **Storage Engine & Charset máy chủ** | `InnoDB`, `utf8mb4`, `utf8mb4_0900_ai_ci`, `sql_mode=STRICT_TRANS_TABLES` |
| **Database Driver** | `PyMySQL 2.2.8` (`pymysql.install_as_MySQLdb()` trong `config/settings.py`); `mysqlclient` (`MySQLdb`) không cài đặt |
| **Coverage** | `7.16.2` (with C extension) |

---

## 3. Cấu hình Kết nối & Cách ly Môi trường (Không chứa Secret)

### 3.1. Cấu hình mặc định (`config.settings`)
- **Database aliases:** `['default']`
- **`DATABASES['default']` (cấu hình dev mặc định từ `.env` — KHÔNG dùng cho kiểm thử):**
  - `ENGINE`: `django.db.backends.mysql`
  - `NAME`: `clubevent` *(CSDL làm việc của chủ dự án — CẤM tuyệt đối ghi/seed/migrate từ bộ test)*
  - `HOST`: `127.0.0.1`, `PORT`: `3306`, `USER`: `kmg`
  - `OPTIONS`: `charset=utf8mb4`, `init_command="SET sql_mode='STRICT_TRANS_TABLES'"`
- **Môi trường mặc định:** `DEBUG=True`, `KMG_ENV=dev`, `ALLOW_DEMO_SEED=True`
- **Lưu trữ file mặc định:**
  - `MEDIA_ROOT`: `D:\clubevent\clubevent\media`
  - `PRIVATE_VAULT_ROOT`: `D:\clubevent\clubevent\private_vault`

### 3.2. Cấu hình kiểm thử cách ly (`config.settings_test`)
- Đặt `KMG_ENV_FILE=""` để **không đọc `.env`**, khóa toàn bộ biến bí mật về giá trị test-only, đặt `EMAIL_BACKEND=locmem`, `SMS_PROVIDER=console`, `AI_PROVIDER=mock`, `AI_API_KEY=""`, `CACHES=LocMemCache`.
- **`MEDIA_ROOT`, `PRIVATE_VAULT_ROOT`, `STATIC_ROOT`, `LOG_ROOT`:** trỏ vào `tempfile.TemporaryDirectory(prefix="kmg-tests-")`.
- **Chế độ SQLite (mặc định khi `KMG_TEST_DB_ENGINE` không đặt):**
  - `ENGINE`: `django.db.backends.sqlite3`
  - `NAME`: `<temp>/base.sqlite3`, `TEST.NAME`: `<temp>/test.sqlite3`
- **Chế độ MySQL 8.4 thực tế (`KMG_TEST_DB_ENGINE=mysql`):**
  - `ENGINE`: `django.db.backends.mysql`
  - `NAME`: `kmg_dev`, `TEST.NAME`: `test_kmg_ci`, `TEST.CHARSET`: `utf8mb4`
  - `HOST`: `127.0.0.1`, `PORT`: `3306`, `USER`: `kmg` (chỉ có quyền thao tác trên DB kiểm thử `test_kmg_ci`, không chạm `clubevent`, `kmg_dev`, `kmg_staging`).

### 3.3. Phân tách các Database hiện có trên MySQL 8.4.13 & File SQLite cục bộ

| Tên CSDL / File | Vai trò | Quyền `kmg@127.0.0.1` | Trạng thái cho `SQL-TASK-01` |
|---|---|---|---|
| `clubevent` | CSDL làm việc cục bộ | `ALL PRIVILEGES` | **CẤM GHI / CẤM TEST** |
| `kmg_dev` | CSDL dev chuẩn (`.env.dev.example`) | `ALL PRIVILEGES` | Không ghi đè trong kiểm thử tự động |
| `kmg_staging` | CSDL staging (`.env.staging.example`) | `ALL PRIVILEGES` | Không dùng làm test DB |
| `kmg_prod` | CSDL production (`.env.production.example`) | Chưa tồn tại local | **CẤM TUYỆT ĐỐI** |
| `test_kmg_ci` | CSDL kiểm thử tự động MySQL 8.4 | `ALL PRIVILEGES` | **ĐƯỢC PHÉP** (`config.settings_test` + `KMG_TEST_DB_ENGINE=mysql`) |
| `kmg_restore_tmp` | CSDL diễn tập restore | `ALL PRIVILEGES` | Dự phòng diễn tập restore |
| `db.sqlite3` | SQLite cục bộ (`2,363,392` bytes, `111` bảng) | File local | Chỉ đọc kiểm kê, không sửa |
| `test_db.sqlite3` | SQLite test cục bộ cũ (`2,306,048` bytes, `111` bảng) | File local | Không dùng, ưu tiên `settings_test` temp |

---

## 4. Cơ chế Chặn Seed / Reset trên Production

1. **`config/settings.py` (Fail-Closed):**
   - Ép `ALLOW_DEMO_SEED = False` khi `KMG_ENV == "prod"`.
   - Khi `not DEBUG or KMG_ENV in ("staging", "prod")` (trừ lúc `_is_static_build`): bắt buộc `DATABASES["default"]["ENGINE"] == "django.db.backends.mysql"`, nếu không ném `ImproperlyConfigured`.
   - Nếu `KMG_ENV == "prod"` và `ALLOW_DEMO_SEED` bật: ném `ImproperlyConfigured`.
   - Khi `DEBUG == False`: bắt buộc `SECRET_KEY`, `CERT_SIGNING_KEY`, `CHAT_MASTER_KEK` là 3 khóa độc lập >= 32 ký tự, không chứa tiền tố yếu.
2. **`core/db_guard.py` (`assert_non_production_seed_allowed`):**
   - Chặn cứng (`CommandError`) khi `KMG_ENV == "prod"` hoặc `ALLOW_DEMO_SEED == False`.
   - Đã gắn vào `seed_kmg`, `seed_demo` (bao gồm `--reset`), và `seed_staging`.
   - *Ghi chú kiểm toán:* `bootstrap_kmg` chỉ khởi tạo danh mục tổ chức dùng thật (`bootstrap_organization_catalog`), không tạo user/dữ liệu giả; `seed_ai_knowledge` dùng `get_or_create` nạp FAQ mặc định & prompt profile (chưa gọi `assert_non_production_seed_allowed` — ghi nhận để rà soát nếu cần).

---

## 5. Kết quả Baseline Trước khi Chỉnh sửa Mã nguồn

| Hạng mục kiểm tra | Lệnh thực thi | Kết quả thực tế |
|---|---|---|
| Biên dịch Python | `.\venv\Scripts\python.exe -m compileall -q .` | Exit `0` |
| Django system check | `.\venv\Scripts\python.exe manage.py check --settings=config.settings_test` | `0 issues (0 silenced)` |
| Kiểm tra migration đồng bộ | `.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings_test` | `No changes detected` |
| Mô phỏng prod deploy check | `.\venv\Scripts\python.exe manage.py check --deploy --settings=config.settings` *(env prod mô phỏng)* | `0 issues (0 silenced)` |
| Full test suite (SQLite) | `.\venv\Scripts\python.exe -m coverage run --omit="*/migrations/*,*/test*.py" manage.py test --settings=config.settings_test` | **Ran 706 tests in 224.192s — OK (`skipped=3`)** |
| Coverage baseline | `.\venv\Scripts\python.exe -m coverage report --skip-covered --fail-under=78` | **79%** (`18,732` stmts, `3,883` miss, `96` file 100%) |
| Coverage `deployment/sqlite_to_mysql.py` | Báo cáo từ lượt chạy trên | **85%** (`442` stmts, `65` miss) |
| Coverage `deployment/mysql_backup.py` | Báo cáo từ lượt chạy trên | **78%** (`111` stmts, `24` miss) |
| Deployment backup/scheduler tests | `.\venv\Scripts\python.exe -m unittest deployment/test_backup_restore.py deployment/test_scheduler.py -v` | **Ran 17 tests in 0.266s — OK (`skipped=1` symlink Windows)** |
| Migration tests trên MySQL 8.4 (`test_kmg_ci`) | `manage.py test core.test_importers_and_migration --settings=config.settings_test --keepdb -v 2` *(env `KMG_TEST_DB_ENGINE=mysql`)* | **Ran 10 tests in 1.709s — OK (`skipped=0`)** |

---

## 6. Kết luận Giai đoạn 0

- Môi trường kiểm thử cách ly hợp lệ đã được xác nhận cho cả **SQLite tạm** và **MySQL 8.4.13 thật (`test_kmg_ci`)**.
- Phát hiện sơ bộ cho Giai đoạn 1: `db.sqlite3` cục bộ có `111` bảng (gồm `django_migrations`, `sqlite_sequence` và thiếu 2 bảng `aiassist_musiclearningprofile`, `aiassist_musicpracticelog` so với migration mới nhất), trong khi Django `apps.get_models(include_auto_created=True)` có **111** model (`101` explicit + `10` auto-created M2M), tương ứng **113** bảng vật lý trên SQLite mới migrate và **112** bảng vật lý trên MySQL mới migrate.
- **Trạng thái cổng `SQL-G0`:** `VERIFIED` (commit `0b5f68a5afe025c83b854ff98ea519fb5f8c9af2`).
