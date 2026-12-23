# Desktop và mobile

| Máy / trình duyệt | Cách chạy | Kết quả |
|---|---|---|
| Laptop Windows, Chrome qua Playwright | Trình duyệt đã cài, điều khiển tự động. Màn hình logic desktop và cảm ứng mô phỏng. | 440 quan sát trong audit, 0 lỗi nặng, 0 tràn ngang >2px, 0 SVG kích thước bằng 0. |
| Laptop Windows, Cốc Cốc 156.0.8078.102 qua Playwright | 24 lượt trang/vai trò × 23 kích thước, gồm xoay ngang. | 552/552 trả 200 đúng URL mong đợi, 0 tràn >2 px, 0 lỗi JS/tải CSS-JS được bộ đo ghi. |
| Chromium Playwright độc lập, Edge | Máy có Playwright driver nhưng thiếu binary Chromium bundled và trình duyệt Edge ở vị trí kiểm tra. | BLOCKED cho hai binary riêng. |
| Android Chrome / iOS Safari | ADB đã có nhưng danh sách thiết bị được phép trống. Chưa có phiên Safari thiết bị thật. | BLOCKED. Kết quả 4G cũ của fixture không dùng để chấm V7.3.2. |

Viewport gồm 1280×720, 1366×768, 1440×900, 1536×864, 1920×1080, tablet 768×1024, 820×1180, 1024×768, mobile 320×640, 360×800, 375×812, 390×844, 393×852, 412×915, 430×932 cùng các biến thể ngang. Phạm vi có đăng nhập, Workspace, show, vé cá nhân, thanh toán, check-in, casting, công việc, lịch tập, cộng đồng, chat, AI, Studio, Coach, tài chính, hồ sơ và admin. Từng viewport là render/đo kích thước, không đồng nghĩa đã thực hiện mọi thao tác tại kích thước đó.

Ảnh fixture trước và sau thay đổi thuộc các thư mục kmg-v731-qa và kmg-v732-qa cạnh worktree. Ảnh audio-fake.png, camera-mock.png, training.png, history.png và đầu ra audit dùng dữ liệu thử. Chưa đo bàn phím mềm, thanh địa chỉ hệ thống, notch/safe area vật lý hay chuyển camera trên iPhone.

Đã mở cửa sổ thật của Chrome 159.0.8154.108 và Cốc Cốc 156.0.8078.102 trên laptop. Cả hai mở được Workspace, Ctrl+K mở tìm kiếm, Escape đóng, Coach hiển thị và camera chưa bật trước thao tác. Bằng chứng cục bộ gồm headed.log, headed-Chrome.png và headed-CocCoc.png. Kiểm tra lại ADB lúc 18h07 vẫn chưa có Android được cấp quyền.
