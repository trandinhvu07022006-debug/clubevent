# Kiểm tra tương thích importer · SQL-TASK-03

**Kết quả** PASS ngày 2026-12-01 trên MySQL 8.4.13 loopback trong một tiến trình tạm riêng, schema mới, collation `utf8mb4_0900_ai_ci` và `config.settings_test`. Dùng duy nhất dữ liệu tổng hợp. Kiểm tra định danh đích trước migrate và bootstrap. Kết thúc phép thử, phiên MySQL và thư mục DB thử được dọn.

**Mã importer đã nghiệm thu** `67e052aaa69de53f6950eb6e95d2ada6e5bad1b0`. CI baseline đạt 4/4 job, 757 test Django, coverage migration 90,72% và importer 91,57%. Các kết quả dưới đây là kiểm thử cục bộ riêng của bộ workbook TASK 03. [CI baseline 46616926752](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46616926752)

| Loại | Workbook mở trong Excel | Bản trống, dòng nhập | Dry-run bản minh họa | Ghi / đối soát nội dung | Chạy lại, bỏ qua |
|---|---:|---:|---|---:|---:|
| structure | 2/2 | 0 | 1 dự kiến tạo, 0 ghi | 1 / 1 | 1 |
| members | 2/2 | 0 | 1 dự kiến tạo, 0 ghi | 1 / 1 | 1 |
| skills | 2/2 | 0 | 1 dự kiến tạo, 0 ghi | 1 / 1 | 1 |
| appointments | 2/2 | 0 | 1 dự kiến tạo, 0 ghi | 1 / 1 | 1 |
| history | 2/2 | 0 | 1 dự kiến tạo, 0 ghi | 1 / 1 | 1 |

## Bằng chứng

- **File Excel.** Microsoft Excel mở read-only 10/10 workbook. Mỗi file có một worksheet, hàng tiêu đề cố định, định dạng Văn bản và gợi ý tiếng Việt tại ô. Kiểm tra XML cho đủ 45 cột tương ứng trong mỗi bộ, header khớp cấu hình importer và không có dòng ví dụ trong các mẫu trống.
- **Điền và lưu trong Excel.** Đã chép dữ liệu minh họa vào bản sao tạm của cả 5 mẫu trống và lưu bằng Excel. Parser hiện hành đọc lại đúng toàn bộ trường của cả 5 file, gồm số 0 đầu và ô trống.
- **Importer.** Dùng `run_org_import`, đường thực thi của lệnh `kmg_import_org`. Tất cả dry-run đều có 0 câu lệnh ghi DB. Execute của mỗi mẫu minh họa dùng token của dry-run tương ứng. Lượt hai dry-run lại trước execute, có tổng 5 dòng bỏ qua và 0 dòng cập nhật. Tài khoản duyệt bổ nhiệm là fixture tổng hợp trong DB thử.
- **Dữ liệu đã lưu.** Tên tiếng Việt và emoji giữ nguyên. MSSV `000001`, SĐT `0900000001` và mã thành viên `000001` giữ số 0 đầu. Hồ sơ mới ở quyền MEMBER, chưa xác minh và dùng mật khẩu không khả dụng. Quan hệ Ban, kỹ năng tự khai, actor bổ nhiệm và mốc lịch sử được đọc lại. Mốc `2026-01-01T09:00:00+07:00` được lưu dưới dạng `2026-01-01T02:00:00+00:00` trong metadata. Kiểm tra khóa ngoại đạt.
- **Cấu hình.** Django system check có 0 vấn đề và kiểm tra migration không phát sinh thay đổi.

## Kiểm tra lại trước bàn giao nhánh

Trên MySQL 8.4.13 cách ly mới, chạy lại cả 10 workbook ở mốc nội dung `38f1914`. Kiểm tra import xác nhận năm mẫu trống có 0 dòng. Mỗi mẫu minh họa dự kiến tạo một dòng ở dry-run, tạo và đối soát đúng một dòng khi execute, rồi bỏ qua dòng đó với lần phê duyệt tiếp theo. Tổng cộng 5 dòng được ghi và đối soát, 5 dòng được bỏ qua khi chạy lại. Django system check đạt, migration drift bằng 0. Kiểm tra nội dung file xác nhận mẫu trống chỉ có header và mẫu minh họa khớp các fixture tổng hợp đã nghiệm thu.

## Lặp lại kiểm thử

Dùng MySQL 8.4 tạm riêng trên loopback với DB rỗng bắt đầu bằng `test_`. Đặt `KMG_TEST_DB_NAME` và `KMG_TEST_DB_TEST_NAME` cùng trỏ đến DB thử đã xác minh. Migrate và bootstrap trong cấu hình `config.settings_test`. Dry-run cả năm bản trống. Với bản minh họa, dùng thứ tự cơ cấu, thành viên, kỹ năng, bổ nhiệm, lịch sử. Duyệt và thực thi từng file bằng token của đúng dry-run, rồi lặp từng file bằng token mới. Bổ nhiệm cần tài khoản tổng hợp có quyền theo quy trình hiện hành. [Bộ workbook](README.md) · [Quy trình importer](../data_readiness/IMPORT_WORKFLOW.md)
