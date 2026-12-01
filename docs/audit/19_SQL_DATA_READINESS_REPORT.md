# SQL-TASK-02 — Chuẩn bị dữ liệu vận hành

**Baseline** `6149c2a351dab141865896f0d3418402435fc82b`, đã được ChatGPT nghiệm thu và Chủ dự án đóng TASK 01. Hồ sơ phê duyệt được kế thừa tại `6abb598`. Baseline có 735 test, coverage toàn hệ thống 80% và migration 90,72%. [CI baseline 46362589111](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46362589111)

**Nhánh** `feature/sql-task-02-data-readiness`. Chạy trên `config.settings_test`, SQLite/MySQL 8.4.13 cách ly và dữ liệu tổng hợp. Chỉ mở năm loại nhập của `kmg_import_org`, dùng model và service hiện hành.

## Kết quả triển khai

- Kiểm kê 112 bảng và 23 nhóm nguồn. Manifest chứa đầu mối đề xuất, nguồn cung cấp, phiên bản, độ nhạy, ngày cập nhật, khóa đối chiếu, đích và trạng thái phê duyệt. Nguồn thật ở `AWAITING_DATA`.
- Bàn giao 10 mẫu CSV/XLSX tổng hợp cho structure, members, appointments, skills và history. Mỗi mẫu có hợp đồng header, kiểu, điều kiện điền, natural key và ví dụ.
- Dry-run chỉ đọc. Execute yêu cầu token khớp hash file, schema, đích và trạng thái nhập. Ghi nguyên tử, đối soát trường đã chuẩn hóa trước commit và báo lỗi chỉ bằng dòng/trường/mã.
- Bổ nhiệm qua `appoint_officer` với tài khoản được xác thực. Hồ sơ mới chưa xác minh, dùng unusable password và role MEMBER. Hồ sơ hiện hữu cập nhật trường hiển thị theo quyền tường minh.

[Kiểm kê](../database/data_readiness/DATA_SOURCE_INVENTORY.md) · [Manifest](../database/data_readiness/data_source_manifest.json) · [Hợp đồng](../database/data_readiness/OPERATIONAL_DATA_CONTRACT.md) · [Ma trận test](../database/data_readiness/DATA_TEST_MATRIX.md)

## Cổng nghiệm thu

Mốc nghiệm thu kỹ thuật và đóng TASK 02 là `67e052aaa69de53f6950eb6e95d2ada6e5bad1b0`. CI đạt 4/4. [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)

| Cổng | Trạng thái | Commit và bằng chứng | Tồn đọng | Người xác nhận |
|---|---|---|---|---|
| DATA-G0 | VERIFIED | `6149c2a`, CI 46362589111 và hồ sơ chủ dự án phê duyệt đóng ở `6abb598`. | — | ChatGPT và Chủ dự án |
| DATA-G1 | VERIFIED | `f5be5e8` · Manifest và test đối chiếu 112 bảng với Django và schema sạch. | Nguồn thật ở AWAITING_DATA. | Codex |
| DATA-G2 | VERIFIED | `f5be5e8` · Hợp đồng, ánh xạ, 10 mẫu CSV/XLSX và test header, kiểu, enum, định danh. | Chủ sở hữu thực tế của từng nguồn chờ xác nhận. | Codex |
| DATA-G3 | PASS | `f5be5e8` · Hàng rào đích cách ly, phê duyệt theo trạng thái, idempotency và rollback sau khi ghi. Bộ hồi quy SQLite/MySQL đều đạt. | — | Codex |
| DATA-G4 | PASS | `f5be5e8` · Smoke, smoke lặp và medium trên ba database MySQL 8.4.13 cách ly. [Đối soát](../database/data_readiness/DATA_RECONCILIATION_REPORT.md) | Full staging SKIP theo giới hạn hạ tầng. | Codex |
| DATA-G5 | PASS | `67e052a` · 4/4 job. SQLite 757 test (29 skip), MySQL 8.4 + Redis 757 test (1 skip). Coverage toàn hệ thống 80%, migration 90,72% (1.271/1.401 dòng), importer 91,57% (554/605 dòng). [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752) | — | Codex |
| DATA-G6 | CLOSED | `67e052a` · Chủ dự án chấp thuận nghiệm thu kỹ thuật ngày 2026-12-01. [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752) | Nguồn thật chuyển sang giai đoạn chuẩn bị TASK 03. | Chủ dự án |

## Kiểm thử và đối soát trước bản vá cuối

