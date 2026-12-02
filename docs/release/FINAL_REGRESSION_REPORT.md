# Kiểm định hồi quy Release Candidate

| Luồng | Bằng chứng cần đối chiếu trên RC |
|---|---|
| Đăng ký, đăng nhập, OTP và quản lý tài khoản | Suite accounts, giới hạn login/OTP và Playwright |
| Thành viên, Ban, bổ nhiệm, phân quyền | organization, importer, test ủy quyền và thu hồi |
| Sự kiện, vé, thanh toán, chuyển vé, check-in | events, registrations và các phép thử InnoDB cạnh tranh vé cuối |
| Công việc, điểm danh và đào tạo | operations, evaluations, programs và UAT |
| Tài chính, duyệt giao dịch và đối soát | finance, concurrency và kiểm một giao dịch được chấp nhận |
| Tài liệu, Vault và ACL | Tập ID tài liệu được xem, hết hạn/thu hồi, 5/45/150 tài liệu và query budget |
| Hội thoại, mạng xã hội và thông báo | social/notifications, benchmark inbox và tin nhắn lịch sử sau restore |
| KMG AI | Test staging mock, evaluate_ai và kiểm PII, trần quyền, fallback |
| Dashboard, Workspace mobile | CI MySQL + Redis và Playwright trên 390/1440px sáng/tối |
| Quản trị, audit và scheduler | Full Django suite, Docker smoke và quyền quản trị |
| MySQL và disaster recovery | Migrate trống, SQLite cũ tổng hợp, đối soát, catalog và backup/restore v2 |

Lượt CI chạy toàn bộ suite, gồm ca thành công, sai quyền, lỗi và đồng thời. Chứng cứ chính xác theo SHA nằm trong log và artifact của [CI nhánh RC](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fsql-task-06-final-integration).

## Bằng chứng cục bộ

- **VERIFIED** Với MySQL 8.4.13 tạm, chạy migration trên schema trống, tạo SQLite tổng hợp bằng checkout `499a398` với seed 2026 smoke, sao chép SQLite và chạy migrate trên bản sao bằng RC. SQLite trả integrity check ok, 112 bảng và 0 bản ghi mồ côi. Bản gốc giữ cùng SHA-256.
- **VERIFIED** Chuyển đổi bản sao SQLite vào MySQL bằng công cụ đã nghiệm thu. Catalog đạt 112 bảng, 255 FK, 468 index. 71 bảng có dữ liệu chuyển được so khớp băm nội dung, các bảng thuộc diện chuyển khớp số dòng, tài chính khớp và 4 tham chiếu tệp tồn tại. Lịch sử migration và phiên đăng nhập nằm ngoài phần chuyển nghiệp vụ. Content type và permission được ánh xạ theo khóa tự nhiên theo chính sách đã duyệt.
- **VERIFIED** 28 test cục bộ cho UAT, Vault, AI staging mock, đánh giá và tải vé đã qua. evaluate_ai đạt holdout 22/22, blind 50/50 và truy xuất holdout 8/8. 46 mục thử nghiệm giữ PENDING và inactive.
- **VERIFIED** Importer trên MySQL 8.4.13 đọc đủ 10 workbook TASK 03. Năm mẫu trống trả 0 dòng. Năm mẫu tổng hợp tạo và đối soát 5 dòng bằng token dry-run rồi bỏ qua cả 5 khi chạy lại. Workbook giữ nguyên theo Git diff.
- **VERIFIED** Backup/restore v2 standalone qua 15 ca với dữ liệu tổng hợp. Phục hồi đủ 112 bảng, 255 FK, đối soát dữ liệu và tệp, đọc tin nhắn cũ và xác minh chữ ký chứng nhận. RPO 1,05 giây và RTO 8,78 giây trong lab smoke.
