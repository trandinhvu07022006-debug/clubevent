# Kiến trúc triển khai

![Triển khai](uml/svg/deployment.svg)

Trên máy của chủ dự án có ba bản tách rời. Mỗi bản có cổng, cơ sở dữ liệu, thư mục tệp và bí mật riêng.

| | V7.3.6.9 trình diễn an toàn | V8 trình diễn | Bản dùng thật |
|---|---|---|---|
| Mã nguồn | `release/kmg-v7369-presentation-safe` | `feature/kmg-v8-system-consolidation` | Không đổi trong đợt này |
| Truy cập | `https://kmg.vudz.workers.dev` | `http://localhost:18800` | Riêng |
| MySQL | cổng 18951 | cổng 18980 | dịch vụ MySQL của máy |
| Redis | riêng | cổng 18970 | riêng |
| Dữ liệu | mẫu | mẫu, đặt lại được | thật |

Bản V8 có thêm hồ sơ tập dượt ở cổng 18801, 18981, 18971 để thử sao lưu, khôi phục và kiểm thử trình duyệt mà không đụng bản sắp trình bày.

## Bản V8 trình diễn

- Thư mục riêng: `%LOCALAPPDATA%\KMG\demo-v800`, chỉ tài khoản Windows hiện tại và hệ thống đọc được.
- Tiến trình: Waitress (12 luồng, tối đa 450 kết nối), MySQL, Redis, bộ chạy định kỳ. Tất cả chỉ nghe ở `127.0.0.1`.
- Tài khoản MySQL của trang web chỉ có quyền đọc, thêm, sửa, xoá dòng; tạo bảng dùng tài khoản khác.
- Thư gửi đi lưu thành tệp, xem bằng `HOP_THU_KMG_DEMO.bat`. Muốn gửi thật, chủ dự án tự tạo `mail.json` trong thư mục riêng.
- Mã QR chuyển khoản dùng mã ngân hàng `000000` không tồn tại nên không ai chuyển nhầm tiền.
- KMG AI chạy trên máy, không gọi dịch vụ tính phí.

## Đường công khai

Worker của Cloudflare chỉ chuyển tiếp những đường dẫn có trong danh sách `deployment/access_c/routes.json`, qua Tunnel về máy. Hiện Worker trỏ về V7.3.6.9. V8 chưa được đưa lên đường công khai; các bước nằm trong [RELEASE_AND_ROLLBACK_GUIDE.md](RELEASE_AND_ROLLBACK_GUIDE.md).

## Phần cứng và chi phí

Một máy Windows 10, MySQL 8.4, Python và Redis. Cloudflare dùng gói miễn phí. Không có chi phí phát sinh.

## Giới hạn

- Máy tắt hoặc mất mạng thì đường công khai ngừng. Bản localhost vẫn chạy khi không có Internet.
- Một máy chủ, không có dự phòng nóng. Phù hợp CLB vài trăm người, không phù hợp dịch vụ cần chạy liên tục.
