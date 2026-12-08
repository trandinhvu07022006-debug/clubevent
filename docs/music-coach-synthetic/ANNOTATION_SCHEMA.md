# Schema annotation và báo cáo

Hai manifest có `schema_version=1`, `dataset`, `synthetic=true` và `samples`. Hàng media có `sample_key`, `kind`, `media_ref`, `sha256`, `synthetic=true` và `eligible_for_real_benchmark=false`. Media phải khớp tên ID trong thư mục `cv/` hoặc `audio/`. Scene và session của sơ đồ là mã của fixture.

| Nhánh | Trường | Cách đọc |
|---|---|---|
| CV | `target_chord`, `case`, `corners`, `wire_ends` | Bốn mốc theo thứ tự đầu lược/dây 6, đầu lược/dây 1, ngăn 3/dây 1, ngăn 3/dây 6. Điểm theo hệ tọa độ chuẩn hóa. |
| CV | `tips`, `reference_tips` tùy chọn, `expected_cells_by_tip` | Mốc 8, 12, 16, 20; ô là cặp dây/ngăn. B dùng `tips` khi manifest không có đầu vào tham chiếu riêng. |
| CV | `upstream_reason`, `expected_status` | Ca `no_hand` để trống đầu ngón. |
| WAV | `category`, `sample_rate`, `duration_seconds`, `channels` | Đối chiếu với header PCM; tệp lỗi có kỳ vọng `rejected`. |
| WAV | `expected` | Status; khi có nốt gồm Hz, MIDI và ngưỡng cents. Giá trị null dùng cho quan sát đa âm. |

Kết quả từng mẫu gồm đầu vào kỳ vọng, đầu ra, thời gian và nguyên nhân lỗi. CV ghi cả ô thiếu/thừa và tọa độ trên mặt phẳng. WAV ghi Hz/MIDI/nốt, sai số Hz tuyệt đối, tương đối, cents và đỉnh FFT. Báo cáo phân biệt trạng thái thuật toán với PASS/FAIL/BLOCKED/NOT RUN.
