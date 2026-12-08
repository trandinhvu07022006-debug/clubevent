# Bộ mẫu trình diễn cục bộ

Bộ mẫu đã chuẩn bị trên máy bàn giao tại `.local-pilot/academic-demo-kit/` của worktree demo. `SAMPLE_MANIFEST.json` ghi nguồn, giấy phép và SHA-256 của từng tệp. Thư mục này được Git bỏ qua.

| Tệp | Nội dung | Quan sát trong demo |
|---|---|---|
| `photos/13.jpg` | Hợp âm C, ảnh của Mjchael | Có 21 mốc và một ô hình học khác mẫu |
| `photos/05.jpg` | Hợp âm Dm, ảnh của Alexander Mikhalenko | Có 21 mốc với các đầu ngón bị loại |
| `photos/04.jpg` | Hợp âm D, ảnh của Alexander Mikhalenko | Thiếu bằng chứng do detector không tìm thấy tay |
| `audio/a3-220hz.wav` | Sin 220 Hz tổng hợp, PCM 16-bit mono 16 kHz, dài 0,75 giây | A3, MIDI 57 |
| `audio/silence.wav` | Mẫu PCM bằng 0 cùng định dạng | Im lặng, để trống tên nốt |

Ba ảnh là bản thu nhỏ QA của tư liệu CC BY-SA 3.0. Giao diện hiển thị ghi công và vẽ lớp phủ từ Lab. Ảnh dùng minh họa luồng xử lý. Hai tệp WAV là tín hiệu tổng hợp. [Ảnh C](https://commons.wikimedia.org/wiki/File:Chord_C.jpg) · [Ảnh Dm](https://commons.wikimedia.org/wiki/File:Accord_Dm_photo.jpg) · [Ảnh D](https://commons.wikimedia.org/wiki/File:Accord_D_photo.jpg)

## Chuẩn bị lại trên máy khác

1. Lấy ba ảnh thu nhỏ từ thư mục QA đã bàn giao hoặc theo trường `url` của đúng ID trong manifest. Giữ tên tệp tuần tự và so SHA-256 qua `Get-FileHash -Algorithm SHA256`. Khi tệp tải từ nguồn có bytes khác, mở bằng chức năng chọn ảnh thủ công rồi đặt lại bốn mốc. [Manifest QA](../music-coach-qa/PHOTO_MANIFEST.json)
2. Lưu ảnh trong `.local-pilot/academic-demo-kit/photos`. Launcher nhận đường dẫn này qua `--photos`. Checkpoint Hand Landmarker lấy từ môi trường CV cục bộ đã được kiểm tra.
3. Tạo lại hai WAV thử bằng thư viện chuẩn Python, hoặc dùng nút tín hiệu tổng hợp trên trang Audio.

```powershell
@'
from math import pi, sin
from pathlib import Path
from struct import pack
import wave

out = Path(".local-pilot/academic-demo-kit/audio")
out.mkdir(parents=True, exist_ok=True)
for name, tone_hz in (("a3-220hz", 220), ("silence", 0)):
    path = out / f"{name}.wav"
    if path.exists():
        continue
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(pack("<h", round(19000 * sin(2 * pi * tone_hz * n / 16000)))
                                 for n in range(12000)))
'@ | python -
```

SHA-256 trên máy bàn giao của `a3-220hz.wav` là `eaa8a304297f570e53b5226df36da59a98e94141ee341b14a42e91df47974d4b`, của `silence.wav` là `62b8f9d61609fca264a5bf857394f3757ab401e84371cec12c8749cde764ee29`.

[Khởi chạy và kịch bản 5 phút](DEMO_GUIDE.md)
