# KMG WEB V7.3.5.1 · trình diễn ngày 30/12/2026

## Bắt đầu trên laptop

Mở `deployment/presentation/open-demo.cmd`. Launcher dùng Chrome với hồ sơ demo riêng, chỉ ghim chứng thư localhost cho hồ sơ này. Không cần cài chứng thư vào Windows. Trang mở đầu là **https://localhost:18451/demo/**. Chứng thư tự ký có thời hạn 14 ngày kể từ lúc chuẩn bị. Nếu chuyển sang trình duyệt hoặc máy khác, xác minh chứng thư trước khi sử dụng.

Để xem tài khoản trên màn hình riêng, chạy `powershell -NoProfile -ExecutionPolicy Bypass -File deployment/presentation/Demo.ps1 accounts`. Đóng Notepad trước khi chia sẻ màn hình. Mỗi vai có mật khẩu ngẫu nhiên riêng. Sau mỗi vai, dùng cửa sổ mới hoặc đăng xuất. Tài khoản ngoài năm vai trình diễn đã bị vô hiệu hóa mật khẩu.

## Kịch bản báo cáo

1. Mở trang demo. Giới thiệu dữ liệu tổng hợp và phạm vi chỉ đọc.
2. Đăng nhập thành viên, mở Tổng quan, Workspace, Sự kiện, Vé của tôi. Từ trang demo có thể mở trực tiếp đào tạo, tin nhắn hoặc casting. Dùng Back để quay lại. Link ngoài danh sách trình diễn có thể trả 403.
3. Đăng nhập Chủ nhiệm trong phiên riêng. Mở Quản trị câu lạc bộ và Tài chính. Đối chiếu với kết quả của thành viên ở cùng URL. Dữ liệu tài chính minh họa, không thực hiện thu tiền.
4. Dùng Cố vấn để mở Giám sát. Trưởng ban và ứng viên có phạm vi riêng. Chỉ giới thiệu các trang ghi trong bằng chứng kiểm thử cho từng vai.
5. Mở Tra cứu kho tri thức. Nhập từ khóa riêng, xem kết quả truy xuất theo quyền. Đây là truy vấn thật trên kho demo; giao diện không gọi mô hình sinh, không điền câu trả lời mẫu. Khi không có nguồn phù hợp, trang báo không có kết quả.
6. Trình diễn mobile bằng viewport đã kiểm tra; điện thoại thật cần nghiệm thu sau khi có hostname HTTPS. Nếu mất Internet hoặc Tunnel lỗi, quay lại launcher trên laptop.

## Backup và reset

Chạy `Demo.ps1 stop` để dừng hai tiến trình web demo theo PID và chủ sở hữu. Chạy `Demo.ps1 backup` để chụp schema trình diễn lúc dừng ghi. Chạy `Demo.ps1 reset` để nạp snapshot vào **schema mới**, kiểm SHA-256 và đối soát số hàng từng bảng trước khi đổi con trỏ. Phiên đăng nhập cũ bị xóa trên bản mới. Sau đó chạy `Demo.ps1 start` hoặc mở launcher. Lệnh stop giữ hai dịch vụ dữ liệu cục bộ ở trạng thái sẵn sàng. Dump SQL và mật khẩu nằm ngoài Git trong thư mục riêng của người dùng Windows. Không chạy setup lần hai trên thư mục đã có.

## Điều kiện mở demo qua Cloudflare

Tên dự kiến `kmg-presentation-v7351.vudz.workers.dev`. Dùng Worker, Tunnel và VPC Service dành riêng cho demo; origin **http://127.0.0.1:19851**. Không trỏ Tunnel vào 8080, MySQL hoặc Redis. Template nằm ở `deployment/cloudflare/worker/wrangler.presentation.jsonc.example`. Điền service ID thực sau khi được duyệt. Mặc định chỉ trình diễn cho người đã được mời; cấu hình kiểm soát truy cập của Cloudflare phải được xác minh trước khi chia sẻ URL. Dừng nếu cần thẻ hoặc phát sinh phí.

Sau khi được duyệt, kiểm tra bên ngoài qua mạng di động: khách chưa được mời bị chặn, người được mời vào demo, cookie Secure, đăng nhập từng vai, quyền tài chính/quản trị, 403 với upload và webhook, lỗi offline khi origin dừng, phục hồi bằng GET mới. Thu hồi truy cập bằng cách ngắt tuyến và connector demo rồi xóa tài nguyên riêng nếu được duyệt. Không tái sử dụng hoặc đổi binding production.

## Backlog sau báo cáo

Pillow CVE-2026-137940 tiếp tục chặn production. Bản trình diễn chặn thao tác tải tệp và các endpoint xử lý ảnh, admin, webhook, thanh toán, ghi dữ liệu nghiệp vụ và chat AI. Kiểm tra đường dẫn mới trước khi mở rộng danh sách. Production vẫn chờ khắc phục dependency, gate AI 411, dữ liệu lịch sử, CI đúng SHA, UAT thiết bị và diễn tập DR.
