# SCHEMA COMPATIBILITY REPORT — KIỂM TOÁN TƯƠNG THÍCH SQLITE → MYSQL 8.4

**Cổng nghiệm thu:** `SQL-G2` — **VERIFIED**
**CSDL đối chiếu:** SQLite `3.50.4` vs MySQL `8.4.13` (`InnoDB`, `utf8mb4`, `utf8mb4_0900_ai_ci`, `STRICT_TRANS_TABLES`).

## 1. Tổng kết Đối chiếu Cấu trúc Bảng & Engine

- **Số bảng MySQL:** `112` (`100%` sử dụng engine `InnoDB` và collation `utf8mb4_0900_ai_ci`; `0` bảng dùng `MyISAM` hoặc `latin1`).
- **Số bảng SQLite mới migrate:** `113` (`112` bảng tương ứng MySQL + `sqlite_sequence`).
- **Sai lệch cột giữa schema mới nhất SQLite vs MySQL:** `0` cột thiếu/thừa khi cả hai đều đã chạy đủ migration mới nhất.
- **Sai lệch ở `db.sqlite3` cục bộ (snapshot cũ tại `aiassist.0004`):** Thiếu 2 bảng mới (`aiassist_musiclearningprofile`, `aiassist_musicpracticelog`) và thiếu các cột mới trên `aiassist_clubknowledge` + `aiassist_aiinteractionlog` từ `aiassist.0006`–`0008`. Công cụ chuyển đổi phải xử lý an toàn trường hợp này (nạp default hợp lệ, serialize JSONField, không đánh dấu đạt khi thiếu kiểm tra).

## 2. Kiểm toán Kiểu dữ liệu (Data Types)

| Nhóm kiểu dữ liệu | Biểu diễn SQLite | Biểu diễn MySQL 8.4 | Rủi ro & Biện pháp kiểm soát |
|---|---|---|---|
| **`VARCHAR(N)` & `TEXT`** | `varchar(N)` / `text` (không cưỡng bức độ dài ở SQLite!) | `varchar(N)` / `longtext` (`STRICT_TRANS_TABLES` cắt hoặc lỗi nếu vượt `N`) | Dry-run phải kiểm tra `len(val) <= N` cho mọi cột `VARCHAR(N)` trước `INSERT`. |
| **`INTEGER` / `BIGINT` / `UNSIGNED`** | `integer` / `bigint` (có dấu 64-bit, không chặn âm ở SQLite nếu không có CHECK) | `int`, `bigint`, `int unsigned`, `smallint unsigned`, `bigint unsigned` + `CHECK (>= 0)` | Kiểm tra giá trị âm và vượt ngưỡng `smallint unsigned` (`0..65535`), `int unsigned` (`0..4294967295`) trong dry-run. |
| **`DECIMAL` tài chính** | `decimal` (SQLite lưu numeric/text/real!) | `programs_departmentproposal.estimated_budget` = `decimal(12,0)`; `finance_financialtransaction.amount` & `finance_membercontribution.amount` = `bigint unsigned` | Chuẩn hóa `Decimal` chính xác (không chuyển qua `float` gây mất độ chính xác), đối soát sổ cái theo `(status, tx_type, adjustment_direction)`. |
| **`BOOLEAN`** | `bool` (`0`/`1`) | `tinyint(1)` (`0`/`1`) | Chuẩn hóa `bool`/`int` thành `0`/`1` khi tính checksum đối soát tương đương. |
| **`DATE` / `DATETIME` & Timezone** | `datetime` / `date` (TEXT ISO-8601 có hoặc không có `+00:00`) | `datetime(6)` (UTC naive trong DB khi `USE_TZ=True`) / `date` | Chuẩn hóa về UTC `YYYY-MM-DDTHH:MM:SS.ffffff` trước khi nạp và khi tính hash đối soát; kiểm tra giá trị ngày/giờ lỗi. |
| **`JSON`** | `text` chứa chuỗi JSON | `json` (MySQL validate cú pháp JSON nghiêm ngặt!) | **Lỗi tìm thấy ở code cũ:** `_model_field_defaults_by_table()` trả Python `list`/`dict` cho `JSONField(default=list/dict)` khiến raw `INSERT` PyMySQL lỗi; phải `json.dumps()` trước khi nạp và kiểm tra `json.loads()` hợp lệ trong dry-run. |
| **`BLOB` / Nhị phân (`AES-256-GCM`)** | `BLOB` (`bytes`) | `social_chatmessage.ciphertext` & `iv_nonce` = `longblob` | Giữ nguyên raw `bytes`, không decode UTF-8, đối soát SHA-256 byte-for-byte và kiểm thử giải mã AES-256-GCM thật sau migration. |
| **Tiếng Việt có dấu & Emoji 4-byte** | UTF-8 | `utf8mb4` (`utf8mb4_0900_ai_ci`) | Kiểm tra không mất dấu/không biến thành `?` và đối chiếu chuỗi gốc sau nạp. |

## 3. Kiểm toán Ràng buộc (PK, FK, UNIQUE, CHECK)

