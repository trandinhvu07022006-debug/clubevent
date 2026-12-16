# Kết quả kiểm thử giao diện

## Môi trường

Chromium qua Playwright có sẵn, Django với MySQL 8.4.13 và Redis 7.2.16 đều cách ly trên loopback. Server preview dùng AI mock, email bộ nhớ và tài khoản thử. DB nghiệp vụ chỉ được kiểm kê bằng truy vấn đọc.

## Ma trận trình duyệt

Chín nhóm màn hình trọng tâm được chạy ở cả 14 kích thước và hai theme. Mười hai nhóm phụ được chạy ở 1920 × 1080, 390 × 844 và 320 × 568, cũng ở hai theme. Danh sách kích thước đầy đủ gồm 1920 × 1080, 1600 × 900, 1536 × 864, 1440 × 900, 1366 × 768, 1280 × 720, 1024 × 768, 768 × 1024, 430 × 932, 393 × 852, 390 × 844, 375 × 812, 360 × 800 và 320 × 568.

| Kiểm tra | Kết quả |
|---|---|
| Playwright trước/sau | 324 lượt trước và 324 lượt sau. Không có tràn ngang cấp tài liệu, lệch URL, lỗi JavaScript/asset hoặc HTTP lỗi ngoài các ca kiểm tra từ chối có chủ đích. |
| Điều hướng mobile | Năm mục, vùng chạm từ 44px ở mẫu 390px. Drawer đóng bằng Escape, focus quay lại nút mở. Nút xem vé chuyển đúng tab và đặt focus. |
| KMG AI và quyền | Khách gửi câu hỏi qua SSE mock; khách bị chuyển về đăng nhập khi vào Workspace, khách đã đăng nhập không đủ quyền bị 403. Thành viên bị từ chối Studio, quản trị được vào. |
| Cảm xúc | Double-click ghi nhận qua backend, tải lại vẫn đúng trạng thái. Lỗi POST mô phỏng khôi phục lựa chọn trước. |
| Tin nhắn | Backend xác nhận gửi và polling hiện tin trên hội thoại cách ly. Mô phỏng lỗi giữ nội dung nháp. |
| Âm thanh và chuyển động | Mặc định tắt. Nghe thử và mức âm lượng hoạt động, ghi nhớ lựa chọn, tải mới không tự phát. Giảm chuyển động, skip link và zoom mô phỏng 125% đạt trong Chromium. |
| Tương phản | 14 mẫu chữ trang chủ và điều hướng tối thiểu 5,14:1. Chữ thời gian/địa điểm show dùng nền đặc và đạt yêu cầu tỷ lệ kiểm tra. Kiểm tra đại diện, chưa phải chứng nhận WCAG toàn site. |
| Hiệu năng | 40 cặp đo luân phiên trên cùng Chromium và các dịch vụ cách ly. FCP trung vị 186 → 202 ms, tăng 16 ms. Trang chủ 204 → 222 ms, chi tiết show 156 → 164 ms, cộng đồng 190 → 228 ms, Workspace 188 → 208 ms, KMG AI 110 → 114 ms. [Dữ liệu đo](../../artifacts/ui-audit/comparison/paired-performance.json) |
| Django check và migration drift | `manage.py check` không báo lỗi. `makemigrations --check --dry-run` không phát hiện thay đổi. |
| Hồi quy Django MySQL/Redis | 298/298 đạt trên DB và cache kiểm thử riêng. Gồm Pages, Events, Registrations, Social, AI, Permission Matrix, Evaluations, Health và kiểm soát API nội bộ. |
| AI evaluator | Dev 38/38, holdout 22/22, blind 50/50, truy xuất 13/13 và 8/8, che PII 6/6, bảo mật & Music Companion 7/7. Fallback đạt trên cấu hình mock. |
| Video | [Clip 7,5 giây](../../artifacts/ui-audit/comparison/interaction-demo.webm) ghi thao tác thực và âm Web Audio của trình duyệt. |

[Số đo trước](../../artifacts/ui-audit/before/metrics-full.json) · [Số đo sau](../../artifacts/ui-audit/after/metrics-full.json) · [Tương phản](../../artifacts/ui-audit/after/contrast.json) · [Kiểm thử tương tác](../../artifacts/ui-audit/after/interaction-results.json)

## Giới hạn

Số đo FCP là tham chiếu cục bộ từ kiểm thử đa lượt, chưa thay cho benchmark CI hoặc thiết bị thật. Mô phỏng mobile không xác nhận hành vi bàn phím trên iOS/Android thật. Chưa kiểm thử camera QR thật, thanh toán thật, AI live, trình duyệt ngoài Chromium hay production.
