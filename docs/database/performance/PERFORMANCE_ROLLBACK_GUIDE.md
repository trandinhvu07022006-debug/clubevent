# Rollback tối ưu hiệu năng

1. Ghi nhận SHA, workload, loại cache, query count, rows examined và lỗi thực tế. Lặp phép đo cùng seed trên đích cách ly để loại ảnh hưởng tài nguyên.
2. Nếu inbox sai thứ tự, trạng thái đọc hoặc quyền xem, phục hồi thay đổi ở `social/services.py` qua Git revert trên nhánh làm việc. Chạy suite hội thoại, kiểm tra hash kết quả và query budget.
3. Nếu số tài liệu không khớp ACL Vault hoặc workspace chậm, hoàn nguyên phần đếm ở `organization/views.py` và `programs/services.py`, rồi chạy lại suite chương trình và UAT theo vai trò.
4. Cấu hình Redis chỉ dành cho test. Khi chẩn đoán, chạy test với môi trường LocMem riêng bằng cách bỏ biến Redis thử nghiệm, giữ nhãn môi trường trong báo cáo.
5. Bản tối ưu ORM dùng schema hiện có. Nếu một DDL khác được duyệt về sau, chỉ thực hiện kế hoạch rollback, kiểm tra FK/unique và backup/restore đã phê duyệt cho thay đổi đó. [Hướng dẫn rollback SQL](../SQL_ROLLBACK_GUIDE.md)
