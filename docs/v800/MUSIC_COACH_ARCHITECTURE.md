# Kiến trúc Music Coach

![Music Coach](uml/svg/music-coach.svg)

## Làm được gì

- So vị trí đầu ngón tay trong một ảnh với thế bấm mở của 8 hợp âm: C, D, E, G, A, Am, Dm, Em.
- Nêu vị trí khớp, khác và thiếu theo dây và ngăn phím.
- Phòng luyện có lên dây, đếm nhịp, sơ đồ hợp âm và nhật ký tập. Lên dây và đếm nhịp chạy trong trình duyệt.

## Không làm được gì

- Không nghe âm thanh, không biết dây có kêu hay không, không đo lực bấm.
- Không nhận xét hợp âm chặn, thế tay khác hoặc nhạc cụ khác guitar.
- Không chấm điểm tay nghề. Kết quả luôn kèm giới hạn này.

## Các bước

| Bước | Nơi chạy | Ghi chú |
|---|---|---|
| Chọn ảnh hoặc camera | Trình duyệt | Thu nhỏ, đổi sang JPEG |
| Đặt bốn góc cần đàn | Trình duyệt | Người dùng kéo điểm |
| Tìm 21 điểm bàn tay | Máy chủ, `detector.py` | MediaPipe chạy tại chỗ. Cần thư viện `mediapipe` và tệp mô hình đặt sẵn |
| Tự chỉ đầu ngón | Trình duyệt | Dùng khi không có mô hình hoặc máy nhận sai. Chỉ gửi toạ độ, ảnh ở lại trên máy người dùng |
| Quy ra dây và ngăn | `geometry.py` | Biến đổi phối cảnh bốn góc |
| So với thế bấm | `engine.py` phiên bản 0.1.0 | Thiếu ngón thì trả lời chưa đủ căn cứ, không kết luận sai |

Khi dùng mô hình, ảnh tối đa 1 MB và 2 triệu điểm ảnh, chỉ JPEG, xử lý trong bộ nhớ rồi bỏ. Không lưu ảnh, không gửi ra ngoài.

## Mức độ đã kiểm chứng

- Phép biến đổi phối cảnh và phép so thế bấm có bài kiểm thử với toạ độ dựng sẵn.
- Trên trình duyệt thật: hợp âm C chỉ đúng được báo khớp, sai một ngón được nêu đúng dây và ngăn; ảnh không có tay thì mô hình yêu cầu chụp lại.
- Độ chính xác trên ảnh chụp người thật **chưa đo**. Cần bộ ảnh có đồng ý sử dụng và người chơi đàn gán nhãn; `aiassist/music_coach/research` có công cụ chuẩn bị.
- Vì vậy khi giới thiệu chỉ nói "gợi ý tham khảo", không nêu phần trăm chính xác.

Các bảng `music_*` trong cơ sở dữ liệu dành cho phần nghiên cứu này và chưa có dữ liệu thật.
