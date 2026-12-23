# Diễn tập migration trên MySQL

**VERIFIED** trên clone. showmigrations và migrate --plan xác định 11 mục. makemigrations --check --dry-run báo No changes detected. Áp dụng không dùng fake. Lịch sử từ 71 đến 82, còn 0 pending. Tên và thứ tự dưới đây trích migration.log. Mười bước SeparateDatabaseAndState cập nhật nhãn trong trạng thái Django. Bước cuối thêm client_nonce và edited_at cho phép NULL, cùng unique index chat_send_once chống gửi lặp. DDL MySQL có thể tự commit, không giả định rollback nguyên khối.

| STT | Migration | Tác động | Clone |
| --- | --- | --- | --- |
| 1 | evaluations.0003_simplify_display_labels | Nhãn, không DDL | OK |
| 2 | finance.0004_simplify_display_labels | Nhãn, không DDL | OK |
| 3 | finance.0005_v72_display_labels | Nhãn, không DDL | OK |
| 4 | notifications.0007_v72_display_labels | Nhãn, không DDL | OK |
| 5 | organization.0002_simplify_display_labels | Nhãn, không DDL | OK |
| 6 | operations.0003_simplify_display_labels | Nhãn, không DDL | OK |
| 7 | operations.0004_v72_display_labels | Nhãn, không DDL | OK |
| 8 | organization.0003_v72_display_labels | Nhãn, không DDL | OK |
| 9 | programs.0002_simplify_display_labels | Nhãn, không DDL | OK |
| 10 | programs.0003_v72_display_labels | Nhãn, không DDL | OK |
| 11 | social.0002_chat_delivery | 2 cột + 1 unique index | OK |

**WAITING FOR APPROVAL** cho PROD. Chạy lại plan ngay trước cửa sổ bảo trì. Dừng nếu có sai khác hoặc lock ngoài dự kiến.
