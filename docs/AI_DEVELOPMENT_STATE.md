# AI Development State — Clubevent & KMG AI

Tài liệu trạng thái dùng chung cho **Antigravity** và **ChatGPT / OpenAI Codex CLI**. Các Agent phải đọc file này cùng `AGENTS.md` trước khi làm việc và cập nhật khi bàn giao.

---

## 1. Trạng thái hệ thống hiện tại
- **Cập nhật lần cuối:** 2026-11-29 (Antigravity — hoàn tất **KMG SQL ONLY — `SQL-TASK-01` + bản vá toàn vẹn cuối `SQL-ERR-01..03`, hàng rào DB đích & xác minh hậu rollback sâu** trên nhánh `feature/mysql-production-readiness`, nền `3b4d53b` / CI xanh `46281605221`; xem [18_SQL_INTEGRITY_REPORT.md](file:///D:/clubevent/clubevent/docs/audit/18_SQL_INTEGRITY_REPORT.md))
- **Thư mục gốc dự án:** `D:\clubevent\clubevent`
- **Nhánh Git hiện hành:** `feature/mysql-production-readiness` (nền `3b4d53b5745f04e0a138a3513addc346ac198ad2`).
- **Phần cứng dev:** Intel Core i5-12500H (12 nhân / 16 luồng), RAM 16 GB DDR4-3200 (`16,869,548,032` bytes), NVIDIA GeForce RTX 3050 Laptop GPU (**4 GB VRAM**, `4,293,918,720` bytes) + Intel Iris Xe Graphics.
- **Môi trường kiểm thử:** Python `3.14.7` (`.\venv\Scripts\python.exe`), Django `5.2.17`, SQLite `3.50.4` / `LocMemCache` và **MySQL `8.4.13`** cô lập tại `test_kmg_ci` (`InnoDB`, `utf8mb4_0900_ai_ci`, `PyMySQL 2.2.8`); chưa cài Docker Desktop, Redis Server, Playwright và Ollama tại máy dev Windows. Tuyệt đối cách ly khỏi DB `clubevent` và `db.sqlite3`.

### Kết quả kiểm chứng sau bản vá cuối (`SQL-TASK-01 — FINAL INTEGRITY PATCH`)
- `.\venv\Scripts\python.exe -m compileall -q .`: exit `0`.
- `.\venv\Scripts\python.exe manage.py check --settings=config.settings_test`: **0 issues (0 silenced)** (exit `0`).
- `.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings_test`: **No changes detected** (exit `0`).
- **SQLite (`config.settings_test`)**: `Ran 726 tests in 199.306s — OK (skipped=21)`; tổng coverage **78%** (`19,647` stmts, `4,331` miss, `96` file đạt 100%, `--fail-under=78` ĐẠT).
- **MySQL `8.4.13` cô lập (`test_kmg_ci`, tạo mới sạch không `--keepdb`)**: `Ran 726 tests in 270.854s — OK (skipped=3)`; tổng coverage **80%** (`19,672` stmts, `3,967` miss, `97` file đạt 100%, `--fail-under=78` ĐẠT); trong đó `deployment/sqlite_to_mysql.py` đạt **89%** (`1,357` stmts, `152` miss), `core/management/commands/migrate_sqlite_to_mysql.py` đạt **100%** (`25/25`), `deployment/mysql_backup.py` đạt **78%** (`111` stmts, `24` miss).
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

### Bàn giao Research Foundation v0.3

- Worktree feature/kmg-music-coach-research-lab từ 69155f96a1f99b17e3f328affb569598fe1e5a1b. Mã Foundation chờ duyệt ở working tree. Bản sửa Tài chính độc lập đã có ở 60e6cc21ca5638492f2822fc7e147fc282b4a281.
- AI Studio tích hợp Debugger, luồng dữ liệu riêng, duyệt nhãn, chia nhóm và ngày lưu, registry cùng CLI A/B/C. Một migration bổ sung metadata sở hữu vào Dataset. Giữ 16 bảng và seed 519.
- SQLite toàn hệ thống 778 ca, 21 skip. MySQL 8.4.13 nhóm SQL/bảo mật/KMG AI 362 ca, 1 skip. Chrome qua 4 tổ hợp kích thước và theme. A/B/C chạy qua fixture synthetic có checkpoint thật. [Báo cáo kiểm thử](music-coach-research/TEST_REPORT.md)
- Trên 20 ảnh hồi quy, A và C tiếp tục 0 khớp, 7 khác mẫu, 13 thiếu bằng chứng. Chất lượng độc lập chờ ground truth. [Tài liệu nghiên cứu](music-coach-research/README.md)

### Bàn giao Music Coach v0.3.1

- Đã đối chiếu 144/144 ảnh với COCO nguồn. Polygon dùng trong bước đề xuất. Mã người chơi, phiên thật và ghép tablature còn cần xác minh.
- Research Lab có luồng duyệt đề xuất độc lập, lịch sử nhãn, lọc ảnh và nhập manifest riêng. Test độc lập chờ ground truth.
- SQLite 785 ca với 21 skip và MySQL 8.4.13 785 ca với 3 skip. GitHub Actions của `69155f9` đạt 4/4 job. Thay đổi ở worktree nghiên cứu chờ duyệt commit. [Báo cáo và bàn giao](music-coach-research/V031_TEST_REPORT.md)

### Bàn giao Academic Research Demo v0.4

- Nhánh `feature/kmg-academic-research-demo` từ baseline `69155f9` và bản sao Foundation `e2ddad4`. Worktree nghiên cứu gốc giữ nguyên.
- Demo dùng CV Debugger trên ba ảnh QA có ghi nguồn, prototype WAV với FFT/YIN trong trình duyệt và dashboard tiếng Việt. Launcher dùng DB SQLite tạm trên loopback.
- SQLite 787 ca với 21 skip, 61 ca tập trung, 6 ca Node và 4 cấu hình Chrome đạt. Kết quả guitar audio thật và CV độc lập còn chờ dữ liệu. [Hướng dẫn](music-coach-demo/DEMO_GUIDE.md) · [Kiểm thử](music-coach-demo/TEST_REPORT.md)
- Bàn giao GitHub gồm mã và tài liệu đã rà. Ba ảnh có ghi nguồn, hai WAV tổng hợp và manifest mẫu được chuẩn bị trong thư mục cục bộ bỏ qua bởi Git. [Bộ mẫu](music-coach-demo/SAMPLE_DATA.md)

### Bàn giao Synthetic Evaluation v0.4.1

- Worktree `D:\clubevent\kmg-synthetic-dataset-evaluation`, nhánh `feature/kmg-synthetic-dataset-evaluation` từ Academic Demo `0ec9eb1`.
- CLI kiểm 196 media, 288 lượt geometry và 100 WAV. 92 WAV có tiêu chí đạt, 8 WAV đa âm dùng để thăm dò. Dashboard đọc báo cáo cục bộ qua quyền Research Studio.
- SQLite và MySQL cách ly đều xác minh 16 bảng, 519 dòng seed, lượt hai tạo 0 và rollback metadata synthetic. Full suite 795 ca mỗi backend, SQLite skip 21 và MySQL skip 4.
- Hồi quy 20 ảnh thật giữ kết quả baseline. Benchmark trên guitar thật chờ ground truth độc lập. [Hướng dẫn](music-coach-synthetic/DEMO_GUIDE.md) · [Kiểm thử và lệnh push đề xuất](music-coach-synthetic/TEST_REPORT.md)

### Bàn giao KMG UI Simplification

- Worktree `D:\clubevent\kmg-ui-simplification`, nhánh `feature/kmg-ui-simplification` từ baseline `98bc2f0`. Preview dùng SQLite fixture cách ly trên cổng 8775.
- Shell có tối đa năm mục chính, lối tắt Trang chủ theo ngữ cảnh và một dãy điều hướng công cụ nghiên cứu. Mẫu thực nghiệm, endpoint và cổng bảo mật dùng lại từ baseline.
- Full SQLite 795 ca với 21 skip. MySQL QA 69 ca với 1 skip. Playwright audit 312 lượt và ma trận bổ sung 264 lượt đều có 0 lỗi giao diện nghiêm trọng, 0 tràn ngang. Cặp ảnh trước/sau đóng gói cục bộ.
- Bàn giao trên nhánh riêng, chờ phê duyệt push. [Báo cáo kiểm thử](ui-ux-redesign/REGRESSION_REPORT.md) · [Ảnh trước/sau](ui-ux-redesign/BEFORE_AFTER.md)

### Bàn giao KMG Experience 2.0

- Ngày 09/12/2026. Worktree `D:/clubevent/kmg-experience-2.0`, nhánh `feature/kmg-experience-2.0`, nền `092898f`. Đã giải phóng khóa.
- Rail, offcanvas, truy cập AI Studio/Research theo PermissionEngine, giảm chuyển động, Web Audio và xác nhận thật ở AI/Vé/Kanban/QR. Audit MySQL chỉ đọc và không có migration mới.
- Toàn bộ Django 798 ca trên mỗi backend cách ly, SQLite 21 skip, MySQL 4 skip. Hồi quy sau review 68 ca trên mỗi backend, Playwright 440 lượt và ma trận bổ sung 836 lượt. AI offline và DSP WAV đạt.
- Bản bàn giao `1e5e4f2` đã lên GitHub theo yêu cầu chủ dự án. Chưa có xác nhận Redis, Firefox/WebKit, thiết bị thật hay Core Web Vitals ngoài thực địa. [Báo cáo bàn giao](ui-ux-refresh/FINAL_ACCEPTANCE_REPORT.md)


### Bàn giao KMG-UX-FIX-02

- Ngày 09/12/2026. Worktree `D:/clubevent/kmg-global-layout`, nhánh `feature/kmg-global-layout`, nền `1e5e4f2`. Đã giải phóng khóa.
- Audit trực tiếp 8775. Bản kiểm tra ứng viên trên 8805 dùng fixture riêng. Ma trận Chrome 540 lượt mỗi pha Before/After, 450 test Django liên quan và 8 lượt chạy lại tập trung đạt. Quyền, feature flags và schema giữ nguyên.
- Bản sửa `264f2da` đã lên GitHub trên nhánh `feature/kmg-global-layout` theo yêu cầu chủ dự án. [Số đo và ảnh đối chiếu](layout-fix/REPORT.md)


### Bàn giao KMG Experience 3.0

- Ngày 09/12/2026. Worktree `D:/clubevent/kmg-experience-3.0`, nhánh `feature/kmg-experience-3.0`, nền `8bea3ab`. Đã giải phóng khóa.
- Bảy bố cục theo nhóm trang, rail thu gọn, bảng tin có vùng đọc riêng. Hệ thống tương tác tập trung và 14 mẫu âm Web Audio nguyên bản. Giữ nguyên API, flags và quyền nghiệp vụ.
- Chromium có 660 lượt mỗi pha Before/After, audit chuẩn thêm 440 lượt. Django 799 test với 21 skip, 95 test tập trung đạt, bộ đánh giá AI đạt. Bản preview SQLite riêng trên cổng 8817.
- Bản bàn giao `02ee668` đã lên GitHub theo yêu cầu chủ dự án. [Báo cáo và ảnh](experience-3/REPORT.md) · [Đối chiếu chức năng](experience-3/FEATURE_PARITY_MATRIX.md)

### Bàn giao AI-TASK-11 ngày 2026-12-15

- Nhánh feature/ai-task-11-knowledge-activation-evaluation từ 69155f9. Báo cáo ở [AI-TASK-11](ai/AI_TASK_11/12_FINAL_ACCEPTANCE_REPORT.md).
- Website MySQL local vẫn 55 tri thức, 9 approved/active và 46 pending. Đã kiểm restore 112 bảng. V2 đủ 46 mục và 411 input. Diễn tập bật 31 mục trên MySQL tổng hợp, lần hai ghi 0, rollback sạch.
- Baseline, sau bật thử và sau sửa mỗi lượt 411/411, offline mock. Sau sửa xác nhận 11 PASS, 46 PARTIAL, 228 FAIL, 126 NEEDS_REVIEW, 0 exception. Test SQLite 770 ca với 21 skip, MySQL chọn lọc 212 ca với 1 skip, bổ sung 9/9. Chờ duyệt live và đánh giá phần còn lại.

### Tích hợp AI-TASK-11 vào KMG Experience 3.0 ngày 2026-12-15

- Tích hợp bản AI-TASK-11 công bố ở 20e2340 vào feature/kmg-experience-3.0 trên nền 4bdd04c. Giữ nội dung báo cáo lịch sử theo snapshot gốc.
- Bản local tích hợp chạy tại http://127.0.0.1:8820 trên MySQL clubevent. Health, Trang chủ, Trợ lý, Cổng công khai, Sự kiện và CSS Experience 3.0 trả HTTP 200. Workspace và AI Studio yêu cầu đăng nhập.
- Trên môi trường test cách ly, Django check và kiểm tra migration đều đạt. AI evaluator gốc đạt và Dataset V2 chạy đủ 411 câu không có exception. Chrome headless kiểm Chat/Studio; JSON, SSE, quyền Studio và Music Coach qua smoke với fixture.
- Website giữ 55 tri thức, 9 approved/active và 46 pending. Không cần migration cho luồng hiện có; Music Coach và Research giữ cấu hình local tắt.
- Full SQLite: 807 ca, 786 đạt, 21 skip, 0 lỗi.
