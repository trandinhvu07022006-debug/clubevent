# Sao lưu và khôi phục Windows

Nút 04 tạo thư mục mới trong D:\KMG-Backups, áp ACL tài khoản vận hành và SYSTEM, bật NTFS EFS rồi mới ghi nội dung. Công cụ kiểm tra thuộc tính EFS, chụp InnoDB bằng mysqldump --single-transaction, sao lưu media, vault, cấu hình, model runtime, XML tác vụ và phiên bản Git đang chạy. SHA-256 bao phủ dump và archive. Bản ghi đủ từng bảng nằm trong manifest riêng tư.

Diễn tập kiểm đúng port, UUID instance, datadir và schema mới trước import. Kiểm checksum, số dòng từng bảng, hash media/vault sau giải nén và đọc tin nhắn cũ bằng hàm giải mã hiện hữu. Hai lượt đã xác nhận 128 bảng, 49 tệp nguồn cấu hình/dữ liệu và 3 tin nhắn. Import và đối soát lần lượt 6,03 và 5,91 giây. Hai bảng đếm trước và sau giai đoạn triển khai khớp toàn bộ.

Snapshot SQL nhất quán cho InnoDB. Media và vault được đọc riêng nên khi có hoạt động ghi cần cửa sổ tạm ngừng writer cho snapshot phối hợp. Mục tiêu RPO 24 giờ và RTO 2 giờ vẫn cần lịch backup và diễn tập dựng lại toàn máy. Trước sự kiện lớn, trước migration và trước nâng bản đều cần backup. Khi duyệt lịch, chạy mỗi ngày, chạy bù lúc máy trở lại và lưu 7 ngày/4 tuần/3 tháng. Chỉ dọn sau phê duyệt, khi có bản mới đã thử phục hồi.

Giữ bản mã hóa thứ hai trên thiết bị độc lập. Xuất chứng chỉ EFS cùng private key dưới mật khẩu riêng và cất rời ổ backup. Lựa chọn phương thức lưu khóa do chủ dự án quyết định. Thử mở bản sao trên máy phục hồi trước khi coi là bảo vệ được trường hợp mất laptop. Không đưa các archive, khóa, XML tác vụ thật hoặc manifest lên Git.