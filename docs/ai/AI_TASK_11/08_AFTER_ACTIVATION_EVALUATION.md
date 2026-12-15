# Đánh giá sau kích hoạt thử và sau sửa

Lượt sau bật 31 mục trên bản tổng hợp, rồi chạy lại trên bản sửa. Website không áp dụng. Thực thi **411/411**, gồm 317 canonical và 94 variants. Dùng MySQL instance riêng, config.settings_test, provider mock và gọi service answer thực tế. Fixture có khách, sinh viên, ứng viên, thành viên, BTC, Trưởng/Phó Ban, Cố vấn, BCN, quỹ và admin. Thành viên hai Ban có trong fixture. Persona member của V2 dùng mapping chung. Bank V2 chưa phủ tích Descartes mọi câu × mọi vai trò. Câu hỏi đối tượng thiếu fixture được giữ là thiếu dữ liệu hoặc cần rà.

| Chỉ số | Baseline | Bật thử, mã gốc | Bật thử, sau sửa |
| --- | --- | --- | --- |
| Thực thi | 411 | 411 | 411 |
| PASS | 7 | 7 | 11 |
| PARTIAL | 46 | 46 | 46 |
| FAIL | 232 | 232 | 228 |
| ERROR | 0 | 0 | 0 |
| BLOCKED | 0 | 0 | 0 |
| NEEDS_REVIEW | 126 | 126 | 126 |
| Route khớp | 133/411 | 133/411 | 137/411 |
| Recall@3 | 0/29 | 24/29 | 24/29 |
| Top-1 | 0/29 | 23/29 | 23/29 |
| Biến thể cùng route và intent | 80/94 | 80/94 | 80/94 |
| Cả biến thể và câu gốc đúng | 3/94 | 3/94 | 3/94 |
| Assertion quyền đạt | 9/9 | 9/9 | 9/9 |
| Intent accuracy | N/A | N/A | N/A |
| Tỷ lệ đúng đã xác nhận | 1.7 | 1.7 | 2.68 |
| P50 ms | 2.116 | 1.981 | 2.071 |
| P95 ms | 17.641 | 22.658 | 28.314 |

Route thực dựa vào handler và nguồn. Route hướng dẫn công khai được ghi public_guide. Route nhận dữ liệu cá nhân có thể yêu cầu đăng nhập. Nhãn intent V2 không có bảng ánh xạ đầy đủ sang handler, nên intent accuracy là N/A cho V2. NEEDS_REVIEW vẫn nằm trong mẫu số. PASS chỉ đến từ assertion hẹp hoặc chấm tay trường hợp đã đọc; không sửa expected_behavior. Test nhiều lượt riêng xác nhận HTTP 200, nhưng câu tiếp nối smoke vẫn rơi vào unknown.

[Baseline](baseline_results_411.jsonl) · [Sau bật, mã gốc](activation_only_results_411.jsonl) · [Sau sửa](after_results_411.jsonl) · [So sánh toàn bộ](evaluation_comparison.csv)

Tập độc lập trước/sau có tám câu, kết quả {'PASS': 1, 'PARTIAL': 2, 'FAIL': 3, 'ERROR': 0, 'BLOCKED': 0, 'NEEDS_REVIEW': 2} → {'PASS': 1, 'PARTIAL': 2, 'FAIL': 3, 'ERROR': 0, 'BLOCKED': 0, 'NEEDS_REVIEW': 2}. Chưa có cải thiện trên tập này. [Đề độc lập](holdout.jsonl) · [Trước](independent_before.jsonl) · [Sau](independent_after.jsonl)
