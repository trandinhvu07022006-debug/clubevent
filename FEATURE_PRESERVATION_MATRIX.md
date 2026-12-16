# Ma trận bảo toàn tính năng KMG

So sánh baseline `0aa1c7f` với ứng viên `fix/kmg-security-hardening`. Bằng chứng đến từ môi trường cách ly và fixture tổng hợp. Xem số liệu và các giới hạn trong [báo cáo hồi quy](REGRESSION_TEST_REPORT.md).

| Nhóm | Baseline tích hợp | Kiểm chứng ứng viên |
|---|---|---|
| Tài khoản | `accounts` có đăng ký, đăng nhập, OTP, phiên, khoá và throttle của web/admin. | Suite tài khoản và hồi quy API kiểm tra 401, 403 và CSRF. |
| Thành viên và quyền | `organization` có tư cách, bổ nhiệm, ủy quyền có hạn và quyền theo Ban. | Suite quyền và API kiểm tra guest, pending, suspended, active chưa phân Ban, thành viên, trưởng ban, cố vấn và admin. |
| Workspace | `organization`, `operations`, `programs` giữ nạp quyền một lần, đếm tài liệu theo lô, tác vụ, RSVP, lối tắt theo quyền. | Django UAT kiểm tra ngân sách truy vấn; Playwright kiểm tra trình tự nội dung, lối tắt và quyền quản trị ở 390/1440 px, sáng/tối. |
| Sự kiện, show và lịch | `events`, `organizing`, `feedback`, `operations`, `programs` giữ luồng công khai và nội bộ. | Suite nghiệp vụ và trình duyệt. API lịch tập và khóa đào tạo kiểm tra quyền đọc cấp CLB và quyền ghi cấp Ban. |
| Vé và check-in | `registrations` giữ đặt và chuyển vé, thanh toán và check-in. | Suite nghiệp vụ, các ca tải đặt vé/check-in và canary chữ ký chứng nhận sau restore MySQL. |
| Tài chính | `finance` giữ ledger, duyệt phiếu, chứng từ và đối soát. | Suite Tài chính và đối chiếu ledger trong restore. |
| Tuyển và CV | `recruitment` giữ luồng hồ sơ và đánh giá. | Suite tuyển dụng với fixture, Playwright kiểm tra đường dẫn ứng tuyển. |
| AI và RAG | `aiassist`, `music_coach_data` giữ định tuyến, kho tri thức và Music Coach. | Quality gate offline đạt, 411 đầu vào có kết quả giống baseline, 46 ứng viên tổng hợp đều pending và chưa kích hoạt. |
| AI Studio | Luồng kiểm duyệt tri thức, import/export và công cụ nghiên cứu nằm trên Experience 3.0. | Suite AI/Studio và luồng trình duyệt kiểm tra truy cập nghiên cứu theo vai trò. |
| Chat và tài liệu | `social`, `notifications`, `programs` có chat mã hoá, thông báo và ACL tài liệu. | Suite chat, tải tệp và ACL, canary giải mã cùng kiểm kê media/Vault sau restore. |
| Giao diện | `pages`, `public_portal`, template và CSS Experience 3.0. | Kiểm tra 7 vai trò, sáng/tối, nhiều viewport; giữ luồng chuyển theme, điều hướng bàn phím, mobile drawer và cổng công khai. |
| Hạ tầng và dữ liệu | MySQL 8.4, Redis 7, công cụ backup/restore và bộ kiểm tra index. Baseline tích hợp còn lệch số bảng DR. | Danh mục 128 bảng khớp schema, diễn tập riêng kiểm tra backup/restore MySQL, cache Redis và Docker còn chờ chạy đầy đủ trên Linux. |

Kết quả 411 ca đo hoạt động của pipeline với provider mock. Các nhãn FAIL, PARTIAL và NEEDS_REVIEW vẫn giữ nguyên. Việc chuẩn y nội dung tri thức và chất lượng mô hình cần quyết định của chủ dự án và reviewer nghiệp vụ.
