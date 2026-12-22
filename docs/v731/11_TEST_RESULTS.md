# Kiểm thử và CI ngày 23/12/2026

| Suite | Tổng | Đạt | Lỗi | Bỏ qua |
|---|---:|---:|---:|---:|
| Django SQLite, 275,070s | 887 | 849 | 0 | 38 |
| Django MySQL 8.4.13 và Redis riêng, 415,562s | 887 | 884 | 0 | 3 |
| SQLite ghi trace route, 267,366s | 887 | 849 | 0 | 38 |
| UAT quyền và giao diện, thuộc Django | 3 | 3 | 0 | 0 |
| Chat sync và V7.3.1, thuộc Django | 9 | 9 | 0 | 0 |
| deployment backup và scheduler | 24 | 23 | 0 | 1 |
| Chrome audit, mỗi lượt thành công | 440 | 440 | 0 | 0 |
| Worker node:test | 7 | 7 | 0 | 0 |
| AI V2 mock | 411 | 3 | 229 | 0 |

AI còn 45 PARTIAL, 134 NEEDS_REVIEW. Không cộng tổng các dòng vì có tập con và lượt lặp. Hai lần chạy đầy đủ trong bảng ghi nhận 887 test, tăng 5 ChatPatchTests so với 882. Khi bàn giao đã thêm 2 ca TicketFlowTests, chạy riêng bên dưới. SQLite bỏ 26 ca MySQL CI, 6 InnoDB, 2 collation/metadata MySQL, 3 Redis và 1 symlink không được hỗ trợ. MySQL bỏ 1 ca sandbox riêng do check_databases.py thực hiện, 1 SQLite fallback và 1 symlink. Deployment bỏ 1 symlink. Không mở rộng quyền.

Django check, makemigrations --check --dry-run, check --deploy nghiêm ngặt giả lập và Ruff E9,F63,F7,F82 đạt. Helper [check_databases.py](../../deployment/music_coach_qa/check_databases.py) xác minh datadir và cổng riêng trước chạy, seed Music Coach hai lần, không còn migration chờ trên MySQL thử. Redis 19878/1 dành riêng đã dừng. Chi tiết SQL, UI, data, dependency và AI tại các báo cáo cùng thư mục.

## Tái kiểm tra

Dùng Python của venv đã được dự án chỉ định và các package QA. Lệnh Django chỉ trên config.settings_test với DB/cache độc lập. Xóa biến KMG_TEST_REDIS_URL trong tiến trình test SQLite. Không dùng cache đang chạy thật.

```text
python manage.py test --settings=config.settings_test --noinput -v 2
python deployment/music_coach_qa/check_databases.py mysql --mysqld <mysqld-test> --full-suite
python -m unittest deployment/test_backup_restore.py deployment/test_scheduler.py -v
node deployment/music_coach_qa/camera_v73.cjs
npm --prefix deployment/cloudflare/worker test
python deployment/v731/regression.py <thu-muc-QA-rieng>
python deployment/playwright_ui_audit.py --base-url http://127.0.0.1:19881 --out-dir <thu-muc-audit> --browser-executable <chrome>
```

Regression khởi tạo fixture mới, nhận mật khẩu seed tổng hợp từ KMG_QA_PASSWORD trong tiến trình. Đã thử camera Node, Chrome camera giả, sidebar, thu hồi, giao diện và hồi phục proxy. Audit đầu phát hiện tràn Workspace rồi đã sửa và đo lại. Bộ đầy đủ chạy trong khi phát triển, trước một số tinh chỉnh frontend. Regression Chrome được chạy lại sau thay đổi JS cuối. Không coi các lần chạy này là chứng nhận CI của SHA phát hành.

## Kiểm tra lại trước khi bàn giao

Chạy lại 17/17 test của social.test_chat_v731, social.test_chat_sync, core.test_uat_e2e và core.test_internal_api_access trên SQLite cách ly. Chrome chạy lại regression.py với fixture mới, kiểm tra thu hồi, HTTP 500/502/503, retry, tìm tin cũ, RSVP 320px, sidebar, cuộn, tệp và đổi tài khoản. Các assertion đạt. Camera Node mock và Worker 7/7 đạt. Xem [trích xuất đã lọc](evidence/local-checks.txt).

Đợt bàn giao chạy lại 153/153 test thuộc recruitment.tests, registrations.tests, registrations.test_transfer, registrations.test_features, finance.test_phase6_coverage và social.test_phase4_social. Lượt bổ sung 4/4 gồm hai [ca vé](../../registrations/test_v731_flows.py) và hai ca rút đơn, duyệt đơn vào CLB. Thử trên fixture mới. Kiểm tra trực tiếp trạng thái DB sau POST, lần quét thứ hai phải trả CHECKIN_USED và rời hàng chờ trước khi trả chỗ không được cấp vé. Hai ca tuyển trùng với bộ 153, không cộng dồn.

## CI của nhánh nghiệm thu

Workflow đã thêm chính xác fix/kmg-v7.3.1-stability vào on.push.branches, không đổi tiêu chuẩn của 4 job. Chủ dự án đã duyệt push nhánh riêng. Đối chiếu head SHA của lần chạy [GitHub Actions theo nhánh](https://github.com/trandinhvu07022006-debug/clubevent/actions/workflows/ci.yml?query=branch%3Afix%2Fkmg-v7.3.1-stability) với SHA được kiểm duyệt. Không lấy kết quả từ commit khác. Docker CLI không có cục bộ. Quét lại pip-audit vẫn phát hiện CVE-2026-137940. Xem [biên bản nghiệm thu](13_FINAL_ACCEPTANCE.md).
