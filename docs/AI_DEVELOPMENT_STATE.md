# AI Development State — Clubevent & KMG AI

Tài liệu trạng thái dùng chung cho **Codex**, **ChatGPT** và **Chủ dự án**. Các Agent phải đọc file này cùng `AGENTS.md` trước khi làm việc và cập nhật khi bàn giao.

---

## 1. Trạng thái hệ thống hiện tại

- 2026-12-23, V7.3.1 trên fix/kmg-v7.3.1-stability. Nền 6824e2c, mã ứng dụng 2581457, bổ sung kiểm thử vé fd597cc. BLOCKED chờ xử lý CVE Pillow, chất lượng AI, migration trên clone và CI đúng SHA. Đã duyệt push nhánh riêng, chưa duyệt merge hay chuyển production. Xem [nghiệm thu](v731/13_FINAL_ACCEPTANCE.md). Xem [kiểm thử](v731/11_TEST_RESULTS.md), [dữ liệu](v731/01_MYSQL_INTEGRITY.md) và [runtime](v731/12_VERSION_AND_RUNTIME.md).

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
| — | Codex | fix/kmg-v7367 | Khóa mã nguồn đã giải phóng. Kiểm thử ngữ cảnh AI, DPAPI, QR và quyền đăng nhập. Xem biên bản V7367 cho trạng thái phát hành. | 2026-12-29 |
| — | Codex | fix/kmg-v7366 | Đã giải phóng khóa. Chrome 3 × 13/13 trên QA, 41/41 phòng thủ. Gmail và QR thật chưa xác minh. Đăng ký demo, OTP, định tuyến AI, cookie Worker và xử lý mất kết nối. QA cục bộ, chưa triển khai. | 2026-12-29 |
| — | Codex | demo/v7.3.5.1-presentation | Đã bàn giao bootstrap và sửa giao diện chỉ đọc | 2026-12-28 |
| — | Codex | demo/v7.3.5.1-presentation | V7.3.6 local, khóa đã giải phóng | 2026-12-28 |
| — | Codex | demo/v7.3.5.1-presentation | Bàn giao demo local, giải phóng khóa | 2026-12-28 |
| — | Codex | fix/kmg-v7.3.5-production-readiness | Đã bàn giao QA local và giải phóng khóa V7.3.5 | 2026-12-28 |
| — | — | — | Đã giải phóng khóa V7.3.4 sau kiểm thử và lập hồ sơ cục bộ | 2026-12-27 |
| — | Codex | fix/kmg-v7.3.3-final-production | Đã bàn giao V7.3.3 local và giải phóng khóa | 2026-12-24 |
| — | Codex | fix/kmg-v7.3.2-mysql-production-integration | Đã giải phóng khóa sau khi hoàn tất diễn tập | 2026-12-23 |
| — | codex | fix/kmg-v7.3.1-stability | Đã giải phóng khóa sau đối soát, kiểm thử và lập biên bản bàn giao. | 2026-12-23 |
| — | codex | feature/kmg-v73-cloudflare-deployment | Đã giải phóng khóa. Staging HTTPS qua 4G/5G, phục hồi GET và backup đã thử. CI 08849da đạt 3/4, production chờ Pillow. Xem docs/deployment/11_FINAL_ACCEPTANCE.md. | 2026-12-22 |
| — | — | — | Đã giải phóng khóa sau kiểm thử và đối soát khôi phục KMG AI | 2026-12-03 |

- **Hàng đợi bàn giao còn lại (Chủ dự án / BCN / Môi trường ngoài):**
  - [KMG UI Redesign] **CHỜ DUYỆT (2026-12-17):** Mốc `c0eb72b` trên `fix/kmg-security-hardening`. Đã cập nhật giao diện và âm thanh tương tác, giữ nguyên dữ liệu nghiệp vụ. MySQL/Redis cách ly: Django 298/298, AI evaluator đạt, 324 lượt Chromium mỗi pha trên 14 kích thước và hai theme. Preview http://127.0.0.1:8821/ đang chạy. Đã giải phóng khóa. [Báo cáo](ui-redesign/FINAL_REPORT.md) · [Kiểm thử](ui-redesign/TEST_RESULTS.md)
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

