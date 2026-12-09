# KMG Sonic Engine

Âm tổng hợp bằng Web Audio API. Sóng tam giác ngắn tạo tiếng gõ gỗ. Các quãng sine có attack 8 ms và decay ngắn tạo cảm giác piano điện nhẹ. Mỗi cue dùng 1–3 nốt, khoảng 45–290 ms, tối đa ba cue đang phát. Âm lượng ban đầu 25%, mặc định tắt.

| Nhóm | Cue và điểm gọi |
| --- | --- |
| Điều hướng | `press` gửi câu hỏi; `select` tab/liên kết; `toggle_on` và `toggle_off` tùy chọn; `panel_open` và `panel_close` disclosure/Bootstrap; `drag_start` bắt đầu kéo |
| Phản hồi | `drop` sau POST Kanban thành công; `success` thử âm; `warning` và `error` theo phản hồi/lỗi; `ticket_confirmed` sau xác nhận thanh toán nhóm; `checkin_success` sau check-in nhập tay hợp lệ; `ai_complete` khi nhận kết quả hoàn chỉnh |
| Thông báo | `notification` khi mở chuông có thông báo chưa đọc và khi nghe thử nhóm phù hợp |

`KMGSound.play(cue)`, `setEnabled`, `setVolume`, `setCategoryEnabled` và `stopAll` quản lý một ngữ cảnh âm thanh. `unlock(event)` kiểm tra thao tác tin cậy. Mỗi lần reload cần thao tác mới để khởi tạo. Tùy chọn lưu ở `localStorage` có xử lý ngoại lệ khi storage bị chặn. Cooldown giữa hai cue 45 ms, cùng cue 110 ms cho điều hướng và 300 ms cho phản hồi/thông báo.

Tab ẩn và pagehide dừng cue. Music Coach và Research dùng chế độ im lặng theo trang. Check-in khóa âm từ khi yêu cầu camera tới khi dừng stream; xác nhận bằng chữ, màu và phản hồi rung sẵn có. Máy không hỗ trợ Web Audio vẫn dùng đầy đủ luồng thanh toán, AI và Workspace. Các cue thất bại khi chính sách autoplay từ chối, với trạng thái trực quan tương ứng.

Thiết kế tham khảo tên cue theo ý nghĩa, mô phỏng âm tại chỗ, quãng âm nghe rõ trên loa nhỏ và phản hồi có nhịp thị giác: [UI SFX](https://uisfx.com/) · [SpaceUI Sounds](https://sounds.spaceui.one/) · [SND](https://snd.dev/) · [Foley](https://usefoley.dev/) · [Chrome Music Lab](https://musiclab.chromeexperiments.com/) · [Google Design](https://design.google/library/ux-sound-haptic-material-design).
