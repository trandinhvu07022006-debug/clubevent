# Rollback Release Candidate

1. Ghi SHA, image, cấu hình đã duyệt, trạng thái migrations, nguồn writer và thời điểm sự cố.
2. Với lỗi ứng dụng trong khi schema tương thích, quay về image/commit đã nghiệm thu gần nhất và xác minh lại quyền, vé, tài chính, Vault, chat và scheduler trên đích cách ly. Với RC này, baseline kỹ thuật là a916b4b.
3. Nếu dữ liệu hoặc schema cần phục hồi, dùng gói v2 COMPLETE với khóa gốc và đúng image. Restore sang MySQL, Media, Vault mới, đối soát và chạy smoke trước khi trình quyết định chuyển traffic.
4. Giữ đích FAILED cách ly để điều tra. Dùng đích mới khi thử lại. Đối chiếu giao dịch mới sau cutover để tránh mất bản ghi nếu đổi tuyến.
5. Kích hoạt scheduler và traffic theo quyết định của Chủ dự án sau xác minh. Một nhóm người dùng có một hệ thống ghi đang phục vụ.

[Rollback DR](../database/disaster_recovery/DISASTER_RECOVERY_ROLLBACK.md) · [Quyết định phát hành](PRODUCTION_GO_NO_GO_CHECKLIST.md)