### Bàn giao KMG Security Hardening ngày 2026-12-17

- Nhánh `fix/kmg-security-hardening` tại worktree riêng. Baseline tích hợp `0aa1c7f` từ Experience 3.0/AI-TASK-11 `d49bf22` và SQL/AI recovery `cd06ad4`. Commit mã cuối `8b711f2`. Hai checkout người dùng đang chỉnh tiếp tục giữ các thay đổi chưa commit.
- Chuẩn hóa quyền API nội bộ và CSRF, từ chối khóa mẫu và host production không hợp lệ, giữ nguồn IP đã xác minh qua TLS terminator, đối soát đủ schema Music Coach trong khôi phục. Hồ sơ [bảo mật](../SECURITY_HARDENING_REPORT.md), [hồi quy](../REGRESSION_TEST_REPORT.md), [bảo toàn tính năng](../FEATURE_PRESERVATION_MATRIX.md) và [rollback](../ROLLBACK_PLAN.md).
- SQLite 869 ca, 38 skip, coverage 76,91%. MySQL 8.4.13 với LocMem 868 ca, 6 skip, coverage 78,09% tại `f0a76d6`; kiểm tra tập trung trên commit ứng dụng cuối 49 ca, 3 skip. Playwright 440 lượt mỗi lần, AI 411 đầu vào không đổi kết quả, 46 ứng viên tổng hợp vẫn pending trong giao dịch thử, DR 128 bảng đã đối soát.
- Quyết định **NO-GO production**. Còn chờ Redis 7 và Docker Compose thực, chuỗi TLS terminator, audit image phát hành và phê duyệt UAT/AI. Venv dùng chung và lockfile tham chiếu có Django/Pillow cũ; bộ cài production mới cách ly đã audit và chạy test tập trung. Nhánh bàn giao chỉ tồn tại cục bộ. Khóa tệp của nhiệm vụ đã được giải phóng.

## KMG Nhịp · bàn giao local 17/12/2026

Worktree riêng trên nhánh `feature/kmg-nhip`. Snapshot giao diện trước Nhịp là `62b24ad`, nền bảo mật `c0eb72b`. Trang thử 32 SVG ở `ad1afc0`. Giao diện và phản hồi nghiệp vụ ở `56ed438` cùng các điều chỉnh qua `88da43e`. Đã giải phóng khóa Nhịp sau khi kiểm tra.

