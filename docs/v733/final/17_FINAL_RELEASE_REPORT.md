# KMG WEB V7.3.3 FINAL RELEASE ACCEPTANCE

**BLOCKED** • 24/12/2026. Giữ website hiện hành. Không có thay đổi dữ liệu, hạ tầng hoặc kích hoạt AI trên production.

## 1. Phiên bản và SHA

V7.3.3, nhánh fix/kmg-v7.3.3-final-production. Mã ứng dụng b9da0c6448e68a1a35c55d8b04bc56469ad199e4. Mốc GitHub 9716d18da160cdeeddd8171d6857111620b1cb7a. Commit bàn giao tài liệu ở sau mã ứng dụng. Xem [00_CURRENT_BASELINE](00_CURRENT_BASELINE.md).

## 2. Công việc hoàn thành

Sửa phân loại và điều kiện đăng ký show, ổn định dữ liệu thử OTP, bổ sung 37 hợp đồng, cải thiện trả lời và nguồn AI, dừng camera và mic khi ẩn trang, kiểm tra branch và trạng thái DDL khi chạy launcher. Diễn tập restore và 11 migration trên clone mới.

## 3. Lỗi trước và sau sửa

| ID | Lỗi | Nguyên nhân và sửa | File chính | Bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| EV | Show hủy vẫn có thể lọt danh sách, show đang diễn bị tính đã qua | Thống nhất theo trạng thái và kết thúc hiệu lực | events/models.py, events/views.py, registrations/services.py | registrations/test_v731_flows.py, 89 test mục tiêu | VERIFIED |
| REG | 400 ngẫu nhiên trên đăng ký QA | Hai chuỗi hex có thể quá giống nhau. Tách bảng chữ cái sinh mật khẩu | deployment/v733/route_qa.py, register_qa.py | 40/40 hợp lệ và các nhóm âm | VERIFIED |
| AI | Nhầm tư vấn, bản nháp và nghiệp vụ, thiếu nguồn | Phân biệt ngữ cảnh, giới hạn nguồn công khai, chuẩn hóa từ và bí danh | aiassist/chatbot.py, music_tutor.py, services.py | 179 → 222 đúng tuyến, còn 143 FAIL | FAILED |
| PLAN | Lỗi mới khi yêu cầu lập lộ trình nhạc | Nhánh draft chạy trước kế hoạch cá nhân. Đưa kế hoạch lên trước | aiassist/music_tutor.py | test_music_profile_crud_and_adaptive_plan và test_v732 trực tiếp, stream | VERIFIED |
| MEDIA | Chưa dừng thu khi ẩn trang | Dừng track và thu âm khi chuyển tab | static/js/music_coach.js, music_coach_audio.js | camera_v73.cjs và thiết bị giả | VERIFIED |
| START | Thiếu kiểm tra branch và DDL một phần | Dừng nếu manifest sai hoặc trạng thái chat mâu thuẫn | deployment/v733/release.py, control.ps1 | deployment/v733/test_release.py | VERIFIED |
| DEP | Audit Pillow | Phiên bản khóa có cảnh báo, chưa có bản ổn định phù hợp trên chỉ mục lúc kiểm tra | requirements.lock.txt | hai lượt audit | BLOCKED |


Chi tiết và giới hạn tái hiện ở [01_REMAINING_BUGS](01_REMAINING_BUGS.md).

## 4. Lỗi phát sinh

Nhánh tạo bản nháp từng bắt nhầm kế hoạch học nhạc. Đã ưu tiên kế hoạch cá nhân, thêm test và chạy lại hai suite. Audit giao diện lần đầu gặp 429, lượt đầy đủ sau cửa sổ giới hạn đạt. Không nới ngưỡng. Sau Back từ hội thoại mở rộng có lúc phải chọn lại phòng.

## 5. Đối soát MySQL

| Bảng | Trước | Sau | Chênh lệch | Kết luận |
| --- | --- | --- | --- | --- |
| accounts_user | 15 | 15 | 0 | VERIFIED |
| accounts_userprofile | 15 | 15 | 0 | VERIFIED |
| organization_clubmembership | 11 | 11 | 0 | VERIFIED |
| events_event | 6 | 6 | 0 | VERIFIED |
| events_tickettype | 4 | 4 | 0 | VERIFIED |
| registrations_ticket | 4 | 4 | 0 | VERIFIED |
| finance_financialtransaction | 4 | 4 | 0 | VERIFIED |
| social_conversation | 5 | 5 | 0 | VERIFIED |
| social_chatmessage | 3 | 3 | 0 | VERIFIED |
| recruitment_application | 0 | 0 | 0 | VERIFIED |
| aiassist_clubknowledge | 55 | 55 | 0 | VERIFIED |
| aiassist_aiinteractionlog | 17 | 17 | 0 | VERIFIED |
| django_migrations | 71 | 82 | 11 | VERIFIED |
| Cả 128 bảng | 1363 | 1374 | 11 | VERIFIED |


