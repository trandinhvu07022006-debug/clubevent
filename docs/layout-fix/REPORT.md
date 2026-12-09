# KMG-UX-FIX-02 — Bố cục và tỷ lệ giao diện

Ngày 09/12/2026. Worktree `D:/clubevent/kmg-global-layout`, nhánh `feature/kmg-global-layout` từ `1e5e4f2` của KMG Experience 2.0.

## Nguyên nhân quan sát tại cổng 8775

- Dashboard ở cổng 8775 có khung Bootstrap rộng 1.140px. Rail lối tắt nằm trong khung này nên cột chính của Chủ nhiệm bắt đầu ở x=378 tại viewport 1440px. Workspace bắt đầu nội dung tại x=162, trong khi header sử dụng bề ngang khác. Các khung lồng trong Chat và Music Coach tiếp tục giảm không gian hoạt động.
- Ở Dashboard tổ chức, thông báo nằm trước việc và sự kiện. Thẻ công việc trống nạp một empty state lớn với padding và margin; hai cột dịch theo chiều cao của cột dài hơn. Cỡ chữ, khoảng cách và bề mặt có độ nhấn tương tự giữa các khối.
- Nhánh điều kiện cũ hiển thị “Tạo Ban đầu tiên” khi tài khoản chưa trực thuộc Ban nào, trong khi ngay bên dưới có tiến độ của ba Ban. Lưới tài khoản có năm nhóm vai trò nhưng dùng hai ô mỗi hàng và để ô cuối chiếm nửa hàng.
- Trên mobile, chatbot nổi ở cổng 8775 nằm trước nội dung. Một số layout phụ sử dụng breakpoint theo chiều rộng cửa sổ dù chiều rộng thực đã giảm do rail. Trong lượt đầu của bản sửa, min-content của bảng tiến độ kéo Grid rộng đến 498px trên viewport 320px. Đặt track `minmax(0, 1fr)` ở cả khung chính lẫn hai stack giải quyết nguồn tràn. Bảng vẫn cuộn trong vùng có focus bàn phím.
- Giao diện quản trị Django gốc có khai báo `width: 600px` cho dashboard. Phần hoạt động và danh sách module dùng float và margin riêng.

## Bố cục đã áp dụng

- Token chung cho chiều rộng, lề và kiểu chữ. App dùng khung bao tối đa 1.600px, rail 216px và lề linh hoạt trong khoảng 16–40px. Topbar nội dung, main và footer dùng cùng một chiều rộng và padding. Trang đọc dùng tối đa 1.216px; Workspace, Dashboard, bảng quản trị, Sự kiện, Tài chính, đào tạo và AI dùng chiều ngang còn lại. Public dùng lưới tối đa 1.440px.
- Dashboard mở hai cột 65:35 khi cột nội dung đủ rộng, với khoảng cách 20–24px. Laptop hẹp dùng một cột. Việc, lịch, tiến độ và sự kiện được đưa lên trước; empty state rút thành nội dung ngắn. Ô vai trò lẻ cuối chiếm toàn hàng. Vai trò có quyền tạo Ban vẫn có đường dẫn tương ứng.
- Menu offcanvas trên tablet/mobile, thanh truy cập nhanh mobile và vùng chạm chính 44px. Cổng giới thiệu có menu mở rộng chứa năm điểm đến. KMG AI giữ lối vào trên thanh điều hướng của app. Khu vực phân tích tự chuyển cột theo phần không gian thực tế.
- Bề mặt tối có các lớp xanh mực và xanh xám phân biệt nền, panel và vùng phụ. Quản trị Django dùng grid riêng trong landmark có sẵn. Các luồng dữ liệu và quyền tiếp tục dùng view, guard và PermissionEngine hiện hành.

## Phương pháp kiểm thử

Chromium đã truy cập trực tiếp cổng 8775 để đo CSS, chụp ảnh và kiểm tra đường dẫn. Cặp Before/After kiểm soát dùng hai bản sao SQLite từ một fixture, cùng thời điểm cố định, flags giống nhau, quy mô ảnh 1× và đúng mười viewport yêu cầu. 8775 dùng UI Simplification và Music Coach bị tắt theo cấu hình; cặp đối chiếu dùng nền Experience 2.0 và bật Music Coach/Research trong môi trường test riêng.

Preview cho bản sửa tại `http://127.0.0.1:8805/tong-quan/`. Ảnh và JSON ghi từng hộp render, giá trị CSS, theme, viewport, lỗi trình duyệt, phần tràn và nhóm đường dẫn.


## Số đo trước và sau

Các số đo dưới đây dùng bản Before Experience 2.0 và bản After trên cùng fixture. Cả hai ảnh Desktop đều dùng Dashboard Chủ nhiệm ở 1440 × 900, Light Mode.

| Hạng mục | Before | After |
| --- | ---: | ---: |
| Chiều rộng rail | 248px | 216px |
| Mép trái nội dung Dashboard | x=276,8 | x=249,1 |
| Chiều rộng lưới nội dung Dashboard | 1.134,4px | 1.157,8px |
| Hai cột Dashboard và khoảng cách | 704,2 / 414,2px, gap 16px | 737,6 / 397,2px, gap 23,04px |
| Chiều cao cột chính / cột phụ | 1.175 / 1.175px | 975,2 / 358,9px |
| Cỡ tiêu đề Dashboard | 28px | 32px |
| Vị trí đầu thẻ việc / chiều cao thẻ khi trống | y=567,9 / 366,8px | y=246,7 / 103,2px |
| Vị trí đầu thẻ sự kiện | y=950,7 | y=372,9 |
| Chiều rộng vùng nội dung Django Admin | 680px | 1.440px |

