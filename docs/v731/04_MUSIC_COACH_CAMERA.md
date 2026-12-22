# Music Coach và camera

Chạy `node deployment/music_coach_qa/camera_v73.cjs` trên bản vá. Giữ tất cả kiểm tra trước và thêm trường hợp từ chối, bận, thiếu API hoặc thiết bị, webcam USB chỉ có deviceId, sự kiện ended cũ, xoay kích thước, ảnh vượt giới hạn. Mock đạt. Chuyển sang thiết bị dự phòng dùng hướng mong muốn, hủy kết quả phân tích cũ khi mở camera mới. Trạng thái gương chỉ lưu theo thiết bị trong RAM. Khung gốc và bốn mốc dùng chung tọa độ, phép lật chỉ áp dụng một lần.

Chrome 159 trên Windows với thiết bị video giả, chế độ cảm ứng và cờ MUSIC_COACH_ENABLED chỉ bật trên fixture. Đạt 16 kích thước, đổi dọc/ngang, lật, chụp, video track ended, không có audio track, reload không tự mở lại camera. Mock phân tích kiểm tra payload, không gửi ảnh thật. Chưa xác nhận suy luận CV bằng mô hình thật.

Khi tắt cờ, endpoint cố ý trả 404. Trang debug Django của profile test tràn 67, 27, 12px ở 320, 360, 375px. Đây là trang chẩn đoán của Django và không được đưa lên public. Giữ nguyên cờ production.

Windows báo có một thiết bị camera. Webcam thật, camera trước/sau Android và iOS đều NOT TESTED. Không tự cấp quyền. Không có MediaRecorder hay getUserMedia audio trong luồng Coach. Thu, dừng, phát lại bản thu và phân tích microphone chưa được xác minh. 18 âm thanh giao diện qua Web Audio đã kiểm tra riêng, kể cả mute và giảm chuyển động.
