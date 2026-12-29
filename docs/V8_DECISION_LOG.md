# V8 · Nhật ký quyết định

Ghi cách từng quyết định đã duyệt được đưa vào mã nguồn, và các lựa chọn kỹ thuật phải tự đưa ra.

| Số | Quyết định | Cách thực hiện | Lý do |
|---|---|---|---|
| 04, 09 | Admin bổ nhiệm Chủ nhiệm và Cố vấn. Chủ nhiệm bổ nhiệm Phó chủ nhiệm và Trưởng ban. Trưởng ban bổ nhiệm cấp dưới trong Ban mình | `appointing_permission()` chọn `server.leadership.manage` hoặc `club.officer.appoint_head` | Quyết định không nói về Cố vấn nên giữ như cũ: do Admin bổ nhiệm |
| 08 | Có nhiều Phó chủ nhiệm, mỗi người một mảng | Chức vụ không đơn nhiệm; quyền đến từ gói được giao | |
| 13, 43 | Nhiệm kỳ mặc định 12 tháng, có gia hạn, nhắc trước 30, 14 và 7 ngày | `default_term_end`, `extend_appointment`, `close_expired_appointments`, `send_term_reminders` chạy trong `run_periodic` | Nhiệm kỳ cũ không có ngày kết thúc được giữ nguyên, không tự đặt ngày thay người quản trị |
| — | Quyền điều hành đọc trực tiếp từ nhiệm kỳ | `User.is_lead`, `is_staff_btc`, `is_club_member` suy ra từ `role` hoặc nhiệm kỳ đang hiệu lực | Trước đây bổ nhiệm ghi `role=LEAD` và không hạ lại, nên hết nhiệm kỳ vẫn còn quyền |
| — | Vai trò LEAD do phiên bản cũ để lại không bị tự động hạ | `manage.py audit_lead_roles` chỉ liệt kê; phải thêm `--apply` mới thay đổi | Tránh thu hồi nhầm vai trò được cấp riêng |
| — | Người bị tạm khoá, đã rời hoặc là cựu thành viên mất mọi quyền BTC | `CLOSED_CLUB_STATUSES` | Trước đây `role=LEAD` vẫn còn tác dụng sau khi bị tạm khoá |
| 03 | Một Ban chính, nhiều Ban kiêm nhiệm | `ClubMembership.primary_department` | Một khoá ngoại trên hồ sơ duy nhất bảo đảm mỗi người chỉ có một Ban chính |
| 10, 48 | Tách người lập, người duyệt, đối soát, xuất báo cáo và tài liệu mật | Các gói `FINANCE_*`, `CONFIDENTIAL_DOCUMENT`; một người không giữ cả gói lập và gói duyệt | Gói gộp cũ còn hiệu lực với người đã được cấp nhưng không cấp mới |
| — | Quyền AI Studio riêng | `ai.studio.*`, `ai.dataset.*`; mảng Sự kiện vẫn mở được Studio như trước | Quyền xem tài liệu mật không còn kéo theo quyền quản trị AI |
| — | `organization.*` là nguồn chính thức; Ban cũ là bản phản chiếu | `organization/sync.py`, `organizing.Department.canonical` | Không xoá bảng cũ, không phải nhập tay hai nơi |
| 42 | Thu hồi quyền thất bại thì huỷ cả thao tác | `best_effort` chỉ dùng cho việc thêm vào nhóm chat và gắn cờ bàn giao; có ghi log | Thay cho `except Exception: pass` |
| 21–23 | Giữ mạng xã hội, chat, chia sẻ nhạc và Music Coach | Hai tài liệu phân tích đề nghị xoá; chỉ thị V8 giữ lại nên theo chỉ thị | Hai tài liệu được dùng làm danh sách lỗi |
