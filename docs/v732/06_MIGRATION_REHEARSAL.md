# Diễn tập trên bản sao dữ liệu hiện có

| Kiểm tra | Trước | Sau |
|---|---:|---:|
| Migration đã áp dụng | 71 | 82 |
| Migration đang chờ | 11 | 0 |
| Bảng và khóa ngoại | 128 / 274 | 128 / 274 |
| Index | 512 | 513 |
| Bản ghi mồ côi | 0 | 0 |
| Tổng dòng | 1363 | 1374 |
| Tin nhắn đọc được | 3 | 3 |

Django thực thi đúng thứ tự graph trong 2,537 giây. Riêng social mất 0,234 giây. Xác minh index mới có đủ ba cột theo đúng thứ tự, tin cũ có cả hai cột mới NULL. Đối chiếu từng hàng gồm ciphertext, nonce mã hóa, conversation, sender và thời gian theo các cột cũ. Chỉ django_migrations có 11 hàng mới. Chạy lại migrate --plan cho kết quả trống. Chống gửi trùng đã thử bằng hành vi gửi lại trên QA tổng hợp.

Diễn tập rollback dữ liệu bằng phục hồi lại chính backup vào schema thứ hai, để nguyên clone đã migrate. Schema thứ hai đối chiếu 128/1363/274/512, không mồ côi và đọc được 3 tin. Chưa thực hiện chuyển dữ liệu thật. [Công cụ đối soát](../../deployment/v732/reconcile.py)
