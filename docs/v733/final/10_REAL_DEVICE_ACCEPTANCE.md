# Desktop thật và giả lập thiết bị

| Môi trường | Bằng chứng | Trạng thái |
| --- | --- | --- |
| Windows, Chrome 159.0.8154.108 | Trình duyệt có cửa sổ, Workspace, Ctrl + K, Escape, Coach không tự bật camera | VERIFIED |
| Windows, Cốc Cốc 156.0.8078.102 | Cùng luồng, ảnh chụp riêng ngoài Git | VERIFIED |
| Edge | Không thấy bản chạy phù hợp trong môi trường kiểm tra | NOT TESTED |
| Chrome tự động | 440 lượt viewport, theme và trang. 0 lỗi nghiêm trọng, 0 tràn ngang trên 2 px, 0 SVG kích thước 0, 0 trang bị cờ tương phản | VERIFIED |
| Cốc Cốc tự động | 552 lượt, 23 kích thước × 24 ca. HTTP cuối 200, không ghi nhận lỗi JS hay tràn quá 2 px | VERIFIED |
| Android thật | adb devices không liệt kê thiết bị, không tự cấp quyền USB hay debugging | BLOCKED |
| iPhone thật | Không có phiên Safari trên máy thật được cấp quyền | NOT TESTED |

Audit Chrome đầu bị 429 khi đăng nhập liên tiếp. Đã chạy lại toàn bộ sau cửa sổ giới hạn, giữ nguyên chính sách. Lượt sau gồm khách 120, thành viên 144, trưởng ban 24, phó ban 16, chủ nhiệm 96, cố vấn 16. Có kiểm ứng viên, từ chối Research, theme, điều hướng bằng bàn phím, sidebar, Workspace 390/1440, quyền tài chính chỉ đọc và 18 mẫu Web Audio. Có chuyển hướng hợp lệ nên HTTP cuối không phải bằng chứng duy nhất về quyền.

Bằng chứng cục bộ ngoài Git trong kmg-v733-qa/final gồm audit2/SUMMARY.md, desktop.log, ảnh headed, mobile.png, history.png và video mobile-guest.webm cuộn trang khách QA bằng Chrome giả lập. Không gắn kết quả 4G của fixture cũ cho bản ứng dụng này.

| Màn hình giả lập | Lượt | Lỗi ghi nhận |
| --- | --- | --- |
| 320×640 | 24 | 0 |
| 360×800 | 24 | 0 |
| 375×812 | 24 | 0 |
| 390×844 | 24 | 0 |
| 393×852 | 24 | 0 |
| 412×915 | 24 | 0 |
| 430×932 | 24 | 0 |
| 640×320 | 24 | 0 |
| 768×1024 | 24 | 0 |
| 800×360 | 24 | 0 |
| 812×375 | 24 | 0 |
| 820×1180 | 24 | 0 |
| 844×390 | 24 | 0 |
| 852×393 | 24 | 0 |
| 915×412 | 24 | 0 |
| 932×430 | 24 | 0 |
| 1024×768 | 24 | 0 |
| 1180×820 | 24 | 0 |
| 1280×720 | 24 | 0 |
| 1366×768 | 24 | 0 |
| 1440×900 | 24 | 0 |
| 1536×864 | 24 | 0 |
| 1920×1080 | 24 | 0 |


Còn phải thử ở từng nền tảng thật với QA tổng hợp. Kiểm đăng nhập, Dashboard, Workspace, sidebar, bàn phím và cuộn chat, chọn ảnh và tệp, modal, thông báo, đặt vé, QR và check-in, lịch tập, đào tạo, AI và Coach. Xoay máy, chuyển ứng dụng, mất mạng và kết nối lại. Chỉ dùng USB và quyền camera/mic khi chủ máy cho phép.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
