# Kiến trúc Music Coach

![Music Coach](uml/svg/music-coach.svg)

## Làm được gì

- So vị trí đầu ngón tay trong một ảnh với thế bấm mở của 8 hợp âm: C, D, E, G, A, Am, Dm, Em.
- Nêu vị trí khớp, khác và thiếu theo dây và ngăn phím.
- Chế độ trực tiếp (thử nghiệm): xem camera, báo ngay ngón nào sai dây hoặc sai ngăn và phải đặt ở đâu.
- Phòng luyện có lên dây, đếm nhịp, sơ đồ hợp âm và nhật ký tập. Lên dây và đếm nhịp chạy trong trình duyệt.
- Lên dây có 8 kiểu dây, chỉnh từng dây nửa cung, nốt La chuẩn từ 415 đến 466 Hz. Trình duyệt nhớ lựa chọn.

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

Khi dùng mô hình trên máy chủ, ảnh tối đa 1 MB và 2 triệu điểm ảnh, chỉ JPEG, xử lý trong bộ nhớ rồi bỏ. Không lưu ảnh, không gửi ra ngoài.

## Chế độ trực tiếp

Mọi bước chạy trong trình duyệt. Trang chỉ được nối về máy chủ của chính nó (`Content-Security-Policy: connect-src 'self'`), hình camera không được gửi hay lưu.

| Bước | Hàm hoặc lớp | Ghi chú |
|---|---|---|
| Đánh dấu cần đàn | `static/js/music_coach_live.js` | Dừng một khung hình, chạm bốn điểm bằng chuột hoặc phím mũi tên |
| Bám theo cần đàn | `BoardTracker` trong `static/js/coach_core.js` | So các mảnh ảnh giữa hai khung. Mất dấu thì tìm lại trên toàn khung, không chắc thì báo |
| Tìm 21 điểm bàn tay | MediaPipe HandLandmarker, bản web 0.10.21 | Chạy trên card đồ hoạ, không được thì chạy trên bộ xử lý |
| Quy ra dây và ngăn | `Fretboard`, `nearestCell` | Cùng phép biến đổi với `geometry.py` |
| So với thế bấm | `judge`, `explain` | Gộp 0,35 giây gần nhất, kết quả phải giữ 0,3 giây mới hiện |
| Chỉnh lệch theo người tập | `learnOffset` | Nút "Tay tôi đang bấm đúng" |

### Bật chế độ trực tiếp

Mặc định tắt. Cần cả hai:

1. `MUSIC_COACH_ENABLED` và `MUSIC_COACH_LIVE_ENABLED` bằng 1.
2. `MUSIC_COACH_LIVE_ASSETS` trỏ tới thư mục có đủ bốn tệp dưới đây, rồi chạy `collectstatic`.

| Tệp | Nguồn | SHA-256 |
|---|---|---|
| `vision_bundle.mjs` | npm | `40f4123dfcd75cfa58add046919cc6f52fde66f009ff582997c09ba54c6ba27c` |
| `vision_wasm_internal.js` | npm | `4a97e2520ba506c680ecd6ba6acfb146888afa0e2746d57f205352bc6ebb82eb` |
| `vision_wasm_internal.wasm` | npm | `f00ec4731faa23b3e714d00e88d4d10e2df5c0a427d3a2b4ae6e3526fdd14ef7` |
| `hand_landmarker.task` | mô hình MediaPipe | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |

Ba tệp đầu lấy từ gói npm `@mediapipe/tasks-vision` bản 0.10.21, giấy phép Apache-2.0. Tệp cuối là mô hình bàn tay của MediaPipe đang dùng cho phần phân tích ảnh.

Không nâng phiên bản khi chưa kiểm lại: các bản mới hơn tự gửi số liệu sử dụng về Google (`odml.pa.googleapis.com`, `play.googleapis.com`). Phía máy chủ vì thế ghim `mediapipe==0.10.33`. Bản dùng Nginx phải thêm `'wasm-unsafe-eval'` vào `script-src` nếu muốn bật.

### Giới hạn

- Camera phải hơi chếch về phía đầu đàn. Quay chính diện khi các ngón co lại thì mô hình thường không thấy tay; trang nói "Chưa thấy tay bấm", không đoán.
- Mỗi lần chỉ xem một hợp âm trong 8 thế bấm mở.
- Lần mở đầu tải khoảng 12 MB.

## Mức độ đã kiểm chứng

- Phép biến đổi phối cảnh và phép so thế bấm có bài kiểm thử với toạ độ dựng sẵn.
- Chế độ trực tiếp, thử trên Chrome với hai ảnh và một đoạn video người đàn thật có giấy phép mở: ảnh thế bấm La trưởng chụp chếch được báo khớp khi chọn A; khi chọn Am, trang chỉ đúng ngón áp út và nói chỗ phải đặt. Ảnh thứ hai chụp chính diện: báo chưa thấy tay. Video 249 khung hình: bám cần đàn không mất dấu. Không có kết nối ra ngoài.
- Hai ảnh và một video là quá ít để gọi là đo độ chính xác.
- Trên trình duyệt thật: hợp âm C chỉ đúng được báo khớp, sai một ngón được nêu đúng dây và ngăn; ảnh không có tay thì mô hình yêu cầu chụp lại.
- Độ chính xác trên người đàn thật **chưa đo**. Cần bộ ảnh có đồng ý sử dụng và người chơi đàn gán nhãn; `aiassist/music_coach/research` có công cụ chuẩn bị.
- Vì vậy khi giới thiệu chỉ nói "gợi ý tham khảo", không nêu phần trăm chính xác.

Các bảng `music_*` trong cơ sở dữ liệu dành cho phần nghiên cứu này và chưa có dữ liệu thật.