Ở cùng kích thước, topbar, main và footer bản After có x=216, rộng 1.224px và đệm 33,12px. Workspace và Dashboard cùng bắt đầu tại x=249,1. Lưới Dashboard chuyển sang một cột ở 1024px. Tại 320px, bảng sự kiện cuộn trong chính nó, vùng menu có nút mở cao ít nhất 44px và khi đóng bằng Escape, focus trở lại nút mở.

## Ma trận trình duyệt và hồi quy

- Kiểm tra trực tiếp cổng 8775 bằng Chrome cục bộ. Có 480 ảnh render thành công trên các nhóm trang và vai trò, cùng một kiểm tra HTTP 404 dự kiến vì Music Coach tắt tại cổng này.
- 27 cặp trang và vai trò trong đối chiếu kiểm soát, gồm khách, thành viên, trưởng Ban, Chủ nhiệm và Admin. Mỗi cặp chạy Light và Dark tại 1920 × 1080, 1600 × 900, 1440 × 900, 1366 × 768, 1024 × 768, 768 × 1024, 430 × 932, 390 × 844, 360 × 800 và 320 × 568. Mỗi pha có 540 ảnh, đầy đủ các cặp, scale viewport 1×.
- 540 lượt After trả về HTTP 200, không ghi nhận lỗi JavaScript hoặc tải tài nguyên nội bộ và không tràn ngang cấp trang. Phạm vi gồm Public Portal, Dashboard, Workspace, Ban, Đào tạo/lịch tập, sự kiện và chi tiết vé, tài chính, KMG AI, AI Studio, Music Coach, Research Lab, quản lý tài khoản và Django Admin.
- Kiểm tra thao tác bằng Chrome và Playwright. Rail mở/thu, chuyển cột ở 1024px, bảng tiến độ cuộn cục bộ, menu mobile mở/đóng, focus quay lại bằng Escape. Trên Portal ở 320 × 568 và 640 × 360, cả năm mục có thể truy cập, menu tự đóng sau khi chọn và mục đích hiển thị dưới header dính. Kiểm tra nút nhật ký ở cùng hàng tiêu đề quản lý tài khoản trên desktop.
- Dashboard Admin chưa thuộc Ban vẫn thấy tiến độ toàn hệ thống và đường dẫn “Tạo Ban mới”. “Tạo Ban đầu tiên” xuất hiện khi hệ thống thực sự trống. Truy cập trực tiếp AI Studio và quản lý tài khoản bằng thành viên trả 403; kiểm tra tham số không gian tổ chức cũng giữ đúng nội dung theo quyền.
- Django chạy 450 test hồi quy liên quan, tất cả đạt. Chạy lại 8 test tập trung sau các sửa đổi từ review, tất cả đạt. Django system check sạch, kiểm tra migration không phát hiện thay đổi, bộ đánh giá AI offline đạt và JavaScript mới qua Node syntax check.
- Review độc lập phát hiện ba điểm cần sửa gồm menu Portal che điểm neo, lưới KPI quá hẹp tại bề ngang trung gian và căn hàng tiêu đề tài khoản. Luồng Playwright của bản After kiểm tra cả ba điểm.

## Ảnh và dữ liệu đo

- [Dashboard Chủ nhiệm đang chạy trên 8775](screenshots/8775-dashboard-1440.png)
- Dashboard Chủ nhiệm ở 1440 × 900, Light. [Before](screenshots/before-dashboard-1440.png) · [After](screenshots/after-dashboard-1440.png)
- Dashboard thành viên ở 390 × 844, Dark. [Before](screenshots/before-dashboard-dark-390.png) · [After](screenshots/after-dashboard-dark-390.png)
- Hồ sơ cục bộ `.local-pilot/kmg-global-layout-evidence.zip` gồm 540 cặp ảnh đối chiếu, 480 ảnh kiểm tra trực tiếp 8775, dữ liệu computed CSS và tóm tắt kiểm thử.

## Tệp thay đổi

- Khung và token dùng chung trong `templates/base.html`, `static/css/tokens.css`, `static/css/app_shell.css`, `static/css/site.css`, `static/css/kmg_editorial.css`.
- Dashboard, empty state, Workspace và tài khoản trong `templates/pages/dashboard.html`, `templates/partials/empty_state.html`, `templates/organization/workspace_home.html`, `templates/accounts/profile.html`, `templates/accounts/user_list.html`.
- KMG AI, Music Coach và Research trong `templates/aiassist/chat.html`, `templates/aiassist/music_coach.html`, `static/css/music_research.css`.
- Portal và quản trị Django trong `templates/public_portal/home.html`, `static/js/portal_nav.js`, `templates/admin/base_site.html`, `static/css/admin_layout.css`.
- Test điều kiện theo vai trò trong `pages/test_sprint_e_ui.py`, bàn giao trong `docs/AI_DEVELOPMENT_STATE.md` và thư mục báo cáo này.

## Phạm vi xác minh

Kiểm thử màn hình và tương tác chạy trên Chrome cục bộ qua Playwright. Firefox, Safari và thiết bị cảm ứng vật lý chưa nằm trong lần xác minh này. Preview 8805 dùng fixture cách ly với dữ liệu demo. Cổng 8775 tiếp tục chạy bản được kiểm tra ban đầu. Bản sửa đã lên GitHub trên nhánh `feature/kmg-global-layout`. Production chưa được triển khai.
