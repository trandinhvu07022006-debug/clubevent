# AI Development State — Clubevent & KMG AI

Tài liệu trạng thái dùng chung cho **Codex**, **ChatGPT** và **Chủ dự án**. Các Agent phải đọc file này cùng `AGENTS.md` trước khi làm việc và cập nhật khi bàn giao.

---

## 1. Trạng thái hệ thống hiện tại

- **Cập nhật lần cuối** 2026-12-02. TASK 01, 02, 04 và 05 đã đóng. TASK 03 ở `AWAITING_DATA`.
- **Feature Freeze & System Consolidation** đã được Chủ dự án nghiệm thu tại `aa210d3426d94306d8f09597b1048c699aa05650`. `docs/kmg-feature-freeze` là nhánh hồ sơ tổng hợp hiện tại, gồm 14 tài liệu và 245 mục định tuyến. [Commit nghiệm thu](https://github.com/trandinhvu07022006-debug/clubevent/commit/aa210d3426d94306d8f09597b1048c699aa05650) · [Chỉ mục hồ sơ](final_report/SYSTEM_OVERVIEW.md).
- **SQL-TASK-06 đã nghiệm thu kỹ thuật** tại RC `7922824b545db1c17cf6fc442acc29bd36fb299b` trên `feature/sql-task-06-final-integration`. [Kết quả kiểm thử](final_report/TEST_AND_EVALUATION.md) · [CI RC 46821618964](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964).
- **Phạm vi chức năng đã đóng băng.** Giữ kiến trúc, schema và giao diện hiện có. Các đề xuất sửa lỗi, giảm dư thừa hoặc tăng nhất quán có bằng chứng cần quyết định riêng trước khi sửa mã.
- **Production NO-GO.** Phạm vi phát hành `REL-04` còn chờ quyết định của Chủ dự án và bằng chứng pilot. [Checklist phát hành](release/PRODUCTION_GO_NO_GO_CHECKLIST.md).
- GitHub Actions TASK 02 đạt **4/4 job** tại `67e052a`. SQLite 757 test (29 skip), MySQL 8.4 + Redis 757 test (1 skip). Coverage toàn hệ thống 80%, migration 90,72% (1.271/1.401 dòng), importer 91,57% (554/605 dòng). [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)
- **Baseline TASK 01:** `6149c2a`, 735 test, coverage toàn hệ thống 80% và migration 90,72% (1.271/1.401 dòng). [CI 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111)
- **Môi trường kiểm thử:** `config.settings_test`, SQLite tạm và MySQL 8.4.13 cách ly với dữ liệu tổng hợp.
- **Thư mục gốc dự án:** `D:\clubevent\clubevent`.
- **Phần cứng dev:** Intel Core i5-12500H (12 nhân / 16 luồng), RAM 16 GB DDR4-3200, NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM) và Intel Iris Xe Graphics.

---

- **Khôi phục KMG AI ngày 2026-12-03.** MySQL local có 55 mục tri thức (46 chờ duyệt), 8 Prompt và 10 log trên đích (6 hiển thị theo quyền Studio). Đã kiểm tra bản sao lưu, MySQL staging và AI Studio. Hồ sơ học nhạc cá nhân chưa có nguồn xác thực để phục hồi. [Báo cáo đối soát](AI_MYSQL_DATA_RECOVERY_REPORT.md).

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

### SQL-TASK-01 — Đã nghiệm thu và đóng ngày 2026-11-30