- **Primary Key:** `111/112` bảng MySQL dùng `id bigint AUTO_INCREMENT`; riêng `django_session` dùng `session_key varchar(40)` (đã thuộc `EXCLUDED_APPROVED`).
- **UNIQUE đơn cột:** `42` ràng buộc.
- **UNIQUE nhiều cột (Composite):** `34` ràng buộc (ví dụ `uniq_dept_membership_user_dept`, `uniq_eval_cycle_member_department`, `uniq_scheduled_reminder_once`, `uniq_club_task_assignee`, `uniq_club_event_attendance_user`, v.v.). **Lỗi tìm thấy ở code cũ:** dry-run chỉ kiểm tra `col_key == 'UNI'` (đơn cột), bỏ sót toàn bộ `34` ràng buộc UNIQUE nhiều cột!
- **CHECK constraints:** Ngoài các `>= 0` cho cột unsigned, `finance_financialtransaction` có ràng buộc nghiệp vụ `fin_confirmed_independent_checker`: `((status <> 'CONFIRMED') OR ((approved_by_id IS NOT NULL) AND (approved_at IS NOT NULL) AND (approved_by_id <> created_by_id)))`. Dry-run và execute phải tôn trọng ràng buộc này.
- **Nullable UNIQUE (`''` vs `NULL`):** Các cột `accounts_user.mssv`, `normalized_email`, `normalized_phone`, `organization_appointment.singleton_active_key`, `aiassist_clubknowledge.knowledge_id`, `social_conversation.direct_pair_key`, `social_conversation.channel_scope_key` dùng `UNIQUE NULL`. Nếu SQLite có chuỗi rỗng `''`, phải chuẩn hóa `'' -> NULL` và ghi nhận số lượng biến đổi hợp lệ (không gộp chuỗi không rỗng).

## 4. Rủi ro Collation `utf8mb4_0900_ai_ci` trên MySQL 8.4

- **Case-insensitive (`_ci`) & Accent-insensitive (`_ai`):** Trong MySQL `utf8mb4_0900_ai_ci`, `'Ban Mới'` == `'Ban Moi'`, `'An'` == `'Ân'`, `'hoa'` == `'hòa'`, `'ABC'` == `'abc'`. SQLite mặc định phân biệt hoa/thường và phân biệt dấu (`BINARY`).
- **Hệ quả:** Dữ liệu ở SQLite có 2 bản ghi khác dấu hoặc khác hoa/thường trên cùng cột/nhóm cột `UNIQUE` (ví dụ `accounts_user.username`, `organization_department.name/slug`, `events_event`, `aiassist_clubknowledge.knowledge_id`) sẽ **nạp được vào SQLite nhưng bị `IntegrityError 1062 Duplicate entry` trên MySQL**!
- **Khoảng trắng đầu/cuối & độ dài:** `utf8mb4_0900_ai_ci` dùng thuộc tính `NO PAD` (khác `utf8mb4_unicode_ci` PAD SPACE), tuy nhiên các khóa chuẩn như `username`, `code`, `email` nếu có khoảng trắng thừa có thể gây lệch tra cứu.
- **Biện pháp bắt buộc ở Phase 3:** Dry-run trên MySQL phải kiểm tra trùng lặp UNIQUE **theo chính collation thực tế của MySQL** (chuẩn hóa bỏ dấu + lowercase / hoặc kiểm tra trực tiếp bằng collation trên MySQL) cho cả UNIQUE đơn cột và UNIQUE nhiều cột.

## 5. Các Lỗi Đã Phát hiện Cần Vá ở Giai đoạn 3 (`SQL-MIG-01`..`08`)

| Mã | Mô tả lỗ hổng trong `deployment/sqlite_to_mysql.py` | Mức độ |
|---|---|---|
| `MIG-GAP-01` | `backup_sqlite_source` chưa chạy `PRAGMA foreign_key_check` và chưa xác minh lại SHA-256 manifest trước khi đọc snapshot. | Cao |
| `MIG-GAP-02` | Dry-run không kiểm tra `InnoDB`, `sql_mode`, `BLOCKED_UNKNOWN`, `UNIQUE` nhiều cột (34 ràng buộc), xung đột dấu/collation `_ai_ci`, `JSON` syntax, `DECIMAL`/`INTEGER` range, và khi chạy trên SQLite (`conn.vendor != 'mysql'`) lại trả `report.ok = True` dù chưa kiểm tra MySQL! | Nghiêm trọng |
| `MIG-GAP-03` | `unknown_tables` chỉ ghi `warnings`, không chặn (`BLOCKED_UNKNOWN`). | Cao |
| `MIG-GAP-04` | `_remap_natural_key_columns` dùng `ct_map.get(id, old_id)` và `perm_map.get(id, old_id)`: tự ý giữ ID cũ khi ánh xạ thất bại thay vì chặn lỗi; chưa kiểm tra ánh xạ mơ hồ/thiếu chiều nguồn->đích. | Nghiêm trọng |
| `MIG-GAP-05` | `_model_field_defaults_by_table()` lấy Python `list`/`dict` cho `JSONField`, làm lỗi raw SQL `INSERT` khi SQLite thiếu cột mới; `DELETE` bỏ qua bảng nguồn có `0` dòng dù MySQL có dữ liệu bootstrap (`pages_clubofficer`), gây lệch đối soát. | Cao |
| `MIG-GAP-06` | Đối soát sau nạp chỉ kiểm tra `COUNT(*)`, `MIN/MAX/SUM(id)` và `CONFIRMED` finance sum — chưa đối soát tập PK thực tế, checksum/hash từng bản ghi đã chuẩn hóa, toàn bộ trạng thái tài chính, quyền hạn/ACL/M2M, dữ liệu mã hóa nhị phân và metadata file đính kèm. | Nghiêm trọng |
| `MIG-GAP-07` | Chưa khôi phục giá trị `@@FOREIGN_KEY_CHECKS` gốc của connection trong `finally` và chưa ghi nhận thông tin chi tiết giai đoạn lỗi / xác minh trạng thái đích sau rollback. | Trung bình |
| `MIG-GAP-08` | `RealMySqlMigrationIntegrationTests` mới kiểm tra 1 case `allow_nonempty=False` bị từ chối; chưa có 25 kịch bản `SQL-T01..SQL-T25` và chưa kiểm chứng rollback sau khi đã `INSERT` dữ liệu thật vào MySQL. | Nghiêm trọng |