Preview tại [localhost 8823](http://127.0.0.1:8823/tong-quan/), dữ liệu QA MySQL và Redis cách ly. Đã kiểm tra 652 lượt render trên 20 màn hình và hai video có âm. Kết quả Django đầy đủ là 834 đạt, 38 bỏ qua trong 872 test. CI GitHub chờ phê duyệt push. Camera, nhạc cụ và vé giấy thật chờ nghiệm thu thiết bị.

[Báo cáo](nhip/REPORT.md) · [Ma trận 32 icon](nhip/ICON_MATRIX.md) · [Kiểm kê điểm vào](nhip/ACCESS_MAP.md)

## KMG Nhịp V3 | Bàn giao local 17/12/2026

Nhánh `feature/kmg-nhip` từ `dc1ea00` đến `05ea250`. Đã giải phóng khóa Nhịp V3. Tích hợp 91 cặp SVG và 19 hình bổ sung, sidebar, bảng màu, phản hồi tương tác và hướng dẫn tiếng Việt cho AI.

[Preview QA 8824](http://127.0.0.1:8824/tong-quan/) · [Báo cáo và phần chưa kiểm thử](nhip/REPORT_V3.md) · [Ma trận](nhip/ICON_MATRIX_V3.csv) · [Kiểm kê](nhip/INVENTORY_V3.csv)

Django đạt 834 bài, bỏ qua 38. Đã chụp 656 lượt Chrome. Còn 373 vị trí chưa hiện trong dữ liệu thử, thiết bị thật và tích hợp AI thật chưa nghiệm thu. MySQL QA thiếu bảng múi giờ nên trình chạy thử dùng độ lệch cố định cho trang quản trị sự kiện. Chưa push hoặc deploy. Chờ duyệt và CI từ xa.

## Ánh sáng icon và con trỏ Nhịp | 17/12/2026

Commit local `1c86df1` bổ sung năm SVG, đưa phòng thử lên 115 mẫu. Nhóm mới gồm chuyển vé, xác nhận OTP, nhận mã qua SMS, đánh dấu đã đọc hết và con trỏ. Đăng nhập dùng lại hình login. Dark Mode dùng viền sáng, bóng sát nét và quầng màu riêng. Banner có rãnh đĩa và chuyển động lúc xuất hiện. Bật Con trỏ Nhịp trong Tùy chỉnh trải nghiệm để thử trên desktop.

Chrome đã mở phòng thử và trang tổng quan ở 390 và 1440 px trên hai nền. Đã kích hoạt năm icon mới bằng Enter hoặc chạm trong 20 trường hợp và kiểm tra con trỏ với chế độ giảm chuyển động. Phép đo tại 20, 24, 46 px trên tám nền cho 2.760 kết quả, P90 thấp nhất 3,90. Django check và bảy bài test liên quan đều đạt. CI từ xa chờ duyệt. Lượt này kiểm tra giao diện trên dữ liệu QA, chưa thực hiện giao dịch chuyển vé hay gửi OTP thật.

Ảnh và video ở `D:/clubevent/nhip-v3-qa/`, gồm grooves-dark-390.png, grooves-dark-1440.png, halo-icons-dark.png, halo-desktop.webm, halo-touch.webm và halo-contrast.csv. Bảng kiểm kê V3 trước đó là ảnh chụp của phiên bản 110 icon.

## Thanh bên và sắc độ SVG | 17/12/2026

Commit local `7bb5682`. Đã tái hiện việc mở nhóm Không gian CLB từ thanh thu gọn rồi chọn Tuyển thành viên khiến thanh bên tự thu. Đã lưu lựa chọn ngay khi mở nhóm, giữ nhóm mở khi chuyển trang trong tab desktop và đặt nút thu mở cạnh Tổng quan. Màu SVG tối có dải chuyển sắc ngắn và cạnh bóng sắc nét.

Chrome và Cốc Cốc đã kiểm tra chuyển trang, quay lại và tải lại ở 1190, 1440, 1859 px. Kiểm tra sidebar Chrome đạt 18 tổ hợp độ rộng và nền. Đã đo 2.760 mẫu icon trên tám nền tại 20, 24 và 46 px, P90 thấp nhất trên nền tối là 5,46. Django check và 35 bài nhóm pages đạt. Ảnh đối chiếu ở `D:/clubevent/nhip-v3-qa/recruitment-before-fix.png` và `D:/clubevent/nhip-v3-qa/coccoc-recruitment-1859.png`. Preview QA tiếp tục hoạt động ở cổng 8824. CI từ xa chờ duyệt.

## Tìm trong menu và con trỏ | 17/12/2026

Commit local `90e04fd`. Thanh bên thu gọn dùng các nút biểu tượng KMG. Hàng Tổng quan có nút thu mở và tìm chức năng. Tìm kiếm dùng các liên kết đã render theo quyền. Ba hình con trỏ mới cho chọn, nhập chữ và kéo thẻ nâng thư viện lên 118 SVG. Bốn con trỏ có mẫu trong Tùy chỉnh trải nghiệm. Mặc định bật khi dùng chuột và tôn trọng lựa chọn tắt đã lưu.

Cốc Cốc đã kiểm tra sáu tổ hợp 390, 1024 và 1440 px với giao diện sáng và tối, tìm có kết quả và trống, Enter, Escape, điều hướng từ thanh bên thu gọn, giải mã bốn SVG và tùy chọn tắt. Django check và 35 bài nhóm pages đạt. Server QA ở cổng 8824. Ảnh nằm trong `D:/clubevent/nhip-v3-qa/`, gồm four-cursors.png, menu-compact-1440-dark.png và menu-find-1440-dark.png. CI từ xa chờ duyệt.

## Tổng quan, thông báo và thanh bên | 17/12/2026

Commit local `0dbb085`. Chuông tập trung hoạt động, thông báo và liên kết Bảng tin nội bộ theo quyền. Trang Tổng quan thêm ánh sáng sân khấu cho hai chế độ màu, chuyển nhẹ khi mở trang và tôn trọng giảm chuyển động. Ở desktop, khi thu gọn, biểu tượng Tổng quan thay cho nút thu mở riêng. Rê chuột hoặc đưa focus bằng bàn phím hiện nút mở rộng. Nút tìm kiếm mở thanh bên và đưa focus vào ô nhập.

Cốc Cốc đã kiểm tra tám tổ hợp vai trò thành viên/quản trị, 390/1859 px và sáng/tối. Đã thử đường dẫn thông báo, bảng tin, thu mở, hover, focus, tìm kiếm, điều hướng Tổng quan và giảm chuyển động. Django check cùng 47 bài pages và notifications đạt. Bằng chứng tại `D:/clubevent/nhip-v3-qa/` gồm overview-activity-before.png, overview-lighting-1859-dark.png, overview-lighting-390-dark.png, overview-notices-390.png và overview-rail-hover.png. Preview QA ở cổng 8824. CI từ xa chờ duyệt.

## Cụm Tổng quan | 18/12/2026

Commit giao diện `7833366`. Khi mở rộng, Tổng quan, thu mở và tìm kiếm dùng chung một khung. Khi thu gọn còn duy nhất nút nhà. Rê chuột hoặc dùng Tab sẽ hiện biểu tượng mở thanh. Kính lúp và ô tìm kiếm ẩn cả khi tải lại. Ngăn kéo mobile vẫn có tìm kiếm.

Đã khởi động lại preview local 8824 với MySQL và Redis QA hiện có, rồi kiểm tra trên Cốc Cốc tại 390, 1024 và 1859 px trên hai nền. Django check và 35 bài pages đạt. Ảnh ở `D:/clubevent/nhip-v3-qa/unified-expanded-dark.png` và `D:/clubevent/nhip-v3-qa/unified-compact-dark.png`. Chỉ bàn giao local.

## Lối vào công việc | 18/12/2026

Commit local `982f4f6`. Thứ tự mới là Tổng quan, Tìm kiếm, Thu gọn. Ba lối tắt Công việc CLB, Công việc BTC và Giao việc BTC nằm ở thẻ Việc cần làm trong Không gian làm việc. Tìm kiếm sử dụng chung danh sách có kiểm tra quyền.

Đã kiểm tra bằng Cốc Cốc trên ba tài khoản QA ở 1859 và 390 px, thứ tự Tab, trạng thái thu gọn, liên kết và kết quả tìm theo quyền. Django check và 49 bài pages, organization đạt. Ảnh ở `D:/clubevent/nhip-v3-qa/workspace-menu-order.png` và `D:/clubevent/nhip-v3-qa/workspace-tasks-admin.png`. Bản local chạy ở cổng 8824. CI từ xa chờ duyệt.

## Tích hợp KMG Nhịp vào main | 18/12/2026

Nhánh mặc định của GitHub đã nhận bản KMG Nhịp tại `a826e94`. Lượt CI cho thấy bài kiểm thử còn đếm 14 nút nghe thử, trong khi giao diện đã có 18. Bài kiểm thử mới đối chiếu đủ khóa từng nút, phát từng hiệu ứng và đo tín hiệu đầu ra. Đã chạy luồng này trên Chromium với cấu hình QA. Cả 18 mẫu, tắt tiếng và giảm chuyển động đều đạt. GitHub Actions chạy CI khi push main. Đích phục vụ người dùng cần được xác nhận riêng.

## KMG Nhịp trên máy Windows vận hành | 18/12/2026

Main bao gồm bản sửa bài kiểm thử âm thanh `143d802` và bộ lọc ngày quản trị `31bbad2`. Trên MySQL thiếu bảng múi giờ, danh sách vé và sự kiện sử dụng bộ lọc khoảng ngày của Django. Các môi trường có bảng múi giờ tiếp tục dùng phân cấp theo ngày. Đã kiểm tra trên bản phục hồi cách ly có múi giờ giống máy vận hành và chạy 160 bài liên quan.

Đã sao lưu MySQL, media, kho riêng và cấu hình ngoài Git. Đã thử phục hồi, kiểm tra đủ dữ liệu, đối soát khóa và chạy migration trên bản sao trước khi áp dụng lên database vận hành theo phê duyệt. Máy chính thức chạy Windows với Waitress, MySQL và Redis riêng, sử dụng cấu hình production. Đã mở Cốc Cốc kiểm tra giao diện, tài nguyên tĩnh, điều hướng đăng nhập, trang sức khỏe và giới hạn truy cập. Tác vụ Windows khởi động web khi tài khoản vận hành đăng nhập.

Cả bốn nhóm CI của commit `143d802` đã đạt, gồm SQLite, MySQL/Redis, kiểm tra gói Docker và Playwright. Bản sao lưu, cấu hình máy và bằng chứng có dữ liệu nội bộ được lưu riêng trên máy vận hành.

## Giao diện thống nhất cho giai đoạn vận hành web, ngày 22/12/2026

Chủ dự án chọn KMG Nhịp V7.3 sau lần tinh gọn trang chủ và sửa vị trí thanh bên ngày 22/12. Mã nguồn ứng dụng khớp gói Windows `v73-075b2c037eba`. Bản này dùng giao diện tối, trang chủ tối giản, bỏ vệt sáng dưới con trỏ, giữ các hiệu ứng Nhịp và lưu vị trí menu khi chuyển trang. Bao gồm tin nhắn nổi và phần luyện đàn đã nghiệm thu.

Đã chạy Django system check, kiểm tra migration, 66 kiểm thử thuộc pages, social và UAT, đánh giá AI và kiểm tra camera mô phỏng. Mốc GitHub dùng để tiếp tục phát triển. Việc đưa phiên bản vào phục vụ tài khoản thật được thực hiện riêng trên máy chủ.

## Bàn giao V7.3.2 ngày 23/12/2026

Đã commit bản vá và diễn tập MySQL trên máy nghiệm thu. Trạng thái phát hành BLOCKED. [Kết quả, bằng chứng và cách mở QA](v732/23_FINAL_ACCEPTANCE.md).

## V7.3.3 • 24/12/2026

[Hồ sơ kiểm thử và 20 mục nghiệm thu](v733/20_FINAL_ACCEPTANCE.md). Đã diễn tập 11 migration trên clone, không đổi hệ thống thật. Chưa push. Còn 37 route, AI, audit Pillow, CI và kiểm thử thiết bị thật.

- 2026-12-24 • V7.3.3 tại fix/kmg-v7.3.3-final-production, mã ứng dụng b9da0c6. [Báo cáo cuối](v733/final/17_FINAL_RELEASE_REPORT.md) ghi nhận BLOCKED. Chưa duyệt push mới, chưa chuyển production.

## V7.3.4 • 27/12/2026

Ứng viên local `fix/kmg-v7.3.4-full-remediation`, mã ứng dụng `7c1e847389fd3f027d9ba9ea9395dd3841d18d37`. NO-GO, CI_REMOTE_PENDING. [Kết quả RC](v734/04_RC_ACCEPTANCE.md) · [Ma trận](v734/03_MASTER_BLOCKER_MATRIX.csv).

## V7.3.5 · 28/12/2026

[Ứng viên local và kết quả kiểm thử](v735/ACCEPTANCE.md). Production NO_GO. Chờ nghiệm thu độc lập.

## V7.3.5.1 · Presentation

[Hướng dẫn trình diễn](presentation/RUNBOOK.md) · [Bằng chứng local](presentation/QA.json). Năm vai đăng nhập HTTPS localhost. Worker/Tunnel staging chờ Vũdz phê duyệt riêng. Production NO_GO.

## V7.3.6 · 28/12/2026

[Runbook](presentation/KMG_DEMO_RUNBOOK.md) và [Access](presentation/KMG_DEMO_ACCESS_GUIDE.md). Worker có lớp kiểm tra JWT và allowlist riêng. Trạng thái live cần xác minh gói cước và Access trên dashboard; chưa phát hành.

## V7.3.6.2 · Single-Writer

| AI | Branch | Tệp phụ trách | Trạng thái |
|---|---|---|---|
| Codex | demo/v7.3.6.2-full-application | deployment/full_demo/, deployment/cloudflare/worker/, docs/AI_DEVELOPMENT_STATE.md | Đã giải phóng khóa sau kiểm thử GREEN |

Bản ứng dụng e0c4acc. Cloudflare DEMO phục vụ GREEN qua 19837. Đã đối chiếu 108 request ID, 27 kiểm thử Worker đạt, Django 914 đạt và 38 bỏ qua. AI đúng tuyến 204/411. Thiết bị thật, camera và quyền đầy đủ còn chờ xác minh. Handover tại D:\clubevent\handover-v7362-20261228-restore. Production NO_GO.

## V7.3.6.3 · QA riêng

| AI | Nhánh | Tệp phụ trách | Trạng thái |
|---|---|---|---|
| Codex | demo/v7.3.6.3-presentation-stabilization | deployment/full_demo/, accounts/throttle.py, accounts/views.py, aiassist/router.py, aiassist/chatbot.py, docs/AI_DEVELOPMENT_STATE.md | Đã giải phóng khóa sửa source; hồi quy và hồ sơ nghiệm thu ghi ngoài cây Git |

| Codex | demo/v7.3.6.3-presentation-stabilization | deployment/full_demo/middleware.py, deployment/full_demo/test_guard.py, templates/full_demo/restricted.html | Đã kiểm thử phản hồi 403 trước xác thực và giải phóng khóa |

## V7.3.6.4 · Final presentation

Codex · demo/v7.3.6.4-final-presentation · Khóa sửa accounts, organization/api_views.py, config/settings.py, templates/accounts, deployment/full_demo và kiểm thử liên quan.

Codex · Đã giải phóng khóa sửa V7.3.6.4. Kết quả kiểm thử, backup và bằng chứng được ghi bên ngoài worktree.

## V7.3.6.5 · Kiểm thử trình diễn

Codex | demo/v7.3.6.5-final-presentation | deployment/access_c, accounts, registrations, aiassist, templates, tests và tài liệu | Đang thực hiện.


V7.3.6.8 · Tách gửi thư giao dịch công khai khỏi chế độ nghiệm thu. Không đổi bộ định tuyến AI. Kết quả hồi quy nằm trong gói nghiệm thu V7368.
Codex | feature/kmg-v8-system-consolidation | accounts/models.py, organization/models.py, organization/permissions.py, organization/test_v8_terms.py | 27 tests passed; released

## V8.0 · Hợp nhất hệ thống

| AI | Nhánh | Tệp phụ trách | Trạng thái |
|---|---|---|---|
| Claude | feature/kmg-v8-system-consolidation | Toàn bộ mã nguồn, migration, template, tài liệu V8 trong worktree kmg-v800 | Đã giải phóng khóa ngày 30/12/2026; mốc quay lại trước V8 là 939b8dc |

Trạng thái V8 ngày 30/12/2026:

- Dùng được để trình diễn trên máy. V8 cũng chạy tại `https://kmg-v8.vudz.workers.dev` với dữ liệu mẫu. Chưa dùng dữ liệu thật, chưa gộp vào `main`.
- Dữ liệu chạy, công cụ và tệp tạm nằm ở `D:\KMG`. Hồ sơ `clb-v800` chứa tên thành viên thật: chỉ mở trên máy, không đưa vào Git, ảnh chụp hay Internet.
- Trang dùng thật và dữ liệu dịch vụ MySQL84 chỉ được chuyển hoặc dừng khi chủ dự án tự chạy kịch bản, xem [kiến trúc triển khai](v800/DEPLOYMENT_ARCHITECTURE.md).
- Yêu cầu và kết quả: [truy vết](REQUIREMENTS_TRACEABILITY_MATRIX.csv), [kiểm thử](V8_TEST_MATRIX.md), [vướng mắc](V8_BLOCKERS.md), [tiến độ](V8_PROGRESS.md), [quyết định](V8_DECISION_LOG.md).
- Tài liệu kỹ thuật: [docs/v800](v800/README.md). Công cụ kiểm thử và vận hành nằm ở `deployment/v800/`.
- Ai làm tiếp cần ghi khóa mới vào bảng trên trước khi sửa.
