# Đối chiếu trước và sau

So sánh nhánh v0.4.1 `98bc2f0` với `feature/kmg-ui-simplification`, dùng cùng lệnh seed smoke trên SQLite riêng và Chrome. Các số nhấp bắt đầu ở Trang chủ đã đăng nhập, trừ khi ghi nguồn khác.

| Chỉ số | Trước | Sau |
|---|---:|---:|
| Liên kết vùng điều hướng mặc định desktop của ứng viên | 7 sidebar | 4 thanh chính |
| Liên kết vùng điều hướng mặc định desktop của thành viên | 11 sidebar | 5 thanh chính |
| Liên kết vùng điều hướng mặc định desktop của chủ nhiệm | 16 sidebar | 5 thanh chính |
| Liên kết vùng điều hướng mặc định desktop Admin trên Studio | 18 sidebar | 5 thanh chính |
| Chọn KMG AI trên mobile | 2 thao tác | 1 thao tác |
| Thành viên mở Bảng tin trên desktop | 1 thao tác | 1 thao tác từ lối tắt Trang chủ |
| Admin mở Studio | 1 thao tác | 2 thao tác qua KMG AI |
| Admin từ Studio đến CV Debugger | 1 thao tác | 2 thao tác qua trang Tổng quan nghiên cứu |
| Tràn ngang | 0/88 lượt | 0/264 lượt |

Vùng mặc định trước là sidebar chính và sau là thanh điều hướng chính. Lối tắt theo ngữ cảnh chỉ xuất hiện trên Trang chủ desktop, sáu mục cho thành viên và năm mục cho tài khoản ứng viên QA sau kiểm tra cuối. Trang nghiệp vụ dùng không gian chính cho nội dung. Điều hướng Studio nghiên cứu đòi hỏi thêm một bước vì quyền và nội dung được đặt trong khu KMG AI.

## Ảnh bàn giao cục bộ

Gói ảnh `.local-pilot/ui-redesign/kmg-ui-before-after.zip` chứa hai thư mục `before/` và `after/`. Mỗi thư mục có 44 PNG gồm Trang giới thiệu, Trang chủ thành viên và Chủ nhiệm, Workspace, Tài chính, AI Studio, Tổng quan nghiên cứu, CV, WAV và kiểm thử synthetic. Cặp CV và WAV có ví dụ đã chạy trên desktop và mobile. Dữ liệu được tạo từ fixture smoke của repo và bộ demo nghiên cứu đã phê duyệt.

| Hạng mục | Tên tệp chung cho ảnh trước và sau |
|---|---|
| Trang chủ | `member-home-light-1366.png`, `member-home-light-390.png` |
| Finance dark | `chair-finance-dark-1366.png` |
| AI Studio | `admin-studio-light-1366.png` |
| CV với ảnh QA | `admin-cv-sample-dark-1366.png`, `admin-cv-sample-light-390.png` |
| Audio với WAV tham chiếu A3 | `admin-wav-sample-dark-1366.png`, `admin-wav-sample-light-390.png` |
| Synthetic Evaluation | `admin-synthetic-dark-1366.png`, `admin-synthetic-dark-390.png` |
