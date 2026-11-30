# Ma trận kiểm thử SQL-TASK-02

| Mã | Kịch bản | Bằng chứng |
|---|---|---|
| DATA-01 | Dry-run chỉ đọc, rollback lô khi lỗi sau ghi và giữ lại dữ liệu trước lô | `test_dry_run_reads_only_and_preserves_text_identifiers`, `test_database_failure_after_write_rolls_back_entire_batch_and_redacts` |
| DATA-02 | CLI trả lỗi và chỉ ghi report đã chỉ định | `test_cli_redacts_bad_values_and_exits_nonzero` |
| DATA-03 | Lỗi báo mã, dòng và trường. Giá trị nguồn không xuất hiện | Unit tests DATA-01/02 |
| DATA-04 | Hai khóa trỏ hai người, email/SĐT/MSSV/mã lặp, collation và natural key | Test importer, test dữ liệu hiện hữu, suite MySQL |
| DATA-05 | Giữ quyền và Ban hiện hữu, vai trò nâng quyền bị từ chối | `test_ambiguous_user_and_protected_existing_profile`, `test_headers_formats_duplicates_and_missing_values_fail_closed` |
| DATA-06 | CSV BOM, XLSX, formula, Excel tự đổi kiểu, tiếng Việt, emoji, ngày sai và số 0 đầu | `test_excel_formula_and_numeric_identifier_are_rejected`, `test_dry_run_reads_only_and_preserves_text_identifiers` |
| DATA-07 | Hash đầu vào/đích thay đổi, danh tính đích thiếu hoặc sai | `test_source_and_target_drift_require_new_approval`, `test_target_guard_uses_isolated_settings_and_database_identity` |
| DATA-08 | Đối chiếu 112 bảng với Django, sống qua migrate sạch | `test_full_schema_inventory_matches_isolated_database_and_model_registry` |
| DATA-09 | Khôi phục tệp, checksum, ACL, maker-checker và seed cố định | `rehearse.py`, suite CI dự án và diễn tập tổng hợp |

Bộ test cài đặt trong `core/test_operational_data_readiness.py` và `core/test_importers_and_migration.py`. [Báo cáo kết quả](DATA_RECONCILIATION_REPORT.md)
