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

AI còn 45 PARTIAL, 134 NEEDS_REVIEW. Không cộng tổng các dòng vì có tập con và lượt lặp. Từ 882 tăng 5 ChatPatchTests. SQLite bỏ 26 ca MySQL CI, 6 InnoDB, 2 collation/metadata MySQL, 3 Redis và 1 symlink không được hỗ trợ. MySQL bỏ 1 ca sandbox riêng do check_databases.py thực hiện, 1 SQLite fallback và 1 symlink. Deployment bỏ 1 symlink. Không mở rộng quyền.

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

## CI còn chặn

Workflow trước bản vá không nhận nhánh fix/kmg-v7.3.1-stability. Đã thêm đúng tên vào on.push.branches, không đổi 4 job. Chưa được duyệt push nên test-sqlite, test-mysql-redis, playwright-ui-audit và docker-build-check ở GitHub đều BLOCKED. Chưa có run ID hay link cho SHA mới. Docker CLI không có cục bộ, chưa build. pip-audit vẫn lỗi. Chưa tái lập coverage CI Linux. Sau duyệt, push nhánh riêng, đối chiếu SHA remote, kiểm tra từng job. Giữ main và production nguyên trạng.
