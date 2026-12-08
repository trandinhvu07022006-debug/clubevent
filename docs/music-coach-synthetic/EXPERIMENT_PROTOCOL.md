# Giao thức thực nghiệm

1. Đọc manifest, kiểm đường dẫn, loại tệp, checksum và độ đầy đủ. Với `--validate-only`, CLI dừng tại đây.
2. Chạy `project_fingertips` và `compare` cho 96 fixture qua A/B/C. A dùng tọa độ fixture và geometry gốc; B dùng đầu vào tham chiếu với geometry gốc; C dùng tọa độ fixture và hai thanh ngăn trong. Kit v1 cung cấp cùng bộ tọa độ cho A và B.
3. Đối chiếu ô dây/ngăn, ô thiếu/thừa, trạng thái và phép chiếu. Ngưỡng sai khác `1e-5` áp dụng với góc, thanh ngăn và đầu ngón trong hệ tọa độ chuẩn hóa.
4. Node dùng `decodeWav` và `analyzeAudio` của trình duyệt để kiểm PCM, waveform, FFT/Hann, YIN và trạng thái. Ngưỡng manifest giữ nguyên 35 cents cho dây gảy/nốt lệch và 10 cents cho sin. Kiểm im lặng, nhiễu, đoạn ngắn và decoder riêng. Tám file đa âm có kết quả quan sát.
5. SQLite và MySQL được kiểm migration drift, schema và seed trong lab tạm. Probe metadata chỉ ghi trong transaction rollback. `--full-mysql` chạy toàn bộ regression trên instance cách ly.
6. Mỗi lượt xuất Run ID, Git SHA, trạng thái worktree, version/hash manifest, runtime, tham số, kết quả từng mẫu và độ trễ. CLI trả mã lỗi khi hỏng cổng bắt buộc.

Sai số cents dùng `1200 × log2(f_dự_đoán / f_tham_chiếu)`. Sai số Hz tuyệt đối lấy độ lớn hiệu; tỉ lệ chia cho f tham chiếu. Thời gian CV gồm hiệu chỉnh, chiếu và so khớp. Audio tính giải mã PCM và DSP sau khi xác minh hash.

Ảnh guitar thật chạy riêng với checkpoint cục bộ qua `aiassist.music_coach.research.experiment`. Báo cáo thăm dò không ghép với chỉ số software correctness.
