# KMG WEB V7.3.2 FINAL ACCEPTANCE

**BLOCKED** · Ngày 23/12/2026. Có thể nghiệm thu độc lập trên laptop bằng profile MySQL QA. Chưa đủ điều kiện chuyển production.

## 1. Phiên bản

Repository trandinhvu07022006-debug/clubevent. Nhánh local **fix/kmg-v7.3.2-mysql-production-integration**, worktree D:\clubevent\kmg-v732. Baseline V7.3.1 là 2198cceb261a3c7297de0475ae62df03c822aa29. Commit mã nguồn cuối là 2d08e894c09e7371d5f9dc57b6c77a6d54b9d973. Commit chứa biên bản này có thể tra bằng lệnh bên dưới. SHA đầy đủ của bản bàn giao được ghi ngoài Git tại D:\clubevent\kmg-v732-qa\release.sha và được launcher kiểm tra lúc mở. Python 3.14.7, Django 5.2.20, MySQL 8.4.13, Redis 7.2.16. [Baseline](00_BASELINE.md)

~~~powershell
git log -1 --format=%H -- docs/v732/23_FINAL_ACCEPTANCE.md
~~~

## 2. Nguyên nhân vấn đề trước đây

8080 phục vụ checkout Windows cũ và đúng MySQL vận hành. 19881 từng phục vụ V7.3.1 bằng SQLite với fixture. Hai URL cho kết quả khác nhau. Production thiếu 11 migration so với nhánh này. Cả 6 show đều qua ngày, 2 show dành cho nội bộ. Bốn vé xuất hiện trong lịch sử đúng chủ sở hữu. Music Coach đã bật. Chưa thấy chứng cứ mất dữ liệu thật hoặc feature flag làm ẩn sai chức năng trên toàn site. Có 145 route chưa đủ bằng chứng. [Runtime](01_RUNTIME_DATABASE_DIAGNOSIS.md) · [Show và vé](11_EVENT_TICKET_REGRESSION.md)

## 3. Đối soát dữ liệu

| Nhóm | Baseline | Sau migration clone | Chênh lệch | Kết quả |
|---|---:|---:|---:|---|
| Tài khoản / thành viên | 15 / 11 | 15 / 11 | 0 | Khớp |
| Show / loại vé / vé | 6 / 4 / 4 | 6 / 4 / 4 | 0 | Khớp chủ sở hữu và trạng thái |
| Giao dịch tài chính | 4 | 4 | 0 | Thu xác nhận 15.200.000 đ, chi xác nhận 2.400.000 đ, chi chờ 1.800.000 đ |
| Đơn thành viên / hồ sơ casting | 1 / 0 | 1 / 0 | 0 | Khớp |
| Hội thoại / tin | 5 / 3 | 5 / 3 | 0 | Đọc lại đủ 3 tin ở hai lượt restore |
| Tri thức / log AI | 55 / 17 | 55 / 17 | 0 | Khớp |
| django_migrations | 71 | 82 | +11 | Đúng kế hoạch |
| Tất cả 128 bảng | 1363 | 1374 | +11 | 127 bảng khớp nội dung từng hàng, đủ lịch sử migration cũ |

274 FK, 0 orphan. Đủ 512 index cũ và một index unique mới. Hai lượt restore độc lập mất 6,38 và 6,11 giây. Đối chiếu 6 media và 20 file vault. [Đối soát đủ 128 bảng](03_DATABASE_RECONCILIATION.md) · [Bằng chứng backup](02_BACKUP_RESTORE_VERIFICATION.md)

## 4. Migration

| Migration | Tác động | Trạng thái | Rollback |
|---|---|---|---|
| evaluations/0003_simplify_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| finance/0004_simplify_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| finance/0005_v72_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| notifications/0007_v72_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| organization/0002_simplify_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| operations/0003_simplify_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| operations/0004_v72_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| organization/0003_v72_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| programs/0002_simplify_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| programs/0003_v72_display_labels | Không DDL | Đạt trên clone | Hoàn nguyên code/metadata theo runbook |
| social/0002_chat_delivery | Hai ADD COLUMN và một ADD CONSTRAINT UNIQUE | Đạt trên clone | Giữ schema tương thích, restore riêng nếu cần |

