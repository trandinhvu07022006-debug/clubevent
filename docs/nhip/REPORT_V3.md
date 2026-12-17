# KMG Nhịp V3 | Nghiệm thu local ngày 17/12/2026

Nhánh `feature/kmg-nhip`, từ `dc1ea00` đến `05ea250`. Chưa push, chưa deploy. Bản xem thử dùng MySQL và Redis QA cách ly. Dữ liệu thử gồm bốn vai trò và AI mô phỏng. Không chỉnh dữ liệu thật, phân quyền hoặc cấu trúc cơ sở dữ liệu.

[Mở website](http://127.0.0.1:8824/tong-quan/) · [Phòng thử dành cho quản trị khi bật DEBUG](http://127.0.0.1:8824/dev/kmg-nhip/) · [110 icon](ICON_MATRIX_V3.csv) · [Kiểm kê từng vị trí](INVENTORY_V3.csv)

Trên máy nghiệm thu, mở `D:/clubevent/nhip-v3-qa/nghiem-thu-v3.html`. Chọn vai trò, đường dẫn và chế độ màu để so sánh desktop với mobile. Chọn ảnh để xem bản gốc. Bên dưới có cặp ảnh trước thay đổi, mẫu V3 và hai video có âm thanh. Ảnh trước chỉ có cho màn hình đối chiếu chính. Ảnh, tệp tham chiếu và video nằm ngoài Git.

## Phạm vi thay đổi

Đã mở trực tiếp cả KMG-Icons.html và KMG-Nhip-v3.html trong Chrome cùng website localhost. Dùng 91 cặp SVG sáng và tối theo khóa. Mỗi cặp dùng chung hình học với màu theo giao diện. Hình đĩa lớn trên banner được tính riêng như minh họa. Mã QR thật giữ nguyên.

Bổ sung 19 hình gồm compass, guitar, palette, star, printer, globe, megaphone, file, circle, external, bank, rocket, gift, camera-off, arrow-left, arrow-right, chevron-right, chevron-left và layers. Các icon có chuyển động phức tạp dùng từng bộ phận riêng. Nhóm yêu cầu nhấn nhẹ dùng những chuyển động ngắn theo hướng và chức năng của chi tiết.

| Đơn vị kiểm kê mã template | Trước | Sau |
|---|---:|---:|
| Thẻ i dùng font Bootstrap Icons | 237 | 0 |
| Lời gọi kmg_icon hoặc nhip_icon | 564 | 836 |
| Khai báo nền Django admin | 0 | 48 |

Các con số tính theo vị trí trong mã nguồn, gồm cả nhánh điều kiện. 48 khai báo nền dùng 16 khóa cho sáng, tối và tự động. CSV kiểm kê ghi riêng 47 vị trí liên quan đến CSS, JS và tham số trạng thái trống. Các tên bi- cũ từ dữ liệu được ánh xạ sang SVG. Câu chữ hệ thống và hai chỉ dẫn trả lời AI đã được sửa tại nguồn. Không lọc toàn cục nội dung người dùng.

## Kết quả kiểm tra

| Vai trò | Đường dẫn yêu cầu | Lượt Chrome |
|---|---:|---:|
| Khách | 18 | 72 |
| Thành viên | 38 | 152 |
| Trưởng ban | 36 | 144 |
| Quản trị | 72 | 288 |
| Tổng | 164 cặp vai trò và đường dẫn | 656 |

84 đường dẫn khác nhau dẫn tới 83 đích. Có chuyển hướng theo quyền như khách vào vé cá nhân được đưa đến đăng nhập. Từng cặp được mở ở 1440 và 390 px trên cả hai nền. Tất cả trang đích trả HTTP 200, không ghi nhận lỗi JavaScript chưa xử lý, tràn ngang toàn trang hoặc thẻ i.bi. Chrome mô phỏng cảm ứng. Ảnh chụp khung nhìn đầu trang không thể hiện mọi thành phần ẩn.

- Phòng thử có 110 khóa. Cả hai mẫu của mỗi khóa kích hoạt chuyển động, nhận Enter và chạm, đồng thời tôn trọng giảm chuyển động. Các phép thử kiểm tra việc kích hoạt. Chưa đánh giá thủ công từng khung hình. Hover không phát âm, âm mặc định tắt, thử 20 lần liên tiếp và kiểm tra dọn hiệu ứng. Hai video WebM có luồng Opus giải mã được.
- Đo 2.640 tổ hợp trên canvas của Chrome tại 20, 24 và 46 px. Nền sáng gồm #F3F4F6, #FFFFFF, #EAEDF3, #DFF2FF. Nền tối gồm #101216, #191C23, #222630, #263E5B. P90 tương phản thấp nhất là 4,94 trên sáng và 3,90 trên tối (menu 20 px, #263E5B). P90 là phân vị 90 của điểm ảnh có tỷ lệ trên 1,10 so với nền. Kết quả này phản ánh phần nét rõ, chưa chứng minh mọi chi tiết nhận diện đều đạt 3:1. Số liệu gốc ở contrast.csv cạnh trang xem ảnh.
- Sidebar dùng khung chia cột, desktop thu còn 76 px. Đã thử 320, 390, 640, 641, 768, 1024, 1190, 1366 và 1440 px trên hai nền, thu mở, lưu trạng thái, URL, focus, Escape, chạm nền khi có khoảng trống, CSS zoom 200% và giảm chuyển động.
- Đã thử đăng phản ứng một lần, khôi phục khi mất kết nối, chọn ảnh cục bộ, AI mô phỏng qua SSE và từ chối thành viên truy cập phòng thử. Chưa kiểm chứng dịch vụ AI thật, thiết bị camera, vé giấy, nhạc cụ hay thanh toán thật.
- Django chạy 872 bài, 834 đạt và 38 bỏ qua. Nhóm pages chạy 35 bài đạt. evaluate_ai đạt. JavaScript đã kiểm tra cú pháp. Sau bộ đầy đủ còn đổi khóa trạng thái hết việc sang check, đã render lại trang đó cả bốn cấu hình. CI từ xa chưa chạy.
- MySQL QA thiếu dữ liệu múi giờ nên trang danh sách sự kiện Django admin ban đầu lỗi 500. Riêng trình chạy QA dùng độ lệch cố định UTC và +07:00 khi thiếu dữ liệu này. Đã mở lại thành công. Cần kiểm tra bảng múi giờ trên môi trường đích trước khi phát hành.

## Phần chưa xác minh

Ngoài hai trang thử, DOM có 85 khóa SVG khác nhau. 25 khóa còn lại được ghi trong ICON_MATRIX_V3.csv. Chúng có thể xuất hiện dưới dạng nền CSS, trong nội dung tạo động hoặc khi có dữ liệu khác. Không phát hiện thiếu tệp nào trong 91 cặp.

Dùng Django để ghi nhận thẻ thực thi theo tệp, dòng và vị trí rồi đối chiếu ảnh Chrome theo vai trò và trang. 511 trong 884 vị trí đã render. Một thẻ có thể thực thi nhiều lần hoặc nằm trong menu đóng. Cột bàn phím và cảm ứng trong INVENTORY_V3.csv chỉ ghi kết quả thử riêng ở vị trí đó. Chưa xác nhận mọi nhánh của form, modal, dropdown, phân trang, widget quản trị hoặc trạng thái chờ và lỗi. Xem riêng 373 vị trí dưới đây. Số dòng lặp biểu thị các thẻ khác nhau cùng dòng.

| Tệp trong templates | Số vị trí | Dòng |
|---|---:|---|
| accounts/membership_status.html | 5 | 38, 66, 75, 103, 123 |
| accounts/profile.html | 4 | 18, 20, 71, 75 |
| accounts/verify_email.html | 6 | 21, 28, 51, 62, 68, 76 |
| accounts/verify_otp.html | 9 | 13, 15, 28, 43, 48, 57, 67, 75, 84 |
| aiassist/research/annotation.html | 2 | 5, 23 |
| aiassist/research/pagination.html | 2 | 4, 6 |
| aiassist/studio.html | 1 | 145 |
| base.html | 4 | 83, 84, 85, 87 |
| components/icon.html | 1 | 1 |
| evaluations/analytics.html | 2 | 25, 42 |
| evaluations/detail.html | 8 | 6, 16, 18, 25, 82, 84, 126, 148 |
| evaluations/hub.html | 2 | 16, 135 |
| events/certificate.html | 1 | 69 |
| events/certificate_verify.html | 2 | 11, 29 |
| events/dashboard.html | 1 | 147 |
| events/detail.html | 9 | 19, 45, 209, 214, 255, 269, 280, 304, 310 |
| events/list.html | 2 | 121, 254 |
| events/media_ai.html | 10 | 16, 24, 34, 45, 48, 63, 66, 78, 89, 105 |
| feedback/list.html | 9 | 15, 39, 101, 122, 131, 137, 143, 165, 165 |
| finance/hub.html | 3 | 18, 145, 158 |
| finance/transaction_detail.html | 8 | 6, 15, 30, 31, 37, 38, 42, 47 |
| notifications/list.html | 3 | 19, 30, 36 |
| operations/_task_table.html | 1 | 20 |
| operations/discipline_center.html | 4 | 16, 82, 109, 122 |
| operations/event_detail.html | 8 | 6, 19, 19, 20, 55, 63, 71, 102 |
| operations/event_hub.html | 1 | 17 |
| operations/task_detail.html | 15 | 7, 18, 33, 40, 52, 61, 62, 71, 102, 118, 125, 131, 167, 181, 186 |
| operations/task_list.html | 3 | 36, 53, 154 |
| organization/advisor_overview.html | 2 | 142, 162 |
| organization/apply_membership.html | 4 | 9, 13, 20, 73 |
| organization/department_detail.html | 8 | 194, 371, 457, 468, 473, 476, 658, 660 |
| organization/governance_center.html | 1 | 270 |
| organization/workspace_home.html | 4 | 31, 133, 146, 332 |
| organizing/budget.html | 3 | 86, 92, 96 |
| organizing/department_detail.html | 17 | 27, 35, 38, 45, 46, 47, 48, 54, 57, 57, 57, 67, 75, 79, 93, 110, 112 |
| organizing/department_form.html | 1 | 73 |
| organizing/department_list.html | 1 | 29 |
| organizing/event_report.html | 19 | 58, 66, 71, 74, 89, 102, 117, 130, 145, 157, 163, 178, 194, 208, 213, 226, 231, 246, 256 |
| organizing/expense_form.html | 1 | 29 |
| organizing/my_tasks.html | 14 | 30, 49, 53, 62, 77, 79, 81, 92, 94, 96, 102, 104, 124, 128 |
| organizing/partials/task_card.html | 7 | 4, 11, 17, 26, 34, 61, 64 |
| pages/about.html | 4 | 42, 43, 44, 118 |
| pages/dashboard.html | 17 | 40, 71, 94, 97, 107, 158, 162, 177, 180, 182, 224, 237, 237, 287, 290, 307, 326 |
| pages/for_organizers.html | 1 | 83 |
| pages/home.html | 2 | 38, 206 |
| pages/partials/home_activity.html | 1 | 11 |
| partials/app_notifications.html | 1 | 27 |
| partials/floating_chat.html | 8 | 108, 109, 116, 122, 125, 133, 151, 398 |
| partials/pagination.html | 4 | 22, 25, 43, 46 |
| partials/public_footer.html | 3 | 13, 14, 15 |
| programs/document_detail.html | 13 | 8, 15, 36, 64, 65, 67, 74, 77, 86, 126, 152, 212, 290 |
| programs/document_vault.html | 6 | 80, 93, 95, 98, 104, 108 |
| programs/proposal_detail.html | 17 | 8, 25, 26, 27, 29, 32, 41, 49, 82, 87, 95, 103, 121, 161, 189, 197, 206 |
| programs/proposal_hub.html | 3 | 52, 53, 54 |
| programs/training_practice_hub.html | 7 | 44, 45, 46, 47, 197, 198, 199 |
| public_portal/home.html | 6 | 69, 84, 306, 325, 338, 346 |
| recruitment/apply.html | 1 | 55 |
| recruitment/home.html | 5 | 21, 23, 29, 39, 63 |
| recruitment/my_application.html | 2 | 23, 39 |
| recruitment/review_detail.html | 5 | 28, 51, 57, 68, 74 |
| recruitment/review_list.html | 1 | 33 |
| registrations/checkin.html | 7 | 15, 33, 34, 35, 36, 54, 59 |
| registrations/my_tickets.html | 17 | 89, 115, 120, 123, 124, 139, 168, 170, 203, 210, 228, 231, 233, 237, 238, 250, 268 |
| registrations/partials/payment_rows.html | 1 | 30 |
| registrations/ticket_print.html | 1 | 74 |
| registrations/transfer.html | 7 | 32, 33, 49, 56, 61, 77, 89 |
| social/abuse_reports.html | 2 | 28, 30 |
| social/feed.html | 4 | 18, 110, 116, 160 |
| social/messaging.html | 2 | 25, 181 |
| social/music_hub.html | 3 | 34, 34, 143 |
| social/partials/post_card.html | 10 | 17, 19, 21, 26, 54, 70, 80, 86, 100, 154 |
| social/playlist_detail.html | 4 | 8, 29, 41, 75 |
