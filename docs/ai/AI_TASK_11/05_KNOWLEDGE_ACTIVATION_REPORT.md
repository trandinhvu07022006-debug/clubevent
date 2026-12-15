# Kích hoạt và diễn tập

| Môi trường | Tổng | Approved/active | Pending/inactive | Bản ghi kích hoạt |
|---|---:|---:|---:|---:|
| Website trước và sau | 55 | 9 | 46 | 0 |
| MySQL tổng hợp trước | 55 | 9 | 46 | 0 |
| Trong transaction diễn tập | 55 | 40 | 15 | 31 |
| Sau rollback của lệnh | 0 | 0 | 0 | 0 tồn dư |

Runner dry-run importer, nhập full V2 một lần trong DB tổng hợp, rồi nối danh sách per-ID. Đợt diễn tập khóa, kiểm pending/inactive, không có admin edit, gọi full_clean rồi cập nhật riêng từng dòng. Lần thứ hai cập nhật 0 và giữ timestamp. Tất cả fixture bị rollback khi hoàn thành. Không import delta và không ghi trường nội dung của ứng viên. Không có phê duyệt live hoặc hành động giả danh approver. 31 mục được bật thử và 15 giữ PENDING theo bảng.

Retriever dùng ORM và BM25 theo request. Không có embedding/rebuild index. Cache của benchmark là LocMem, không dọn Redis. [Danh sách diễn tập](rehearsal_ids.txt) · [Lệnh evaluator](../../../aiassist/management/commands/evaluate_kmg_ai.py)
