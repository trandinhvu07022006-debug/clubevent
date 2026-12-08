# Điều hướng theo vai trò

| Vai trò được thử | Thanh ứng dụng | Lối vào theo quyền |
|---|---:|---|
| Công khai | Menu công khai 5 mục ở desktop | Giới thiệu, Sự kiện, Lịch, Tuyển thành viên, Hướng dẫn |
| Ứng viên | 4 mục | Vé, lịch, ứng tuyển, hồ sơ và hướng dẫn. Câu lạc bộ mở giới thiệu |
| Thành viên chính thức đã phân Ban | 5 mục | Workspace, Âm nhạc, Bảng tin, lịch tập, công việc và Tin nhắn |
| Trưởng ban | 5 mục | Lối tắt thành viên và nhóm Quản lý trong phạm vi hiện có |
| Phó ban được ủy quyền | 5 mục | Công việc và Workspace theo quyền ủy nhiệm. Quyền ghi đến từ endpoint |
| Chủ nhiệm | 5 mục | Quản trị CLB, Finance, Studio theo quyền và công cụ nghiên cứu khi bật trong môi trường lab |
| Cố vấn | 5 mục | Các lối đọc nội bộ. Tài chính giữ chế độ giám sát. Studio bị chặn khi mở trực tiếp |
| Admin | 5 mục | Studio, công cụ quản trị và Research khi cờ môi trường cho phép |

Dấu điều hướng được lấy từ namespace/tên URL. `has_active_club_access` dùng chung điều kiện của Tin nhắn và Âm nhạc. Lối AI Studio trong Chat dùng lại phép xét quyền Studio và dữ liệu quyền đã nạp trong request. Các endpoint tiếp tục xét authentication, authorization, CSRF và cờ môi trường trực tiếp, kể cả khi nhập URL trong thanh địa chỉ.
