# Kế hoạch migration đã kiểm tra

Django 5.2.20 đối chiếu graph trên MySQL 8.4.13. Check đạt, makemigrations --check --dry-run báo No changes detected. Showmigrations đọc 82 mục. Migrate --plan và sqlmigrate chạy với tài khoản dành riêng cho schema clone.

| Thứ tự | Migration | Tác động SQL |
|---:|---|---|
| 1 | evaluations/0003_simplify_display_labels | Không DDL |
| 2 | finance/0004_simplify_display_labels | Không DDL |
| 3 | finance/0005_v72_display_labels | Không DDL |
| 4 | notifications/0007_v72_display_labels | Không DDL |
| 5 | organization/0002_simplify_display_labels | Không DDL |
| 6 | operations/0003_simplify_display_labels | Không DDL |
| 7 | operations/0004_v72_display_labels | Không DDL |
| 8 | organization/0003_v72_display_labels | Không DDL |
| 9 | programs/0002_simplify_display_labels | Không DDL |
| 10 | programs/0003_v72_display_labels | Không DDL |
| 11 | social/0002_chat_delivery | Hai ADD COLUMN và một ADD CONSTRAINT UNIQUE |

Mười migration đầu dùng SeparateDatabaseAndState cho nhãn/metadata, không ghi lại giá trị choices trong bảng. Social thêm client_nonce CHAR(32) NULL và edited_at DATETIME(6) NULL, không backfill hay đặt giá trị giả. chat_send_once duy nhất theo sender_id, conversation_id, client_nonce. MySQL cho phép nhiều NULL nên tin cũ còn tương thích khi code cũ bỏ trống hai cột.

MySQL DDL có thể tự commit qua từng ALTER. Nếu lỗi giữa chừng, dừng và ghi nhận schema cùng migration recorder ở thời điểm lỗi. Chưa xác lập thời gian khóa dưới tải thật. Cần cửa sổ bảo trì, kiểm tra phiên ghi và backup cuối. Xem [diễn tập](06_MIGRATION_REHEARSAL.md) và [rollback](22_ROLLBACK_RUNBOOK.md).
