# Dataset Card · KMG Synthetic Test Kit v1

| Thuộc tính | Giá trị |
|---|---|
| Dataset code / version | `kmg-synthetic-test-kit` / `1.0.0` |
| Nguồn | ZIP do chủ dự án cung cấp |
| Source type / purpose | `synthetic` / `software_testing` |
| Human subject | false |
| Expert reviewed | false |
| Eligible for real-world benchmark | false |
| ZIP SHA-256 | `0098e4240de19bcf104e5341750f929189867a7ef4ba4f5445aadecaa7202dd7` |
| SHA-256 tổ hợp manifest | `810d2780b897455baff3dde243c3759b0b9ca1f77ce726ea9072898843aa18d7` |

Đã kiểm tra 210 thành phần ZIP, đường dẫn, kích thước, bản trùng và CRC khi giải nén. 196/196 media được đối chiếu SHA-256 với manifest. Danh sách media khớp thư mục và 196 ID/hash đều duy nhất.

**CV.** 96 PNG 960 × 540. Tám hợp âm C, D, E, G, A, Am, Dm, Em. Mỗi hợp âm có ba phối cảnh và bốn tình huống. Kỳ vọng 24 khớp, 24 khác mẫu và 48 thiếu bằng chứng. PNG là sơ đồ đầu ngón, dây và ngăn vẽ theo tọa độ công thức.

**WAV.** 78 mẫu nốt đơn qua sáu dây và ngăn 0–12, 8 hợp âm đa âm, 6 nốt lệch cao độ, 2 sin tham chiếu và 6 ca biên. Có 99 WAV PCM16 16 kHz, mono/stereo và dài 0,03–1,00 giây. Một tệp cố ý sai định dạng giữ nguyên SHA-256 để thử decoder.

README, generator, manifest và runner gốc đã được xem trước khi dùng. Hai runner geometry/audio được chạy đối chiếu trên baseline. Manifest độc lập giữ toàn bộ fixture ngoài luồng consent và review của Dataset Lab.
