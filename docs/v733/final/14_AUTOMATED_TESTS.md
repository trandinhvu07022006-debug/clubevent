# Bộ kiểm thử tự động và CI

### Lượt cuối tại b9da0c6

| Hạng mục | Đạt | Lỗi | Bỏ qua | Bằng chứng |
| --- | --- | --- | --- | --- |
| MySQL 8.4.13 và Redis tạm | 928 | 0 | 3 | mysql2.log, 931 test trong 527,030 giây |
| SQLite tạm | 893 | 0 | 38 | sqlite2.log, 931 test trong 428,572 giây |
| Launcher offline | 3 | 0 | 0 | unittest deployment.v733.test_release |
| Backup và scheduler | 23 | 0 | 1 | backup-tests.log, symlink bị giới hạn |
| Worker | 8 | 0 | 0 | worker.log |
| Route và page QA | 90 | 0 | 0 | routes.log và pages.log, rollback |
| Playwright Chrome | 440 | 0 | 0 | audit2/SUMMARY.md |
| Ma trận Cốc Cốc | 552 | 0 | 0 | ui.json |
| Ruff E9,F63,F7,F82, Django check và HTTPS mô phỏng | VERIFIED | 0 | 0 | kiểm lại lệnh cục bộ |
| Audit môi trường và lock | 0 | 2 | 0 | cùng cảnh báo Pillow |
| Docker | BLOCKED | — | — | thiếu CLI, chưa build mới |

Không cộng các bài trùng phạm vi. Hai lần chạy đầu đều có một lỗi adaptive plan bị nhận là draft. Đã sửa và chạy lại toàn bộ. MySQL bỏ qua ca sandbox do check_databases.py quản lý, một ca chỉ cho SQLite và ca symlink. Không chuyển các skip thành pass. Lượt giao diện bị 429 được ghi riêng ở báo cáo thiết bị.

### Coverage

Đo MySQL với coverage run --source=. và cùng omit migrations/test như workflow. Toàn cây có 25.248 câu lệnh, thiếu 5.840, đạt 76,87%. Kiểm cục bộ --fail-under=80 FAILED. Khi chỉ thống kê các tệp repository được thực thi có 24.168 câu, thiếu 4.760, đạt 80,305%. Chênh do 15 tệp không thực thi trong suite, gồm cả script triển khai độc lập. Đây là số giải thích, không thay cho tỷ lệ toàn cây. Lượt ban đầu trên Windows không giới hạn source còn thu thập cả gói ngoài venv và cho 53% trong lần suite có lỗi. Không đổi cấu hình CI hay thêm ngoại lệ. Cần kết quả cùng workflow trên SHA được duyệt để so chính thức với baseline 80%.

coverage json theo đúng hai đường dẫn SQL cho deployment/sqlite_to_mysql.py 1.271/1.401 = 90,72% và organization/importers.py 554/605 = 91,57%. Cả hai đạt ngưỡng chính xác 90%. Không dùng số làm tròn để quyết định.

### Phạm vi chức năng

| Nhóm giao việc | Kiểm tra thực tế và giới hạn |
| --- | --- |
| 01–07 | Auth, OTP, reset mật khẩu, hồ sơ, ACL, thành viên, bổ nhiệm, kết thúc nhiệm kỳ và cấp quyền. Kiểm quyền cố vấn, người ngoài và quản trị |
| 08–09 | Tuyển và casting trên fixture, sàng lọc đơn, thăng cấp. Bản ghi cũ ngoài MySQL cần quyết định chủ sở hữu |
| 10–19 | Show, vé, QR, chuyển nhượng, check-in, hạn và quota, hàng chờ, giao dịch, chứng từ và quỹ. Không kết nối cổng tiền thật |
| 20–25 | Task, Kanban, phân công, đào tạo, lịch tập, RSVP, điểm danh, nhắc lịch lặp. Có kiểm trạng thái và quyền sau di chuyển |
| 26–30 | Tài liệu, truy cập đặc biệt, đề xuất, kỷ luật, phản hồi và vinh danh. Có kiểm log và byte tải |
| 31–38 | Social, bài, bình luận, reaction, tin nhắn, thông báo, playlist riêng và 18 mẫu audio trên giao diện |
| 39–43 | AI, Coach, hình học CV, Studio, Research. Bộ ngắn có dev 38/38, holdout 22/22, blind 50/50, retrieval 13/13 và 8/8, PII 6/6, fallback và 7/7 bảo mật, Music/Companion. Bộ 411 vẫn FAILED |
| 44–47 | Dashboard, Workspace, admin, audit và các trang công khai. Phân quyền, tìm kiếm, biểu mẫu, CSS, chuyển hướng |
| 48–50 | In vé PDF trên Chrome, CSV kiểm BOM và quyền. XLSX kiểm nhập và từ chối tệp lỗi, chưa xác minh mọi xuất Excel trên desktop. Backup và khôi phục sang schema khác |
| Ngoài danh sách | Feedback, analytics, email, công việc định kỳ, health, Redis, migration và proxy. Chi tiết theo ID trong báo cáo 05 |

### GitHub

[Workflow baseline](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/51397171055) áp dụng cho 9716d18. test-mysql-redis, test-sqlite, docker-build-check và playwright-ui-audit đạt. dependency-audit FAILED. Chưa push mã mới. Không có kết quả 5 job của SHA mới, trạng thái WAITING FOR APPROVAL.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
