# Phương án dự phòng khi trình diễn

| Sự cố | Dấu hiệu | Cách xử lý | Nói |
|---|---|---|---|
| Mất Internet | Đường công khai không mở | Dùng `http://localhost:18800`. Toàn bộ kịch bản chạy trên máy, không cần mạng | "Bản này chạy trên máy em, không cần Internet." |
| Link V8 trên Internet lỗi | "Tạm mất kết nối" | Chạy lại `START_KMG_ONLINE.bat`, hoặc dùng localhost | "Em chuyển sang bản chạy trên máy." |
| Thư OTP chậm | Chờ quá 30 giây | Xem mục Thư rác. Vẫn không có thì mở `HOP_THU_KMG_DEMO.bat`: bản trên máy luôn giữ một bản lưu, kể cả khi mất mạng. Bản Internet không giữ mã, nên đăng nhập `khach` đã xác minh sẵn và đi tiếp từ bước đặt vé | "Thư đang chờ máy chủ thư. Em dùng tài khoản đã xác minh để đi tiếp." |
| Camera không chạy ở check-in | Nút quét không hiện hoặc màn hình đen | Nhập mã vé bằng tay ở ô ngay dưới | "Tại cửa luôn có cách nhập tay." |
| Camera không chạy ở Music Coach | Trình duyệt từ chối | Chọn tải ảnh đã chuẩn bị | |
| Music Coach trực tiếp báo "Chưa thấy tay bấm" hoặc "Mất dấu cần đàn" | Chữ báo ở khung kết quả | Đưa camera chếch về phía đầu đàn, đánh dấu lại bốn mốc. Vẫn không được thì sang tab phân tích ảnh | "Bản này đang thử nghiệm. Không chắc thì nó nói chưa thấy, không đoán." |
| Trang thanh toán không hiện mã QR | Có dòng "Liên hệ BTC để nhận thông tin chuyển khoản" | Kiểm tra `D:\KMG\payment-recipient.json` có `owner_verified` là `true`, rồi `STOP` và `START` lại | "Chưa xác nhận tài khoản nhận thì hệ thống ẩn mã." |
| Có người muốn chuyển tiền thử | | Không cho chuyển: mã QR là tài khoản thật | "Đây là tài khoản thật, sự kiện này là dữ liệu mẫu, xin đừng chuyển." |
| Mô hình bàn tay không chạy hoặc nhận sai | Báo cần chụp lại, hoặc ô "Tự chỉ đầu ngón" bị khoá ở trạng thái bật | Bật "Tự chỉ đầu ngón" rồi chạm vào từng ngón | "Em chỉ vị trí ngón, máy so với thế bấm chuẩn." |
| Mô hình ngôn ngữ trên máy không chạy | | Không ảnh hưởng: mặc định KMG AI trả lời bằng luật và dữ liệu | "Trợ lý không phụ thuộc mô hình ngôn ngữ." |
| Trang không phản hồi | | `STOP_KMG_DEMO.bat` rồi `START_KMG_DEMO.bat`, mất dưới một phút | |
| V8 lỗi hẳn | Khởi động lại vẫn lỗi | `ROLLBACK_KMG_DEMO.bat` mở bản V7.3.6 trên đường công khai (cần Internet) | "Em chuyển sang bản ổn định trước đó." |
| Dữ liệu bị thao tác nhầm | | `RESTORE_KMG_DEMO.bat` với bản sao lưu lúc chuẩn bị, hoặc `RESET_KMG_DEMO.bat` nếu có một phút rưỡi | |
| Đêm nhạc trong dữ liệu đã qua giờ | Không đặt vé được | `RESET_KMG_DEMO.bat` | |

## Sau mỗi lần tắt rồi bật máy

Hai địa chỉ trên Internet đều chạy từ máy này, nên chúng báo "Tạm mất kết nối" cho đến khi được mở lại:

1. `START_KMG_ONLINE.bat` mở V8 tại `https://kmg-v8.vudz.workers.dev/`.
2. `START_KMG_LINK_CU.bat` mở bản an toàn V7.3.6 tại `https://kmg.vudz.workers.dev/`. `ROLLBACK_KMG_DEMO.bat` cần địa chỉ này.
3. `CHECK_KMG_ONLINE.bat` kiểm tra V8 từ Internet.

Trong lúc trình diễn, giữ máy bật, cắm sạc, có mạng và tắt chế độ ngủ.

Mang theo: ảnh chụp từng bước trong gói nghiệm thu, thư mục `14_PRESENTATION/ANH_12_BUOC`. Nếu máy hỏng hoàn toàn, trình bày bằng ảnh và nói rõ đây là ảnh chụp.
