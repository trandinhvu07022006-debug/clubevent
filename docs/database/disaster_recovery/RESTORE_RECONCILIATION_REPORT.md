# Đối soát dữ liệu sau phục hồi

Trước xuất, công cụ kiểm bảng KMG, InnoDB, utf8mb4, migration của ứng dụng và tất cả FK. Mỗi bảng được băm theo PK, với dữ liệu tuần tự hóa có kiểu và phân khung độ dài. DDL được băm sau chuẩn hóa bộ đếm AUTO_INCREMENT. Manifest giữ số dòng, SHA-256 nội dung và DDL từng bảng.

Tệp được kiểm theo đường dẫn từ bản ghi, cây tệp và hash. DB và tệp đích được đọc lại sau import. Khác biệt nội dung, schema, FK, tham chiếu hay băm tệp làm restore thất bại. Chỉ bắt đầu kiểm thử ứng dụng trên đích cách ly sau RECONCILED.

Standalone đối chiếu tài khoản và mật khẩu tổng hợp, tư cách Ban, bổ nhiệm, quyền VIEW, vé theo trạng thái, điểm danh và tổng sổ cái. Thử đọc Media có liên kết, Vault, giải mã tin nhắn lịch sử, xác minh chữ ký chứng nhận, Django check, migrate --check, sự kiện công khai và Workspace. Compose thử tham chiếu tệp, tin nhắn, chữ ký, migration, health qua Nginx và UAT công khai.

Standalone smoke, medium và full đạt **112/112 bảng**, 255 FK, 5 liên kết tệp và **0 sai lệch** về số dòng, SHA-256 nội dung, DDL và cây file trước UAT. Compose canary đạt 112/112 bảng, 255 FK và 2 liên kết tệp. Kết quả runtime đạt ở cả hai môi trường. Gói dữ liệu và fingerprint khóa bảo quản ngoài hồ sơ. [Mốc và thời lượng](RPO_RTO_DRILL_REPORT.md)