- Ngày 2026-11-30, ChatGPT nghiệm thu kỹ thuật commit `6149c2a`. Chủ dự án phê duyệt đóng `SQL-TASK-01` và `SQL-G8` trong phạm vi kiểm thử cách ly. [Commit nghiệm thu](https://github.com/trandinhvu07022006-debug/clubevent/commit/6149c2a351dab141865896f0d3418402435fc82b).
- Sáu test bổ sung bao phủ lỗi `SELECT DATABASE()`, FK không đọc được trước ghi và sau rollback, cùng các nhánh lỗi nguồn và điều kiện đích. Nhóm 48 test liên quan đạt trên cả hai hệ quản trị, SQLite 26 skip và MySQL 1 skip.
- Phạm vi `SQL-TASK-01` được khóa tại commit đã nghiệm thu. Việc merge `main`, deploy production và chuyển đổi cơ sở dữ liệu vận hành cần phê duyệt riêng. Công việc SQL tiếp theo chờ chỉ thị `SQL-TASK-02` từ ChatGPT.
- Bằng chứng và danh sách test ở [báo cáo SQL](audit/18_SQL_INTEGRITY_REPORT.md) và [ma trận SQL](database/SQL_TEST_MATRIX.md). Diễn tập pilot, `UAT-05` và `REL-04` theo quy trình phát hành.

### SQL-TASK-02 — Operational Data Readiness đã đóng

- Nhánh riêng `feature/sql-task-02-data-readiness` từ mốc `6149c2a`, kế thừa hồ sơ đóng `6abb598`. Quyết định D-01 và mốc TASK 01 được bảo toàn.
- Kiểm kê 112 bảng, 23 nhóm nguồn và 10 mẫu tổng hợp CSV/XLSX. Nguồn nghiệp vụ thật ở `AWAITING_DATA`.
- Importer kiểm tra nguồn, lập kế hoạch chỉ đọc, ràng buộc phê duyệt với manifest và đối soát giao dịch. Diễn tập smoke, smoke lặp và medium trên MySQL tạm.
- Chủ dự án chấp thuận nghiệm thu kỹ thuật và đóng DATA-G6 ngày 2026-12-01 tại `67e052aaa69de53f6950eb6e95d2ada6e5bad1b0`. Full staging SKIP theo điều kiện hạ tầng. [Báo cáo TASK 02](audit/19_SQL_DATA_READINESS_REPORT.md) · [Đối soát](database/data_readiness/DATA_RECONCILIATION_REPORT.md) · [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)

### SQL-TASK-03 — Chuẩn bị dữ liệu thực tế

- Nhánh `feature/sql-task-03-real-data-preparation` kế thừa baseline `67e052a` qua commit đóng TASK 02 `2883836`. Giai đoạn chuẩn bị đã bàn giao, trạng thái `AWAITING_DATA`.
- Hoàn thiện 5 workbook trống, 5 workbook minh họa tổng hợp, hướng dẫn 45 cột, ma trận 23 nhóm nguồn, kênh lưu trữ và ma trận quyền theo mức nhạy cảm.
- Excel mở read-only 10/10 file. MySQL 8.4.13 cách ly đọc đủ 10 file. Mẫu trống cho 0 dòng. Mẫu minh họa ghi và đối soát 5 dòng, lần hai bỏ qua 5. Django check đạt và migration drift bằng 0. Lượt kiểm tra trước bàn giao lặp lại kết quả trên MySQL cách ly mới. [Bộ hồ sơ TASK 03](database/real_data_preparation/README.md) · [Báo cáo tương thích](database/real_data_preparation/IMPORTER_COMPATIBILITY_REPORT.md)
- Chờ Chủ dự án xác nhận đầu mối, kênh bàn giao, quyền truy cập, thời hạn lưu và phạm vi sử dụng trước khi tiếp nhận dữ liệu thực tế.

### SQL-TASK-04 — MySQL Performance & Scalability

- Nhánh `feature/sql-task-04-mysql-performance` kế thừa baseline `7d06ff5`. ChatGPT chấp nhận Inbox, concurrency, index audit và benchmark medium tại baseline bản vá `ed22e04`, CI 4/4 với 766 test Django. [CI 46693164994](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46693164994)
- PERF-ERR-01 ở commit mã `4507d436e646dc15e4d78af9a9fad4fd4e660cdb`. Quyền tài liệu nạp trong lượt đếm Workspace và dùng chung chính sách VIEW theo đối tượng. Hai cặp A/B CI trên MySQL + Redis ghi Workspace medium 555 → 86 truy vấn với cùng 30 ID. Fixture 5/45/150 tài liệu giữ 7 truy vấn trên cả SQLite và MySQL.
- Mốc vá `af48c49` đạt CI 4/4 với 768 test Django mỗi backend. SQLite skip 36 và MySQL skip 1. Coverage tổng 81%, migration 90,72%, importer 91,57%. Budget UAT 30/45/4 đạt. [CI 46704332588](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46704332588) · [Báo cáo TASK 04](audit/20_SQL_PERFORMANCE_REPORT.md)
- Chủ dự án phê duyệt đóng TASK 04 và PERF-G7 tại `6d7e679d36d061e1b352e3de1cbbf5f8f36407a6`. CI đạt 4/4, 768 test Django, coverage tổng 81%, migration 90,72% và importer 91,57%. Giới hạn còn ghi nhận là full/200 Windows và benchmark staging qua reverse proxy. [CI 46708997288](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46708997288)

- **KMG Soft Icons 1.0 (`D-02` đã duyệt 2026-11-29):** Mở rộng `core/icons.py` lên 47 SVG chuẩn (`static/icons/kmg/`), đồng bộ 401 biểu tượng trên 71 template + global shell (`base.html`, `public_nav.html`, `floating_chat.html`, `empty_state.html`).
- **Ollama Local LLM benchmark:** Phần cứng `RTX 3050 (4 GB VRAM)` sẵn sàng cho mô hình `Q4_K_M` 1.5B–3B, nhưng chưa cài Ollama tại máy dev nên benchmark thực tế giữ trạng thái `BLOCKED`.
- **UAT 7 vai trò bởi người dùng thật (`UAT-05`):** Giữ trạng thái `AWAITING_HUMAN_APPROVAL` để đại diện vai trò CLB nghiệm thu trên staging trước khi phát hành.

---

## 4. Phối hợp KMG và khóa tệp

| File / Thư mục | Chủ sở hữu | Nhánh | Mục đích | Thời điểm khóa |
|---|---|---|---|---|
| — | — | — | Đã giải phóng khóa sau kiểm thử và đối soát khôi phục KMG AI | 2026-12-03 |

- **Hàng đợi bàn giao còn lại (Chủ dự án / BCN / Môi trường ngoài):**
  - **FRZ-01–04 chờ quyết định xử lý.** Hồ sơ Feature Freeze đã nghiệm thu. Các phát hiện là đầu vào cho quyết định xử lý tiếp theo của Chủ dự án. [Phát hiện](final_report/SYSTEM_OVERVIEW.md).
  - **Nghiên cứu KMG AI** tiếp tục theo chiến lược đã duyệt tại `aa210d3`. Benchmark Local LLM, cài công cụ, tải mô hình, gửi dữ liệu Cloud, fine-tuning và kích hoạt tri thức cần phê duyệt tương ứng trước khi thực thi. [Chiến lược nghiên cứu AI](final_report/AI_RESEARCH_STRATEGY.md).
  - `SQL-TASK-05 / DR-G9` **CLOSED:** Chủ dự án phê duyệt phạm vi kiểm thử cách ly tại `a916b4b`, CI 4/4, 775 test mỗi backend. [CI 46815045662](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46815045662) · [Báo cáo TASK 05](audit/21_SQL_DISASTER_RECOVERY_REPORT.md)
  - `SQL-TASK-04 / PERF-G7` **CLOSED:** Chủ dự án chấp thuận nghiệm thu tại `6d7e679`.
  - `SQL-TASK-03` **AWAITING_DATA:** chờ Chủ dự án cung cấp dữ liệu và phê duyệt phạm vi sử dụng.
  - `SQL-TASK-02 / DATA-G6` **CLOSED** theo quyết định của Chủ dự án. Dữ liệu thật tiếp tục ở `AWAITING_DATA`.
  - `[D-01]` **ĐÃ DUYỆT (2026-11-28):** Chốt `organization.Department`, `operations.ClubTask`, `organization.MembershipApplication` là nguồn dữ liệu chính thức (`docs/UNIFIED_BUSINESS_SYSTEM_PLAN.md`), giữ nguyên bảng & route cũ.
  - `[D-03]` **ĐÃ DUYỆT (2026-11-28):** Bổ sung job `playwright-ui-audit` vào `.github/workflows/ci.yml` + `deployment/playwright_ui_audit.py` để kiểm thử & chụp screenshot Light/Dark (`320–1920px`) trên staging cô lập trong CI.
  - `[D-02]` **ĐÃ DUYỆT (2026-11-29):** Triển khai đồng bộ 47 KMG Soft Icons 1.0 sang global shell & toàn bộ 71 template (`UI-01`, `UI-04`).
  - `[D-04 / REL-02]` **ĐÃ CHỐT SLA (2026-11-29):** Chủ dự án chốt `RPO <= 24h`, `RTO <= 2h` vào `docs/deployment/DEPLOYMENT_AND_BACKUP.md` *(vẫn yêu cầu diễn tập 1 lượt trên hạ tầng pilot thật trước `REL-04`)*.
  - `[BUS-05]` **ĐÃ RÀ SOÁT (2026-11-29):** Chủ dự án xác nhận đạt ma trận Vai trò → Nhu cầu → Chức năng trong `docs/PRODUCT_ARCHITECTURE.md`.
  - `[AI-10]` BCN & Ban Chuyên môn tự rà soát và duyệt **46 mục tri thức pending** trong `/troly/huan-luyen/` theo `docs/audit/17_AI_46_KNOWLEDGE_REVIEW_QUEUE.md` (giữ `PENDING` theo lựa chọn ngày 2026-11-29).
  - `[UAT-05]` Chủ dự án và đại diện vai trò CLB nghiệm thu người dùng thật trên staging.
  - `REL-04` **NO-GO.** Chờ `UAT-05`, `AI-10`, phạm vi dữ liệu TASK 03, diễn tập pilot với kho backup ngoài host và quyết định phát hành của Chủ dự án. [Go/No-Go](release/PRODUCTION_GO_NO_GO_CHECKLIST.md).

---

## 5. Hướng dẫn Rollback & Khắc phục RC1
- Chi tiết khắc phục `AUD-001`–`AUD-014`: xem `docs/audit/08_INDEPENDENT_REVIEW_REMEDIATION.md` và `docs/audit/09_RELEASE_CANDIDATE_READINESS.md`.
- Nhánh `main` không bị thay đổi (`315535c`).
- Trên nhánh `feature/kmg-system-stabilization` có thêm migration `aiassist/migrations/0006_clubknowledge_visibility.py` và `aiassist/migrations/0007_rc1_security_hardening.py` (sau `0005`). Nếu DB đã chạy `migrate` trên nhánh mới và cần quay về `main`, chạy `python manage.py migrate aiassist 0004` trước khi `git checkout main`.
