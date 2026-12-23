# Vòng đời show, vé và thanh toán

Commit 7e35fed. Bộ lọc sắp tới trước đây chỉ so thời điểm bắt đầu. Model đánh dấu đã qua ngay khi bắt đầu. Event.in_period, is_happening, is_past, nhãn chi tiết, dashboard, portal và điều kiện nhận đăng ký hiện dùng cùng giới hạn hiệu lực. Khi thiếu ends_at dùng DEFAULT_EVENT_HOURS (2 giờ). Không cập nhật ngày trong DB.

| Tình huống | Điều kiện được đối chiếu |
| --- | --- |
| Sắp diễn, đang diễn, vừa kết thúc | OPEN hoặc CLOSED và thời điểm hiện tại trước bắt đầu, trong khoảng gồm đầu nhưng không gồm cuối, hoặc từ lúc kết thúc. DONE tính là đã qua |
| Thiếu kết thúc | Cộng giờ mặc định cả khi lọc SQL và hiển thị |
| Hủy ở tương lai hoặc quá khứ | Không nằm trong ba nhóm thời gian. Không cho mua hay vào hàng chờ |
| Bản nháp, INTERNAL và PUBLIC | Loại nháp khỏi nhóm thời gian, giữ lọc theo quyền trước khi lọc ngày. Không trả show nội bộ cho khách |
| Đã tham gia, chuyển nhượng, vé hủy | Lọc CHECKED_IN theo chủ hiện tại. Có vé chờ, đã hủy hoặc là chủ cũ không đủ điều kiện |
| Đăng ký | Chặn khi quá hạn hoặc hết show. Kiểm tồn kho và hạn ở luồng đặt và chờ |

89 test mục tiêu đạt. [Chuỗi kiểm thử](../06_EVENT_TICKET_ACCEPTANCE.md) gồm tạo và sửa poster, hạng vé, giới hạn, giữ chỗ, chuyển vé, QR, quét lại, hủy, xử lý thanh toán giả lập và webhook lặp. Kiểm tra bằng registrations/test_v731_flows.py, nhóm internal event, Sepay, concurrency và route_qa. Tải đồng thời xem [hiệu năng](12_PERFORMANCE.md). Sáu show lịch sử được xác minh bằng đối soát bản ghi, không chỉnh thành show tương lai. Chưa giao dịch tiền thật.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
