# Baseline và ổn định môi trường

| Mốc | Trạng thái xác minh |
|---|---|
| Baseline đề bài | `66612ef594eea5a856459170cf2c6248fb4cba1a` ghi kết quả QA của lần tích hợp. |
| HEAD làm nền cho worktree | `69155f96a1f99b17e3f328affb569598fe1e5a1b` là commit Research CLI/loopback mới hơn. Nhánh làm việc mới là `feature/kmg-music-coach-research-lab`. |
| Tài chính | Bản sửa độc lập `60e6cc21ca5638492f2822fc7e147fc282b4a281`. Kiểm tra template đang sửa ở checkout chính cũng biên dịch được. |
| Checkout chính | `feature/music-coach-integration` có thay đổi SQL, tài chính và tài liệu từ trước. Các thay đổi đó ở ngoài worktree mới. Remote `origin` là repo được giao, `upstream` là `dawn2819/kmg-bcbc`. |
| Runtime CV | CPython 3.12.16, MediaPipe 0.10.21, NumPy 1.26.4, Pillow 13.0.0. Checkpoint float16 v1 SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`. [Phiên bản runtime](requirements-cv312.txt) |
| DB SQLite hiện hữu | Mở bằng URI read-only. `PRAGMA quick_check` trả `ok`. Chưa có migration Music Coach trong lịch sử và chưa có bảng Music Coach. |
| Database thử nghiệm | Một migration bổ sung ba trường metadata của Dataset. Schema vẫn có 16 bảng Music Coach. [Báo cáo kiểm thử](TEST_REPORT.md) |

QA cũ ghi 16/27 ảnh tìm thấy một bàn tay, HTTP 200 trên 20/20 ảnh hiệu chỉnh và P95 HTTP 156,89 ms. Trong lượt này, chạy lại checkpoint với 20 ảnh hồi quy đã biên tập ở QA. MediaPipe tìm một tay đủ 21 mốc trên 13/20 ảnh. A và C với bốn mốc cùng cho 0 khớp, 7 khác mẫu, 13 thiếu bằng chứng. P50/P95 detector trên CLI là 79,337/100,648 ms gồm khởi tạo mỗi ảnh. Đây là phép đo khác đường HTTP trước đó. [QA cũ](../music-coach-qa/TEST_REPORT.md) · [Kết quả hiện tại](EXPERIMENT_RESULTS.json)

`MUSIC_COACH_ENABLED` mặc định tắt. `MUSIC_COACH_RESEARCH_ENABLED` cũng mặc định tắt và bị chặn khi `KMG_ENV=prod` hoặc `production`. Kiểm thử dùng cấu hình và cơ sở dữ liệu cách ly. Trạng thái DB MySQL đang sử dụng ngoài môi trường thử nghiệm chưa được xác minh.
