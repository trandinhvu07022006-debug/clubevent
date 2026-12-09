# Báo cáo bàn giao KMG Experience 2.0

Ngày 09/12/2026. Nhánh `feature/kmg-experience-2.0`, nền `092898fef27b92fcc06558d0ed8ce535b4acd111`, worktree `D:/clubevent/kmg-experience-2.0`. Bản preview ở `http://127.0.0.1:8797` dùng SQLite tạm và AI mock. Bản demo Music Coach và Research ở `http://127.0.0.1:8799` bật hai feature flag trong môi trường cách ly.

## Phạm vi bàn giao

- Rail desktop thu gọn, drawer tablet/mobile và năm lối truy cập nhanh di động. Khôi phục lối vào trực tiếp đến tạo show, thống kê, tài liệu, đề xuất, công việc CLB, quản trị tổ chức, tài chính và AI Studio/Research theo quyền hiện hành.
- Dashboard đưa việc cần xử lý lên trước, giữ lịch tập và sự kiện phía trên gợi ý trên mobile. Trang public dùng hero gọn hơn với ảnh âm nhạc sẵn có. Vé, thanh toán, QR, chat và Kanban có phản hồi trực quan rõ ràng hơn.
- Web Audio tổng hợp, opt-in, có âm lượng và nhóm. Chế độ giảm chuyển động theo máy và theo KMG. Âm xác nhận thanh toán, Kanban và check-in đợi kết quả thực. Camera và Research giữ im lặng.
- Sửa tràn ngang do nhãn Band, khoản tiền ở giao diện cố vấn và đường dẫn bài viết Bảng tin. Mục điều hướng dư trên Dashboard và trợ lý nổi trong app được thay bằng các lối truy cập chung theo breakpoint.

## Dữ liệu, quyền và tập tin

Audit MySQL cổng đang phục vụ dùng giao dịch chỉ đọc. Mọi lần ghi khi QA dùng SQLite tạm hoặc MySQL riêng. Code ứng dụng giữ nguyên URL và schema, tiếp tục dùng guard và service hiện hành. Research tiếp tục bị chặn trong production. [Audit](UI_AUDIT.md) · [Danh mục](FEATURE_INVENTORY.md) · [Ma trận chức năng](FEATURE_PARITY_MATRIX.md)

Nhóm tập tin thay đổi gồm shell và giao diện public trong `templates/base.html`, `templates/partials/`, `templates/pages/`, `templates/public_portal/`; giao diện nghiệp vụ trong `templates/{aiassist,organizing,organization,programs,registrations}/`; token/layout/motion trong `static/css/`; âm thanh, tương tác và phản hồi trong `static/js/`; phép kiểm menu trong `events/templatetags/kmg_navigation.py`; dùng lại dữ liệu quyền trong `organization/{permissions,views}.py` và `aiassist/views.py`; phản hồi JSON tương thích trong `organizing/views.py` và `registrations/views.py`; hồi quy Django và Playwright trong các module liên quan. [Design system](DESIGN_SYSTEM.md) · [Tương tác](INTERACTION_SYSTEM.md) · [Âm thanh](SONIC_DESIGN_SYSTEM.md) · [Giấy phép](ASSET_LICENSES.md)

## Kiểm thử và giới hạn

Xem [Test results](TEST_RESULTS.md), [Responsive](RESPONSIVE_MATRIX.md) và [Hiệu năng](PERFORMANCE_COMPARISON.md). Kiểm thử local là bằng chứng kỹ thuật cho bản bàn giao. Nghiệm thu thiết bị thật, Redis trong workflow CI, Firefox/WebKit, người dùng thật và Core Web Vitals ngoài thực địa còn phụ thuộc môi trường. AI Studio 390px ghi nhận CLS lab 0,160; xem chi tiết và các chênh lệch tốc độ tải trong báo cáo hiệu năng.

## Rollback và phê duyệt

Baseline khôi phục là `092898f`. Rollback mã trên nhánh tích hợp về nền `092898f` bằng `git revert <commit-kmg-experience>`. Nếu đã phát hành, dùng lại artifact được duyệt trước phiên phát hành. Đợt này không có migration nên rollback chỉ thay mã, template, static và tài liệu. Sử dụng lại cấu hình môi trường được duyệt và quy trình phát hành sẵn có của dự án.

Lệnh push dưới đây chờ phê duyệt cụ thể của chủ dự án.

```powershell
git push -u origin feature/kmg-experience-2.0
```

## Danh sách file trong commit

```text
M  aiassist/views.py
M  deployment/playwright_ui_audit.py
M  docs/AI_DEVELOPMENT_STATE.md
A  docs/ui-ux-refresh/ASSET_LICENSES.md
A  docs/ui-ux-refresh/DESIGN_SYSTEM.md
A  docs/ui-ux-refresh/FEATURE_INVENTORY.md
A  docs/ui-ux-refresh/FEATURE_PARITY_MATRIX.md
A  docs/ui-ux-refresh/FINAL_ACCEPTANCE_REPORT.md
A  docs/ui-ux-refresh/INTERACTION_SYSTEM.md
A  docs/ui-ux-refresh/PERFORMANCE_COMPARISON.md
A  docs/ui-ux-refresh/RESPONSIVE_MATRIX.md
A  docs/ui-ux-refresh/SONIC_DESIGN_SYSTEM.md
A  docs/ui-ux-refresh/TEST_RESULTS.md
A  docs/ui-ux-refresh/UI_AUDIT.md
A  docs/ui-ux-refresh/screenshots/after-dashboard-light-1440.png
A  docs/ui-ux-refresh/screenshots/after-dashboard-light-390.png
A  docs/ui-ux-refresh/screenshots/before-dashboard-light-1440.png
A  docs/ui-ux-refresh/screenshots/before-dashboard-light-390.png
A  events/templatetags/kmg_navigation.py
M  organization/permissions.py
M  organization/views.py
M  organizing/tests.py
M  organizing/views.py
M  pages/test_sprint_e_ui.py
M  registrations/test_features.py
M  registrations/views.py
M  static/css/app.css
M  static/css/app_shell.css
A  static/css/interaction.css
M  static/css/sidebar.css
M  static/css/site.css
M  static/css/tokens.css
M  static/js/chatbot.js
A  static/js/experience.js
A  static/js/kanban.js
A  static/js/payment-confirm.js
M  static/js/qr-scan.js
A  static/js/sonic.js
M  templates/aiassist/chat.html
M  templates/aiassist/music_coach.html
M  templates/aiassist/research/base.html
M  templates/base.html
M  templates/organization/advisor_overview.html
M  templates/organizing/board.html
M  templates/organizing/partials/task_card.html
M  templates/pages/dashboard.html
M  templates/pages/home.html
M  templates/partials/app_header.html
M  templates/partials/app_menu.html
M  templates/partials/app_notifications.html
D  templates/partials/app_shortcuts.html
A  templates/partials/experience_settings.html
M  templates/partials/floating_chat.html
M  templates/partials/public_footer.html
M  templates/programs/training_practice_hub.html
M  templates/public_portal/home.html
M  templates/registrations/my_tickets.html
A  templates/registrations/partials/payment_rows.html
M  templates/registrations/payment_list.html
M  templates/social/feed.html
M  templates/social/partials/post_card.html
```
