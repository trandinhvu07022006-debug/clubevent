# KMG Experience 3.0 · Báo cáo nghiệm thu

Worktree `D:/clubevent/kmg-experience-3.0`, nhánh `feature/kmg-experience-3.0`, mốc Before `8bea3ab`. [Feature Parity Matrix](FEATURE_PARITY_MATRIX.md)

## Bản đang chạy và prototype

Chrome đã mở cổng **8775**, do worktree UI Simplification `092898f` chạy với SQLite demo. Có 232 lượt render thành công trên trang và vai trò đại diện. Music Coach trả 404 theo flag của cổng này. Cổng **8805** chạy Global Layout `8bea3ab` qua `config.settings_test` trên SQLite fixture riêng. Để chụp Before, cùng commit được mở trên cổng 8820 với bản sao mới. Cặp Before/After dùng bản sao từ cùng fixture SQLite, media, dấu thời gian và flags Music Coach/Research giống nhau.

Tệp `kmg-experience-preview.html` được render riêng bằng Chrome để tham chiếu rail, vùng đọc, cột bổ trợ và panel âm thanh. Bản 3.0 tích hợp trực tiếp với Django, dữ liệu và chức năng hiện hữu.

## Lỗi đã sửa

| Quan sát từ Chrome | Thay đổi |
| --- | --- |
| Dashboard trên 8775 bắt đầu ở x=378 tại 1440px do rail nằm trong khung Bootstrap 1.140px. Bản Global Layout đã mở chiều rộng, song rail sticky 216px và nhóm tab trên đầu vẫn tạo hai lớp điều hướng desktop. | Rail cố định sát trái 240px ở 1440px, 252px ở 1920px, tự thu về 76px ở 1024px. Khi thu gọn, icon và các đích trực tiếp vẫn dùng được. Nhóm mở bằng click hoặc Enter. Mobile dùng ngăn menu theo vai trò và thanh dưới có safe-area. |
| Bảng tin Global Layout dùng lưới Bootstrap 8/4 theo khung rộng chung. Trong lượt 3.0 đầu, một thẻ đóng composer sai khiến bài đăng văng khỏi vùng đọc, rộng 1.101,8px tại 1440px. | Sửa cấu trúc composer và kiểm lại bằng computed CSS và ảnh. Bảng tin ở 1440px có bài đăng 688px, cột phụ 332px, khoảng cách 24,48px. Ở 320px, bài đăng rộng 288px. |
| Công cụ và trang đọc dùng chung kích thước khung. | Social Feed, Management, Workspace, Event, Music, AI Chat và Research có chiều rộng riêng. Grid Workspace có cột hỗ trợ độc lập, KPI xếp bốn cột khi khung đủ rộng, bảng rộng cuộn cục bộ, Event và Music tự đổi số cột. |
| Thông báo và nội dung cần xử lý có độ nhấn tương đương trên Dashboard cá nhân. | Thông báo chuyển sang cột phụ, lối tắt Cộng đồng/Workspace/Âm nhạc ở luồng chính. Dashboard tổ chức giữ công việc, tiến độ và sự kiện. Light sáng trung tính, Dark phân lớp nền, thẻ và trạng thái chọn. |
| Phản hồi thao tác phân tán, phần thử âm thanh chỉ có một mẫu. | Hệ thống chung điều phối hover, nhấn, pulse, active, tab và panel, kéo thả, kết quả, xử lý AI và Music Coach. Music Coach có hiệu chỉnh bằng bàn phím và trạng thái yêu cầu thực. |

## Âm thanh và chuyển động

Mở **Âm thanh và chuyển động** trong menu tài khoản. Panel có 14 nút nghe thử, âm lượng và công tắc cho các nhóm Điều hướng, Phản hồi thao tác, Thông báo. Web Audio tổng hợp tiếng gõ bằng sóng triangle, âm nhẹ kiểu piano bằng sine và tiếng dây bằng phổ harmonic tự thiết kế. Mặc định tắt, AudioContext chỉ khởi tạo sau thao tác đáng tin cậy. Có giới hạn lặp và chế độ yên lặng trên Music Coach và Research. AI phát âm khi nhận kết quả cuối hoặc lỗi. Các hiệu ứng chuyển động tôn trọng cài đặt KMG và `prefers-reduced-motion`.

