# Trạng thái phát triển KMG

Dùng chung cho các AI và chủ dự án. Đọc cùng `AGENTS.md` trước khi làm và cập nhật khi bàn giao.

## V8.0 · Hợp nhất hệ thống

| AI | Nhánh | Tệp phụ trách | Trạng thái |
|---|---|---|---|
| Claude | feature/kmg-v8-system-consolidation | Toàn bộ mã nguồn, migration, template, tài liệu V8 trong worktree kmg-v800 | Đã trả khóa tối 30/12/2026. Việc cuối: lên dây chỉnh được, Music Coach trực tiếp (thử nghiệm), QR nhận tiền của chủ dự án; mốc quay lại là 1a2730f |
| Claude (dọn tệp thừa) | feature/kmg-v8-system-consolidation | `templates/full_demo/restricted.html` | Đã trả khóa tối 30/12/2026: gỡ mẫu trang không còn nơi nào dùng |
| Claude (tên thật cho bản trình diễn) | feature/kmg-v8-system-consolidation | `core/showcase/*`, `seed_showcase`, `load_club_roster`, `pages/{services,views,tests}.py`, `deployment/v800/{demo,test_demo}.py`, kịch bản trình diễn | Đã trả khóa tối 30/12/2026: bản trình diễn dùng tên thật hoặc tên vai, trang giới thiệu chỉ hiện Ban Quản trị thật, hồ sơ CLB hiện đủ các Ban; mốc quay lại là e857e22 |
| Claude (gửi OTP qua Gmail) | feature/kmg-v8-system-consolidation | `deployment/v800/{mail,mail_setup,test_mail,settings,demo}.py`, `trinh-dien/CAI_THU_THAT.bat`, `accounts/{services,test_otp}.py`, `templates/emails/registration_otp.*`, kịch bản và phương án dự phòng | Đã trả khóa tối 30/12/2026: bản trên máy và bản Internet gửi thư thật qua Gmail; mốc quay lại là 27f4c0a |

Trạng thái V8 ngày 30/12/2026:

- Dùng được để trình diễn trên máy. V8 cũng chạy tại `https://kmg-v8.vudz.workers.dev` với dữ liệu mẫu. Chưa dùng dữ liệu thật. Chủ dự án duyệt gộp V8 vào `main` trên GitHub ngày 30/12/2026. Ba phần làm sau đó (lên dây chỉnh được, Music Coach trực tiếp, QR nhận tiền) nằm trên nhánh này, chưa gộp vào `main`.
- Dữ liệu chạy, công cụ và tệp tạm nằm ở `D:\KMG`. Hồ sơ `clb-v800` chứa tên thành viên thật: chỉ mở trên máy, không đưa vào Git, ảnh chụp hay Internet.
- Bản trình diễn trên máy lấy tên thành viên từ `D:\KMG\demo-v800\ten-nguoi-that.csv`, nằm ngoài Git. Bản Internet chỉ có tên bốn người trong Ban Quản trị. Sự kiện, vé, công việc và thu chi ở cả hai bản là dữ liệu mẫu. Bản diễn tập giữ tên hư cấu cho các bài kiểm tự động.
- OTP, liên kết đặt lại mật khẩu và thông báo gửi qua Gmail của chủ dự án ở bản trên máy và bản Internet. Địa chỉ và mật khẩu ứng dụng nằm trong `mail.json` ở thư mục riêng của từng bản, ngoài Git. Bật, đổi hoặc tắt bằng `trinh-dien/CAI_THU_THAT.bat`, xem [kiến trúc triển khai](v800/DEPLOYMENT_ARCHITECTURE.md). Hồ sơ CLB và bản diễn tập không gửi thư ra ngoài.
- Trang dùng thật và dữ liệu dịch vụ MySQL84 chỉ được chuyển hoặc dừng khi chủ dự án tự chạy kịch bản, xem [kiến trúc triển khai](v800/DEPLOYMENT_ARCHITECTURE.md).
- Yêu cầu và kết quả: [truy vết](REQUIREMENTS_TRACEABILITY_MATRIX.csv), [kiểm thử](V8_TEST_MATRIX.md), [vướng mắc](V8_BLOCKERS.md), [tiến độ](V8_PROGRESS.md), [quyết định](V8_DECISION_LOG.md).
- Trang thanh toán của bản trình diễn hiện mã QR của tài khoản nhận tiền thật, đọc từ `D:\KMG\payment-recipient.json`. Không đưa tệp này, số tài khoản hay ảnh chụp chưa che vào Git.
- Giữ `mediapipe` 0.10.33 và `@mediapipe/tasks-vision` 0.10.21: bản mới hơn gửi số liệu sử dụng ra ngoài.
- Tài liệu kỹ thuật: [docs/v800](v800/README.md). Công cụ kiểm thử và vận hành nằm ở `deployment/v800/`.
- Ngày 30/12/2026 đã gỡ công cụ, trình khởi chạy và báo cáo của các bản trước V8. Xem lại bằng `git show e8f77b2:<đường dẫn>`.
- Ai làm tiếp cần ghi khóa mới vào bảng trên trước khi sửa.

## Trang dùng thật

- Chạy trên máy Windows của chủ dự án tại cổng 8080 với Waitress, MySQL và Redis riêng. Mã lấy từ thư mục `kmg-main` ở commit `5352430`, không tự đổi theo `main` trên GitHub. Tác vụ Windows khởi động web khi đăng nhập.
- V8 chưa được đưa vào đây. Việc chuyển cần chủ dự án duyệt riêng, sau khi đã diễn tập trên bản sao dữ liệu thật.

## Quyết định còn hiệu lực từ các bản trước

- Nguồn dữ liệu chính thức: `organization.Department`, `operations.ClubTask`, `organization.MembershipApplication`. Giữ bảng và đường dẫn cũ.
- Mục tiêu khôi phục: mất tối đa 24 giờ dữ liệu, khôi phục trong 2 giờ. Còn phải diễn tập một lượt trên hạ tầng dùng thật.
- Tải mô hình AI, gửi dữ liệu lên dịch vụ AI bên ngoài và tinh chỉnh mô hình đều cần chủ dự án duyệt.

## Còn chờ chủ dự án

- Ban chủ nhiệm và Ban Chuyên môn duyệt các mục tri thức đang chờ trong `/troly/huan-luyen/`.
- Đại diện các vai trò trong CLB nghiệm thu bằng người dùng thật.
- Dữ liệu thật để nhập chính thức, cùng phạm vi được dùng.

## Mốc các bản trước

| Mốc | Commit |
|---|---|
| Bản ứng viên ngày 02/12/2026, dùng trong báo cáo Word | `7922824` |
| KMG Nhịp trên `main`, 18/12/2026 | `a826e94` |
| V7.3.6.9, bản trình diễn an toàn | `e61de0c` |
| Trước khi bắt đầu V8 | `939b8dc` |
| V8 trước khi dọn tệp cũ | `e8f77b2` |
