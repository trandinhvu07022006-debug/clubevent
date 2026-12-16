# Checklist triển khai pilot

- **VERIFIED** Nhánh RC kế thừa các khóa, schema, dữ liệu chính thức D-01 và công cụ backup v2 đã nghiệm thu trong lab. Đối chiếu SHA và CI trong báo cáo RC.
- **BLOCKED** Chuẩn bị host, TLS, domain thử, MySQL/Redis biệt lập, tài khoản thử theo vai trò, lưu trữ và quyền. Xác nhận email/OTP và thanh toán bằng kênh pilot được phép.
- **AWAITING_HUMAN_APPROVAL** Chủ dự án cung cấp và phê duyệt phạm vi dữ liệu TASK 03 trước tiếp nhận. Kiểm thử kỹ thuật dùng fixture.
- **AWAITING_HUMAN_APPROVAL** UAT-05 cần đại diện bảy vai trò hoàn thành đúng kịch bản, ghi SHA, mã ca, kết quả và người xác nhận.
- **BLOCKED** Diễn tập backup/restore trên hạ tầng pilot với Media/Vault đại diện, xác minh RPO ≤24 giờ, RTO ≤2 giờ và khôi phục từ kho ngoài host.

[Ma trận UAT](../UAT_PILOT_MATRIX.md) · [Quy trình triển khai](../deployment/DEPLOYMENT_AND_BACKUP.md) · [Báo cáo RC](RELEASE_CANDIDATE_REPORT.md)
