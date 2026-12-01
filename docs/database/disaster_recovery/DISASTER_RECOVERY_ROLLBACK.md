# Rollback quy trình DR

- Backup lỗi cần kiểm receipt và writer. Gói thiếu manifest hoặc trạng thái COMPLETE phải cách ly.
- Restore lỗi cần giữ đích, gói và receipt để điều tra. DDL MySQL đã nhập có thể persisted. Dùng project, DB, storage và receipt mới cho lần kế tiếp.
- Trước cutover, giữ nguồn và điều phối scheduler. Nếu đích lỗi sau cutover, quyết định tái định tuyến theo trạng thái ghi thực tế để bảo toàn giao dịch mới.
- Khi hoàn nguyên mã, revert commit DR trên nhánh được duyệt, chạy lại kiểm tra cách ly. Giữ công cụ v2 cạnh gói đã tạo. Gói v1 theo quy trình offline riêng.
