# Quy tắc chất lượng dữ liệu

| Kiểm tra | Điều kiện đạt | Kiểm chứng |
|---|---|---|
| Cấu trúc file | Header duy nhất và được nhận diện. XLSX có một sheet và ô định danh/ngày lưu dạng text. | Parser kiểm tra cả CSV UTF-8 BOM và XLSX. |
| Trường bắt buộc và kiểu | Giá trị đúng độ dài, enum, ngày ISO 8601 và kiểu theo hợp đồng. | Kiểm tra theo từng dòng trước khi lập kế hoạch. |
| Unique và định danh | Khóa nghiệp vụ không trùng trong lô. Tra cứu chỉ trả một đích đã xác minh. | Natural key, chuẩn hóa email và SĐT, kiểm tra unique tại MySQL. |
| Khóa ngoại | Quan hệ tới đúng bảng canonical và không có bản ghi mồ côi. | Validation trước ghi, ràng buộc database và diễn tập đối soát. |
| Quyền | Thành viên mới dùng unusable password, trạng thái chờ xác minh và role MEMBER. Bổ nhiệm dùng dịch vụ có người phê duyệt đã xác thực. | Test quyền, mô phỏng người dùng mơ hồ, kiểm tra hồ sơ hiện hữu. |
| Tài chính | Maker và Checker độc lập. Tổng thu, chi, điều chỉnh và số dư khớp nhật ký xác nhận. | Đọc sổ cái và tính lại độc lập trong diễn tập. |
| Tệp | Tham chiếu có mặt, SHA-256 bản Vault khớp và ACL cho phép đúng người. | Kiểm tra storage và quyền đọc trong diễn tập. |
| Toàn vẹn lô | Lỗi nghiêm trọng làm lô bị từ chối hoặc rollback. Import lại hợp lệ đưa ra kết quả bỏ qua. | Test lỗi sau ghi, test lại trên MySQL. |

Báo cáo dòng dùng `row`, `field` và `code`. Dữ liệu nguồn chưa cung cấp hoặc chưa duyệt được đánh dấu `AWAITING_DATA`. [Hợp đồng dữ liệu](OPERATIONAL_DATA_CONTRACT.md)
