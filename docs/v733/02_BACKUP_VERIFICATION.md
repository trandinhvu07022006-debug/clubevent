# Sao lưu và kiểm chứng khôi phục

**VERIFIED** trên clone. Snapshot mới lúc 18 giờ 57 ngày 23/12, trong vùng EFS giới hạn ACL của chủ máy. Lưu DB, cấu hình, media, vault và mã đang chạy. Kiểm tra SHA-256 theo manifest, UUID nguồn, EFS và vị trí dữ liệu trước khi phục hồi. Không đưa tệp, bản mã hay nội dung đã giải mã vào Git.

1. Chọn snapshot mới bằng tham số snapshot của deployment.v732.restore, kiểm tra UUID nguồn khớp manifest gốc.
2. Nạp vào schema trống tên ngẫu nhiên thuộc instance cách ly, không ghi đè bất kỳ schema cũ. Biên nhận restore.txt ghi 6,45 giây và 3 tin giải mã được. Kiểm tra đủ 128 bảng.
3. So sánh cấu hình và tệp với bản đã xác minh trước, trùng byte. Có 6 media và 20 vault. Một poster và bốn tham chiếu phiên bản tài liệu đều tồn tại. Không có tham chiếu avatar để thử.
4. Đối chiếu lại sau migration bằng deployment.v732.reconcile. Xem [03](03_MYSQL_RECONCILIATION.md).

Thời gian trên chỉ tính phục hồi thử. Chưa diễn tập mất máy hoặc mất chứng chỉ EFS. Trước chuyển bản phải sao lưu lại và bảo đảm khả năng đọc EFS từ môi trường khôi phục được duyệt. Không thay khóa.
