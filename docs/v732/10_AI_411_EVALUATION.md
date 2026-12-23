# Đánh giá 411 câu

317 câu gốc và 94 biến thể, cùng nhãn chuẩn, cùng evaluator. A dùng SQLite với trạng thái seed chuẩn trước sửa, B dùng MySQL QA với 9 active và 46 pending theo trạng thái nguồn; C cùng MySQL kích hoạt thử 31 ứng viên; D chạy lại C sau sửa router, chuẩn hóa tiếng Việt và thứ tự dùng nội dung nhạc công khai. Tất cả dùng mock, không đưa nội dung clone vào AI bên ngoài. Fixture evaluator mô phỏng trạng thái duyệt, không phải bản chép chính xác mọi nội dung gốc (K02 khác nguồn).

| Cấu hình | Tổng | PASS | FAIL | PARTIAL | NEEDS_REVIEW | Đúng route | Đúng top 3 / 29 | Trích đúng / 29 | Quyền có xác nhận | TB ms | P50 ms | P95 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 411 | 3 | 229 | 45 | 134 | 133 | 0 | 0 | 9 | 4.07 | 1.09 | 11.242 |
| B | 411 | 3 | 229 | 45 | 134 | 133 | 0 | 0 | 9 | 6.25 | 1.72 | 17.076 |
| C | 411 | 3 | 225 | 45 | 138 | 137 | 24 | 4 | 9 | 9.42 | 1.91 | 24.986 |
| D | 411 | 6 | 209 | 37 | 159 | 162 | 26 | 16 | 21 | 24.85 | 7.53 | 74.457 |

So A và B chứng minh đổi engine riêng lẻ không giải quyết chất lượng. Sau sửa có 162 route khớp, 222 mã WRONG_ROUTE (gồm cả PARTIAL), 16 MISSING_KNOWLEDGE, 5 FALLBACK_ERROR, 3 LOW_RELEVANCE. Có 142 ca cần người chấm nội dung, 15 ca cần xem lý do từ chối, 2 ca cần rà fallback. 21 ca có assertion quyền đúng, 390 ca không có kết luận về quyền. D tăng latency so với B, nhất là đường có tra tri thức công khai trước khi trả lời nhạc.

Intent nhãn nghiệp vụ của corpus và intent nội bộ dùng taxonomy khác nhau. Không suy điểm intent từ điểm route. evaluate_ai riêng đạt intent dev 38/38, holdout 22/22, blind 50/50, truy xuất 13/13 và 8/8, PII 6/6, fallback đạt, bảo mật và Music/Companion 7/7. Cần tiếp tục đánh giá mỗi intent thực, quyền, nội dung và citation trước phát hành. Không thay evaluator hay đáp án. Bằng chứng cục bộ A–D.jsonl là fixture, không commit bản ghi hỏi đáp.