## Kết quả review

- Tab Kiểm duyệt dùng cặp màu trạng thái riêng và đo được độ tương phản trên 10:1 ở cả hai theme. Các vùng tiêu đề sáng trên gradient của trang công khai có thêm màu nền dự phòng. Lượt đo lại tám cảnh công khai cho 0 cảnh báo.
- Music Coach bỏ qua phím Enter/Space lặp khi đặt mốc. Các phím mũi tên vẫn có thể giữ để di chuyển dấu.
- Hình ảnh bài đăng có tỷ lệ khung dành sẵn khi tải trì hoãn. Kiểm tra bàn phím mở một nhóm trước khi thu rail và kiểm tra chính liên kết đó sau khi thu. Kiểm tra Web Audio yêu cầu có tín hiệu mới trong chế độ giảm chuyển động.

## Ảnh đối chiếu

| Cảnh | Before | After |
| --- | --- | --- |
| Bảng tin · 1440 × 900 · Light | [Ảnh](screenshots/before-feed-1440.png) | [Ảnh](screenshots/after-feed-1440.png) |
| Bảng tin · 390 × 844 · Dark | [Ảnh](screenshots/before-feed-390.png) | [Ảnh](screenshots/after-feed-390.png) |
| Dashboard Chủ nhiệm · 1440 × 900 · Dark | [Ảnh](screenshots/before-chair-1440.png) | [Ảnh](screenshots/after-chair-1440.png) |
| Workspace · 1024 × 768 · Light | [Ảnh](screenshots/before-workspace-1024.png) | [Ảnh](screenshots/after-workspace-1024.png) |

33 cặp tuyến/vai trò. Mỗi cặp chạy Light và Dark tại 320 × 568, 360 × 800, 390 × 844, 430 × 932, 768 × 1024, 1024 × 768, 1366 × 768, 1440 × 900, 1600 × 900 và 1920 × 1080 ở zoom 100%. Có 660 ảnh Before và 660 ảnh After. Tệp `.local-pilot/experience-3/experience-3-evidence.zip` chứa ảnh, computed CSS và kết quả kiểm thử.

## Kết quả và giới hạn

- 660 lượt After trả HTTP 200, 0 tràn ngang cấp trang, 0 lỗi JavaScript và 0 lỗi tải tài nguyên tĩnh nội bộ trong ma trận. Audit Playwright của repo có thêm 440 lượt, 0 lỗi nghiêm trọng, 0 tràn ngang trên 2px, 0 SVG có khung bằng 0 và 0 cảnh báo tương phản trong phạm vi audit.
- Django chạy 799 test trên SQLite cô lập, 21 skip, các test còn lại đạt. Có thêm 95 test tập trung chạy lại sau review và tất cả đạt. System check sạch, không có migration mới và bộ đánh giá AI mock/offline đạt.
- Chrome xác minh rail, vùng đọc, hộp menu cảm ứng, focus Escape, vùng chạm ≥ 44px, viewport thu khi bàn phím mở, hover và giảm chuyển động. Form thực tế đăng bài riêng tư kèm ảnh trên fixture riêng, có xác minh quyền tải. Music Coach nhận ảnh qua UI, đặt bốn mốc bằng bàn phím và hiển thị phân tích qua phản hồi mock.
- Playwright đo tín hiệu Web Audio thật cho cả 14 hiệu ứng. Kiểm tra tắt mặc định, tắt nhóm, âm lượng 0% và âm thanh vẫn hoạt động khi giảm chuyển động. Luồng AI offline phát một âm hoàn tất, kéo thả Kanban lưu trạng thái qua POST và check-in thành công phát cue tương ứng.
- Chrome dùng viewport cảm ứng và bàn phím ảo giả lập. Chưa đo thiết bị vật lý, Firefox/WebKit hoặc loa ngoài. Chưa thực hiện quét QR qua camera vật lý, phân tích CV từ camera vật lý hoặc giao dịch SePay sản xuất.
- Preview 3.0 tại `http://127.0.0.1:8817/tong-quan/`. Bản bàn giao `02ee668` đã lên GitHub trên nhánh `feature/kmg-experience-3.0`. Production chưa được triển khai.
