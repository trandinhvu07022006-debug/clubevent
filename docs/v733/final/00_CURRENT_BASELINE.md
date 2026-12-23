# Mốc đối chiếu V7.3.3 • 24/12/2026

Worktree D:/clubevent/kmg-v733, nhánh fix/kmg-v7.3.3-final-production. Git sạch khi bắt đầu. Đã đối chiếu worktree, nhánh, lịch sử và origin sau fetch. Mốc local và [remote](https://github.com/trandinhvu07022006-debug/clubevent/commit/9716d18da160cdeeddd8171d6857111620b1cb7a) lúc nhận việc là 9716d18da160cdeeddd8171d6857111620b1cb7a. Kế thừa c74abaf3bc8abbabe8caea696e7f3e9eeac5f1d4. Giữ 21 báo cáo cũ ở thư mục cha. [CI mốc cũ](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/51397171055) đạt 4/5 job. Audit phụ thuộc FAILED.

Mã ứng dụng được kiểm thử ở b9da0c6448e68a1a35c55d8b04bc56469ad199e4. Commit tài liệu sau đó chỉ chứa báo cáo và nhật ký dự án. Xem SHA bàn giao bằng git rev-parse HEAD. Không tự đồng bộ commit mới.

| Profile | SHA mã ứng dụng | Port | Dữ liệu | Migration | AI |
| --- | --- | --- | --- | --- | --- |
| PROD Windows | 535243051621dced0fcb99770481b3f82486b5da | 8080 | MySQL 8.4.13 cổng 3306, Redis 16379/0 | 71 | Giữ nguyên, 9 mục active |
| QA V7.3.3 | b9da0c6 | 19833 | MySQL 18932, Redis 19932/1, tổng hợp | 82 | mock |
| Rehearsal | schema theo 9716d18, migration không đổi | Không mở web | 18932, schema phục hồi mới | 71 → 82 | Không kích hoạt |
| Test | b9da0c6 | Không mở web | SQLite tạm hoặc MySQL test riêng, Redis 19933/1 tạm | Theo test runner | mock |
| Cloudflare | Chưa xác nhận origin hiện hành | HTTPS | Không đưa bản sao lên mạng | Không áp dụng | Không công khai QA |

Python 3.14 từ venv của checkout clubevent, Django 5.2.20. QA bind loopback, profile settings_v733_mysql_qa, 250 static đã đối chiếu, media riêng. Không dùng tab 8080 để nghiệm thu. Không đưa đường dẫn vault, biến môi trường, định danh máy hay checksum riêng vào Git.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
