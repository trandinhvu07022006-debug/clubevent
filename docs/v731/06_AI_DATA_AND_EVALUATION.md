# KMG AI | Dữ liệu và kết quả

| Chỉ số | Trước | Sau |
|---|---:|---:|
| ClubKnowledge | 55 | 55 |
| Đã duyệt và active | 9 | 9 |
| Pending đồng thời inactive | 46 | 46 |
| Inactive khác | 0 | 0 |
| Trùng tiêu đề / nội dung theo collation | 0 / 0 | 0 / 0 |
| Không URL và không ghi chú nguồn | 9 | 9 |
| Nội dung trống | 0 | 0 |
| Prompt / interaction log | 8 / 17 | 8 / 17 |

Đối chiếu 46 ID từ [V2](../../aiassist/datasets/v2/) với DB không thiếu hay thừa ID. 24/24 dòng bổ sung nhạc nằm trong 46, không cộng hai lần. 24 ứng viên không có URL. Một ứng viên ngoài nhóm nhạc khác nội dung kể cả sau chuẩn hóa khoảng trắng. Chín mục gốc khớp tiêu đề nguồn seed, cả chín khớp văn bản code production 5352430. Một mục seed tài chính đổi lời trong nhánh mới. Hai sai khác cần chủ tri thức rà soát. Không có căn cứ coi chúng là mất dữ liệu. Không đồng bộ đè hay tự duyệt. Kiểm tra định dạng của evaluator chấp nhận 46/46. Chưa xác thực từng nguồn ngoài.

## Đánh giá có đối chứng

Hai checkout chạy cùng lệnh dưới config.settings_test với DB SQLite tạm trống, LocMem, mock, dữ liệu tổng hợp. Không truyền rehearsal-ids. Sau rollback evaluator còn 0 user và 0 knowledge trong DB test. Không gọi AI trả phí.

```text
manage.py evaluate_kmg_ai --settings=config.settings_test --migrate --include-variants --labels docs/ai/AI_TASK_11/retrieval_labels.json --output <qa-output> --summary <qa-summary>
manage.py evaluate_ai --with-migrate --settings=config.settings_test
```

| Chỉ số | 6824e2c | V7.3.1 |
|---|---:|---:|
| Gốc + biến thể | 317 + 94 | 317 + 94 |
| PASS / FAIL | 3 / 229 | 3 / 229 |
| PARTIAL / NEEDS_REVIEW | 45 / 134 | 45 / 134 |
| SKIP / ERROR | 0 / 0 | 0 / 0 |
| PASS nghiêm ngặt | 0,73% | 0,73% |
| Route khớp | 133/411 | 133/411 |
| Truy xuất đúng top 3 / trích đúng nguồn có nhãn | 0/29 và 0/29 | 0/29 và 0/29 |
| Trung bình / P50 / P95 ms | 12,89 / 5,14 / 46,20 | 4,46 / 1,30 / 12,25 |

411/411 cùng ID, variant, route thực, trạng thái, lý do và cờ quyền. Tải nền máy khác nhau, không quy chênh lệch thời gian cho bản vá. 231 WRONG_ROUTE gồm cả PARTIAL, 26 MISSING_KNOWLEDGE, 10 PERMISSION_BEHAVIOR_UNCONFIRMED, 5 FALLBACK_ERROR, 2 MISSING_LOGIN_GUIDANCE. 126 cần duyệt nội dung, 6 cần duyệt lý do từ chối và 2 cần duyệt fallback. 9 kiểm tra quyền trả true, 402 không kết luận. Chưa xác minh được số câu sai nghiệp vụ thực tế hay rò rỉ. Không coi 0/29 là đánh giá toàn bộ kho. Các nguồn ứng viên vẫn chờ duyệt. Khác cấu hình [diễn tập activation trước](../ai/AI_TASK_11/07_BASELINE_EVALUATION.md).

Bộ evaluate_ai riêng đạt intent dev 38/38, holdout 22/22, blind 50/50, RAG 13/13 và 8/8, PII 6/6, fallback đạt, bảo mật và Music/Companion 7/7. Không dùng bộ này để thay thế 411 câu.