Áp dụng riêng trên clone, 2,537 giây. Khi có giao dịch phát sinh phải đối soát delta trước khi đổi đích. [Kế hoạch](05_MIGRATION_PLAN.md) · [Kết quả](06_MIGRATION_REHEARSAL.md) · [Rollback](22_ROLLBACK_RUNBOOK.md)

## 5. Dữ liệu lịch sử

| Nguồn | Dữ liệu thiếu | Trùng | Có thể phục hồi | Kết quả |
|---|---|---|---|---|
| 10 dump cũ | Chưa phát hiện PK thiếu trong nhóm so sánh | Một show và một vé từng khác nội dung, cùng PK | Dùng bản đã xác minh khi có căn cứ | Giữ dữ liệu mới |
| 21 SQLite, schema dev/staging | Chưa xác nhận dòng thật bị thiếu | Có nhiều bản seed/preview | Chưa đủ nguồn gốc | Không import |
| 365 workbook, 18 nội dung phân biệt | Chưa có chứng từ xác nhận dòng cần nhập | Nhiều bản trùng | Cần chủ dữ liệu xác nhận | Đã kiểm kê |
| AI và kho tệp | K02 khác nội dung nguồn | Đủ 46 mã ứng viên, các file cùng tên so được khớp byte | Đã có bản sao | K02 cần biên tập |

[Đối chiếu nguồn lịch sử và giới hạn](04_HISTORICAL_DATA_RECOVERY.md)

## 6. Chức năng cũ

| Module | Tổng | PASS | FAIL | Chưa test | Không áp dụng | Bị mất |
|---|---:|---:|---:|---:|---:|---|
| accounts | 22 | 10 | 0 | 12 | 0 | Chưa xác định |
| aiassist | 27 | 13 | 0 | 14 | 0 | Chưa xác định |
| core | 1 | 1 | 0 | 0 | 0 | Chưa xác định |
| django | 471 | 454 | 0 | 16 | 1 | Chưa xác định |
| evaluations | 14 | 3 | 0 | 11 | 0 | Chưa xác định |
| events | 13 | 9 | 0 | 4 | 0 | Chưa xác định |
| feedback | 3 | 2 | 0 | 1 | 0 | Chưa xác định |
| finance | 12 | 6 | 0 | 6 | 0 | Chưa xác định |
| notifications | 6 | 3 | 0 | 3 | 0 | Chưa xác định |
| operations | 21 | 5 | 0 | 16 | 0 | Chưa xác định |
| organization | 29 | 12 | 0 | 17 | 0 | Chưa xác định |
| organizing | 24 | 17 | 0 | 7 | 0 | Chưa xác định |
| pages | 7 | 6 | 0 | 1 | 0 | Chưa xác định |
| programs | 20 | 9 | 0 | 11 | 0 | Chưa xác định |
| public_portal | 2 | 2 | 0 | 0 | 0 | Chưa xác định |
| recruitment | 8 | 7 | 0 | 1 | 0 | Chưa xác định |
| registrations | 16 | 11 | 0 | 5 | 0 | Chưa xác định |
| social | 34 | 14 | 0 | 20 | 0 | Chưa xác định |

Tổng 730 mục, 584 PASS, 145 chưa test đủ, 1 không áp dụng. Đã xác minh 227 mục trong nhóm 280 từng thiếu bằng chứng. Chưa xác định được chức năng cụ thể bị mất. [Ma trận từng route và bằng chứng](15_FULL_REGRESSION_MATRIX.md)

## 7. Lỗi đã sửa và bằng chứng

