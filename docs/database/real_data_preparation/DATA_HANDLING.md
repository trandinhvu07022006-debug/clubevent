# Mức độ nhạy cảm, lưu trữ và quyền truy cập

Áp dụng quy tắc của mức cao nhất nếu nguồn chứa nhiều nhóm dữ liệu. Đây là quy định bàn giao cho giai đoạn chuẩn bị. Chủ dự án xác nhận người được nhận, người được duyệt, kho sử dụng và kỳ hạn lưu trước khi tiếp nhận.

| Mức | Ví dụ | Vị trí lưu và người được truy cập |
|---|---|---|
| Công khai đã duyệt | Tên sự kiện, hạng vé công bố, danh sách cán bộ đã được duyệt công khai | Thư mục nghiệp vụ đã duyệt. Đầu mối Truyền thông hoặc Sự kiện duyệt bản công bố. |
| Nội bộ | Mã Ban, danh mục kỹ năng, mã tham chiếu, tài liệu thứ tự nhập | Kho nội bộ giới hạn theo nhóm công việc. Đầu mối nguồn có quyền sửa và người kiểm tra có quyền đọc. |
| Cá nhân | Họ tên, username, email, SĐT, MSSV, mã thành viên và ghi chú gắn với người | Kho nội bộ hạn chế theo lô. Đầu mối Nhân sự, người kiểm tra được chỉ định và người vận hành importer chỉ có quyền theo nhiệm vụ. |
| Hạn chế đặc biệt | Hồ sơ bổ nhiệm, quyền/ACL, lịch sử kỷ luật, tài chính, đánh giá, tài liệu Vault, nội dung riêng | Kho hạn chế riêng theo nghiệp vụ. Cấp quyền đích danh, ghi lại lượt cấp/thu hồi và tách người cung cấp, người xử lý với người phê duyệt. |
| Bí mật hệ thống hoặc loại trừ | Mật khẩu, OTP, token, session, khóa, backup, mã vé riêng, dữ liệu mã hóa và gói xuất xác thực | Giữ theo quy trình quản trị/quyền hiện hành ngoài bộ Excel. |

- **Tiếp nhận.** Dùng kênh truyền được Chủ dự án duyệt và kho có mã hóa cùng kiểm soát truy cập. Giữ bản gốc chỉ đọc, tạo bản làm việc theo phiên bản. Giới hạn quyền xem theo lô, không để liên kết công khai hoặc chuyển qua kênh cá nhân.
- **Xử lý.** Người phụ trách nguồn và người phê duyệt kiểm tra đúng mục đích. Người vận hành chỉ xử lý số trường tối thiểu. Log kiểm tra giữ số dòng, trường, mã lỗi và số tổng hợp. Chỉ đưa workbook trống, minh họa tổng hợp và hồ sơ kỹ thuật đã loại PII lên GitHub.
- **Kết thúc.** Chốt thời hạn lưu theo mục đích và phê duyệt của Chủ dự án trước khi nhận. Khi hết hạn, thu hồi quyền theo lô và xóa các bản làm việc theo quy trình kho. Giữ quyết định phê duyệt và báo cáo đối soát đã khử PII trong kho được duyệt.
- **Thẩm quyền đặc biệt.** Chức vụ, quyền, xác minh kỹ năng, tài chính và ACL dùng kiểm tra nghiệp vụ hiện hữu. Giao dịch tài chính cần maker và checker độc lập. Người chuẩn bị file không tự cấp quyền hoặc phê duyệt.