Bảng đầy đủ, phạm vi đối chiếu cột, tài chính và giới hạn thời điểm ở [02_DATABASE_INTEGRITY](02_DATABASE_INTEGRITY.md).

## 6. Migration

| Migration theo thứ tự | Tác động | Clone | Production |
| --- | --- | --- | --- |
| evaluations.0003_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| finance.0004_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| finance.0005_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| notifications.0007_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| organization.0002_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| operations.0003_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| operations.0004_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| organization.0003_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| programs.0002_simplify_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| programs.0003_v72_display_labels | Nhãn hiển thị, không đổi giá trị nghiệp vụ | VERIFIED | WAITING FOR APPROVAL |
| social.0002_chat_delivery | Thêm 2 cột nullable và 1 unique index | VERIFIED | WAITING FOR APPROVAL |


Không có bản ghi mồ côi. Cột mới giữ NULL với tin cũ. Xem [03_MIGRATION_VERIFICATION](03_MIGRATION_VERIFICATION.md).

## 7. Dữ liệu lịch sử

Không nhập nguồn SQLite. Ba vé sau seed và một hồ sơ casting cần chủ sở hữu đối chiếu. Không đổi 6 show.

## 8. Chức năng

Bảng theo hợp đồng route có bằng chứng kể cả kế thừa. Không đại diện mọi luồng người dùng. Đánh giá chất lượng AI riêng ở mục 10.

| Module | Tổng | Pass | Fail | Chưa thử | Bị mất | Loại trừ | Trong đó kế thừa |
| --- | --- | --- | --- | --- | --- | --- | --- |
| accounts | 22 | 22 | 0 | 0 | 0 | 0 | 10 |
| aiassist | 27 | 27 | 0 | 0 | 0 | 0 | 13 |
| core | 1 | 1 | 0 | 0 | 0 | 0 | 1 |
| django | 471 | 470 | 0 | 0 | 0 | 1 | 454 |
| evaluations | 14 | 14 | 0 | 0 | 0 | 0 | 3 |
| events | 13 | 13 | 0 | 0 | 0 | 0 | 6 |
| feedback | 3 | 3 | 0 | 0 | 0 | 0 | 2 |
| finance | 12 | 12 | 0 | 0 | 0 | 0 | 6 |
| notifications | 6 | 6 | 0 | 0 | 0 | 0 | 3 |
| operations | 21 | 21 | 0 | 0 | 0 | 0 | 5 |
| organization | 29 | 29 | 0 | 0 | 0 | 0 | 12 |
| organizing | 24 | 24 | 0 | 0 | 0 | 0 | 17 |
| pages | 7 | 7 | 0 | 0 | 0 | 0 | 6 |
| programs | 20 | 20 | 0 | 0 | 0 | 0 | 9 |
| public_portal | 2 | 2 | 0 | 0 | 0 | 0 | 2 |
| recruitment | 8 | 8 | 0 | 0 | 0 | 0 | 7 |
| registrations | 16 | 16 | 0 | 0 | 0 | 0 | 11 |
| social | 34 | 34 | 0 | 0 | 0 | 0 | 14 |



## 9. 730 URL và API

641 URL, 89 API. 729 mục có bằng chứng theo phạm vi, trong đó 581 kế thừa và 37 mới bổ sung. F0419 chỉ có khi DEBUG. Khớp resolver, không mất route. Xem [05_ROUTE_730_ACCEPTANCE](05_ROUTE_730_ACCEPTANCE.md).

## 10. AI trên 411 câu

6 PASS, 143 FAIL, 43 PARTIAL và 219 NEEDS_REVIEW. Đúng tuyến 179 → 222, top 3 giữ 26/29, trích đúng ID 15 → 23/29. 21/21 assertion quyền đạt. Tập mới 18/20 đúng tuyến. Thang gốc chưa đạt 90%. Xem [06_AI_411_COMPARISON](06_AI_411_COMPARISON.md).

## 11. 15 câu AI suy giảm

11 chuyển sang NEEDS_REVIEW, 1 PARTIAL, KMG-052, KMG-061 và KMG-064 còn FAIL. Không thay kết quả gốc bằng điểm bổ sung.

## 12. 46 mục cần duyệt

31 đề xuất giữ, 14 đã biên tập và 1 trùng. Chỉ kích hoạt trong giao dịch thử, không triển khai. Xem danh sách, nguồn, nội dung, quyền và đề xuất ở [07_KNOWLEDGE_APPROVAL](07_KNOWLEDGE_APPROVAL.md).

