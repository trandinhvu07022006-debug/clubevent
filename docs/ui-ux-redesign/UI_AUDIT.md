# Kiểm tra giao diện trước thay đổi

Baseline `98bc2f0f7e2a44cb6e8d4d7f0500758c13d4f59a` được đối chiếu với GitHub trước khi tạo worktree riêng. Đã chạy 88 lượt xem trên dữ liệu QA, bao gồm 22 tổ hợp trang và vai trò, 390/1366 px và hai theme.

| Vai trò | Trang khảo sát | Quan sát ở baseline |
|---|---|---|
| Khách chưa đăng nhập | Trang giới thiệu, Sự kiện | Logo mở trang chủ nhưng menu chính thiếu mục Trang chủ. Hướng dẫn đã có nhóm riêng |
| Ứng viên | Tổng quan, Vé | Sidebar desktop 7 liên kết. Vé và lịch cũng xuất hiện trong nội dung Tổng quan |
| Thành viên | Tổng quan, Workspace, Bảng tin, Đào tạo, AI, Tin nhắn | Sidebar 11 liên kết. Chuông có lối truy cập lặp trong sidebar. Số liệu cá nhân chiếm 4 ô ở đầu trang |
| Trưởng ban | Công việc | Điều hướng chứa cả mục thao tác cá nhân lẫn nghiệp vụ của Ban. Bộ lọc và thao tác theo ngữ cảnh cần giữ |
| Phó ban được ủy quyền | Workspace | Điều hướng điều hành và quyền theo Ban khác quyền nhận xét hoặc quản trị toàn CLB |
| Chủ nhiệm | Tổng quan, Tài chính, Quản trị | Sidebar 16 liên kết. Nhiều chỉ số đồng thời trong Tổng quan tổ chức |
| Cố vấn | Tài chính | Có lối xem tài chính theo quyền hiện tại. Biểu mẫu tạo giao dịch phải tiếp tục ẩn và bị kiểm tra ở server |
| Admin | Studio, Tổng quan nghiên cứu, CV, WAV, Dataset, Synthetic | Sidebar 18 liên kết. Studio giới thiệu dài, hai lối vào demo và CV, nhiều nút kiểm định nằm cùng cấp. Research có breadcrumb và các nút lặp nav phụ |

- **Thứ bậc.** Badge phù hợp với thông báo, hàng chờ và trạng thái thực nghiệm. Badge vai trò lặp lại ở đầu trang, tiêu đề nghiên cứu lớn và các thẻ giới thiệu dài lấn vùng đọc kết quả.
- **Mobile.** Điều hướng chính nằm trong offcanvas nên cần mở menu để đổi vùng. Các bảng chuyên sâu đã có vùng cuộn riêng ở nhiều trang và cần giữ. Lượt khảo sát trước sửa có 0 quan sát tràn ngang.
- **Phong cách.** Shell dùng logo KMG, KMG Soft Icons, Bootstrap Icons self-hosted, font Be Vietnam Pro và vỏ sidebar có nền. Giao diện research có gradient riêng, nút và màu nhấn khác nhịp nền ứng dụng.
- **CSS.** Màu nền, chữ, viền và bán kính định nghĩa trùng trong `tokens.css` và `app.css`. Luật sidebar lặp trong `sidebar.css` và `app.css`. Một số quy tắc tối đã dựa trên token, một số ghi màu trực tiếp.
- **Quyền.** Lối vào Studio cũ dùng vai trò Trưởng BTC. Backend dùng quyền duyệt sự kiện hoặc quản lý tài liệu mật. Ứng viên, thành viên và cố vấn bị từ chối tại URL nghiên cứu. Khách chưa đăng nhập được chuyển đến trang đăng nhập.

Ảnh trước thay đổi dùng fixture QA đã có, chụp trước từ worktree baseline riêng. [Ảnh và phép đo](BEFORE_AFTER.md)
