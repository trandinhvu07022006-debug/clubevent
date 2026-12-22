# Chi phí, tải và hạn mức

Tài khoản được chủ dự án xác nhận Workers Free và không yêu cầu thẻ. Phiên triển khai chỉ tạo tài nguyên staging miễn phí. Chưa đối soát hóa đơn toàn tài khoản. Workers VPC miễn phí trong beta; chính sách có thể thay đổi. Workers Free hiện có 100.000 request/ngày, 10 ms CPU/invocation, 128 MB RAM, 50 subrequest và 6 kết nối ra đồng thời trên mỗi invocation. Request body của tài khoản Free có giới hạn 100 MB; ngưỡng upload thực tế còn phụ thuộc Django/Waitress. Streaming không loại bỏ giới hạn của edge. [Giới hạn Workers](https://developers.cloudflare.com/workers/platform/limits/) · [Giá VPC](https://developers.cloudflare.com/workers-vpc/platform/pricing/)

Trang chủ cache lạnh trên Django staging gọi 27 request cùng origin, gồm 26 static. Trong một phút mở trang tin nhắn, Chromium gọi 17 request đồng bộ. Nếu toàn bộ đi qua Worker, 100 phiên mở trang lần đầu/ngày và 1.000 phút chat/ngày riêng hai phần này đã tương đương khoảng 19.700 request/ngày. Phải cộng các trang con, chatbot, upload, thông báo và thăm dò offline. Đây là kịch bản tính toán. Chưa có số liệu người dùng theo ngày hoặc analytics toàn tài khoản để dự báo sản lượng thực.

| Số client thử local | Trung bình (ms) | P50 (ms) | P95 (ms) |
|---:|---:|---:|---:|
| 1 | 28,3 | 30,1 | 37,5 |
| 5 | 73,3 | 72,1 | 94,2 |
| 10 | 115,4 | 129,5 | 159,4 |
| 20 | 237,8 | 274,1 | 308,1 |
| 50 | 737,8 | 749,0 | 1069,8 |

Mẫu ngắn trên GET trang chủ với Django/Waitress và DB giả lập. Mốc 50 là một đợt 50 yêu cầu đọc đồng thời. Khi mô phỏng tab ẩn trong 60 giây, số request chat là 0, sau khi hiển thị có một request trong 1,5 giây. Trong MySQL 8.4.13 riêng, CaptureQueriesContext đo được 11 truy vấn ở trang chủ, 41 ở trang đào tạo và 20 ở trang tin nhắn cho lần GET thử. Chưa đo thông lượng upload WAN hay tải ổn định dài hạn.

Cloudflare khuyến nghị workers.dev cho dự án cá nhân/hobby. Trước bán vé chính thức cần xác nhận quyền đại diện CLB, điều khoản và yêu cầu độ sẵn sàng. [workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/) · [Điều khoản](https://www.cloudflare.com/terms/)
