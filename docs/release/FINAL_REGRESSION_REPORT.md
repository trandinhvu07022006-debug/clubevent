# Kiểm định hồi quy Release Candidate

| Luồng | Trạng thái kỹ thuật | Bằng chứng |
|---|---|---|
| Đăng ký, đăng nhập, OTP và quản lý tài khoản | VERIFIED | Suite accounts, giới hạn login/OTP và Playwright |
| Thành viên, Ban, bổ nhiệm, phân quyền | VERIFIED | organization, importer, test ủy quyền và thu hồi |
| Sự kiện, vé, thanh toán, chuyển vé, check-in | VERIFIED | events, registrations và các phép thử InnoDB cạnh tranh vé cuối |
| Công việc, điểm danh và đào tạo | VERIFIED | operations, evaluations, programs và UAT |
| Tài chính, duyệt giao dịch và đối soát | VERIFIED | finance, concurrency và kiểm một giao dịch được chấp nhận |
| Tài liệu, Vault và ACL | VERIFIED | Tập ID tài liệu được xem, hết hạn/thu hồi, 5/45/150 tài liệu và query budget |
| Hội thoại, mạng xã hội và thông báo | VERIFIED | social/notifications, benchmark inbox và tin nhắn lịch sử sau restore |
| KMG AI | VERIFIED | Test staging mock, evaluate_ai và kiểm PII, trần quyền, fallback |
| Dashboard, Workspace mobile | VERIFIED | CI MySQL + Redis và Playwright trên 390/1440px sáng/tối |
| Quản trị, audit và scheduler | VERIFIED | Full Django suite, Docker smoke và quyền quản trị |
| MySQL và disaster recovery | VERIFIED | Migrate trống, SQLite cũ tổng hợp, đối soát, catalog và backup/restore v2 |

Lượt CI chạy toàn bộ suite, gồm ca thành công, sai quyền, lỗi và đồng thời. Chứng cứ chính xác theo SHA nằm trong log và artifact của [CI nhánh RC](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afeature%2Fsql-task-06-final-integration).

## Bằng chứng cục bộ

- **VERIFIED** Với MySQL 8.4.13 tạm, chạy migration trên schema trống, tạo SQLite tổng hợp bằng checkout `499a398` với seed 2026 smoke, sao chép SQLite và chạy migrate trên bản sao bằng RC. SQLite trả integrity check ok, 112 bảng và 0 bản ghi mồ côi. Bản gốc giữ cùng SHA-256.
- **VERIFIED** Chuyển đổi bản sao SQLite vào MySQL bằng công cụ đã nghiệm thu. Catalog đạt 112 bảng, 255 FK, 468 index. 71 bảng có dữ liệu chuyển được so khớp băm nội dung, các bảng thuộc diện chuyển khớp số dòng, tài chính khớp và 4 tham chiếu tệp tồn tại. Lịch sử migration và phiên đăng nhập nằm ngoài phần chuyển nghiệp vụ. Content type và permission được ánh xạ theo khóa tự nhiên theo chính sách đã duyệt.
- **VERIFIED** 28 test cục bộ cho UAT, Vault, AI staging mock, đánh giá và tải vé đã qua. evaluate_ai đạt holdout 22/22, blind 50/50 và truy xuất holdout 8/8. 46 mục thử nghiệm giữ PENDING và inactive.
- **VERIFIED** Importer trên MySQL 8.4.13 đọc đủ 10 workbook TASK 03. Năm mẫu trống trả 0 dòng. Năm mẫu tổng hợp tạo và đối soát 5 dòng bằng token dry-run rồi bỏ qua cả 5 khi chạy lại. Workbook giữ nguyên theo Git diff.
- **VERIFIED** Backup/restore v2 standalone qua 15 ca với dữ liệu tổng hợp. Phục hồi đủ 112 bảng, 255 FK, đối soát dữ liệu và tệp, đọc tin nhắn cũ và xác minh chữ ký chứng nhận. RPO 1,05 giây và RTO 8,78 giây trong lab smoke.

## Kết quả CI trên bản tích hợp

- **4/4 job** tại `19deeab`, 779 test Django trên mỗi backend, 0 lỗi, SQLite skip 36 và MySQL skip 1. Coverage tổng 80%, migration 90,72%, importer 91,57%, UAT 30/45/4. Static scan, kiểm tra phụ thuộc, Django check và migration drift đạt. [CI 46819768291](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46819768291)
- Hai cặp A/B xác nhận Workspace medium 86 SQL, cùng 30 ID và Inbox service 5 SQL. P95 Workspace 169,66 ms và 184,50 ms ở hai lượt RC. Vault giữ 7 truy vấn ở 5/45/150 tài liệu theo suite hồi quy. [Benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46819768291/artifacts/15575384992)
- Trên bản tích hợp, Workspace đạt kiểm tra thứ tự hành động, tràn ngang, lối tắt và quyền ở 390/1440px sáng/tối. Thành viên mở bốn lối tắt, truy cập trực tiếp Quản trị trả 403 và Chủ nhiệm mở được Quản trị qua mobile Workspace. [Playwright](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46819768291/artifacts/15575558261)
- Docker restore v2 đạt 112/112 bảng, 255 FK, hai tham chiếu tệp, giải mã chat và xác minh chữ ký gốc. RPO 13,95 giây, RTO 31,17 giây, gồm restore, đối soát và smoke HTTP. Pilot với dữ liệu và kho ngoài host đại diện còn BLOCKED. [Bằng chứng Docker](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46819768291/artifacts/15575522022)
