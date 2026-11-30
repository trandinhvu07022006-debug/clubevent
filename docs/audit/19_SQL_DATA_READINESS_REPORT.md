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

| Cổng | Trạng thái | Commit / bằng chứng | Tồn đọng | Người xác nhận |
|---|---|---|---|---|
| DATA-G0 | VERIFIED | `6149c2a`, CI 46362589111 và phê duyệt đóng ở `6abb598`. | — | ChatGPT, Chủ dự án |
| DATA-G1 | VERIFIED | Manifest và test đối chiếu 112 bảng với Django và schema sạch. | Nguồn dữ liệu thật đang AWAITING_DATA. | Codex |
| DATA-G2 | VERIFIED | Hợp đồng và 10 mẫu CSV/XLSX, test header/kiểu/enum/định danh. | Chủ sở hữu nguồn thật chờ xác nhận. | Codex |
| DATA-G3 | LOCAL_PASS | Hàng rào DB cách ly, token, idempotency và rollback sau ghi. | Bằng chứng CI theo nhánh. | Codex |
| DATA-G4 | LOCAL_PASS | Smoke lặp và medium với dữ liệu tổng hợp. Xem báo cáo đối soát. | Full staging chờ địa điểm cách ly phù hợp. | Codex |
| DATA-G5 | AWAITING_CI | Bộ test trên nhánh và CI MySQL/Redis có ngưỡng coverage chính xác. | CI nhánh và coverage sau push. | Codex |
| DATA-G6 | AWAITING_INDEPENDENT_REVIEW | Tài liệu TASK 02, manifest và kết quả đối soát. | ChatGPT review độc lập, Chủ dự án quyết định cuối. | ChatGPT / Chủ dự án |

## Kiểm thử cục bộ

Django system check đạt, kiểm tra migration báo không có thay đổi. Bộ importer chạy 29 test trên cả hai hệ quản trị. SQLite bỏ qua 3 test dành riêng cho MySQL; MySQL 8.4.13 chạy đủ 29 test. Coverage importer trên MySQL đạt 91,36% (518/567 dòng).

## Bàn giao

Mã importer, CLI và workflow ở `organization/importers.py`, `organization/management/commands/kmg_import_org.py` và `.github/workflows/ci.yml`. Hồi quy ở `core/test_importers_and_migration.py` và `core/test_operational_data_readiness.py`. Tài liệu bàn giao và công cụ diễn tập tại `docs/database/data_readiness/`.

Quyết định còn chờ Chủ dự án là duyệt nguồn thật, đầu mối quản trị, quy tắc xung đột và giới hạn quyền của từng nguồn nghiệp vụ. Các bảng legacy giữ tương thích theo D-01. [Kết quả đối soát](../database/data_readiness/DATA_RECONCILIATION_REPORT.md) · [CI của nhánh](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fsql-task-02-data-readiness)
