# Kiểm toán index MySQL 8.4

Smoke xác nhận 112 bảng InnoDB utf8mb4 khớp manifest TASK 02. Có 468 index vật lý, 255 FK có index leading phù hợp, 0 index trùng định nghĩa hoàn toàn, 0 index Django khai báo bị thiếu theo tên và 0 migration chưa áp dụng. Script kiểm tra cột, thứ tự, prefix, loại và chủng loại unique khi xác định trùng. Danh mục theo bảng nằm trong artifact benchmark CI.

| Truy vấn kiểm tra | Plan smoke | Nhận định |
|---|---|---|
| Tin nhắn mới nhất theo hội thoại | Reverse index lookup `idx_chat_msg_conv_id` và LIMIT 1, actual 1 dòng | Dùng lại index đã có cho truy vấn con. |
| Thông báo chưa đọc | Covering lookup `notificatio_user_id_f2ad08_idx` theo user/is_read, actual 13 dòng | Index hiện hành phục vụ filter và thứ tự. |
| Sự kiện công khai theo giờ bắt đầu | Lookup qua index visibility và sort 5 dòng trong dữ liệu smoke | Sort nhỏ chưa có bằng chứng nghẽn. |
| Sổ cái xác nhận | Lookup `finance_fin_status_57fa1d_idx`, smoke đọc 18 dòng CONFIRMED | Theo dõi tỷ lệ trạng thái và tăng trưởng trước khi cân nhắc index mới. |

Ưu tiên xem plan, dòng đọc, thời gian thực tế và tỷ lệ chọn lọc. Đề xuất DDL cần thử A/B trên bản sao tổng hợp được duyệt, đo kích thước, chi phí INSERT/UPDATE, metadata lock và kiểm tra cách rollback trước khi trình migration. Đợt này dùng các index hiện hành. [MySQL EXPLAIN](https://dev.mysql.com/doc/refman/8.4/en/explain.html) · [Online DDL InnoDB](https://dev.mysql.com/doc/refman/8.4/en/innodb-online-ddl-operations.html)
