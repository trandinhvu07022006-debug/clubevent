# Ứng phó sự cố mất DB hoặc storage

1. Ghi thời điểm, cô lập nguồn, giữ log, gói backup, image và khóa gốc.
2. Chọn gói COMPLETE từ kho đáng tin cậy. Kiểm checksum, fingerprint, recovery point và tuổi gói. Báo người phê duyệt nếu vượt RPO.
3. Chuẩn bị MySQL và Media/Vault mới, trống, đúng quyền và đủ dung lượng. Compose dùng project kmg-dr-* và KMG_DR_TARGET=true. Standalone dùng server UUID khác nguồn.
4. Restore với receipt riêng. Giữ web, scheduler và writer ngoài stack dừng. Nếu FAILED hoặc IN_PROGRESS, cách ly đích và chọn đích mới khi thử lại.
5. Sau RECONCILED, kiểm migrate --check và Django check, rồi thử ứng dụng cách ly. So khớp quyền, phiếu, điểm danh, sổ cái, tham chiếu, tin nhắn và chứng nhận. Ghi thời điểm sẵn sàng.
6. Trình kết quả để phê duyệt việc chuyển traffic và mở scheduler.

Nếu mất khóa, tìm bản gốc từ kho được duyệt và kiểm fingerprint. Nếu nghi rò rỉ, khóa quyền đọc và giữ bằng chứng, đánh giá dữ liệu liên quan rồi đề nghị kế hoạch luân chuyển và mở lại. Khôi phục bằng đúng khóa gốc.
