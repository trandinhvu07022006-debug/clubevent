# Kiểm tra trực quan KMG WEB

Ngày 17/12/2026. Worktree `D:\clubevent\kmg-security-hardening`, mốc `c0eb72b` với mã ứng dụng `8b711f2`. Đây là bản tích hợp local có SQL-TASK-01 đến 06, Experience 3.0 và AI-TASK-11. Mốc công bố trên GitHub là `d49bf22`.

MySQL nghiệp vụ được kiểm kê bằng truy vấn chỉ đọc. Kết quả là MySQL 8.4.13, InnoDB, utf8mb4, 6 sự kiện, 4 loại vé, 4 vé và 55 mục tri thức AI, trong đó 9 mục đang bật. Cấu hình hiện hành chưa có Redis và lịch sử Music Coach chưa được ghi nhận trong DB này. Không có server nghiệp vụ đang lắng nghe khi bắt đầu. Vì vậy toàn bộ ảnh dùng cùng cây ứng dụng, Chromium, MySQL 8.4.13 và Redis 7.2.16 cách ly, với dữ liệu và phiên xác thực thử. Ảnh không chứa dữ liệu nghiệp vụ hoặc phiên đăng nhập thật.

| Màn hình | Quan sát trước thay đổi | Vị trí bằng chứng |
|---|---|---|
| Trang chủ desktop | Phần mở đầu chiếm phần lớn khung nhìn đầu. Khung trình duyệt mô phỏng và thẻ sự kiện nghiêng làm phân tán điểm nhìn. | [1920 sáng](../../artifacts/ui-audit/before/home-1920x1080-light.jpg) |
| Trang chủ mobile | Show sắp tới bị ẩn khỏi phần đầu. Vé và trợ lý nằm sau menu mở rộng. | [390 tối](../../artifacts/ui-audit/before/home-390x844-dark.jpg) |
| Tổng quan cá nhân | Nút tìm sự kiện nổi bật, còn vé, bảng tin và Workspace nằm rải trong nhóm nội dung dưới. | [390 tối](../../artifacts/ui-audit/before/overview-390x844-dark.jpg) |
| Bảng tin | Cột phải có nhiều khung và hướng dẫn dài. Cảm xúc chuyển trang theo form POST, thiếu phản hồi trong bài. | [1920 sáng](../../artifacts/ui-audit/before/community-1920x1080-light.jpg) |
| KMG AI mobile | Phần nền ảnh phía sau làm giảm phân cấp nội dung. Trang có ô nhập riêng và cần giữ ô này trên thanh điều hướng. | [390 tối](../../artifacts/ui-audit/before/assistant-390x844-dark.jpg) |
| Chi tiết show mobile | Thời gian và hạn đăng ký nằm trên vùng sáng của ảnh bìa. Đường mở tab vé thiếu hành động chính ngay cạnh tên show. | [390 tối](../../artifacts/ui-audit/before/show-390x844-dark.jpg) |
| Sự kiện, vé, Workspace và Studio | Bố cục chuyên biệt vẫn có giá trị. Chỉ đổi lớp điều hướng và độ ưu tiên chung, sau đó kiểm tra từng điểm vào. | [Sự kiện](../../artifacts/ui-audit/before/events-1920x1080-light.jpg) · [Workspace](../../artifacts/ui-audit/before/workspace-1920x1080-light.jpg) · [Studio](../../artifacts/ui-audit/before/studio-1920x1080-light.jpg) |

324 lượt trước sửa có 0 tràn ngang cấp tài liệu, 0 lỗi đường dẫn hoặc tài nguyên và 0 lỗi JavaScript. Việc thiết kế lại tập trung vào thứ tự thị giác, khả năng tìm chức năng và phản hồi tương tác.

Vòng kiểm tra đầu sau chỉnh sửa [xác nhận thứ tự thông tin trên trang chủ](../../artifacts/ui-audit/home-layout/home-390x844-dark.jpg) và tìm ra cụm ngày/tháng còn dính chữ. Vòng kiểm tra sau sửa lại ngày, độ gọn của lối tắt, nền chữ ở chi tiết show và khoảng trống của ô chat phía trên dock. [Ảnh đối chiếu mobile](../../artifacts/ui-audit/comparison/home-390x844-dark.jpg) · [Chi tiết show](../../artifacts/ui-audit/comparison/show-390x844-dark.jpg)

## Tham khảo công khai

- Facebook gợi ý tách điều hướng ổn định, luồng nội dung và phần hỗ trợ. Instagram gợi ý dành ưu tiên thị giác cho nội dung ảnh và nhất quán khi chuyển desktop/mobile. [Meta về Facebook](https://about.fb.com/news/2020/05/the-new-facebook-com/) · [Meta về Instagram](https://www.meta.com/design-at-meta/blog/behind-instagrams-brand-evolution-movement-inclusivity-and-a-new-purpose/)
- Discord gợi ý nhóm theo không gian cộng đồng và cho phép điều chỉnh chuyển động. Spotify gợi ý dùng ảnh dẫn dắt khám phá âm nhạc và phản hồi nhỏ cho thao tác yêu thích. [Discord Accessibility](https://discord.com/accessibility) · [Spotify Discovery](https://www.newsroom.spotify.com/2023-03-08/new-home-page-scroll-clips-previews/) · [Spotify Design về chuyển động](https://medium.com/spotify-design/bringing-the-spotify-heart-to-life-e31440625d7)
- Valorant cung cấp ví dụ về lựa chọn âm thanh chủ động. League of Legends ưu tiên tín hiệu dễ đọc. Genshin Impact cung cấp ví dụ điều chỉnh phản hồi chạm và rung chuyển camera. [VALORANT](https://playvalorant.com/en-us/news/game-updates/valorant-patch-notes-8-0/) · [League](https://www.leagueoflegends.com/en-us/news/dev/clarity-in-league/) · [Genshin](https://genshin.hoyoverse.com/en/news/detail/13423)

Phạm vi tham khảo là tài liệu và hình ảnh công khai. Việc rà soát không yêu cầu đăng nhập dịch vụ hoặc chạy game.
