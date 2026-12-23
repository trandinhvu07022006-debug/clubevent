# V7.3.3 • Mốc đối chiếu ngày 23–24/12/2026

Nhánh fix/kmg-v7.3.3-final-production tách từ origin/fix/kmg-v7.3.2-mysql-production-integration tại c74abaf3bc8abbabe8caea696e7f3e9eeac5f1d4. Lịch sử có 2198cce (V7.3.1) và 6824e2c (V7.3). Đã kiểm tra fetch, worktree, nhánh, remote, trạng thái và lịch sử. Giữ nguyên worktree cũ. Bản mã trước báo cáo là 4accbf23214bd1b7731146e44e8689a65cc59a15. Khi bàn giao, đối chiếu HEAD với pin ngoài Git và chẩn đoán của tiến trình.

| Chỉ tiêu | Kế thừa từ V7.3.2 | Lần này |
|---|---|---|
| Django | 894 | 901 mỗi backend |
| Giao diện | 440 và 552 | Chạy lại, xem [11](11_DESKTOP_MOBILE_QA.md) |
| URL/API | 584 có bằng chứng, 145 thiếu, 1 loại trừ | Xem [07](07_FULL_FEATURE_MATRIX.md) |
| Worker | 7 | 8 |
| AI | 411 câu | Đo lại hai lượt, xem [08](08_AI_411_EVALUATION.md) |

Đối chiếu dữ liệu dùng backup mới, không dựng mốc lịch sử. Không ghi DB vận hành, không chuyển dịch vụ, không push. Bằng chứng gốc gồm log UTF-16, JSON và ảnh tổng hợp lưu cục bộ ngoài Git tại thư mục ngang cấp kmg-v733-qa. Không phát hành log thô.
