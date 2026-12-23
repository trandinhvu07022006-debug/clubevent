# Lỗi, bằng chứng và giới hạn

| ID | Lỗi | Nguyên nhân và sửa | File chính | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| EV | Show hủy vẫn có thể lọt danh sách, show đang diễn bị tính đã qua | Thống nhất theo trạng thái và kết thúc hiệu lực | events/models.py, events/views.py, registrations/services.py | registrations/test_v731_flows.py, 89 test mục tiêu | VERIFIED |
| REG | 400 ngẫu nhiên trên đăng ký QA | Hai chuỗi hex có thể quá giống nhau. Tách bảng chữ cái sinh mật khẩu | deployment/v733/route_qa.py, register_qa.py | 40/40 hợp lệ và các nhóm âm | VERIFIED |
| AI | Nhầm tư vấn, bản nháp và nghiệp vụ, thiếu nguồn | Phân biệt ngữ cảnh, giới hạn nguồn công khai, chuẩn hóa từ và bí danh | aiassist/chatbot.py, music_tutor.py, services.py | 179 → 222 đúng tuyến, còn 143 FAIL | FAILED |
| PLAN | Lỗi mới khi yêu cầu lập lộ trình nhạc | Nhánh draft chạy trước kế hoạch cá nhân. Đưa kế hoạch lên trước | aiassist/music_tutor.py | test_music_profile_crud_and_adaptive_plan và test_v732 trực tiếp, stream | VERIFIED |
| MEDIA | Chưa dừng thu khi ẩn trang | Dừng track và thu âm khi chuyển tab | static/js/music_coach.js, music_coach_audio.js | camera_v73.cjs và thiết bị giả | VERIFIED |
| START | Thiếu kiểm tra branch và DDL một phần | Dừng nếu manifest sai hoặc trạng thái chat mâu thuẫn | deployment/v733/release.py, control.ps1 | deployment/v733/test_release.py | VERIFIED |
| DEP | Audit Pillow | Phiên bản khóa có cảnh báo, chưa có bản ổn định phù hợp trên chỉ mục lúc kiểm tra | requirements.lock.txt | hai lượt audit | BLOCKED |

## Đăng ký và OTP

Trong 40 lần với kiểu sinh cũ ghi nhận 7 lỗi bất ngờ. Thử riêng bộ kiểm tra mật khẩu có 176/1.000 trường hợp password_too_similar. Lỗi trả ở password2. Không còn payload gốc để quy kết mọi HTTP 400 lịch sử. Tái hiện được lỗi fixture mà không cần thay đổi thời gian, Redis hoặc chính sách bảo mật. Log giới hạn mã tương quan, tên trường và mã lỗi. Không log giá trị.

Sau sửa có 40 tài khoản tổng hợp đăng ký thành công. Mỗi nhóm chạy 6 lượt cho trùng username, trùng email, mật khẩu sai, submit trùng và chuỗi OTP sai, hết hạn, gửi lại, xác minh. Dùng giao dịch QA và định danh mới. Không nới CSRF, phiên, hạn OTP hay rate limit. Client Django chưa thay thế kiểm thử trình duyệt với CSRF thật. HTTP 429 khi chạy dồn nhiều bài kiểm thử trình duyệt là sự cố riêng. Giữ giới hạn 20 lần đăng nhập trên IP trong 300 giây.

## Còn mở

Chưa đạt mục tiêu AI, chưa chốt nguồn và lịch sử, chưa kiểm chứng phần cứng, phòng sự cố toàn máy và Tunnel trực tiếp. Listener MySQL và quyền rộng cần quyết định của quản trị. Xem [15_PRODUCTION_READY_CHECKLIST](15_PRODUCTION_READY_CHECKLIST.md).

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
