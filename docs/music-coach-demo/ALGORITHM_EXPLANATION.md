# Giải thích thuật toán

## Hand Landmark Detection

MediaPipe dùng detector lòng bàn tay để lấy vùng ảnh rồi hồi quy 21 mốc từ vùng đó. Demo trình bày `x,y` trên ảnh chuẩn hóa. Khung bao dùng min/max của 21 mốc, và bốn đầu ngón dùng mốc 8, 12, 16, 20. MediaPipe chạy thật trên ảnh được chọn. Nếu có nhiều tay hoặc thiếu mốc, hệ thống ghi lý do và dừng suy luận thế bấm. [MediaPipe Hands](https://arxiv.org/abs/2006.10214)

## Homography và gán dây/ngăn

1. Chọn bốn giao điểm giữa hai dây ngoài cùng với đầu lược và thanh ngăn 3. Ghép chúng với `(0,0), (0,1), (1,1), (1,0)` theo thứ tự hiển thị.
2. Giả sử vùng đó gần đồng phẳng. Với `h₃₃ = 1`, mỗi cặp `(x,y) → (u,v)` cho hai phương trình tuyến tính. Bốn cặp để giải tám hệ số. Kiểm tra tứ giác có đủ diện tích, đúng thứ tự và phép chiếu có mẫu số ổn định.
3. Tính điểm trên mặt phẳng, trong đó trục `u` dọc cần và `v` qua các dây. Lưới được chiếu ngược để vẽ trên ảnh.

```text
[U, V, W]ᵀ = H · [x, y, 1]ᵀ
u = (h₁₁x + h₁₂y + h₁₃) / (h₃₁x + h₃₂y + 1)
v = (h₂₁x + h₂₂y + h₂₃) / (h₃₁x + h₃₂y + 1)
```

4. Đặt sáu dây tại `v = k/5` với `k = 0,…,5`, dây tương ứng là `6 − k`. A dùng khoảng cách thanh ngăn theo bình quân luật `uₙ = (1 − 2^(−n/12))/(1 − 2^(−3/12))`. C có thể dùng hai thanh ngăn trong được đánh dấu riêng và nội suy theo `v`. Nếu không có mốc phụ, C dùng các vị trí thanh theo công thức.
5. Loại điểm ngoài cần đàn, quá sát thanh ngăn hoặc quá xa dây gần nhất. Đối chiếu các ô còn lại với mẫu thế bấm. Tọa độ chiếu và ma trận `H` được hiển thị trong Debugger. [Homographies, Foundations of Computer Vision](https://visionbook.mit.edu/homography.html)

## WAV, FFT và STFT

Đọc RIFF/WAVE PCM nguyên. Với stereo, trung bình hai kênh. Chọn khung tối đa 180 ms có năng lượng AC cao nhất, từ các khung chồng lấn xấp xỉ 50%. Trừ trung bình để giảm DC. Waveform dùng min/max mỗi cột pixel để giữ các đỉnh ngắn.

FFT radix-2 tính DFT của khung nhân cửa sổ Hann, thêm zero tới lũy thừa hai. Tần số của bin `k` là `k·Fₛ/N_FFT`. Đồ thị phổ dùng `20 log₁₀(|X[k]|/max |X|)` và hiển thị phần 0–2.500 Hz. Đỉnh FFT có thể là họa âm. Zero-padding làm dày lưới bin, trong khi độ phân giải vật lý chủ yếu do thời lượng khung.

```text
X[k]     = Σₙ x[n] w[n] exp(−j·2πkn/N_FFT)
X[m, k]  = Σₙ x[n + mR] w[n] exp(−j·2πkn/N_FFT)
```

Dòng thứ hai là STFT với bước trượt `R`. STFT lặp phân tích trên nhiều khung để theo dõi nốt thay đổi và onset. Prototype hiện hiển thị FFT của một khung.

## Pitch Detection và tên nốt

YIN tối giản tính tổng bình phương sai khác của tín hiệu khi trễ `τ`, rồi chuẩn hóa mỗi độ trễ theo trung bình sai khác tích lũy. Prototype tìm cực tiểu cục bộ đầu tiên dưới ngưỡng 0,16 và nội suy parabol. Tín hiệu được lấy trung bình theo nhóm mẫu trước bước này khi sample rate cao. Nếu RMS nhỏ hơn −55 dBFS, khung quá ngắn hoặc thiếu chu kỳ đủ rõ, trả trạng thái từ chối.

```text
d(τ)   = Σⱼ (x[j] − x[j+τ])²
d′(τ)  = τ·d(τ) / Σₖ₌₁…τ d(k)
f₀     = Fₛ / τ̂
m      = 69 + 12·log₂(f₀/440)
```

Với `m` làm tròn, `m mod 12` chọn tên nốt và `floor(m/12) − 1` chọn octave. Hàm đổi giữ sai số cent so với nốt gần nhất. Ví dụ 440 Hz cho MIDI 69 và A4. [de Cheveigné và Kawahara, YIN](https://pubmed.ncbi.nlm.nih.gov/12002874/)
