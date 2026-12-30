# Kiến trúc hệ thống

KMG WEB là một ứng dụng Django 5.2 duy nhất, chia thành các module theo nghiệp vụ. Trang web dựng ở máy chủ bằng template, JavaScript chỉ bổ sung tương tác. Dữ liệu nằm trong MySQL 8.4, bộ đếm và cache nằm trong Redis.

Chọn một ứng dụng thay vì nhiều dịch vụ vì CLB có một người vận hành trên một máy. Đặt vé, đối soát và ghi sổ quỹ cần chung một giao dịch cơ sở dữ liệu; tách dịch vụ sẽ mất điều đó mà không đổi lại lợi ích nào ở quy mô này.

![Thành phần](uml/svg/component.svg)

## Module

| Module | Trách nhiệm |
|---|---|
| `accounts` | Tài khoản, đăng nhập, OTP, phiên thiết bị, nhật ký thao tác |
| `organization` | Ban, chức vụ, nhiệm kỳ, quyền, tư cách thành viên, chuyển Ban. Nguồn chính thức về tổ chức |
| `recruitment` | Đợt tuyển, đơn, casting |
| `events`, `registrations` | Sự kiện, loại vé, vé, danh sách chờ, chuyển vé, đối soát, hoàn tiền, check-in |
| `organizing`, `operations` | Công việc theo sự kiện và công việc CLB, duyệt sự kiện, chuyên cần, kỷ luật, khiếu nại |
| `finance` | Sổ quỹ, đóng góp, đối soát với vé |
| `programs` | Tài liệu theo mức mật, đề xuất, đào tạo, buổi tập |
| `social`, `notifications` | Bảng tin, nhắn tin, nhạc, thông báo |
| `evaluations`, `feedback` | Đánh giá, vinh danh, phản hồi sau sự kiện |
| `aiassist`, `music_coach` | KMG AI, phòng luyện, nhận xét thế bấm |
| `pages`, `public_portal` | Trang chủ, tìm kiếm, lịch, liên hệ |
| `core` | Kho tệp riêng, giới hạn lượt, kiểm tra tệp, kiểm tra sức khoẻ |

## Đường đi của một yêu cầu

1. Middleware gắn phiên, kiểm tra CSRF, đặt header bảo mật.
2. View gọi bộ kiểm tra quyền: đăng nhập, vai trò, rồi `PermissionEngine.authorize(người, mã quyền, phạm vi)`.
3. View gọi hàm trong `services.py` của module. Quy tắc nghiệp vụ, khoá dòng và giao dịch nằm ở đây.
4. Hàm nghiệp vụ ghi `AuditLog` và gửi thông báo.
5. View trả trang hoặc JSON.

API `/api/v1/` và KMG AI gọi cùng những hàm nghiệp vụ đó nên không có đường vòng qua quyền.

## Nguồn dữ liệu chính thức

Một số khái niệm có hai bảng vì phiên bản trước để lại. V8 chọn một nguồn và không xoá bảng cũ.

| Khái niệm | Nguồn chính thức | Bảng cũ còn giữ | Cách nối |
|---|---|---|---|
| Ban | `organization.Department` | `organizing.Department` | `organization/sync.py` chép một chiều |
| Chức vụ, quyền điều hành | `organization.Appointment` | `accounts.User.role` | Quyền suy ra từ nhiệm kỳ còn hiệu lực |
| Công việc | Đọc cả hai | `organizing.Task`, `operations.ClubTask` | `operations/worklist.py` gộp, việc đã chuyển chỉ đếm một lần |
| Doanh thu sự kiện | Vé đã xác nhận, khoản chi BTC, sổ quỹ | | `budget_summary` bỏ các phiếu kết chuyển để không đếm hai lần |
| Mã OTP | Hai bảng theo hai luồng | | Chung một chính sách ở `accounts/services.py` |

Hai bảng công việc chưa gộp thành một. Đây là nợ kỹ thuật có chủ ý: gộp bảng cần di chuyển dữ liệu thật nên để thành một đợt riêng.

## Tác vụ định kỳ

`manage.py run_periodic` chạy mỗi 15 phút: huỷ vé quá hạn, đóng lời mời chuyển vé, cập nhật trạng thái sự kiện, dọn danh sách chờ, nhắc lịch và hạn việc, đóng nhiệm kỳ hết hạn, nhắc nhiệm kỳ, nhắc bảo lưu, xoá thông báo đã đọc quá 90 ngày. Một bước lỗi không chặn bước sau. Những giới hạn quan trọng (giữ chỗ vé, nhiệm kỳ) được kiểm lại ngay lúc thao tác, không chờ chu trình này.

## Bảo mật

- Mật khẩu băm Argon2id. OTP chỉ lưu HMAC.
- Tin nhắn mã hoá AES-256-GCM, chỉ người đang ở trong hội thoại đọc được, kể cả quản trị viên cũng không.
- Tệp riêng nằm ngoài thư mục công khai, tải về qua hàm kiểm quyền. Kiểm tra chữ ký đầu tệp, chặn HTML, SVG và tệp chạy.
- Thiếu bí mật hoặc cấu hình sai ở môi trường chạy thật thì ứng dụng dừng ngay lúc khởi động.
- Giới hạn lượt theo tài khoản và địa chỉ mạng; lượt đăng nhập đúng không bị tính.
- Dịch vụ AI bên ngoài tắt mặc định.
