# Hướng dẫn nhập dữ liệu tổ chức từ CSV/XLSX

`kmg_import_org` đọc CSV UTF-8 (có hoặc không có BOM) và XLSX cho năm nhóm `structure`, `members`, `appointments`, `skills` và `history`. SQL-TASK-02 kiểm tra dữ liệu tổng hợp với `config.settings_test` và đích cách ly đã xác minh. Dry-run là mặc định. Bước ghi cần `--execute` và token phê duyệt khớp báo cáo dry-run.

- [Header, kiểu dữ liệu, khóa và ví dụ](database/data_readiness/OPERATIONAL_DATA_CONTRACT.md)
- [Quy trình dry-run, phê duyệt, ghi và đối soát](database/data_readiness/IMPORT_WORKFLOW.md)
- [Mẫu tổng hợp CSV/XLSX](database/data_readiness/templates/)
