# Music Coach, camera và micro

Flag MUSIC_COACH_ENABLED đang bật trên Windows production tại thời điểm chẩn đoán. QA bật Coach để thử, còn research tắt theo profile. Camera và micro có nút xin quyền riêng.

| Kiểm tra | Kết quả |
|---|---|
| Node camera_v73.cjs | PASS. Kiểm facingMode và USB thiếu facingMode, đổi trước/sau, mirror khi đổi hướng, trả tọa độ ảnh gốc, yêu cầu quyền bị từ chối, camera bận/thiếu/bị ngắt, callback cũ, giải phóng track và từ chối tệp quá lớn. |
| Chrome với camera giả | PASS. Capture chỉ có video, thao tác lật, xoay viewport, chụp, track kết thúc, reload xóa stream. |
| Chrome với micro giả | PASS. MediaRecorder thu riêng audio, giải mã trong Web Audio, đo RMS dBFS, nghe lại, nhả track sau dừng, đóng panel xóa bản thu, nhánh từ chối quyền có hướng dẫn. |
| Thời lượng và dữ liệu | Giới hạn mỗi lần thu 20 giây trong code. Bản thu và thông số ở RAM trên thiết bị, không upload. Chỉ đánh giá mức tín hiệu của bản thu. |
| Webcam laptop, USB, điện thoại và micro vật lý | BLOCKED, chưa có phiên cấp quyền phần cứng của chủ máy. Không có kết luận về chất lượng hình, âm hoặc cao độ thực. |

[Kiểm thử audio bằng thiết bị giả](../../deployment/v732/audio_qa.py) · [test camera](../../deployment/music_coach_qa/camera_v73.cjs)
