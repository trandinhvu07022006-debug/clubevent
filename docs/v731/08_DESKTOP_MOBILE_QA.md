# Kiểm thử giao diện

Chrome 159.0.8154.108 cài trên Windows, điều khiển bằng Playwright headless. AUTOMATED BROWSER TEST và MOBILE EMULATION. REAL DESKTOP thao tác tay, REAL ANDROID, REAL IOS và bàn phím điện thoại thật đều NOT TESTED. Không thấy adb trong PATH. Không dùng tài khoản thật.

| Nhóm | Kích thước CSS px |
|---|---|
| Điện thoại | 320×640, 360×800, 375×812, 390×844, 393×852, 412×915, 430×932 |
| Ngang | 844×390 |
| Tablet | 768×1024, 820×1180, 1024×768 |
| Desktop | 1280×720, 1366×768, 1440×900, 1536×864, 1920×1080 |

[Audit hiện hữu](../../deployment/playwright_ui_audit.py) đạt 440 kiểm tra trên tập viewport riêng, 0 lỗi nghiêm trọng, 0 tràn >2px, 0 SVG kích thước 0, 0 cảnh báo tương phản theo tiêu chí script. Đã chạy lại sau điều chỉnh sidebar. Khách 120, thành viên 144, Trưởng ban 24, Phó ban 16, Chủ nhiệm 96, Cố vấn 16, Admin 24.

Lượt bổ sung 24 tổ hợp trang và vai trò × 16 kích thước. 368 lượt HTTP 200 ở đúng URL, không tràn >2px, không ghi nhận pageerror. Gồm trang chủ, đăng nhập, dashboard, Workspace, danh sách/chi tiết sự kiện, vé của tôi, tuyển, task, đào tạo, mạng xã hội, chat, trợ lý, hồ sơ, quản trị, tài chính, thanh toán, check-in, Studio, admin, đơn gia nhập và giám sát. Bán vé, casting, xác nhận thanh toán và check-in nghiệp vụ có kiểm thử backend, chưa giao dịch thật. 16 lượt Coach tắt trả 404, trong đó 3 trang debug tràn. Bật riêng trên fixture và đo lại Coach đạt 16/16. Xem [04](04_MUSIC_COACH_CAMERA.md).

Trước sửa, mất nháp và đóng cả ba cửa sổ. Sau sửa, Chrome xác nhận khôi phục nháp và chỉ phòng B bị đóng. Tên lịch và địa điểm liền chữ dài làm tràn 834px dù nhóm nút đã có mw-100. Sửa vùng văn bản tại lịch tập, Workspace và trang Ban. Đã bấm Xác nhận tập và Xin phép vắng ở 320px, nút đổi trạng thái, tràn 0. Chưa đo riêng chi tiết Ban với mọi chuỗi.

Sidebar trước sửa lưu 120px nhưng reload chỉ còn 4px. Sau sửa 120px qua reload, điều hướng, Back và Forward, giữ 6 nhóm đang mở. Đã kiểm tra thu gọn, mở lại, Ctrl+K với dao tao, Escape, đóng drawer bằng chạm ngoài, điều hướng vai trò và giảm chuyển động. Không chứng nhận mọi nút, mọi phím tắt hay mọi tổ hợp ACL. Ảnh fixture và log tổng hợp nằm ngoài Git trong kmg-v731-qa.