- **PASS** Django system check và kiểm tra không phát sinh migration. Bộ hồi quy importer và Phase 7 có 33 test trên mỗi hệ, SQLite skip 3 ca dành riêng cho MySQL. Coverage importer ở lượt MySQL cục bộ đạt 91,36% (518/567 dòng).
- **PASS** CI đầy đủ 4/4 job, gồm SQLite, MySQL 8.4 + Redis 7, Docker và Playwright. Hai test Phase 7 từng kỳ vọng ghi một phần và ghi ở dry-run đã được cập nhật để xác minh lô lỗi không ghi, execute cần phê duyệt, bổ nhiệm có actor và chạy lại giữ nguyên số bản ghi. [CI 46373828130](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46373828130)
- **PASS** Qua hai lượt của mỗi quy mô có 10 dòng hợp lệ, gồm 5 dòng tạo mới, 0 cập nhật và 5 dòng bỏ qua. Cả 5 dòng đã ghi đều khớp nội dung nguồn. Lô lỗi có 1 dòng sai và 1 dòng trùng bị từ chối. Thử lỗi sau ghi rollback 1 dòng đã hoàn tất trong 2 lần thử và còn 0 bản ghi. File, checksum, ACL, khóa ngoại và maker-checker đạt. [Báo cáo đối soát](../database/data_readiness/DATA_RECONCILIATION_REPORT.md)
- **SKIP** Full staging theo điều kiện hạ tầng của chỉ thị. 23 nhóm nguồn đề xuất chưa có nguồn thật được duyệt. [Manifest](../database/data_readiness/data_source_manifest.json)

## Bàn giao

Mã triển khai ở `organization/importers.py` và `organization/management/commands/kmg_import_org.py`. Ba tệp hồi quy ở `core/`. Ngưỡng CI ở `.github/workflows/ci.yml`. Hồ sơ và mẫu tổng hợp ở `docs/database/data_readiness/`. [Thay đổi TASK 02 tại mốc đóng](https://github.com/trandinhvu07022006-debug/clubevent/compare/6abb5981e6eeb2263aeecb69ac16102628d9cc37...67e052aaa69de53f6950eb6e95d2ada6e5bad1b0)

Chủ dự án chấp thuận đóng DATA-G6 trong phạm vi nghiệm thu kỹ thuật. SQL-TASK-03 đã bàn giao bộ Excel và xác minh tương thích cả năm importer bằng dữ liệu tổng hợp trên MySQL cách ly. Nguồn thật tiếp tục ở `AWAITING_DATA`. [Bộ biểu mẫu TASK 03](../database/real_data_preparation/README.md) · [Báo cáo tương thích](../database/real_data_preparation/IMPORTER_COMPATIBILITY_REPORT.md)

## Rà soát DATA-ERR-01 và DATA-ERR-02 ngày 2026-12-01

- `DATA-ERR-01` kiểm tra định danh theo từng dòng của skills, history và appointments. Một giá trị giữ cách tra cứu hiện hành. Cặp giá trị phải cùng chỉ đến một tài khoản và trường username chỉ tra tên tài khoản khi có cặp. Dòng lỗi trả mã, số dòng và tên trường. Lô có cả dòng hợp lệ và dòng xung đột ghi 0 bản ghi nghiệp vụ.
- `DATA-ERR-02` đối soát hồ sơ tạo mới và cập nhật bằng cách đọc lại từ cơ sở dữ liệu sau khi ghi toàn lô. Kiểm tra họ tên, tên hiển thị, trường/đơn vị, định danh, liên kết CLB và Ban, và mốc lịch sử phát sinh khi tạo hồ sơ. Hồ sơ hiện hữu chỉ sửa họ tên, tên hiển thị và trường/đơn vị theo chế độ cập nhật. Hai trường tùy chọn để trống giữ giá trị cũ. Bất kỳ sai lệch nào đều rollback lô.
- Manifest dùng chính sách `org-v3`. Token phát hành theo chính sách trước trả `STALE_APPROVAL` và cần dry-run lại.
- Django system check đạt và migration drift bằng 0 trên SQLite và MySQL 8.4.13. Nhóm importer và migration SQLite chạy 61 ca, skip 28 ca theo backend. Diễn tập MySQL smoke và medium đều đạt. [Đối soát ngày 2026-12-01](../database/data_readiness/DATA_RECONCILIATION_REPORT.md#đối-soát-data-err-02-ngày-2026-12-01)
- GitHub xác nhận cả bốn job tại `67e052aaa69de53f6950eb6e95d2ada6e5bad1b0`. SQLite 757 test (29 skip), MySQL 8.4 + Redis 757 test (1 skip). Coverage toàn hệ thống 80%, migration 90,72% (1.271/1.401 dòng), importer 91,57% (554/605 dòng). [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)
- Ngày 2026-12-01, Chủ dự án chấp thuận nghiệm thu kỹ thuật TASK 01 và TASK 02, đóng TASK 02 và DATA-G6 tại `67e052a`. [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)
