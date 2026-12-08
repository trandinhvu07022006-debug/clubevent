# Kế hoạch nghiên cứu Audio Intelligence

Mục tiêu đầu tiên là kiểm thử offline từng lớp đọc PCM, ước lượng cao độ nốt đơn, chroma đa âm, hợp âm và onset. Dùng hợp đồng Python trong `aiassist/music_coach/research/audio.py`.

1. Khởi động bằng fixture synthetic với tín hiệu đã biết, lưu seed và tham số tạo sóng. Sáu dây mở có tần số mục tiêu khác nhau. Đo độ lệch cent và sai octave trước khi dùng bản ghi dài.
2. Chọn GuitarSet cho nốt và hợp âm, đối chiếu nhãn onset đã công bố có lỗi đã biết. Ưu tiên tập nhỏ đã được chủ dự án cho phép tải và biết trước dung lượng. AG-PT-set phù hợp đánh giá onset nốt đơn. Guitar Style hỗ trợ câu hỏi phân loại kỹ thuật theo bài tập, guitar hoặc ampli. [Nguồn và giấy phép](DATA_SOURCE_INVENTORY.md)
3. Đóng băng tập theo người chơi hoặc phiên ghi hình. So YIN/pYIN cho nốt đơn, STFT–chroma–mẫu hợp âm cho đa âm và spectral flux cho onset. Chỉ thử CNN hoặc mô hình chuỗi sau khi có baseline ổn định.
4. Khi cả hai modality có bằng chứng thật, ghép timeline bằng timestamp cùng clock. So image-only, audio-only và ghép bằng chứng trên cùng ghi hình độc lập. Công cụ nghiên cứu hiện chỉ có hợp đồng offline.
