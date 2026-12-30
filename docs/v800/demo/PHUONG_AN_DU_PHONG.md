# Phương án dự phòng khi trình diễn

| Sự cố | Dấu hiệu | Cách xử lý | Nói |
|---|---|---|---|
| Mất Internet | Đường công khai không mở | Dùng `http://localhost:18800`. Toàn bộ kịch bản chạy trên máy, không cần mạng | "Bản này chạy trên máy em, không cần Internet." |
| Thư OTP chậm | Chờ quá 30 giây khi dùng Gmail thật | Mặc định bản trình diễn không dùng Gmail: mở `HOP_THU_KMG_DEMO.bat`. Nếu đã bật gửi thật mà chậm, đăng nhập `khach` đã xác minh sẵn và đi tiếp từ bước đặt vé | "Thư đang chờ máy chủ thư. Em dùng tài khoản đã xác minh để đi tiếp." |
| Camera không chạy ở check-in | Nút quét không hiện hoặc màn hình đen | Nhập mã vé bằng tay ở ô ngay dưới | "Tại cửa luôn có cách nhập tay." |
| Camera không chạy ở Music Coach | Trình duyệt từ chối | Chọn tải ảnh đã chuẩn bị | |
| Mô hình bàn tay không chạy hoặc nhận sai | Báo cần chụp lại, hoặc ô "Tự chỉ đầu ngón" bị khoá ở trạng thái bật | Bật "Tự chỉ đầu ngón" rồi chạm vào từng ngón | "Em chỉ vị trí ngón, máy so với thế bấm chuẩn." |
| Mô hình ngôn ngữ trên máy không chạy | | Không ảnh hưởng: mặc định KMG AI trả lời bằng luật và dữ liệu | "Trợ lý không phụ thuộc mô hình ngôn ngữ." |
| Trang không phản hồi | | `STOP_KMG_DEMO.bat` rồi `START_KMG_DEMO.bat`, mất dưới một phút | |
| V8 lỗi hẳn | Khởi động lại vẫn lỗi | `ROLLBACK_KMG_DEMO.bat` mở bản V7.3.6.9 trên đường công khai (cần Internet) | "Em chuyển sang bản ổn định trước đó." |
| Dữ liệu bị thao tác nhầm | | `RESTORE_KMG_DEMO.bat` với bản sao lưu lúc chuẩn bị, hoặc `RESET_KMG_DEMO.bat` nếu có một phút rưỡi | |
| Đêm nhạc trong dữ liệu đã qua giờ | Không đặt vé được | `RESET_KMG_DEMO.bat` | |

Trước giờ trình diễn, mở thử `https://kmg.vudz.workers.dev/`. Đường công khai chạy từ máy này: sau khi tắt rồi bật máy, nó báo "Tạm mất kết nối" cho đến khi máy chủ và Tunnel của bản cũ được mở lại. Khi đó `ROLLBACK_KMG_DEMO.bat` cũng không dùng được. Ghi nhận ngày 30/12/2026.

Mang theo: ảnh chụp từng bước trong gói nghiệm thu, thư mục `14_PRESENTATION/ANH_12_BUOC`. Nếu máy hỏng hoàn toàn, trình bày bằng ảnh và nói rõ đây là ảnh chụp.
