# Vận hành KMG trên laptop

Hiện có hai môi trường. KMG nội bộ đang phục vụ tại http://127.0.0.1:8080. Địa chỉ HTTPS staging mở từ nút 06 chỉ hiển thị fixture thử kết nối. Hãy chia sẻ địa chỉ ghi ở nút 03 khi cần thử mạng. Nếu tạo QR, dùng chính URL đó bằng thư viện qrcode nội bộ.

Trong thư mục deployment/windows, bấm 01 để bật staging, 03 xem trạng thái, 06 mở trình duyệt. Bấm 07 để tạm bảo trì, bấm lại để mở. Bấm 05 để khởi động lại. Bấm 02 để dừng. Trang offline ở Cloudflare tiếp tục phản hồi khi connector ngừng. Khi mất Wi-Fi, chờ laptop kết nối trở lại, mở 03 và chỉ dùng 05 nếu vẫn Degraded. Khi điện thoại cũng mất mạng, cần khôi phục Internet trên điện thoại.

Nút 04 sao lưu dữ liệu thật và tự đối soát trên MySQL riêng. Xem đường dẫn bản đã xác minh ở phần kết quả. Giữ chứng chỉ EFS và bản mã hóa trên thiết bị độc lập. Muốn phục hồi thật, giữ nguyên DB hiện tại, phục hồi sang bản khác và đối soát trước khi quyết định chuyển. Chỉ dùng 08 cho Worker staging khi có UUID đã nghiệm thu.

Khi cần ngừng công khai khẩn cấp, tắt route workers.dev của Worker staging trong dashboard. Các bước thu hồi Tunnel, quyền và công cụ được ghi trong docs/deployment/09_ROLLBACK_GUIDE.md. Khi cập nhật KMG, chờ CI và phê duyệt release, backup, thử phục hồi, kiểm readiness rồi mới đổi bản. Công cụ hiện tại không tự cập nhật code.

Giữ khe thoát nhiệt thông thoáng. Có thể khóa màn hình khi sử dụng bình thường. Tình trạng sleep và khởi động trước đăng nhập của máy này chưa được nghiệm thu. Chủ dự án chọn giữ cấu hình Windows hiện tại.