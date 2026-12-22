# Rollback và ngừng công khai

Dùng nút 07 để trả trang bảo trì staging hoặc nút 02 để dừng connector và fixture. Worker vẫn trả trang offline. Muốn ngừng cả địa chỉ công khai, tắt route workers.dev của đúng Worker trong dashboard. Chỉ nút 08 thay phiên bản Worker. Xem lịch sử deployment, đối chiếu UUID đã nghiệm thu và xác nhận trước khi thao tác.

Để gỡ staging đã được duyệt, dừng fixture/connector, tháo binding hoặc xóa Worker thử nghiệm, xóa VPC Service rồi xóa Tunnel đúng tên, thu hồi credential staging và OAuth nếu không dùng ở nơi khác. Giữ subdomain tài khoản nếu còn Worker khác. Các launcher có thể gỡ sau khi giữ lại công cụ phục hồi và backup. Đợt này không đăng ký dịch vụ hay tác vụ mới nên không có tác vụ startup staging phải xóa.

Khi có cutover thật, giữ bản phát hành cũ, XML tác vụ và cấu hình ban đầu trong bản sao bảo vệ. Bật bảo trì, ngừng writer, xác nhận tương thích schema rồi mới đổi launcher về release đã xác minh. Database thật chỉ phục hồi theo quyết định riêng sau đối soát dữ liệu tạo từ thời điểm backup.