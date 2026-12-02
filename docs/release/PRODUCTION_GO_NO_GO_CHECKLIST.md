# Checklist quyết định Go/No-Go

| Điều kiện | Trạng thái |
|---|---|
| Kiểm duyệt độc lập RC và quyết định phát hành REL-04 | AWAITING_HUMAN_APPROVAL |
| Phạm vi sử dụng và đối soát dữ liệu vận hành TASK 03 | AWAITING_HUMAN_APPROVAL |
| Duyệt 46 mục AI-10 | AWAITING_HUMAN_APPROVAL. Mặc định PENDING và inactive |
| Nghiệm thu UAT-05 và đối chiếu thiết bị, OTP, thanh toán pilot | AWAITING_HUMAN_APPROVAL |
| Đích pilot, RPO/RTO có dữ liệu đại diện và kho ngoài host | BLOCKED |
| Giám sát, cảnh báo, phân quyền kho bí mật, trực vận hành và kế hoạch rollback | BLOCKED trong môi trường pilot |
| Phê duyệt chuyển traffic, merge và deploy | AWAITING_HUMAN_APPROVAL |

Chủ dự án quyết định Go/No-Go sau khi đọc bằng chứng và chốt các mục còn mở. [Checklist pilot](PILOT_DEPLOYMENT_CHECKLIST.md) · [Rollback](RELEASE_ROLLBACK_PLAN.md)
