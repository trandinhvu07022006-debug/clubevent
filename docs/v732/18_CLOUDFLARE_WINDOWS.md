# Cloudflare và Windows

Đối chiếu deployment/cloudflare và deployment/windows với baseline. Fixture public hiện có là `https://kmg-v73-staging.vudz.workers.dev`, origin thử chỉ nghe 127.0.0.1:19873. Test Worker bằng Node đạt 7/7, gồm multipart tổng hợp, session cookie, redirect, HTTPS, loại header chuyển tiếp đến từ client, lỗi ứng dụng, trang offline và ngắt kết nối khi ghi.

Ngày 23/12/2026 đã dùng script Windows của chính fixture. Ban đầu GET trả 503. Sau khi mở fixture, cùng URL trả 200 và header x-kmg-fixture=phase01. Trong diễn tập trình duyệt, GET /event/1?sample=v732 ở chế độ bảo trì trả 503. Khi phục hồi, trang gọi health rồi tự mở đúng URL mang query cũ. Chrome ghi đúng 3 GET, không có POST. Kết thúc thử, fixture và connector được dừng về trạng thái ban đầu. Chỉ fixture này đi qua Tunnel.

QA chứa dữ liệu tổng hợp chạy trên 19832. CSRF, session, chat polling, upload và static được thử nội bộ. Chưa thử E2E toàn bộ Django qua Cloudflare. Rehearsal dữ liệu clone chỉ ở loopback. Windows vẫn giữ task KMG-Production-web, chưa kiểm thử cold boot sau khi đăng nhập hoặc trước đăng nhập cho release mới. [Test proxy](../../deployment/cloudflare/worker/tests/proxy.mjs)
