# Kiểm toán an toàn backup và restore

| Vấn đề baseline | Quy tắc gói v2 |
|---|---|
| DR-01 snapshot DB có thể lệch hai cây tệp | Standalone xác minh writer, dừng writer và giữ read lock MySQL trong capture. Compose xác minh volume, dừng writer, từ chối khi migrate đang chạy, yêu cầu xác nhận writer ngoài stack, đối chiếu DB–tệp trước/sau. Cả hai khôi phục và kiểm tra trạng thái writer cũ. |
| DR-02 fingerprint trống được bỏ qua | Ba khóa bắt buộc độc lập và có ít nhất 32 ký tự. Restore kiểm tra ba fingerprint trước ghi. |
| DR-03 tự tạo thư mục nguồn rỗng | Standalone chỉ nhận hai thư mục thật tại layout đã cấu hình, đọc được và độc lập với output. Compose yêu cầu mount đúng và volume vật lý tồn tại, đúng nhãn project. |
| Gói dở và gói tốt khó phân biệt | Thư mục output mới có backup-state.json. Manifest publish sau capture, đối soát và khôi phục writer. Restore yêu cầu COMPLETE. |
| Đích sai hoặc đích thất bại bị dùng lại | Kiểm tra tên và xác nhận cách ly, UUID khác nguồn, DB và storage trống, quyền, dung lượng và phiên bản. Lỗi giữ receipt và đích cách ly. |
| Archive nguy hiểm | Duyệt archive trước ghi, từ chối traversal, tên thiết bị Windows, xung đột đường dẫn, symlink, junction, hardlink và tệp đặc biệt. |

SHA-256 phát hiện sai khác với manifest. Xác thực nguồn gốc và mã hóa có xác thực thuộc kho lưu giữ. Dùng gói từ nguồn tin cậy và giữ gói chỉ đọc xuyên suốt restore. Bảo quản khóa mã hóa kho tách biệt với ba khóa ứng dụng.

Gói v1 bị từ chối. Bảo toàn gói v1 và tạo bản v2 từ nguồn đã xác minh. Nếu v1 là bản cuối, người phụ trách phê duyệt quy trình offline riêng có đối soát, thay vì sửa manifest để ép qua cổng.

Standalone dùng MySQL loopback với quyền read lock đã được duyệt. Read lock ảnh hưởng ghi toàn instance. Adapter vận hành phải kiểm kê đủ writer DB/tệp và có timeout cho từng lệnh. Diễn tập chỉ dùng quyền trên server tạm. [MySQL FLUSH](https://dev.mysql.com/doc/refman/8.4/en/flush.html) · [MySQL mysqldump](https://dev.mysql.com/doc/refman/8.4/en/mysqldump.html)

Cùng một instance MySQL standalone chỉ phục vụ một tác vụ DR của công cụ tại một thời điểm. Compose dùng khóa cục bộ theo project và tài khoản vận hành. Trong cửa sổ DR, điều phối tác vụ ngoài tiến trình theo runbook. [MySQL GET_LOCK](https://dev.mysql.com/doc/refman/8.4/en/locking-functions.html)
