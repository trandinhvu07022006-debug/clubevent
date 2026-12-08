# Tiếp cận và hiệu năng

| Phép kiểm tra | Kết quả |
|---|---|
| Bàn phím | Skip link nhận focus qua Tab. Menu mở/đóng bằng nút có nhãn. Sau khi thu gọn sidebar, Tab vẫn chuyển tới liên kết có tên và viền focus |
| Ngữ nghĩa | Điều hướng có accessible name. Tab quản trị có `aria-selected` và `aria-controls`. Mục hiện hành có `aria-current`. Thông báo phân tích dùng `role="status"` |
| Tương phản nhóm mới | 28 phép đo trên chữ của shell và Research, nhỏ nhất 4,93:1. Kiểm ngưỡng 4,5:1 của chữ thông thường |
| Vùng chạm | Nút menu, tin nhắn, thông báo và tài khoản 44 × 44 CSS px. Nút và trường CV/Audio mới cao tối thiểu 40 px. Các hàng WAV có vùng bấm 44 px |
| Chuyển động | Menu và widget giảm chuyển động theo thiết lập hệ điều hành. Đã mở luồng CV/WAV bằng chế độ reduced motion của Chrome |
| Theme và tài nguyên | Theme lưu qua tải lại. 264 lượt xác nhận `data-bs-theme` khớp theme yêu cầu. Browser matrix chặn tài nguyên ngoài loopback và các tài nguyên chức năng đã qua kiểm tra |
| Audio trên mạng chậm | Điều khiển WAV chỉ được bật khi module gắn sự kiện. Kiểm lại bằng mô phỏng script trễ và WAV 220 Hz trả A3 |

Đối chiếu theo tiêu chí tương phản chữ, focus nhìn thấy và kích thước vùng chạm. Phạm vi đo tương phản trực tiếp là các thành phần đã nêu. [W3C · Contrast Minimum](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [W3C · Focus Visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html) · [W3C · Target Size Minimum](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)

## Rà lại cảnh báo nền gradient và ảnh

Playwright audit mặc định báo 7 cảnh báo khi dùng màu nền CSS đặc thay cho lớp gradient hoặc ảnh. Đo lại trực tiếp pixel nền bên dưới vùng chữ, với heading tạm ẩn trong trình duyệt, cho tỷ lệ thấp nhất 8,378:1. Các heading gồm CTA trang giới thiệu, hero Cổng công khai, hero Sự kiện và lời giới thiệu ở trang đăng nhập. Cả bảy điểm đều vượt ngưỡng tương phản của chữ lớn. Dữ liệu ở `.local-pilot/ui-redesign/rendered-contrast.json`.

## Truy vấn Django

Đo bằng `CaptureQueriesContext` trên bản QA có cùng seed, cache được làm lạnh trước mỗi request.

| Vai trò và trang | Trước | Sau |
|---|---:|---:|
| Thành viên · Trang chủ | 24 | 20 |
| Thành viên · Workspace | 465 | 462 |
| Thành viên · Trò chuyện AI | 17 | 11 |
| Chủ nhiệm · Trang chủ | 27 | 25 |
| Chủ nhiệm · Quản trị | 45 | 43 |
| Admin · AI Studio | 21 | 21 |
| Admin · Nghiên cứu | 12 | 12 |

Shell chia sẻ kết quả quyền nội bộ và danh sách thông báo trong cùng lần render. Chat dùng cùng tập quyền đã nạp để tạo gợi ý và quyết định hiển thị Studio. Dependency và nguồn font/icon self-hosted tiếp tục dùng từ repo. [Các giới hạn kiểm thử](KNOWN_ISSUES.md)