| ID | Nguyên nhân hoặc rủi ro | File | Thay đổi | Bằng chứng |
|---|---|---|---|---|
| CHAT-1 | Preview trả lời thiếu nội dung dù có quyền | social/chat_sync.py | Kiểm quyền và dựng preview | Test reply theo quyền, MySQL suite |
| CHAT-2 | Rời trang có thể mất nháp | static/js/kmg-chat.js | Cảnh báo khi còn nháp | Luồng browser mobile và lịch sử 1.000 tin |
| AI-1 | Sai intent thanh toán hoặc truy xuất nhạc | aiassist/router.py, chatbot.py | Chuẩn hóa câu và ưu tiên nguồn công khai đã duyệt | 411 câu, 26/29 đúng top 3 |
| AI-2 | Yêu cầu riêng tư khi đổi quyền | aiassist/chatbot.py, router.py | Kiểm tra quyền/ngữ cảnh khi route | Regression multi-turn và quyền |
| QA-1 | Có thể mở nhầm checkout hoặc schema | deployment/v732/control.ps1, check_runtime.py | Ghim SHA, xác minh schema, instance và profile | Từ chối cấu hình sai, kiểm qua HTTP và ORM |
| QA-2 | Static collect có thể không khớp mã phục vụ | deployment/v732/staging_mysql.py | So từng file với finder | Đủ 250 file |
| COACH-1 | Thiếu kiểm chứng âm thanh đầu vào | static/js/music_coach_audio.js | Thu theo thao tác người dùng, đo dBFS và nghe lại cục bộ | Browser với microphone giả lập |

Bổ sung ca tranh vé cuối, bốn người mua, đúng một lượt bán. [Chat](08_CHAT_ACCEPTANCE.md) · [Coach](13_CAMERA_MUSIC_COACH.md) · [Vé](11_EVENT_TICKET_REGRESSION.md)

## 8. Lỗi và khoảng trống còn lại

| ID | Mức độ | Ảnh hưởng | Giải pháp |
|---|---|---|---|
| DEP-1 | Chặn phát hành | pip-audit báo Pillow 13.0.0 | Khi có bản vá phát hành, cập nhật lock, chạy audit và suite |
| AI-3 | Cao | 209/411 câu FAIL sau sửa | Rà router, nguồn, quyền, chấm các câu chưa kết luận |
| COVER-1 | Cao | 145 route còn thiếu assertion nghiệp vụ | Kiểm các ID ghi NOT TESTED theo từng vai trò và phương thức |
| DEV-1 | Chặn nghiệm thu thiết bị | Chưa có Android/iOS và camera/mic vật lý | Chạy trực tiếp trên thiết bị có quyền |
| CI-1 | Chặn phát hành | Chưa có Actions cho chính SHA này | Duyệt push nhánh V7.3.2 rồi kiểm từng job |
| OPS-1 | Cao | Cần xác minh phạm vi mạng/quyền MySQL, HTTPS, thời gian khóa dưới tải và RPO/RTO | Thẩm định vận hành và diễn tập trong cửa sổ được duyệt |
| PERF-1 | Theo dõi | Workspace dùng 84 truy vấn, P95 khoảng 301 ms | Đo trên nhiều kích thước dữ liệu và chạy soak |

## 9. AI

55 tri thức, 9 active, 46 pending. Rà từng mã và đề xuất 31 chờ duyệt, 14 cần sửa, 1 trùng. Hai cấu hình nền SQLite và MySQL cùng đạt 3 PASS, 229 FAIL, 45 PARTIAL, 134 NEEDS_REVIEW. Trên MySQL QA, sau khi kích hoạt thử 31 mục và áp dụng bản vá đạt 6 PASS, 209 FAIL, 37 PARTIAL, 159 NEEDS_REVIEW. Đúng route từ 133 lên 162. Tìm đúng trong top 3 từ 0 lên 26/29, trích đúng từ 0 lên 16/29. Mock cho cả bốn lượt. Production cấu hình Gemini, chưa đánh giá bằng provider thật. [Rà 46 mã](09_AI_KNOWLEDGE_REVIEW.md) · [Đánh giá 411 câu](10_AI_411_EVALUATION.md)

## 10. Desktop và mobile

| Thiết bị | Trình duyệt | Độ phân giải | Thật/Giả lập | Kết quả |
|---|---|---|---|---|
| Laptop Windows | Chrome 159 / Cốc Cốc 156 | Cửa sổ desktop | Trình duyệt cài trên máy, mở cửa sổ thật | Workspace, phím tắt, Coach đạt |
| Laptop Windows | Chrome / Cốc Cốc qua Playwright | 320×640 đến 1920×1080 và xoay ngang | Viewport và cảm ứng mô phỏng | 440/440 và 552/552 quan sát đạt |
| Laptop Windows | Chrome | QA Coach | Camera/mic giả lập | Đã kiểm capture, phân tích, phát lại, thu hồi thiết bị và đường lỗi |
| Android / iPhone | Chrome / Safari | Chưa đo | Thiết bị vật lý | Chưa nghiệm thu |

