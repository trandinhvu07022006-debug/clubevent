# Show, bán vé và đối soát

Rehearsal đọc 6 show OPEN (4 PUBLIC, 2 INTERNAL). Cả 6 đã qua thời điểm bắt đầu và hạn đăng ký theo Asia/Ho_Chi_Minh. Có 4 hạng vé, quota tổng 260 và sold tổng 1. Trong 4 vé, 3 CANCELLED trị giá danh nghĩa 177.000 và 1 PENDING 59.000, 0 đã check-in. Giá trên vé chưa xác nhận thu tiền. Bốn mã vé và bốn mã đặt riêng. Một poster có file tương ứng. Cần dùng đúng bộ lọc lịch sử và quyền xem nội bộ.

| Phạm vi QA tổng hợp | Phép thử và giới hạn |
|---|---|
| Tạo, cập nhật show, ảnh, giá, quota, mở bán | Các bộ events và registrations chạy trên cả hai DB. Đã kiểm tra tham chiếu poster clone. Chưa có một video hoặc hành trình browser liên tục cho đủ cả 24 bước. |
| Đặt, giữ, hủy, xếp hàng, rời hàng | TicketFlowTests qua HTTP xác minh thay đổi DB sau redirect. Kiểm chuyển trạng thái và sold bằng assertions. |
| Thanh toán thử, xác nhận, mã QR, vé của tôi, chuyển nhượng | Các test dịch vụ/HTTP của registrations, gồm quyền chuyển và thay mã khi đổi chủ. In vật lý chưa thử. |
| Vé cuối | Bốn buyer song song cạnh tranh một chỗ. Đúng một vé được ghi, đúng một lượt bán. Có thêm bộ RC1 về quota theo người, hủy và đôn hàng, xác nhận trùng và check-in đồng thời. |
| Hai lần quét | Lần đầu cập nhật vé, lần hai báo đã dùng. Ca tải MySQL báo 100/100 lượt check-in, đặt đồng thời 60 vé trong 60 suất và từ chối 40 lượt. |
| Tài chính | So nội dung, số dòng và tổng theo trạng thái ở bản sao. Hoàn nguyên giao dịch thử trong test. Chưa thử với thiết bị in, ngân hàng hoặc đối soát sao kê thật. |

[Ca cạnh tranh vé cuối](../../registrations/test_rc1_concurrency.py) · [luồng HTTP](../../registrations/test_v731_flows.py) · [đối soát MySQL](03_DATABASE_RECONCILIATION.md)

Đã render giao diện từ bản phục hồi với quyền SELECT và so dữ liệu trong HTML. Khách thấy 4 show công khai trong bộ lọc đã qua, 0 trong bộ lọc sắp tới. Hai show còn lại là nội bộ. Cả 4 vé đều xuất hiện đúng lịch sử của chủ vé, gồm 3 vé hủy và 1 vé chờ. Không có vé đang hoạt động ở snapshot.
