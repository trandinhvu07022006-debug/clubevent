# HTTPS cho staging

Trình duyệt → Worker trên workers.dev → VPC Service HTTP cố định → named Tunnel → cloudflared → fixture ở 127.0.0.1:19873. Cổng quản lý connector 19874 chỉ nghe loopback. App thử nghiệm không truy cập cấu hình, database, hệ thống tệp hay origin khác. Trang web thật tiếp tục chạy riêng ở 8080.

Worker dùng tên công khai đã xác minh làm Host. Đích kết nối được ràng buộc ở VPC Service. Giữ nguyên method, path, query, body dạng stream và header nghiệp vụ. Redirect được xử lý thủ công. Location cùng host được chuẩn hóa sang HTTPS. Redirect khác host đang bị chặn và cần được kiểm tra theo từng tích hợp trước cutover. Cache-Control trả private, no-store kể cả với static trong đợt thử này.

Tài khoản xác nhận Workers Free, chưa cần thẻ. Phương án dùng workers.dev, không mua domain. VPC hiện miễn phí trong beta. Nếu điều kiện thay đổi, chủ dự án quyết định tiếp tục trên tên miền mình có quyền dùng hay dừng. [VPC Service](https://developers.cloudflare.com/workers-vpc/configuration/vpc-services/) · [Binding API](https://developers.cloudflare.com/workers-vpc/api/) · [workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/)