# Cloudflare và Windows

Giữ nguyên deployment/cloudflare, deployment/windows và docs/deployment của 6824e2c. URL được duyệt https://kmg-v73-staging.vudz.workers.dev chỉ phục vụ fixture phase01. Worker, readiness Tunnel và Waitress nội bộ trả 200. DNS, cấu hình Worker, origin thật, dịch vụ và lịch Windows giữ nguyên.

7/7 kiểm thử Node trong deployment/cloudflare/worker. Bao gồm query, multipart, cookie, redirect, HTTPS, loại header chuyển tiếp không tin cậy, lỗi ứng dụng, đứt kết nối khi ghi, JSON offline, HEAD và maintenance. Không gửi lại POST bị ngắt. Không xác nhận E2E Django thật qua mạng công khai.

Chrome truy cập GET /event/1?sample=original trong bảo trì staging nhận 503 và trang offline. Sau khôi phục fixture, GET /health/ nhận 200 rồi GET lại URL ban đầu nhận 200 với X-KMG-Fixture phase01. Chỉ ba GET, giữ query. Đã trả trạng thái online. Bằng chứng recovery.json và recovered-get.png ngoài Git. Kết quả 4G/5G xác nhận trước đây chỉ dành cho fixture.

Phiên, CSRF, tải tệp riêng, static và polling kiểm tra tách ở Django local. Chưa thử upload thật qua Cloudflare, timeout trên đường truyền vật lý hay khởi động lại máy. Một listener mỗi cổng 19873, 19874, 8080. Redis loopback. MySQL nghe wildcard cục bộ cần rà firewall trước khi công khai. Không định tuyến DB hoặc admin qua fixture.
