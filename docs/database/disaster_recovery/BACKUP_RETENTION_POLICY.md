# Lịch và lưu giữ backup

- Tạo bản hàng ngày trong cửa sổ bảo trì được duyệt. Ghi exit code, trạng thái và recovery point của bản tốt gần nhất.
- Dùng `python -m deployment.backup_restore check --input <gói>` trong scheduler của host. Cảnh báo lệnh lỗi, backup thất bại hoặc bản tốt gần nhất quá 24 giờ. Dùng --incident-utc để diễn tập quá hạn.
- Giữ 14 bản tốt gần nhất. Chỉ tính gói COMPLETE đã qua kiểm tra. Giữ bản tốt và bản đã thử restore thành công khi vòng backup lỗi.
- Mã hóa có xác thực trước khi ghi kho ngoài host, truyền qua kênh mã hóa, tách quyền đọc và xóa. Kiểm tra có thể đọc lại và phục hồi trước khi quyết định bỏ bản cũ.
- Bảo quản ba khóa ứng dụng và khóa mã hóa kho tại nơi riêng có sao lưu. Kiểm tra quyền thư mục backup trên NTFS hoặc Linux.
- Diễn tập định kỳ và sau thay đổi môi trường hoặc khóa. Lưu kết quả tổng hợp và thời gian.

Lịch production, phạm vi offsite, quyền và việc xóa cần phê duyệt vận hành riêng. [Ứng phó sự cố](INCIDENT_RESPONSE_RUNBOOK.md)
