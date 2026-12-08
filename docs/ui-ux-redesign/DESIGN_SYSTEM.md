# Hệ thống thiết kế KMG

Nguồn token giao diện là `static/css/tokens.css`. `app.css` giữ lớp tương thích Bootstrap. `app_shell.css`, `sidebar.css` và `music_research.css` dùng lại các token nền, chữ, viền, trạng thái và kích thước.

| Token | Sáng | Tối |
|---|---|---|
| Nền ứng dụng | `#F0F2F5` | `#18191A` |
| Bề mặt | `#FFFFFF` | `#242526` |
| Bề mặt phụ | `#F5F6F8` | `#3A3B3C` |
| Chữ | `#1C1E21` | `#E4E6EB` |
| Chữ phụ | `#65676B` | `#B0B3B8` |
| Chữ thương hiệu | `#34477D` | `#93A7E0` |
| Viền trang trí | `#E4E6EB` | `#484A4C` |

- Font Be Vietnam Pro tải từ static. Tiêu đề shell nghiên cứu và Trang chủ 24–28 px, nội dung cơ bản 15 px và metadata 12–13 px.
- Nhịp khoảng cách 4, 8, 12, 16, 24, 32 px. Bo 8–12 px cho phần tử thông dụng. Dùng viền nhẹ, nền đặc và khoảng trắng để phân nhóm.
- Logo, xanh mực và vàng KMG giữ nhận diện thương hiệu. Vàng dùng ở điểm nhấn có nghĩa. Thanh đang chọn có gạch dưới, nền đổi màu và `aria-current`.
- Các mục điều hướng mới dùng `kmg_icon` cỡ mặc định 20 px. Một số trang nghiệp vụ cũ còn icon Bootstrap Icons đã self-host. Nội dung của người dùng, nhãn trạng thái, QR, đồ thị và biểu tượng có nghĩa nghiệp vụ giữ trình bày riêng phù hợp.
- `details` dùng cho cấu hình, bộ lọc bổ sung, thuật toán và số liệu. Vùng có tác vụ chính giữ nút chính độc lập. Màu PASS, FAIL và BLOCKED đi cùng chữ.
- Theme nạp từ localStorage trước CSS. Dark mode dùng cùng bộ component. Giảm chuyển động tắt transition của menu và chuyển động trang trí của trợ lý.
