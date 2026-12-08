# Hướng nghiên cứu tiếp theo

## Từ dataset đến kiểm chứng

1. Chốt quy trình xin đồng ý và mã giả danh. Ghi người chơi, phiên, hợp âm mục tiêu, thế bấm quan sát và góc chụp. Giữ các bản ghi liên quan trong cùng một split.
2. Reviewer gán riêng đầu ngón, tiếp xúc quan sát, dây/ngăn, mốc hiệu chỉnh và mức che khuất. Giữ `unknown` khi ảnh thiếu bằng chứng. Đo độ đồng thuận trên một nhóm được gán độc lập.
3. Cố định việc chia tập và tham số trước test. So A với B để ước lượng ảnh hưởng của lỗi landmark, rồi A với C để kiểm tra ánh xạ. Báo coverage, selective accuracy, tỷ lệ cảnh báo sai, P50 và P95.
4. Lập baseline nốt đơn từ bản ghi thật phản ánh nhiễu phòng, loại guitar và kỹ thuật. Khi chuyển sang đa âm, so một baseline STFT/chroma với nhãn hợp âm hoặc tập nốt phù hợp. Tách trường hợp quạt và rải.

## Kiến trúc đa phương thức đề xuất

```mermaid
flowchart LR
    C[Ảnh hoặc video có timestamp] --> V[Ứng viên dây và ngăn]
    A[WAV đồng bộ cùng phiên] --> P[Cao độ, onset và độ ổn định]
    V --> S[Căn theo mốc thời gian]
    P --> S
    S --> F[Đối chiếu bằng chứng và độ tin cậy]
    F --> R[Phản hồi hoặc yêu cầu thêm bằng chứng]
```

Bắt đầu bằng bộ quy tắc có thể giải thích. Khi CV thấy ngón gần dây và âm thanh thấy nốt kỳ vọng, báo hai quan sát đồng thuận. Nếu lệch nhau hoặc một nguồn im lặng, giữ bất định. Một nốt có thể phát ra trên nhiều dây/ngăn khác nhau. Thiết kế đối chứng trên cùng phiên với CV-only, audio-only và kết hợp trước khi bàn về lợi ích của fusion.
