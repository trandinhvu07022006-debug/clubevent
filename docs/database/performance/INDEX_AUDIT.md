# Kiểm toán index MySQL 8.4

Smoke xác nhận 112 bảng InnoDB utf8mb4 khớp manifest TASK 02. Có 468 index vật lý, 255 FK có index leading phù hợp, 0 index trùng định nghĩa hoàn toàn, 0 index Django khai báo bị thiếu theo tên và 0 migration chưa áp dụng. Script kiểm tra cột, thứ tự, prefix, loại và chủng loại unique khi xác định trùng. Danh mục theo bảng nằm trong artifact benchmark CI.

| Truy vấn kiểm tra | Plan smoke | Nhận định |
|---|---|---|
| Tin nhắn mới nhất theo hội thoại | Reverse index lookup `idx_chat_msg_conv_id` và LIMIT 1, actual 1 dòng | Dùng lại index đã có cho truy vấn con. |
| Thông báo chưa đọc | Covering lookup `notificatio_user_id_f2ad08_idx` theo user/is_read, actual 13 dòng | Index hiện hành phục vụ filter và thứ tự. |
| Sự kiện công khai theo giờ bắt đầu | Lookup qua index visibility và sort 5 dòng trong dữ liệu smoke | Sort nhỏ chưa có bằng chứng nghẽn. |
| Sổ cái xác nhận | Lookup `finance_fin_status_57fa1d_idx`, smoke đọc 18 dòng CONFIRMED | Theo dõi tỷ lệ trạng thái và tăng trưởng trước khi cân nhắc index mới. |

Ưu tiên xem plan, dòng đọc, thời gian thực tế và tỷ lệ chọn lọc. Đề xuất DDL cần thử A/B trên bản sao tổng hợp được duyệt, đo kích thước, chi phí INSERT/UPDATE, metadata lock và kiểm tra cách rollback trước khi trình migration. Đợt này dùng các index hiện hành. [MySQL EXPLAIN](https://dev.mysql.com/doc/refman/8.4/en/explain.html) · [Online DDL InnoDB](https://dev.mysql.com/doc/refman/8.4/en/innodb-online-ddl-operations.html)

## Đối chiếu trùng tiền tố ở medium

Kiểm toán tìm thấy 3 non-unique BTREE có prefix trùng với một index dài hơn. Đây là danh sách để đối chiếu digest sử dụng index khi có workload đại diện. Mỗi ứng viên cần kiểm chứng riêng trước một đề xuất DDL.

| Bảng | Index ngắn | Index dài giao nhau |
|---|---|---|
| `operations_clubtask` | `operations_clubtask_reassignment_needed_51294326` | `operations__reassig_321978_idx` |
| `organization_policyversion` | `organization_policyversion_policy_key_be4bd0ec` | `uniq_policy_key_version` |
| `social_socialpost` | `social_socialpost_visibility_c1bf9e6b` | `idx_soc_post_vis_mod_dt` |

Plan cuối của hộp thư trên fixture 29 hội thoại dùng covering index skip scan `idx_chat_msg_conv_id` và trả 28 khóa tin cuối. Tra người gửi dùng range lookup theo PRIMARY và đọc 28 bản ghi. Phép đo 24 mẫu cho 10.111 dòng trước và 10.118 dòng sau, ngay cả khi một hội thoại có 4.000 tin. Bản thử SELECT tương quan bị loại sau khi đo 403.539 dòng trên fixture medium ban đầu.

## Kiểm chứng CI

MySQL và Redis CI xác nhận 112 bảng, 468 index, 255 FK có leading index và 3 trường hợp giao prefix. Mỗi điều kiện và plan chạy ở DB tổng hợp. Bộ đếm digest được đặt lại trên service MySQL tạm của job sau regression suite, và CI yêu cầu các số đo rows examined dương trước khi áp dụng chặn hồi quy. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/artifacts/15512462099)
