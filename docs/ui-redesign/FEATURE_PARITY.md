# Đối chiếu chức năng trước và sau thiết kế

Đối chiếu theo [Function Catalog](../final_report/FUNCTION_CATALOG.md), [Product Architecture](../PRODUCT_ARCHITECTURE.md), URL và guard ở backend. Những điểm vào dưới đây giữ route hiện có. Việc ẩn mục nội bộ vẫn dựa vào quyền hiện hành.

| Nhóm chức năng | Điểm vào | Quyền | Vị trí trước → sau | Bằng chứng |
|---|---|---|---|---|
| Đăng nhập, đăng ký, hồ sơ, đổi mật khẩu, phiên | `/taikhoan/dangnhap/`, `/taikhoan/dangky/`, `/taikhoan/hoso/` | Form công khai hoặc phiên xác thực tương ứng | Menu trên → menu trên và dock theo trạng thái; hồ sơ vẫn trong menu tài khoản | Chromium và Django `pages` |
| Tổng quan, sự kiện, lịch | `/tong-quan/`, `/sukien/`, `/lich/` | Tổng quan cần đăng nhập; sự kiện công khai theo phạm vi | Rail/menu → dock, rail, lối tắt ngay trang chủ | 14 viewport, hai theme cho các route trọng tâm |
| Bán vé, QR và check-in | `/ve/cua-toi/`, chi tiết show, route check-in theo sự kiện | Xác thực và quyền sở hữu/vai trò BTC | Vé dưới nhóm Sự kiện → nút riêng ở rail và trang chủ; QR/check-in vẫn theo show | Django `registrations`, trang vé Chromium |
| Thành viên, Ban, thế hệ, hỗ trợ và quản trị | `/workspace/`, `/workspace/quan-tri/`, `/taikhoan/quanly/` | PermissionEngine và quyền theo đối tượng | Nhóm Không gian/Quản lý → giữ nhóm; Workspace thêm lối tắt | Chromium khách, thành viên, quản trị; hồi quy quyền |
| Bảng tin, phạm vi, bình luận và cảm xúc | `/workspace/mang-xa-hoi/`, bài chi tiết | Thành viên và quyền theo bài/Ban | Bảng tin ở rail → Cộng đồng; cột trợ giúp gọn; phản hồi ngay trên bài | Chromium double click, POST, reload và lỗi mạng; Django `social` |
| Tin nhắn và thông báo | `/workspace/tin-nhan/`, `/thongbao/` | Thành viên hội thoại; thông báo theo tài khoản | Icon header giữ nguyên, thêm thông báo vào dock; tin nhắn có trạng thái gửi | Chromium gửi thật trên DB cách ly, lỗi mạng giữ bản nháp |
| Lịch tập, đào tạo, âm nhạc | `/workspace/dao-tao/`, `/workspace/nhac/` | Thành viên và quy tắc quyền theo đối tượng | Nhóm Đào tạo và Âm nhạc giữ nguyên; Góc âm nhạc ở lối tắt cá nhân | Chromium trang đào tạo, test nghiệp vụ liên quan |
| Công việc, Workspace, tài liệu và đề xuất | `/workspace/`, `/workspace/tai-lieu/`, `/workspace/de-xuat/` | Theo thành viên và phạm vi công việc | Nút Workspace và nhóm cũ; Kanban giữ API và âm xác nhận sau lưu | Chromium Workspace; kiểm thử quyền |
| Tuyển thành viên và casting | `/tuyen-thanh-vien/` và các màn hồ sơ/vòng liên quan | Mở phần giới thiệu; nộp/duyệt theo quyền | Liên kết tuyển ở trang chủ, menu trên và nhóm nội bộ | Chromium công khai; giữ route và form |
| Đánh giá, vinh danh, tài chính và báo cáo | `evaluations:hub`, `evaluations:analytics`, `/workspace/tai-chinh/`, dashboard sự kiện | Theo cấp duyệt, quyền dữ liệu và scope | Giữ lối vào nhóm Quản lý; vinh danh có hiệu ứng sau xác nhận | Django `evaluations` và kiểm thử quyền; Chromium tài chính |
| AI, kho tri thức, Music Coach, nghiên cứu | `/troly/`, `/troly/huan-luyen/`, `/troly/music-coach/` | AI công khai theo scope, Studio theo quyền, Music Coach theo flag và xác thực | AI vào dock; tab Phòng luyện đàn và Studio giữ theo guard | Chromium SSE mock, Studio 403/200 và trang Music Coach |
| Quản trị, CSRF, phiên, luồng định kỳ | URL admin/Django và API hiện có | Xác thực và backend bảo vệ | Vị trí giữ nguyên; frontend dùng form POST hiện có với CSRF | Hồi quy máy chủ, ACL và request lỗi cách ly |

Vé, thông báo, KMG AI và hồ sơ có đường trực tiếp hơn. Không có bằng chứng route nghiệp vụ từng bị mất hoàn toàn trong các màn hình audit. Tài khoản không đủ quyền vẫn bị ẩn lối nội bộ và bị backend từ chối khi truy cập trực tiếp. Các thao tác quản trị chuyên sâu, kịch bản camera thật và UAT dữ liệu nghiệp vụ chưa được xác nhận bằng ảnh.