[Desktop/mobile](14_DESKTOP_MOBILE_ACCEPTANCE.md) · [Sidebar và giao diện](12_UI_SIDEBAR.md)

## 11. Automated tests

| Suite | Total | Pass | Fail | Skip |
|---|---:|---:|---:|---:|
| Django MySQL + Redis | 894 | 891 | 0 | 3 |
| Django SQLite | 894 | 856 | 0 | 38 |
| Playwright Chrome | 440 | 440 | 0 | 0 |
| Cốc Cốc, quan sát màn hình | 552 | 552 | 0 | 0 |
| Worker Node | 7 | 7 | 0 | 0 |
| Kiểm chứng bổ sung gắn assertion với route | 114 | 114 | 0 | 0 |

Bộ AI 411 câu chấm riêng ở mục 9. [Kết quả và log](20_AUTOMATED_TEST_RESULTS.md) · [13 phép đo hiệu năng](17_MYSQL_PERFORMANCE.md)

## 12. Bảo mật và CI

pip check, Django check và kiểm tra migration đạt. Kiểm health MySQL/Redis và isolation trên QA đạt. Hai lượt pip-audit báo CVE-2026-137940. Đến lúc kiểm ngày 23/12 chưa có Pillow 13.1.0 trên PyPI. CI V7.3.1 có 3/4 job đạt, job MySQL dừng ở audit. Chưa push V7.3.2, chưa có CI cho chính SHA. Docker CLI chưa có trên máy. Phạm vi mở cổng MySQL live và hardening HTTPS cần xác minh trước công bố. [Nguồn advisory và kết quả kiểm tra](16_SECURITY_AND_DEPENDENCIES.md)

## 13. Trạng thái môi trường

| Profile | Version | Port | Database | AI | Trạng thái |
|---|---|---|---|---|---|
| Windows production | 5352430 | 8080 | MySQL clubevent:3306 | Gemini cấu hình | Tác vụ hiện hữu |
| MySQL rehearsal | V7.3.2 | DB 18932 | Schema clone phục hồi trên EFS | Không gọi ngoài | Đã migrate, kiểm tra SELECT |
| MySQL QA | V7.3.2 | Web 19832, DB 18932 | v732_qa, Redis 19932/1 | Mock | Seed tổng hợp riêng |
| SQLite test | V7.3.2 test suite / staging V7.3.1 cũ | 19881 thuộc staging cũ | SQLite | Mock | Suite kết thúc, staging cũ dừng |
| Cloudflare staging | Worker fixture V7.3 | workers.dev | Origin fixture | Không | Đã thử 503→200, phục hồi trạng thái fixture |

[Profile MySQL](07_MYSQL_INTEGRATION.md) · [Cloudflare và Windows](18_CLOUDFLARE_WINDOWS.md)

## 14. Mở đúng phiên bản

Từ D:\clubevent\kmg-v732\deployment\v732 chạy 01-KHOI-DONG-KMG-QA.bat và 02-MO-KMG-QA.bat. Mở http://127.0.0.1:19832/ và đối chiếu commit tại http://127.0.0.1:19832/__kmg_version__/ với git rev-parse HEAD và release.sha. Chạy 03-KIEM-TRA-PHIEN-BAN.bat để kiểm listener và 04-KIEM-TRA-MYSQL.bat để kiểm qua Django. Dùng 05-DUNG-KMG-QA.bat để dừng Waitress, chạy lại 01 để khởi động. [Các launcher và điều kiện trên máy](19_VERSION_AND_LAUNCHER.md)

## 15. Kết luận

**BLOCKED**. Đã sửa code, chạy kiểm thử tự động, kết nối và migrate MySQL clone. Đã diễn tập restore độc lập và đối soát snapshot trước/sau. Chưa push V7.3.2 lên GitHub, chưa merge, chưa migrate hay chuyển production. Việc xét duyệt phát hành còn phụ thuộc các mục ở phần 8. [Kế hoạch chuyển production](21_PRODUCTION_CUTOVER.md) · [Runbook rollback](22_ROLLBACK_RUNBOOK.md)
