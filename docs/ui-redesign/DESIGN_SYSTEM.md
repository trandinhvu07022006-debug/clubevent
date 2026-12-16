# Hệ thống thiết kế KMG

KMG tiếp tục dùng Bootstrap tự lưu trữ, font hỗ trợ tiếng Việt, KMG Soft Icons và token hiện có. [community_ui.css](../../static/css/community_ui.css) mở rộng token cho trang chủ và điều hướng. [interaction.css](../../static/css/interaction.css) giữ các thành phần dùng chung.

| Nhóm | Áp dụng |
|---|---|
| Nền sáng / tối | Nền trang chủ `#f7f5ef` / `#171b27`. Bề mặt nội dung lấy từ `--app-surface` theo chủ đề. |
| Chữ chính | `#202643` / `#f2efe8` trên nền trang chủ. `--app-muted` cho mô tả và metadata. |
| Hành động và lựa chọn | Xanh chàm `#384a91` / `#c0cbfa`, nền lựa chọn `#e8ecfa` / `#2d385b`. Trạng thái hiện tại dùng thêm nét và `aria-current`. |
| Trạng thái | Giữ token thành công, cảnh báo, lỗi của Bootstrap, icon và câu chữ. Cảm xúc dùng thêm `aria-pressed`. |
| Nhịp và chữ | Spacing 4/8/12/16/20/24/32/40/48px. Tiêu đề trang chủ co theo chiều rộng và xuống dòng theo từ. Tài liệu và màn hình nội bộ giữ font/size phân cấp đã dùng. |
| Bán kính, đường viền và bóng | 20px ở ảnh chủ đạo, phân tách cột phụ bằng đường viền và khoảng thở. Bóng chỉ dùng ở panel cần phân lớp, modal và menu. |
| Lớp giao diện | Dùng token header/dock hiện có. Modal và offcanvas giữ lớp của Bootstrap. Focus dùng đường viền nhìn thấy được và skip link hiện có. |
| Responsive | Ở dưới 768px, dùng dock 5 mục, safe-area và mép 14–16px. Rail desktop từ 992px, auto thu trên 992–1199px. Quick nav desktop từ 1200px. Các cột phụ hoạt động theo chiều rộng nội dung. |
| Bảng, chương trình và AI | Giữ bảng cuộn trong vùng có chủ đích. Workspace, quản trị, vé, đào tạo, hội thoại, Music Coach và Studio giữ bố cục chuyên biệt. |

Trang công khai đặt giới thiệu và show gần nhất thành hai khối trên desktop. Trong app, Trang chủ và Cộng đồng dùng rail trái khoảng 240–252px, luồng chính khoảng 690–830px và cột phụ khoảng 300–380px trên màn hình đủ rộng. Trên mobile, rail chuyển vào drawer và chức năng thường dùng vẫn ở dock. Trang đăng nhập giữ chiều cao cho form và menu trên.

Chi tiết show tách ảnh ra khỏi khối thông tin và dùng nền chàm đặc cho tên, thời gian và hạn đăng ký. Workspace sắp việc cần làm và phản hồi sự kiện cạnh nhau ở độ rộng thích hợp, giữ hai nhóm theo thứ tự đọc trên mobile.

Ảnh mới [kmg-acoustic-session.webp](../../static/img/kmg-acoustic-session.webp) được tạo với công cụ ImageGen tích hợp và mã hóa WebP khoảng 152 KiB.

```text
Use case: photorealistic-natural. Asset type: original editorial hero photograph for KMG, a Vietnamese university acoustic music club website, square-friendly crop. Intimate student rehearsal room at dusk, waist-level close view of a young adult musician in a warm cream knit top and dark navy pants playing a natural amber six-string acoustic guitar, one hand authentically picking near the sound hole, neck extending toward right and loosely framed, face and any identifying features outside frame. Diffuse amber practical light from left, velvety navy-indigo shadows, subtle analog film grain, tactile worn guitar wood, calm premium Vietnamese indie music magazine editorial. Main subject centered within the middle 65% for wide and portrait crops. Natural documentary photography, no graphics, no type, no logos, no watermark, no recognizable person, no audience.
```
