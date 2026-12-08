# Thiết kế baseline audio

`AudioClip` là PCM mono, kiểu float trong [-1,1], sample-rate dương và nguồn `synthetic` hoặc `reviewed_recording`. `AudioAnalysis` trả version thuật toán, thông tin nguồn, mốc thời gian giây, chuỗi cao độ, chroma 12 lớp C đến B, khoảng hợp âm và onset. Dùng `None` khi chưa có cao độ hoặc hợp âm đủ bằng chứng. Giữ đường xử lý xác định và ghi frame/hop/sample rate vào giao thức.

| Tầng | Baseline đề xuất | Kiểm thử synthetic |
|---|---|---|
| Input → tiền xử lý | Xác minh header, chuyển mono có kiểm soát, chuẩn hóa DC và đơn vị biên độ, giới hạn độ dài. | Im lặng, PCM đầy thang, clipping, stereo lệch pha, sample-rate sai. |
| Cao độ | YIN đo sai khác khi trượt hai đoạn tín hiệu, chuẩn hóa theo độ trễ và chọn cực tiểu phù hợp để tính `f0 = sample_rate / lag`. Thử pYIN trên chuỗi nốt đơn. [Bài báo YIN](https://pubmed.ncbi.nlm.nih.gov/12002874/) | Sin 82,41 Hz, 110 Hz và 440 Hz. Thử họa âm mạnh, nhiễu, rung tần và ngừng giữa các nốt. |
| Chroma và hợp âm | STFT cửa sổ Hann, quy năng lượng phổ về 12 lớp cao độ và so mẫu hợp âm bằng cosine similarity. Giữ khoảng trống khi năng lượng thấp hoặc hai mẫu khó tách. | Hợp âm C/E/G và biến thể đảo nốt, E/Em, pad im lặng và gảy theo thứ tự. |
| Onset | Spectral flux theo frame, chuẩn hóa cục bộ, chọn đỉnh cách nhau tối thiểu. | Chuỗi xung có onset biết trước, strum chậm và một đuôi tiếng dài. |
| Đánh giá | P50/P95, sai số cent, tỷ lệ sai octave, chord-weighted accuracy, precision/recall onset theo cửa sổ ghép. | Đo khoảng dung sai định trước và bảo đảm mẫu số bằng 0 trả N/A. |

YIN phân tích một cao độ nổi trội. Với hợp âm, chroma bỏ thông tin quãng tám và vị trí dây/ngăn, nên không thể dùng để xác nhận thế bấm. CNN hoặc mô hình chuỗi là đối chứng sau baseline khi có tập audio đủ nhãn. Tích hợp sau này qua timestamp và kết quả theo modality trên cùng phiên được đồng ý.

## Giao thức thử nghiệm trên bản ghi thật

- Dùng JAMS từ GuitarSet v1.1.0 để lấy onset, offset, MIDI và cao độ từng dây. Dùng tín hiệu trộn micro hoặc pickup làm đầu vào. Chỉ dùng tín hiệu từng dây khi kiểm tra chất lượng nhãn. Lưu kênh, tuning, phiên bản bộ nhãn, checksum và cách chuyển đổi timestamp. Giấy phép CC BY 4.0 yêu cầu ghi công. [GuitarSet v1.1.0](https://zenodo.org/records/3371780)
- Ưu tiên IDMT-SMT-Guitar subset 4 khi cần bộ kiểm tra ngoài về onset và hợp âm. Khóa phiên bản và kiểm tra lớp nhãn trước khi đối chiếu. Điều khoản CC BY-NC-ND cần được tôn trọng khi dùng và chia sẻ. [Bản phát hành IDMT](https://zenodo.org/records/7544110) · [Điều khoản Fraunhofer](https://www.idmt.fraunhofer.de/en/publications/datasets/guitar.html)
- Với nốt đơn, chọn cửa sổ có đúng một nốt tham chiếu. Báo tỷ lệ có/không tiếng, độ chính xác cao độ trong ±50 cent, sai số cent, tỷ lệ nhầm octave, và precision/recall/F1 khi ghép onset một-một trong ±50 ms. Tách dây buông, nốt bấm, âm dây rè, palm mute, legato, rung và chuyển nốt. Ghi số mẫu ở từng nhóm và kiểm tra im lặng riêng.
- Với hợp âm đa âm, khóa bộ lớp và quy tắc xử lý hợp âm ngoài từ điển. Đo độ chính xác có trọng số theo thời lượng, F1 phát hiện tập nốt tham chiếu, tỷ lệ từ chối và độ chính xác trên phần có dự đoán. Tách quạt chậm, quạt nhanh, rải nốt, hợp âm đảo, hợp âm liền nhau và phần để ngân. Ghép onset hợp âm theo tay bấm hoặc nhãn hợp âm cấp đoạn, tách biệt với onset của từng dây. Báo thêm P50/P95 của phân tích, giữ cố định phần cứng và sample rate.
- Chia theo người chơi và phiên đã xác minh. Đưa tất cả phiên bản micro, pickup và tách dây của cùng take vào cùng một tập. Chọn tham số trên train/validation và đo test sau khi đóng băng giao thức. Các tín hiệu kiểm thử mã chạy riêng với bộ bản ghi có nhãn.

Trạng thái hiện tại là thiết kế và xác minh nguồn. Đánh giá trên bản ghi thật chờ dữ liệu và phê duyệt tải.
