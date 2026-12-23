# Show, vé và check-in

**VERIFIED** theo các ca dưới đây trên MySQL cô lập. Đã chạy route_qa.py và các test Django, đối chiếu bản ghi hoặc nội dung phản hồi. Các ca riêng biệt dùng fixture tổng hợp, chưa chạy một phiên thanh toán thật xuyên suốt.

| Bước | Kiểm tra và kết quả | Nguồn |
|---|---|---|
| 1–3 | Tạo, cập nhật show, đọc lại địa điểm và poster | events:create, events:update |
| 4–8 | Tạo hạng, giá, quota và vượt sức chứa, mở bán, trạng thái DB. Cửa sổ thời gian kiểm qua suite đặt vé, chưa xác minh toàn bộ UI cấu hình | events:tt_create, events:set_status, registrations.tests |
| 9–13 | Đặt, giữ, thanh toán mô phỏng, xác nhận, phát hành. Thiếu tiền vẫn pending, webhook lặp không ghi nhận hai lần | BookingRefTests, SepayWebhookTests, test_payment_then_two_scans |
| 14–17 | QR, quyền chủ vé, in, chuyển chủ, chủ cũ bị chặn | test_print_and_transfer_change_ownership |
| 18–19 | Quét lần đầu và quét lại, kiểm tra tiến độ | test_payment_then_two_scans, test_operator_payment_csv_and_scan_progress |
| 20–22 | Hủy, rời hàng chờ, đua đặt chỗ, giới hạn theo người dùng | test_waitlist_leave_before_owner_cancels, RegistrationsConcurrencyTests |
| 23–24 | CSV theo quyền và tổng doanh thu từng show | test_operator_payment_csv_and_scan_progress, events:dashboard |

Trước sửa, lọc theo thời điểm bắt đầu làm lẫn show đang diễn và show đã kết thúc. events/views.py và templates/events/list.html phân loại theo kết thúc thực tế hoặc mặc định hai giờ. Lịch sử tham dự dựa trên vé đã check-in của chính người xem. test_event_time_filters_and_attended_owner và test_int01 của public_portal kiểm tra phạm vi lịch sử và show nội bộ. Không cập nhật dữ liệu show cũ.
