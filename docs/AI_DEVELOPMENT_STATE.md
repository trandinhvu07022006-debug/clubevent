# AI Development State — Clubevent & KMG AI

Tài liệu trạng thái dùng chung cho **Antigravity** và **ChatGPT / OpenAI Codex CLI**. Các Agent phải đọc file này cùng `AGENTS.md` trước khi làm việc và cập nhật khi bàn giao.

---

## 1. Trạng thái hệ thống hiện tại
- **Cập nhật lần cuối:** 2026-11-29 (Antigravity — hoàn tất phần triển khai kỹ thuật **KMG SQL ONLY — `SQL-TASK-01` (`SQL-G0`..`SQL-G7` VERIFIED)** trên nhánh `feature/mysql-production-readiness` tại working tree trên nền `0b5f68a`; chờ kiểm duyệt độc lập của ChatGPT & quyết định nghiệm thu của Chủ dự án cho cổng `SQL-G8`; xem [18_SQL_INTEGRITY_REPORT.md](file:///D:/clubevent/clubevent/docs/audit/18_SQL_INTEGRITY_REPORT.md))
- **Thư mục gốc dự án:** `D:\clubevent\clubevent`
- **Nhánh Git hiện hành:** `feature/mysql-production-readiness` (nền `0b5f68a5afe025c83b854ff98ea519fb5f8c9af2`).
- **Phần cứng dev:** Intel Core i5-12500H (12 nhân / 16 luồng), RAM 16 GB DDR4-3200 (`16,869,548,032` bytes), NVIDIA GeForce RTX 3050 Laptop GPU (**4 GB VRAM**, `4,293,918,720` bytes) + Intel Iris Xe Graphics.
- **Môi trường kiểm thử:** Python `3.14.7` (`.\venv\Scripts\python.exe`), Django `5.2.17`, SQLite `3.50.4` / `LocMemCache` và **MySQL `8.4.13`** cô lập tại `test_kmg_ci` (`InnoDB`, `utf8mb4_0900_ai_ci`, `PyMySQL 2.2.8`); chưa cài Docker Desktop, Redis Server, Playwright và Ollama tại máy dev Windows. Tuyệt đối cách ly khỏi DB `clubevent` và `db.sqlite3`.

### Kết quả kiểm chứng sau lượt chỉnh sửa mã nguồn cuối cùng (`SQL-TASK-01`)
- `.\venv\Scripts\python.exe -m compileall -q .`: exit `0`.
- `.\venv\Scripts\python.exe manage.py check --settings=config.settings_test`: **0 issues (0 silenced)** (exit `0`).
- `.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings_test`: **No changes detected** (exit `0`).
- `.\venv\Scripts\python.exe manage.py check --deploy --settings=config.settings` *(mô phỏng `DEBUG=False`, `KMG_ENV=prod`, `DB_ENGINE=mysql`, `USE_HTTPS=True`, `ALLOW_DEMO_SEED=False`, biến môi trường tạm)*: **0 issues (0 silenced)** (exit `0`).
- **SQLite (`config.settings_test`)**: `Ran 721 tests in 184.671s — OK (skipped=17)`; tổng coverage **78%** (`19,421` stmts, `4,243` miss, `96` file đạt 100%, `--fail-under=78` ĐẠT).
- **MySQL `8.4.13` cô lập (`test_kmg_ci`, tạo mới sạch không `--keepdb`)**: `Ran 721 tests in 276.270s — OK (skipped=3)`; tổng coverage **80%** (`19,446` stmts, `3,930` miss, `97` file đạt 100%, `--fail-under=78` ĐẠT); trong đó `deployment/sqlite_to_mysql.py` đạt **90%** (`1,131` stmts, `115` miss), `core/management/commands/migrate_sqlite_to_mysql.py` đạt **100%** (`25/25`), `deployment/mysql_backup.py` đạt **78%** (`111` stmts, `24` miss).
- **Nhóm migration SQL chuyên biệt trên MySQL `8.4.13`** (`core.test_mysql_migration_matrix`, `core.test_importers_and_migration`, `core.test_phase7_mysql_readiness` với `--keepdb`): `Ran 34 tests in 22.962s — OK (skipped=1)` *(gồm ma trận `SQL-T01`..`SQL-T25`, rollback thật sau `INSERT`, natural-key mapping, collation `đ`/`d`, đối soát SHA-256)*.
- `.\venv\Scripts\python.exe manage.py evaluate_ai --with-migrate --settings=config.settings_test`: **EVAL ĐẠT** (`dev` **38/38**, `holdout` **22/22**, `blind` **50/50**, RAG `dev` **13/13**, `holdout` **8/8**, Che PII **6/6**, Fallback đạt, Bảo mật & Music/Companion **7/7**, p50=`0.10ms`, p95=`0.18ms`).
- `.\venv\Scripts\python.exe -m unittest deployment/test_backup_restore.py deployment/test_scheduler.py -v`: **Ran 17 tests in 0.213s — OK (`skipped=1` symlink Windows)**.
- **Codex CLI:** Bỏ qua theo chỉ đạo trực tiếp của người dùng (`"bỏ qua codex và bạn hoàn thiện nốt công việc còn lại đi"`).

---

## 2. Các thay đổi chính trên nhánh `feature/mysql-production-readiness`

1. **Sprint A & B — An toàn chuyển đổi MySQL & Backup/Restore (`33f0082`):**
   - `deployment/sqlite_to_mysql.py`, `deployment/mysql_backup.py`, `core/test_importers_and_migration.py`.
2. **Sprint C — KMG AI & Quyền nghiệp vụ (`67cf549`):**
   - `aiassist/business_queries.py`, `aiassist/views.py`, `aiassist/test_business_queries.py`, `aiassist/test_ai_consolidation.py`.
3. **Sprint E — Frontend Refinement & KMG Soft Icons (`fa91ea0`, đợt vá CI & Dark-mode sau `afe00d6`):**
   - `templates/**`, `static/css/tokens.css`, `pages/tests.py`, `pages/test_sprint_e_ui.py`, `finance/test_phase5_finance.py`.
4. **Kiến trúc sản phẩm, Hiệu năng truy vấn & Diễn tập hợp nhất nghiệp vụ (`afe00d6`, đợt hoàn thiện Roadmap 5.0):**
   - `organization/permissions.py` (`_preloaded` trong `summarize_actor_context()`), `organization/views.py` (tối ưu N+1 `workspace_home`), `organization/business_consolidation.py`, `core/management/commands/audit_unified_business.py`, `core/test_unified_business_rehearsal.py`, `core/test_uat_e2e.py` (query budget `dashboard <= 30`, `workspace_home <= 45`).
   - Báo cáo kiến trúc & kiểm toán: `docs/PRODUCT_ARCHITECTURE.md`, `docs/UNIFIED_BUSINESS_SYSTEM_PLAN.md`, `docs/audit/14_KMG_PRODUCT_REFINEMENT_REPORT.md`, `docs/audit/15_INDEPENDENT_REAUDIT_REMEDIATION.md`, `docs/audit/16_MASTER_ROADMAP_CONSOLIDATION_HANDOFF.md`.

---

## 3. Blocker môi trường & Việc chờ xác nhận

- **GitHub Actions CI (`46246333949` tại `01b97c5`):** Đạt **4/4 job xanh**: `test-sqlite`, `test-mysql-redis` (706 tests OK, 17 deploy tests OK, coverage 79%, `EVAL ĐẠT`), `docker-build-check` (kèm diễn tập `BK-04` backup/restore MySQL 8.4 + `media` + `private_vault` + giải mã chat AES-256-GCM + chặn sai khóa `BK-01`), và `playwright-ui-audit` (**280/280** kiểm tra 7 vai trò × Sáng/Tối × `320–1920px`, 0 overflow >2px, 0 zero-box SVG, 0 JS/asset error, `fcp_median=184.0ms`, `load_median=155.6ms`, `load_max=549.9ms`, artifact `15304795120`).
- **KMG Soft Icons 1.0 (`D-02` đã duyệt 2026-11-29):** Mở rộng `core/icons.py` lên 47 SVG chuẩn (`static/icons/kmg/`), đồng bộ 401 biểu tượng trên 71 template + global shell (`base.html`, `public_nav.html`, `floating_chat.html`, `empty_state.html`).
- **Ollama Local LLM benchmark:** Phần cứng `RTX 3050 (4 GB VRAM)` sẵn sàng cho mô hình `Q4_K_M` 1.5B–3B, nhưng chưa cài Ollama tại máy dev nên benchmark thực tế giữ trạng thái `BLOCKED`.
- **UAT 7 vai trò bởi người dùng thật (`UAT-05`):** Giữ trạng thái `AWAITING_HUMAN_APPROVAL` để đại diện vai trò CLB nghiệm thu trên staging trước khi phát hành.

---

## 4. Trạng thái môi trường phối hợp Antigravity ↔ Codex & Khóa File

| File / Thư mục | Chủ sở hữu | Nhánh | Mục đích | Thời điểm khóa |
|---|---|---|---|---|
| *(Không có file bị khóa)* | — | `feature/mysql-production-readiness` | Đã hoàn thành triển khai kỹ thuật `SQL-TASK-01` (`SQL-G0`..`SQL-G7` VERIFIED) và giải phóng khóa | Đã giải phóng 2026-11-29 |

- **Hàng đợi bàn giao còn lại (Chủ dự án / BCN / Môi trường ngoài):**
  - `[SQL-TASK-01 / SQL-G8]` **CHỜ NGHIỆM THU (`AWAITING_APPROVAL`):** ChatGPT kiểm duyệt độc lập & Chủ dự án nghiệm thu kết quả kiểm toán SQL + công cụ `deployment/sqlite_to_mysql.py` theo [18_SQL_INTEGRITY_REPORT.md](file:///D:/clubevent/clubevent/docs/audit/18_SQL_INTEGRITY_REPORT.md) và bộ tài liệu [docs/database/](file:///D:/clubevent/clubevent/docs/database/DATABASE_INVENTORY.md).
  - `[D-01]` **ĐÃ DUYỆT (2026-11-28):** Chốt `organization.Department`, `operations.ClubTask`, `organization.MembershipApplication` là nguồn dữ liệu chính thức (`docs/UNIFIED_BUSINESS_SYSTEM_PLAN.md`), giữ nguyên bảng & route cũ.
  - `[D-03]` **ĐÃ DUYỆT (2026-11-28):** Bổ sung job `playwright-ui-audit` vào `.github/workflows/ci.yml` + `deployment/playwright_ui_audit.py` để kiểm thử & chụp screenshot Light/Dark (`320–1920px`) trên staging cô lập trong CI.
  - `[D-02]` **ĐÃ DUYỆT (2026-11-29):** Triển khai đồng bộ 47 KMG Soft Icons 1.0 sang global shell & toàn bộ 71 template (`UI-01`, `UI-04`).
  - `[D-04 / REL-02]` **ĐÃ CHỐT SLA (2026-11-29):** Chủ dự án chốt `RPO <= 24h`, `RTO <= 2h` vào `docs/deployment/DEPLOYMENT_AND_BACKUP.md` *(vẫn yêu cầu diễn tập 1 lượt trên hạ tầng pilot thật trước `REL-04`)*.
  - `[BUS-05]` **ĐÃ RÀ SOÁT (2026-11-29):** Chủ dự án xác nhận đạt ma trận Vai trò → Nhu cầu → Chức năng trong `docs/PRODUCT_ARCHITECTURE.md`.
  - `[AI-10]` BCN & Ban Chuyên môn tự rà soát và duyệt **46 mục tri thức pending** trong `/troly/huan-luyen/` theo `docs/audit/17_AI_46_KNOWLEDGE_REVIEW_QUEUE.md` (giữ `PENDING` theo lựa chọn ngày 2026-11-29).
  - `[UAT-05]` Chủ dự án và đại diện vai trò CLB nghiệm thu người dùng thật trên staging.
  - `[REL-03 / REL-04]` Đã chuẩn bị PR từ `feature/mysql-production-readiness` vào `main` (`REL-03`); giữ nguyên chưa merge cho tới khi hoàn tất `UAT-05`, `AI-10` và ký Go/No-Go (`REL-04`).

---

## 5. Hướng dẫn Rollback & Khắc phục RC1
- Chi tiết khắc phục `AUD-001`–`AUD-014`: xem `docs/audit/08_INDEPENDENT_REVIEW_REMEDIATION.md` và `docs/audit/09_RELEASE_CANDIDATE_READINESS.md`.
- Nhánh `main` không bị thay đổi (`315535c`).
- Trên nhánh `feature/kmg-system-stabilization` có thêm migration `aiassist/migrations/0006_clubknowledge_visibility.py` và `aiassist/migrations/0007_rc1_security_hardening.py` (sau `0005`). Nếu DB đã chạy `migrate` trên nhánh mới và cần quay về `main`, chạy `python manage.py migrate aiassist 0004` trước khi `git checkout main`.
