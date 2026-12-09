# Ma trận responsive

| Viewport kiểm tra | Bố cục và hành động |
| --- | --- |
| 320×640, 360×740, 375×812, 390×844, 430×932 | Thanh truy cập nhanh phía dưới với safe-area, ngăn điều hướng đầy đủ qua nút Mở menu, lề nội dung 12px ở 320 và 16px ở các cỡ còn lại. Cột chính duy nhất. |
| 640×360 | Landscape. Các tab ở dưới header, drawer trượt theo chiều ngang, nội dung một cột khi cần, khung chat cuộn theo chiều dọc. |
| 768×1024 | Tablet. Điều hướng đầy đủ qua offcanvas, dashboard xếp dọc và bảng lớn cuộn trong vùng bảng. |
| 1024×768, 1280×800, 1366×900 | Desktop/laptop. Rail 248px hoặc 56px khi thu gọn, lề 24–32px. Các vùng làm việc, bảng, Studio và Research được dùng chiều rộng còn lại. |
| 1440×900, 1920×1080 | Desktop. Dashboard chia cột, vùng thao tác lớn theo kích thước thực. Cổng công khai giữ bố cục editorial. |

- Kiểm tra Sáng/Tối, các trạng thái menu và cặp giao diện trước/sau ở 390×844 và 1440×900. Các ảnh có sẵn trong gói riêng và ảnh Tổng quan minh họa tại thư mục `screenshots/`.
- Kiểm tra tràn dựa trên `document.documentElement.scrollWidth - innerWidth`, ngưỡng báo cáo >2px. Đã sửa nhãn dài ở Lịch tập Band, trường badge người tham gia và các khoản tiền ở Cổng Giám sát và đường dẫn bài viết ở Bảng tin tại 320px. Các bảng thanh toán có vùng cuộn có tên và focus bàn phím.
- Trợ lý nổi chỉ hiển thị trên trang chủ public desktop, ở dưới lớp phủ Bootstrap. KMG AI có đường dẫn riêng trên thanh di động. Touch Playwright, focus, Escape và reduced motion xác minh bằng Chromium. Cỡ có thể dùng để đánh giá luồng UI, dữ liệu thiết bị iOS thật được ghi riêng trong kết quả.
- Kết quả định lượng và phạm vi công cụ xem [Test results](TEST_RESULTS.md).

| Ảnh Tổng quan | Trước | Sau |
| --- | --- | --- |
| Desktop 1440 | [Baseline](screenshots/before-dashboard-light-1440.png) | [Experience 2.0](screenshots/after-dashboard-light-1440.png) |
| Mobile 390 | [Baseline](screenshots/before-dashboard-light-390.png) | [Experience 2.0](screenshots/after-dashboard-light-390.png) |

Ma trận bổ sung gồm 38 cặp tuyến/vai trò × 11 viewport × 2 theme, tổng 836 lượt. Sau khi sửa đường dẫn bài viết, chạy lại toàn bộ 22 tổ hợp của Bảng tin. Kết quả hợp nhất có 836 phản hồi HTTP 200 và 0 lần tràn >2px, lỗi JavaScript hoặc static lỗi.
