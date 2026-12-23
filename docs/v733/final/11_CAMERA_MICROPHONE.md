# Camera, âm thanh và Computer Vision

Đã sửa giải phóng thiết bị khi ẩn trang trong static/js/music_coach.js và music_coach_audio.js. Kiểm lại khi đổi tab bằng sự kiện visibilitychange. Không thu hình hay âm thanh người dùng thật.

| Ca | Kết quả |
| --- | --- |
| Trình duyệt có cửa sổ | Vào Coach không gắn stream video, điều khiển ghi âm sẵn sàng |
| camera_v73.cjs | Camera trước scaleX(-1), sau không lật, chuyển qua lại chỉ một stream, bỏ sự kiện cũ, dừng khi mất thiết bị hoặc ẩn trang, từ chối tệp quá lớn và lỗi quyền |
| media2.log | Camera giả chụp không lấy âm thanh, ended và reload. Microphone giả thu, dừng, phân tích tín hiệu và phát lại, dừng khi ẩn trang, nhánh từ chối quyền |
| Bộ Django | Logic Coach, phân tích và Studio trên input thử. Không đo độ chính xác ảnh thực địa |

VERIFIED cho các quan sát mô phỏng. NOT TESTED với webcam laptop, USB, camera trước/sau điện thoại và mic vật lý. Chưa xác nhận hướng ảnh sau xoay, điều khiển mirror thủ công trên mọi máy, tọa độ cần đàn so ảnh gốc, độ chính xác nốt và tay, tiếng ồn, cuộc gọi đến, thiết bị bận thực hay tài nguyên AudioContext sau nhiều giờ. Cần so chỉ báo phần cứng khi rời trang, từ chối quyền và thử lại khi có thiết bị.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
