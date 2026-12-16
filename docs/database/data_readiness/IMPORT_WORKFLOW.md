# Luồng nhập dữ liệu cách ly

1. **VALIDATE và DRY_RUN.** Chạy `manage.py kmg_import_org --settings=config.settings_test --kind members --file <csv>`. CLI mặc định dry-run và đọc file một lần. Kế hoạch được lập bằng truy vấn chỉ đọc. Có thể chỉ định `--report-json` tới một tệp mới.
2. **APPROVAL.** Duyệt báo cáo và đối chiếu manifest. Token có hiệu lực 60 phút, ký trên SHA-256 byte nguồn, định dạng, loại lô, tuỳ chọn cập nhật, người thao tác bổ nhiệm, lịch sử migrations, danh sách bảng, danh tính server/DB và fingerprint các bản ghi thuộc phạm vi nhập.
3. **EXECUTE.** Thêm `--execute --approval <token>` vào cùng lệnh đã duyệt. Cấu hình test và định danh đích phải khớp. MySQL 8.4 kiểm tra tên bắt đầu bằng `test_`, loopback, schema đang chọn, tên DB kiểm thử đã cấu hình và UUID server. SQLite dùng file tạm riêng cho test trong cùng tiến trình. Luồng CLI qua hai tiến trình dùng MySQL kiểm thử riêng đã cấu hình. Lệnh đối chiếu lại manifest trong transaction trước khi ghi.
4. **RECONCILE.** Kiểm tra dữ liệu vừa ghi qua ORM trong transaction. JSON phân biệt kế hoạch với `created`, `updated`, `skipped`, `rejected`, `attempted`, `rolled_back` và `reconciled`. Lỗi dẫn đến exit code khác 0.

Bổ nhiệm cần `--approve-by` và đăng nhập tương tác vào tài khoản nghiệp vụ ở cả hai lượt. Duyệt lại nếu file, trạng thái nguồn/đích, scope, actor hoặc token đổi. Dùng phiên DB kiểm thử riêng khi diễn tập để các lần chạy không bị giao dịch ngoài importer can thiệp. Bảo quản token và báo cáo tại vùng thử nghiệm.

[Hợp đồng dữ liệu](OPERATIONAL_DATA_CONTRACT.md) · [Hướng dẫn rollback](DATA_IMPORT_ROLLBACK_GUIDE.md)
