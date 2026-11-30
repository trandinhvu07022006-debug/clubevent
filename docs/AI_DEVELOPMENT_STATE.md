# AI Development State — Clubevent & KMG AI

Tài liệu trạng thái dùng chung cho **Codex**, **ChatGPT** và **Chủ dự án**. Các Agent phải đọc file này cùng `AGENTS.md` trước khi làm việc và cập nhật khi bàn giao.

---

## 1. Trạng thái hệ thống hiện tại

- **Cập nhật lần cuối:** 2026-11-30. `SQL-TASK-01 — FINAL ACCEPTANCE` đã đạt CI và bàn giao `SQL-G8`.
- **Nhánh SQL hiện tại:** `feature/codex-sql-final-safety-gate`. [CI của nhánh](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fcodex-sql-final-safety-gate).
- GitHub Actions đạt **4/4 job** tại commit `8d16038`. SQLite chạy 735 test (27 skip). MySQL 8.4.13 + Redis chạy 735 test (1 skip), coverage toàn hệ thống **80%** và coverage `deployment/sqlite_to_mysql.py` **90,72%** (1401 dòng, 130 chưa được test). Docker và Playwright đều đạt. [CI 46361557592](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46361557592)
- Commit test `78676cf` đạt 735 test cục bộ trên SQLite (28 skip, coverage tổng 78%) và MySQL 8.4.13 (3 skip, coverage tổng 80%). Coverage `deployment/sqlite_to_mysql.py` đạt **90,72%** (1.271/1.401 dòng, 130 chưa được test).
- **Môi trường kiểm thử:** `config.settings_test`, SQLite tạm và MySQL 8.4.13 cách ly với dữ liệu tổng hợp.
- **Thư mục gốc dự án:** `D:\clubevent\clubevent`.
- **Phần cứng dev:** Intel Core i5-12500H (12 nhân / 16 luồng), RAM 16 GB DDR4-3200, NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM) và Intel Iris Xe Graphics.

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

### SQL-TASK-01 — FINAL ACCEPTANCE ngày 2026-11-30

- ChatGPT đã kiểm duyệt và Chủ dự án đã chấp nhận các bản sửa tại `3208527`. Bộ test FINAL ACCEPTANCE đã đạt CI và bàn giao Chủ dự án nghiệm thu `SQL-G8`.
- Sáu test bổ sung bao phủ lỗi `SELECT DATABASE()`, FK không đọc được trước ghi và sau rollback, cùng các nhánh lỗi nguồn và điều kiện đích. Nhóm 48 test liên quan đạt trên cả hai hệ quản trị, SQLite 26 skip và MySQL 1 skip.
- Bằng chứng và danh sách test ở [báo cáo SQL](audit/18_SQL_INTEGRITY_REPORT.md) và [ma trận SQL](database/SQL_TEST_MATRIX.md). Diễn tập pilot, `UAT-05` và `REL-04` theo quy trình phát hành.

- **KMG Soft Icons 1.0 (`D-02` đã duyệt 2026-11-29):** Mở rộng `core/icons.py` lên 47 SVG chuẩn (`static/icons/kmg/`), đồng bộ 401 biểu tượng trên 71 template + global shell (`base.html`, `public_nav.html`, `floating_chat.html`, `empty_state.html`).
- **Ollama Local LLM benchmark:** Phần cứng `RTX 3050 (4 GB VRAM)` sẵn sàng cho mô hình `Q4_K_M` 1.5B–3B, nhưng chưa cài Ollama tại máy dev nên benchmark thực tế giữ trạng thái `BLOCKED`.
- **UAT 7 vai trò bởi người dùng thật (`UAT-05`):** Giữ trạng thái `AWAITING_HUMAN_APPROVAL` để đại diện vai trò CLB nghiệm thu trên staging trước khi phát hành.

---

## 4. Phối hợp KMG và khóa tệp

| File / Thư mục | Chủ sở hữu | Nhánh | Mục đích | Thời điểm khóa |
|---|---|---|---|---|
| *(Không có file bị khóa)* | — | `feature/codex-sql-final-safety-gate` | FINAL ACCEPTANCE đã bàn giao SQL-G8 | Đã giải phóng 2026-11-30 |

- **Hàng đợi bàn giao còn lại (Chủ dự án / BCN / Môi trường ngoài):**
  - `SQL-TASK-01 / SQL-G8` **CHỜ NGHIỆM THU (`AWAITING_FINAL_ACCEPTANCE`):** ChatGPT đã kiểm duyệt `3208527`. CI xác minh bộ test bổ sung và coverage mô-đun 90,72%. Chờ Chủ dự án nghiệm thu. [CI 46361557592](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46361557592)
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
