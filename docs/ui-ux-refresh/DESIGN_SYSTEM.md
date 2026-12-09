# KMG Design System 2.0

| Token | Giá trị sử dụng |
| --- | --- |
| Màu sáng | Xanh mực `#34477d`, vàng cát `#a87d26`, nền giấy `#f6f4ef`, bề mặt `#ffffff` |
| Màu tối | Xanh chữ `#93a7e0`, vàng `#d9a441`, nền `#171a22`, bề mặt `#222630` |
| Typography | Be Vietnam Pro self-host, system UI dự phòng. Tiêu đề theo cấp độ và cỡ màn hình |
| Spacing | 4, 8, 12, 16, 24, 32, 48, 64px tại font gốc 16px |
| Góc | 8, 10, 12, 24px từ `--kmg-radius-*` |
| Bề mặt | Viền nhẹ, bóng `--app-shadow-sm` và `--kmg-shadow-raised` cho panel |
| Z-index | Shell 1030, trợ lý nổi 1020. Backdrop, offcanvas và modal dùng thứ tự Bootstrap |
| Breakpoint | Mobile ≤575px, tablet 576–991px, desktop ≥992px. Kanban xếp dọc khi viewport ≤850px |
| Biểu tượng | `kmg_icon` dùng cho các điểm chạm mới. Font icon cũ vẫn có ở các template phụ thuộc |

`tokens.css` quản lý màu, khoảng cách, bóng và motion. `app.css` giữ thành phần nghiệp vụ chung, `site.css` giữ landing/public, `kmg_editorial.css` giữ portal và mô-đun dùng bố cục editorial, `sidebar.css` giữ nhóm menu, `app_shell.css` quản lý khung responsive và `interaction.css` quản lý phản hồi. Các khai báo overflow toàn trang được tháo khỏi container chính và section landing. Bảng dùng vùng cuộn cục bộ. Các CSS đặc thù cho QR, Music Coach và Research tiếp tục do mô-đun quản lý.

## Tham khảo thiết kế

- Persona 5 Royal, Genshin Impact và Honkai: Star Rail gợi ý dùng nhấn trạng thái, nhóm hành động theo ngữ cảnh và duy trì thứ bậc của menu. KMG áp dụng thời lượng chuyển động ngắn và chỉ đánh dấu các thao tác thực sự tương tác được. [Persona 5 Royal](https://ojs.unikom.ac.id/index.php/divagatra/article/view/12339) · [Genshin](https://www.hoyolab.com/article/14030) · [Honkai](https://personacentral.com/persona-5-honkai-star-rail-interview/)
- Detroit: Become Human gợi ý trình bày thông tin phân tích cạnh kết quả và tôn trọng không gian hiển thị của ảnh. KMG giữ nhãn theo từng bước CV và giữ canvas ở hệ tọa độ hiện có. [Phân tích về giao diện Detroit](https://www.frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2022.854960/full)
- Apple Music gợi ý cỡ ảnh, tiêu đề và nhóm nội dung âm nhạc. Linear và Notion gợi ý điều hướng có cấp và lối vào ổn định cho công việc thường dùng. [Apple Music](https://support.apple.com/guide/music-web/customize-the-sidebar-apdm81dfae8d/web) · [Linear](https://linear.app/changelog/2024-12-18-personalized-sidebar) · [Notion](https://www.notion.com/help/navigate-with-the-sidebar)