## 13. Desktop

Chrome và Cốc Cốc có cửa sổ trên Windows đạt các ca thao tác đã nêu. 440 lượt Chrome và 552 lượt Cốc Cốc tự động. Xem [08_CHAT_ACCEPTANCE](08_CHAT_ACCEPTANCE.md) và [09_EVENT_TICKET_ACCEPTANCE](09_EVENT_TICKET_ACCEPTANCE.md).

## 14. Android và iPhone thật

Không thấy thiết bị ADB, chưa thử Safari iPhone thật. Ma trận kích thước là giả lập. Xem [10_REAL_DEVICE_ACCEPTANCE](10_REAL_DEVICE_ACCEPTANCE.md).

## 15. Camera và microphone

Đã xác nhận bằng thiết bị giả, chưa kiểm phần cứng và độ chính xác CV thực địa. Xem [11_CAMERA_MICROPHONE](11_CAMERA_MICROPHONE.md).

## 16. Hiệu năng

Workspace 42 → 42 SQL, P95 102,92 → 102,42 ms. Chưa tái lập 81,08 ms lịch sử. Danh sách show 41,97 → 38,62 ms, chi tiết 41,93 → 41,50 ms, dashboard 39,12 → 38,15 ms. Xem [12_PERFORMANCE](12_PERFORMANCE.md).

## 17. Bảo mật

Cả hai audit báo CVE-2026-137940 ở Pillow 13.0.0. MySQL còn listener wildcard và quyền rộng. HTTPS mô phỏng đạt. Xem [04_SECURITY_AND_DEPENDENCIES](04_SECURITY_AND_DEPENDENCIES.md).

## 18. Automated tests

MySQL/Redis 928 đạt, 3 bỏ qua. SQLite 893 đạt, 38 bỏ qua. Mỗi bộ 931, không còn lỗi. Worker 8/8, launcher 3/3, backup và scheduler 23 đạt, 1 bỏ qua. Coverage toàn cây 76,87%, tệp được thực thi 80,305%. Chưa có Docker local. Xem [14_AUTOMATED_TESTS](14_AUTOMATED_TESTS.md).

## 19. Git và GitHub Actions

WAITING FOR APPROVAL cho push mới. [CI trước](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/51397171055) chỉ cho 9716d18, 4/5. Không suy ra kết quả SHA mới. Không merge.

## 20. Môi trường

| Profile | SHA mã ứng dụng | Port | Dữ liệu | Migration | AI |
| --- | --- | --- | --- | --- | --- |
| PROD Windows | 535243051621dced0fcb99770481b3f82486b5da | 8080 | MySQL 8.4.13 cổng 3306, Redis 16379/0 | 71 | Giữ nguyên, 9 mục active |
| QA V7.3.3 | b9da0c6 | 19833 | MySQL 18932, Redis 19932/1, tổng hợp | 82 | mock |
| Rehearsal | schema theo 9716d18, migration không đổi | Không mở web | 18932, schema phục hồi mới | 71 → 82 | Không kích hoạt |
| Test | b9da0c6 | Không mở web | SQLite tạm hoặc MySQL test riêng, Redis 19933/1 tạm | Theo test runner | mock |
| Cloudflare | Chưa xác nhận origin hiện hành | HTTPS | Không đưa bản sao lên mạng | Không áp dụng | Không công khai QA |

Chưa kiểm lại Tunnel trực tiếp vì lệnh staging bị xét duyệt tự động chặn với thông báo “blocked by policy”. Xem [13_CLOUDFLARE_WINDOWS](13_CLOUDFLARE_WINDOWS.md).

## 21. Phê duyệt còn thiếu

Push mới, thử thiết bị và hạ tầng, thay đổi quyền DB, xác nhận lịch sử, duyệt tri thức, migration và chuyển vận hành là các quyết định riêng. Xem [15_PRODUCTION_READY_CHECKLIST](15_PRODUCTION_READY_CHECKLIST.md).

## 22. Chuyển production

Chưa thực hiện. Sau khi đóng các lỗi chặn mới xem xét 28 bước tại [16_CUTOVER_AND_ROLLBACK](16_CUTOVER_AND_ROLLBACK.md).

## 23. Rollback

Giữ bản cũ. Dừng ghi, bảo toàn phát sinh và chụp snapshot khi lỗi. Kiểm tương thích mã và schema. Chỉ phục hồi song song, so chênh lệch trước khi chuyển đích theo quy trình được duyệt.

## 24. Kết luận nghiệm thu

**BLOCKED**. Còn audit, chất lượng AI, xác minh coverage và CI, giới hạn MySQL, thiết bị thật và diễn tập hạ tầng. Chưa đủ cơ sở mở website chính thức.
