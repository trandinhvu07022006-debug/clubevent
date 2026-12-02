# Kiểm thử và đánh giá Release Candidate

**Baseline** `7922824b545db1c17cf6fc442acc29bd36fb299b`. [GitHub Actions 46821618964](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964) xác nhận đúng SHA và bốn job thành công. Đây là kết quả CI của RC; kiểm tra hồ sơ cục bộ ở cuối trang.

| Job | Kết quả | Phạm vi |
|---|---|---|
| `test-sqlite` | PASS, 779 test Django, 36 skip | SQLite cách ly theo settings test |
| `test-mysql-redis` | PASS, 779 test Django, 1 skip | MySQL 8.4 + Redis; coverage toàn hệ thống 80% với ngưỡng 78%; migration 1.271/1.401 dòng (90,72%), importer 554/605 dòng (91,57%), ngưỡng hai tệp 90%; kiểm tra tĩnh, phụ thuộc, drift và đánh giá AI dùng mock |
| `docker-build-check` | PASS | Image, Compose/Nginx, health, migration, scheduler, smoke HTTP và BK-04 |
| `playwright-ui-audit` | PASS | Chromium trên dữ liệu tổng hợp, desktop/mobile, sáng/tối, truy cập và điều hướng đại diện |

[Workflow và quality gate](../../.github/workflows/ci.yml) · [Artifact Playwright](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964/artifacts/15574464762) · [Báo cáo tích hợp trước mốc RC](../release/FINAL_REGRESSION_REPORT.md).

## Kiểm tra đánh giá theo miền

| Miền | Bằng chứng và giới hạn |
|---|---|
| Hành trình và quyền | Budget **30/45/4** gồm Dashboard ≤ 30, Workspace ≤ 45 và danh sách sự kiện đúng 4 query ở fixture tương ứng. Playwright chạy Chromium với dữ liệu tổng hợp. Đại diện bảy vai trò còn chờ nghiệm thu staging. [E2E Django](../../core/test_uat_e2e.py) · [Danh sách sự kiện](../../registrations/test_phase6_perf.py). |
| Độ ổn định và hiệu năng SQL | Workspace medium **86** truy vấn, giữ đúng **30 ID** được phép trên hai lượt cùng fixture; hai giá trị P95 của RC **246,831 ms** và **203,023 ms**. Vault có **7** truy vấn ở fixture 5/45/150 tài liệu, Inbox 5 truy vấn. Tải giải lập gồm các lượt truy cập của cùng tài khoản fixture, không đo nhiều người dùng thật. [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964/artifacts/15576349248) · [TASK 04](../audit/20_SQL_PERFORMANCE_REPORT.md). |
| Migration | Tại mốc tích hợp mã, bản sao SQLite tổng hợp từ `499a398` chuyển sang MySQL cách ly, 71 bảng có dữ liệu khớp băm, 0 orphan, 4 tham chiếu file tồn tại. Xác minh xử lý auth theo natural key, chạy lỗi DB/FK và rollback theo ma trận. [Ma trận SQL](../database/SQL_TEST_MATRIX.md) · [Final regression](../release/FINAL_REGRESSION_REPORT.md). |
| Importer | Bộ 10 workbook TASK 03 được đọc trên MySQL cách ly: 5 mẫu trống cho 0 dòng, 5 mẫu tổng hợp cho 5 dòng, lặp lại bỏ qua 5. Test sai danh tính hoặc sai dữ liệu sau ghi chứng minh fail-closed/rollback. [Báo cáo tương thích](../database/real_data_preparation/IMPORTER_COMPATIBILITY_REPORT.md) · [Test importer](../../core/test_operational_data_readiness.py). |
| DR | Artifact RC Docker ghi 112/112 bảng, 255 FK, khôi phục và đối soát file refs, giải mã chat, xác minh chữ ký đã tạo trước backup. RPO **14,03 giây**, RTO **31,60 giây** trong lab. Standalone smoke ở mốc tích hợp có 15 ca, RPO 1,05 giây, RTO 8,78 giây. SLA mục tiêu `RPO ≤ 24 h`, `RTO ≤ 2 h` cần nghiệm thu riêng trên pilot và kho ngoài host. [Artifact BK-04](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964/artifacts/15574928665) · [Báo cáo DR](../audit/21_SQL_DISASTER_RECOVERY_REPORT.md). |
| AI | Test rule/DB lookup, retrieval, quyền, redaction, fallback và provider mock. Tại lượt eval của mốc tích hợp, router holdout 22/22, blind 50/50, retrieval holdout 8/8 trong tập test hiện có. Foundation flag có test adapter. Latency và chất lượng mô hình cục bộ thật chưa đo. [Năng lực AI](AI_CURRENT_CAPABILITIES.md) · [Mốc tích hợp](../release/FINAL_REGRESSION_REPORT.md) · [Báo cáo eval](../AI_EVALUATION_REPORT.md). |

## Phạm vi xác nhận

- CI xác nhận RC trong môi trường cách ly. `UAT-05` trong checklist phát hành là cột mốc UAT của đại diện vai trò; test tình huống `UAT-05` trong ma trận cũ là case quyền sự kiện INTERNAL. Hai định danh lịch sử cần đọc kèm phạm vi. [Ma trận UAT](../UAT_PILOT_MATRIX.md) · [Go/No-Go](../release/PRODUCTION_GO_NO_GO_CHECKLIST.md).
- TASK 03 còn `AWAITING_DATA`. Pilot backup/off-host, `AI-10`, human UAT và `REL-04` tiếp tục chờ bằng chứng hoặc phê duyệt.
- Kiểm tra cục bộ đợt đóng băng dùng `manage.py check --settings=config.settings_test`, **PASS, 0 vấn đề**. Chạy thêm 44 test từ 7 nhóm UAT, quyền, SQL, AI Business Queries, Companion, Foundation và biên bảo mật AI trên SQLite tạm + LocMem + mock. **38 pass, 6 skip** do cần MySQL, 0 lỗi. CI RC cung cấp các ca đối chứng MySQL. [Job RC](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964).

```text
manage.py test core.test_uat_e2e organization.test_permission_matrix core.test_mysql_performance aiassist.test_business_queries aiassist.test_kmg_companion aiassist.test_foundation_integration aiassist.test_rc1_security --settings=config.settings_test --noinput
```

Hồ sơ qua kiểm tra 14 tệp, 911 liên kết cục bộ, 245 mục khớp thứ tự Django resolver, 43 mã danh mục gồm mã định hướng, và 4 hash dataset. Năm khối Mermaid qua kiểm tra cấu trúc, chưa render bằng trình Mermaid.
