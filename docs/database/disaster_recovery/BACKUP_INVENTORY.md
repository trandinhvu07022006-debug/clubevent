# Kiểm kê dữ liệu phục hồi

| Thành phần | Artifact và cách kiểm chứng |
|---|---|
| 112 bảng MySQL 8.4 | database.sql xuất DDL và nội dung InnoDB utf8mb4. Đối chiếu danh mục, migration, PK, DDL và SHA-256 nội dung từng bảng. |
| Tài khoản, quyền, Ban, chức vụ, ACL | MySQL giữ cả quan hệ M2M và lịch sử. Kiểm tra FK rồi thử lại tư cách Ban, bổ nhiệm và tập tài liệu VIEW. |
| Vé, đăng ký, điểm danh và sổ cái | MySQL. Drill so sánh vé theo trạng thái, điểm danh, số phiếu và tổng tiền theo trạng thái và loại. |
| Media công khai | media.tar.gz giữ ảnh đại diện, sự kiện, chức vụ và tệp khác dưới thư mục. |
| Private Vault | private_vault.tar.gz giữ phiên bản tài liệu, chứng từ, chi phí cũ, đề xuất, bài nộp, mạng xã hội và đính kèm chat. Chứng từ và tài liệu có checksum lưu trong DB được so với nội dung tệp. |
| Tin nhắn mã hóa | Ciphertext, IV và DEK đã bọc nằm trong MySQL. CHAT_MASTER_KEK gốc mở lại tin cũ. |
| Chứng nhận | Vé đã check-in và sự kiện đã hoàn thành nằm trong DB. CERT_SIGNING_KEY xác minh chữ ký cũ. PDF sinh theo yêu cầu có thể tạo lại. |
| Phiên bản, schema và cấu hình | Manifest ghi fingerprint mã Python và migration. Compose ghi thêm ID image. Lưu checkout/image và mẫu cấu hình đã duyệt. Cấu hình bí mật bảo quản riêng. |
| Ba khóa gốc | SECRET_KEY, CERT_SIGNING_KEY và CHAT_MASTER_KEK lưu độc lập trong kho bí mật. Manifest giữ fingerprint. |

Redis, cache, static có thể build lại và runtime log nằm ngoài gói. Bản ghi audit và lịch sử migration trong DB thuộc gói. Bảng phiên Django được xuất cùng schema, với thời hạn như tại recovery point. View, routine, trigger và event ngoài schema KMG cần phân tích riêng trước khi hỗ trợ. [Danh mục bảng](../data_readiness/data_source_manifest.json)

Trình đối soát đọc server và hai thư mục thật, kiểm tra đường dẫn của 10 trường tệp. Archive được giải nén để kiểm cấu trúc và tập băm độc lập. [Đối soát](RESTORE_RECONCILIATION_REPORT.md)
