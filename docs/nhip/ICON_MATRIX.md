# Nghiệm thu 32 biểu tượng

Đã render từng SVG ở 20, 24 và 46 px trên cả hai nền trong Chrome. Nút Thử gọi chuyển động tương ứng với điều kiện của biểu tượng. Cột kết quả chỉ áp dụng cho biểu tượng đợi xác nhận. Với các biểu tượng còn lại, thao tác kích hoạt được ghi ở cột riêng. Cột cuối phân biệt điểm tích hợp với luồng nghiệp vụ đã trực tiếp thử.

| Khóa | Chuyển động | Nghỉ | Hover | Nhấn Thử | Kết quả ở trang thử | Giảm chuyển động | Vị trí và mức xác minh thực tế |
|---|---|---|---|---|---|---|---|
| `calendar` | Nốt nhảy −6px, nghiêng 20° rồi hạ (420 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Lịch tập trên Trang chủ |
| `ticket` | Sao xoay 144°, phóng 1.28 rồi thu (420 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Sự kiện và vé trên Trang chủ |
| `check` | Nét tích vẽ từ trái sang phải, dài 20 đơn vị (420 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Công việc trên Trang chủ theo quyền |
| `music` | Hai đệm giãn ngang 1.18 → 0.92 → 1 (420 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Music Coach hoặc Góc âm nhạc theo cấu hình |
| `spark` | Mắt khép còn 8% chiều cao rồi mở (420 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Trợ lý KMG ở thanh chính và Trang chủ |
| `grid` | Xoay 180° từng cuộn quanh tâm riêng (420 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Không gian CLB trên Trang chủ |
| `home` | Mái nhấc 2px rồi khớp lại (240 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Trang chủ, Tổng quan |
| `users` | Hai đầu nghiêng vào nhau 6° (300 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Liên kết Cộng đồng |
| `folder` | Nắp trước mở 12°, giấy nâng 2px (280 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Kho tài liệu trong menu |
| `settings` | Vành răng xoay 30° (260 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Nhóm Quản lý trong menu |
| `sliders` | Hai núm dịch ngược chiều 3px rồi trả (220 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Mở tùy chỉnh trải nghiệm |
| `sun` | Sau đổi, tia thu rồi chuyển hình bằng opacity (240 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Nút giao diện sáng/tối |
| `volume` | Bật hiện lần lượt 2 cung cách 45ms, tắt hiện gạch (200 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Nút âm và công tắc trong hộp tùy chỉnh |
| `bell` | Tin mới lắc quanh móc ±10° hai nhịp, gộp tin 5 giây (380 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Thông báo và tin đến khi mở hội thoại. Chưa kích hoạt tin đến từ phiên thứ hai |
| `chat` | Ba chấm nhô 2px lệch 45ms khi mở (300 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Mở tin nhắn |
| `heart` | Bật 0.9 → 1.18 → 1, 5 tia khi thành công, bỏ thích thu nhẹ (320 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Đạt trên feed bằng tap, hoàn tác khi mất mạng |
| `image` | Mặt trời ló lên 3px khi chọn ảnh (240 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Đã chọn ảnh trong form đăng bài, quan sát hoạt ảnh và xóa lựa chọn trước khi tải lên |
| `send` | Sau gửi thành công dịch 5px chéo, mờ rồi trở lại (260 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Đã xác nhận gửi và nhận SSE trong Trợ lý. Chưa gửi tin giữa hai tài khoản |
| `menu` | Khi mở, hai nét xoay ±45°, nét giữa mờ (200 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Mở menu mobile |
| `x` | Nhấn co 0.92, đóng khung ngay (100 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Đóng hộp tùy chỉnh |
| `record` | Nhấn xoay rãnh 180°, đệm nảy ngang 1.12, mặt đứng yên (490 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Linh vật trên Trang chủ, bốn nốt trong video |
| `search` | Khi focus, vệt sáng lướt một lần (200 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Điều khiển có biểu tượng tìm kiếm |
| `profile` | Vòng viền vẽ 90° khi mở (220 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Trang cá nhân trong menu tài khoản |
| `qr` | Vé trượt lên 8px, giữ mã thật tĩnh, không che vùng quét (300 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Liên kết Vé của tôi. Chưa quét bằng camera thật |
| `attendance` | Sau xác nhận, dấu hạ 6px rồi nảy lại 2px (360 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Trạng thái xác nhận điểm danh. Đã chạy hồi quy check-in, chưa thao tác thiết bị thật |
| `award` | Sau nhận mới, huy chương bung 0.8 → 1.08 → 1, 6 sao (620 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Thông báo phê duyệt vinh danh. Chưa tái hiện việc cấp mới qua giao diện |
| `training` | Lật góc giấy 14° khi mở (260 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Mở lịch tập/đào tạo |
| `stage` | Hai luồng sáng mở 12° rồi dừng (320 ms) | Đã render | Đạt | Đạt | Không áp dụng | Đạt | Mở danh sách show và nhãn chương trình |
| `mic` | Thân nghiêng 8° khi chọn, chỉ hiển thị sóng khi đang thu (280 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Điểm vào duyệt tuyển và tiêu đề gợi ý casting. Vùng này không có nghiệp vụ ghi âm |
| `security` | Chốt hạ 2px khi lưu thành công (240 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Thông báo thu hồi phiên thành công. Chưa thu hồi phiên qua trình duyệt |
| `error` | Hiện nét cảnh báo, giữ mô tả lỗi cạnh trường (180 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Đạt ở trang thử | Đạt | Thông báo lỗi Django. Feed đã thử mất mạng và đọc thông báo lỗi |
| `loading` | Nhấp lệch 90ms khi chờ trên 300ms, dừng sau 3 vòng (700 ms) | Đã render | Không áp dụng, đã kiểm tra đứng yên | Đạt | Không áp dụng | Đạt | Đã quan sát tín hiệu bắt đầu và kết thúc chờ trong Trợ lý KMG, hoạt ảnh khi chờ trên 300 ms, tối đa ba lượt |

## Biểu tượng còn lại

Các khóa tĩnh sau đây xuất hiện trong template và tiếp tục dùng bộ tiện ích KMG sẵn có. Chúng phục vụ thao tác ngoài danh sách 32, ví dụ mũi tên, khóa, tải xuống và thanh toán. Các lớp Bootstrap có sẵn ở khu vực chuyên môn vẫn phục vụ đúng nghiệp vụ.

`arrow-left`, `arrow-right`, `check-circle`, `chevron-right`, `clock`, `compass`, `download`, `edit`, `eye`, `file-text`, `guitar`, `info`, `key`, `layers`, `lock`, `logout`, `map-pin`, `palette`, `plus`, `refresh`, `star`, `trash`, `wallet`.

Ảnh ba pha của sáu hình mẫu và linh vật nằm tại `D:/clubevent/kmg-nhip-evidence/motion.html`. Kết quả đo từng biểu tượng nằm trong `icon-matrix.json` và `extra.json` cùng thư mục.
