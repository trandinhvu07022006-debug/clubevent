# Ma trận kiểm thử SQL-TASK-02

| Mã | Kịch bản | Bằng chứng |
|---|---|---|
| DATA-01 | Dry-run chỉ đọc, rollback lô khi lỗi sau ghi và giữ lại dữ liệu trước lô | `test_dry_run_reads_only_and_preserves_text_identifiers`, `test_database_failure_after_write_rolls_back_entire_batch_and_redacts` |
| DATA-02 | CLI trả lỗi và chỉ ghi report đã chỉ định | `test_cli_redacts_bad_values_and_exits_nonzero` |
| DATA-03 | Lỗi báo mã, dòng và trường. Giá trị nguồn không xuất hiện | Unit tests DATA-01/02 |
| DATA-04 | Hai khóa trỏ hai người, email/SĐT/MSSV/mã lặp, collation và natural key | Test importer, test dữ liệu hiện hữu, suite MySQL |
| DATA-05 | Giữ quyền và Ban hiện hữu, vai trò nâng quyền bị từ chối | `test_ambiguous_user_and_protected_existing_profile`, `test_headers_formats_duplicates_and_missing_values_fail_closed` |
| DATA-06 | CSV BOM, XLSX, formula, Excel tự đổi kiểu, tiếng Việt, emoji, ngày sai và số 0 đầu | `test_excel_formula_and_numeric_identifier_are_rejected`, `test_dry_run_reads_only_and_preserves_text_identifiers` |
| DATA-07 | Hash đầu vào/đích thay đổi, danh tính đích thiếu hoặc sai, chặn đích trước khi xác thực CLI | `test_source_and_target_drift_require_new_approval`, `test_target_guard_uses_isolated_settings_and_database_identity`, `test_cli_appointment_checks_target_before_authenticating` |
| DATA-08 | Đối chiếu 112 bảng với Django, sống qua migrate sạch | `test_full_schema_inventory_matches_isolated_database_and_model_registry` |
| DATA-09 | Đối soát tệp, checksum, ACL, maker-checker, vòng đời, thu hồi quyền, gia hạn và seed cố định | `rehearse.py`, suite CI dự án và diễn tập tổng hợp |

Bộ test nằm trong `core/test_operational_data_readiness.py`, `core/test_importers_and_migration.py` và `core/test_phase7_mysql_readiness.py`. [Báo cáo kết quả](DATA_RECONCILIATION_REPORT.md)

## Kết quả CI trước bản vá cuối

| Kiểm tra | Kết quả |
|---|---|
| Cục bộ, SQLite / MySQL 8.4.13 | PASS. 33 test mỗi hệ. SQLite skip 3 ca dành cho MySQL. |
| CI SQLite và MySQL 8.4 + Redis | PASS. SQLite chạy 753 test (29 skip). MySQL 8.4 + Redis chạy 753 test (1 skip). Coverage toàn hệ thống 80%, migration 90,72% (1.271/1.401 dòng) và importer 91,36% (518/567 dòng). |
| Docker và Playwright | PASS |
| Diễn tập MySQL 8.4.13 | PASS smoke, smoke lặp và medium với seed 2026. SKIP full staging. |

Commit kiểm thử `f5be5e8eb7e7105a1bb3227009ffb40ccef28605`. [CI 46373828130](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46373828130)

## Hồi quy DATA-ERR-01 và DATA-ERR-02

| Mã | Kịch bản | Bằng chứng |
|---|---|---|
| DATA-ERR-01 | Một định danh, cặp đồng nhất, cặp xung đột, không tìm thấy, kết quả mơ hồ và lô lẫn dòng hợp lệ với dòng lỗi | `test_skills_requires_matching_paired_user_identifiers`, `test_appointments_requires_matching_paired_user_identifiers`, `test_history_requires_matching_paired_user_identifiers` |
| DATA-ERR-02 | Sai lệch hồ sơ, liên kết CLB/Ban hoặc mốc lịch sử sau ghi. Rollback cả lô sau sai lệch ở dòng đã xử lý. | `test_persisted_member_and_related_field_mismatches_roll_back_entire_batch` |
| DATA-ERR-02 | Ô cập nhật trống giữ giá trị cũ, sai lệch ở hồ sơ cập nhật rollback cả cập nhật và tạo mới | `test_corruption_of_preserved_profile_field_rolls_back_update_and_creation`, `rehearse.py` |

## Kết quả CI tại mốc đóng TASK 02

Commit `67e052aaa69de53f6950eb6e95d2ada6e5bad1b0`, 4/4 job đạt. SQLite 757 test (29 skip), MySQL 8.4 + Redis 757 test (1 skip). Coverage toàn hệ thống 80%, migration 90,72% (1.271/1.401 dòng), importer 91,57% (554/605 dòng). [CI 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)
