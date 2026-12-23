# Giao diện desktop và mobile

**VERIFIED** với trình duyệt desktop cài trên Windows. Chrome 159.0.8154.108 và Cốc Cốc 156.0.8078.102 có cửa sổ thật, chạy phím Ctrl+K, tìm đào tạo, Escape, mở Workspace và Coach, camera không tự bật. Có ảnh QA cục bộ. Chưa chạy Edge hoặc binary Chromium độc lập.

| Bộ | Kết quả | Bằng chứng tại máy |
|---|---|---|
| Playwright | 440 tổ hợp trang, kích thước và theme. 0 lỗi nặng, 0 tràn hơn 2 px, 0 SVG rỗng, 0 trang bị cảnh báo tương phản | audit/SUMMARY.md |
| Cốc Cốc | 552 quan sát, HTTP cuối 200, 0 tràn và 0 lỗi được bộ thu ghi nhận | ui.json |
| Tương tác | Drawer, sidebar, tìm nhanh, phím Tab, tùy chọn theme, trang giám sát chỉ đọc, RSVP, 18 bản nghe thử | headed.log, chat-final.log và audit/SUMMARY.md |

Các kích thước mô phỏng gồm 320×640, 360×800, 375×812, 390×844, 393×852, 412×915, 430×932, 640×320, 768×1024, 800×360, 812×375, 820×1180, 844×390, 852×393, 915×412, 932×430, 1024×768, 1180×820, 1280×720, 1366×768, 1440×900, 1536×864, 1920×1080.

**NOT TESTED** trên điện thoại vật lý. Đã kiểm tra ADB ngày 23 và 24/12, không có thiết bị được cấp quyền. Không có iOS Safari. Xác nhận 4G/5G trước đây chỉ dành cho văn bản staging. Cần kiểm tra lại cuộn, xoay ngang dọc, bàn phím chat, cấp và thu hồi quyền media trên máy thật. Không suy từ HTTP 200 thành mọi thao tác đạt.
