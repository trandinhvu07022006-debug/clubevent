# Bàn giao thiết kế lại giao diện KMG WEB

## Phiên bản và môi trường

Thực hiện trên `fix/kmg-security-hardening`, mốc local `c0eb72b` và mốc ứng dụng `8b711f2`. Nhánh này bảo toàn các cải tiến Experience 3.0, AI-TASK-11, SQL-TASK-01 đến 06 và các bản vá bảo mật. Bản đã công bố ở GitHub là `d49bf22`.

Bản xem trước đang phục vụ tại [http://127.0.0.1:8821/](http://127.0.0.1:8821/) trên MySQL 8.4.13 và Redis 7.2.16 cách ly. Đã kiểm tra đăng nhập bằng tài khoản thử ở [trang đăng nhập](http://127.0.0.1:8821/taikhoan/dangnhap/). Tài khoản thử lưu riêng ngoài Git. MySQL nghiệp vụ được đối chiếu chỉ đọc; Redis và schema Music Coach vận hành chưa đáp ứng cổng khởi động. Không dùng dữ liệu nghiệp vụ trong ảnh hoặc bản xem trước.

## Cải tiến giao diện

- Trang chủ có ảnh guitar gốc, show gần nhất hiển thị cả mobile, hành động xem sự kiện và vé rõ ràng, lối đi vào các nhóm người dùng giữ nguyên. Bỏ khung trình duyệt mô phỏng và thẻ nghiêng.
- Trang chủ thành viên và bảng tin phân trọng tâm cho nội dung. Vé, Workspace, Cộng đồng và lịch ở vị trí dễ tìm. Bảng tin thu gọn hướng dẫn quyền riêng tư, vẫn truy cập được bằng bàn phím. Điều hướng mobile đủ 5 mục, có safe-area, hỗ trợ ẩn khi bàn phím ảo xuất hiện và còn drawer cho tính năng nội bộ.
- Show có nền chữ đặc để thời gian và hạn đăng ký dễ đọc, nút mở tab vé chuyển focus đúng chỗ. Workspace đưa việc và phản hồi sự kiện cạnh nhau trên màn hình rộng. KMG AI và Studio giữ bố cục chuyên biệt. Studio hiển thị hướng dẫn thêm tri thức từ chính biểu mẫu.
- Cảm xúc phản hồi ngay rồi đồng bộ với dữ liệu server, có hoàn tác khi lỗi. Nhắn tin văn bản hiển thị trạng thái gửi và giữ nội dung nháp khi mất kết nối. Âm thanh tổng hợp mặc định tắt và phát tín hiệu sau sự kiện được xác nhận. Không thêm điểm, cấp độ hay nghiệp vụ.

## Ảnh và video

- [Trang chủ desktop trước/sau](../../artifacts/ui-audit/comparison/home-1920x1080-light.jpg)
- [Trang chủ mobile trước/sau](../../artifacts/ui-audit/comparison/home-390x844-dark.jpg)
- [Trang 320 px trước/sau](../../artifacts/ui-audit/comparison/home-320x568-dark.jpg)
- [Bảng tin desktop trước/sau](../../artifacts/ui-audit/comparison/community-1920x1080-light.jpg)
- [Tổng quan mobile trước/sau](../../artifacts/ui-audit/comparison/overview-390x844-dark.jpg)
- [Workspace trước/sau](../../artifacts/ui-audit/comparison/workspace-1920x1080-light.jpg)
- [Trang chi tiết show trước/sau](../../artifacts/ui-audit/comparison/show-390x844-dark.jpg)
- [KMG AI mobile trước/sau](../../artifacts/ui-audit/comparison/assistant-390x844-dark.jpg)
- [Video Chromium có âm thanh giao diện](../../artifacts/ui-audit/comparison/interaction-demo.webm)

[Tồn tại ban đầu và nguồn tham khảo](UI_AUDIT.md) · [Thiết kế hệ thống](DESIGN_SYSTEM.md) · [Đối chiếu chức năng](FEATURE_PARITY.md) · [Motion và Sound](MOTION_SOUND.md) · [Kiểm thử](TEST_RESULTS.md)

## File thay đổi và hoàn tác

- Giao diện chung gồm `templates/base.html`, `templates/partials/{app_header,app_menu,public_nav,experience_settings}.html`.
- Các màn hình gồm `templates/pages/{home,dashboard}.html`, `templates/events/detail.html`, `templates/organization/workspace_home.html`, `templates/aiassist/studio.html`, `templates/social/{feed,post_detail,messaging,partials/post_card}.html`.
- Tài nguyên gồm `static/css/{community_ui,interaction}.css`, `static/js/{experience,feed_reactions,kanban,sonic}.js`, `static/img/kmg-acoustic-session.webp`.
- Phản hồi vinh danh và kiểm thử gồm `evaluations/views.py`, `pages/tests.py`, `pages/test_sprint_e_ui.py`.
- Tài liệu gồm sáu tệp `docs/ui-redesign/` và `docs/AI_DEVELOPMENT_STATE.md`. Ảnh, số đo và video nằm riêng trong `artifacts/ui-audit/`.

Giữ mốc `c0eb72b` và [bản lưu các file giao diện gốc](../../artifacts/ui-audit/comparison/baseline-c0eb72b.zip). Nếu cần hoàn tác, so sánh từng file với mốc đó, bảo toàn nội dung mới của người khác trước khi áp dụng bản gốc và chạy lại kiểm tra giao diện. Việc hoàn tác phần trình bày không cần migration hoặc khôi phục database.

Bản cập nhật còn ở local, chờ chủ dự án duyệt. Các giới hạn hiện tại gồm UAT dữ liệu thật, thiết bị di động thật, camera QR, AI live và đo hiệu năng ngoài môi trường cách ly.
