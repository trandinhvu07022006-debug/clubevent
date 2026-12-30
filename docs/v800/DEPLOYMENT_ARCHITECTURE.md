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

Bản V8 có thêm ba hồ sơ cùng mã nguồn, mỗi hồ sơ có thư mục, cơ sở dữ liệu và mật khẩu riêng:

| Hồ sơ | Cổng web, MySQL, Redis | Dùng để |
|---|---|---|
| Tập dượt | 18801, 18981, 18971 | Thử sao lưu, khôi phục và kiểm thử trình duyệt mà không đụng bản sắp trình bày |
| Trên Internet | 18802, 18982, 18972 | Phục vụ `https://kmg-v8.vudz.workers.dev`. Người lạ thao tác không ảnh hưởng bản localhost |
| CLB | 18803, 18983, 18973 | Danh sách thành viên thật (họ tên và Ban). Không có dữ liệu mẫu, không có lệnh đặt lại, không mở ra Internet |

## Nơi lưu trên máy

Mọi thứ của dự án nằm ở ổ D. Mã nguồn ở `D:\clubevent`. Dữ liệu chạy ở `D:\KMG`, chỉ tài khoản Windows của chủ máy và hệ thống đọc được, tách khỏi mã nguồn để không lọt vào Git:

| Trong `D:\KMG` | Chứa |
|---|---|
| `demo-v800`, `demo-v800-rehearsal`, `demo-v800-online`, `clb-v800` | Bốn hồ sơ V8: cơ sở dữ liệu, tệp đính kèm, bản sao lưu, mật khẩu |
| `demo-v800-python`, `tools` | Thư viện Python, Redis, mô hình tìm bàn tay |
| `presentation-v7351`, `full-demo-*` | Dữ liệu bản V7.3.6 |
| `tmp` | Tệp tạm khi chạy và khi kiểm thử |
| `production-windows`, `mysql84` | Trang dùng thật (cổng 8080) và dữ liệu dịch vụ MySQL84 |

Nơi lưu do `deployment/v800/runtime.py` quyết định: thư mục `KMG` ở gốc ổ đĩa chứa mã nguồn. Trên ổ C chỉ còn các chương trình cài sẵn (Python, MySQL Server, Chrome) và bản sao cũ của trang dùng thật cùng dữ liệu MySQL84, không còn được dùng.

Trang dùng thật và dữ liệu MySQL84 chuyển sang ổ D ngày 30/12/2026 bằng `D:\KMG\CHUYEN_BAN_CHINH_THUC_SANG_D.bat`, do chủ máy chạy: 524 tệp dữ liệu khớp SHA-256, 348 bảng khớp số dòng và mã kiểm. Chạy lại tệp đó và gõ `XOA` để xóa bản sao cũ ở ổ C; nó chỉ xóa những tệp đã chép và chưa đổi.

## Bản V8 trình diễn

- Thư mục riêng: `D:\KMG\demo-v800`, chỉ tài khoản Windows hiện tại và hệ thống đọc được.
- Tiến trình: Waitress (12 luồng, tối đa 450 kết nối), MySQL, Redis, bộ chạy định kỳ. Tất cả chỉ nghe ở `127.0.0.1`.
- Tài khoản MySQL của trang web chỉ có quyền đọc, thêm, sửa, xoá dòng; tạo bảng dùng tài khoản khác.
- Thư: `CAI_THU_THAT.bat` hỏi địa chỉ Gmail và mật khẩu ứng dụng, đăng nhập thử, gửi một thư thử rồi mới ghi `mail.json` vào thư mục riêng của bản trên máy và bản Internet. Thêm `--off` để tắt và xóa mật khẩu. Tệp này nằm ngoài Git và không vào bản sao lưu.
- Khi có `mail.json`, OTP, liên kết đặt lại mật khẩu và thông báo gửi tới địa chỉ thật. Địa chỉ mẫu (`.invalid`, `.test`, `example.com`) luôn vào hộp thư nội bộ. Bản trên máy giữ thêm bản lưu và vẫn chạy khi mất mạng; bản Internet không lưu mã và báo lỗi khi không gửi được.
- Trần số thư của mỗi bản: 60 thư mỗi giờ, 300 mỗi ngày; mỗi địa chỉ nhận 10 thư mỗi giờ, 30 mỗi ngày. Không có `mail.json` thì mọi thư lưu thành tệp, xem bằng `HOP_THU_KMG_DEMO.bat`.
- Mã QR chuyển khoản đọc từ `D:\KMG\payment-recipient.json`, tệp riêng ngoài Git. Chỉ dùng khi `owner_verified` là `true`; thiếu tệp hoặc chưa xác nhận thì trang ẩn mã QR. Đây là tài khoản thật: tiền chuyển vào là tiền thật dù sự kiện là dữ liệu mẫu. Bản diễn tập và kiểm thử luôn dùng ngân hàng `000000` không tồn tại.
- Music Coach trực tiếp cần bốn tệp ở `D:\KMG\tools\coach-live` (xem [MUSIC_COACH_ARCHITECTURE.md](MUSIC_COACH_ARCHITECTURE.md)). Thiếu một tệp thì chế độ này tự tắt.
- KMG AI chạy trên máy, không gọi dịch vụ tính phí.

## Đường công khai

Hai địa chỉ, hai Worker, dùng chung một Tunnel về máy này:

| Địa chỉ | Worker | Bản | Mở bằng |
|---|---|---|---|
| `https://kmg-v8.vudz.workers.dev` | `kmg-v8`, mã ở `deployment/v800/edge/worker.mjs` | V8 | `START_KMG_ONLINE.bat` |
| `https://kmg.vudz.workers.dev` | `kmg`, mã ở `deployment/access_c/worker.mjs` | V7.3.6 | `START_KMG_LINK_CU.bat` |

Bản V8 trên Internet siết thêm so với bản localhost:

- Chỉ HTTPS. Cookie có tiền tố `__Host-`. Worker chỉ chuyển cookie và header ứng dụng cần, tự gắn địa chỉ IP thật của khách để giới hạn số lần đăng nhập.
- `/admin/`, `/health/` và webhook ngân hàng trả về 404. Tài khoản quản trị hệ thống bị từ chối, chỉ dùng trên máy.
- Gửi thư thật từ ngày 30/12/2026, theo mục về thư ở trên. Khi tắt bằng `CAI_THU_THAT.bat --off`, trang đăng ký và quên mật khẩu tự nói rõ là chưa gửi thư, và người trình bày đọc mã bằng `HOP_THU_KMG_ONLINE.bat`.
- Máy tìm kiếm được yêu cầu không lập chỉ mục.

Cấu hình đẩy Worker nằm ngoài Git, ở `D:\KMG\demo-v800-online\edge`.

## Phần cứng và chi phí

Một máy Windows 10, MySQL 8.4, Python và Redis. Cloudflare dùng gói miễn phí. Không có chi phí phát sinh.

## Giới hạn

- Máy tắt hoặc mất mạng thì đường công khai ngừng. Bản localhost vẫn chạy khi không có Internet.
- Một máy chủ, không có dự phòng nóng. Phù hợp CLB vài trăm người, không phù hợp dịch vụ cần chạy liên tục.
