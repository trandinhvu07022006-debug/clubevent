# KMG Experience 3.0 · Đối chiếu chức năng

Baseline `8bea3ab` trên `feature/kmg-global-layout`. Bản 3.0 sử dụng các view, URL, thao tác POST, policy và feature flags hiện hành.

| Khu vực | Luồng được giữ | Kiểm chứng |
| --- | --- | --- |
| Công khai, tài khoản, tuyển thành viên | Giới thiệu, portal, show, lịch, đăng nhập, đăng ký, trạng thái thành viên, ứng tuyển | Chrome công khai, khách, ứng viên và điều hướng bằng bàn phím. Django kiểm biểu mẫu và quyền. |
| Show và vé | Danh sách/lọc, chi tiết, đăng ký, vé cá nhân, VietQR, SePay, danh sách chờ, check-in, xác nhận thanh toán | Chrome danh sách, chi tiết, vé, thanh toán và check-in thành công bằng mã trong fixture. Django kiểm đặt/chuyển/hủy vé, hàng chờ và webhook thử nghiệm. |
| Tổ chức và các Ban | Quản trị tổ chức, tiến độ Ban, hành động theo vai trò, cổng cố vấn chỉ đọc | Chrome Admin, Chủ nhiệm, trưởng Ban, phó Ban được ủy quyền, thành viên, cố vấn và khách. Django kiểm quyền tổ chức. |
| Workspace, Kanban, lịch tập, đào tạo | Công việc, đổi trạng thái, thông báo, lịch và đào tạo | Chrome kiểm trang Workspace, lịch tập và đào tạo. Kéo thả Kanban cập nhật trạng thái qua backend. Django kiểm nghiệp vụ và biểu mẫu. |
| Tài chính, chứng từ, đánh giá, tài liệu | Sổ thu chi, chứng từ theo quyền, đánh giá, kho tài liệu | Chrome Finance và cổng cố vấn. Django kiểm quyền đọc/ghi, chứng từ và kho tài liệu. |
| Cộng đồng và nhắn tin | Bài đăng, ảnh riêng tư, phản ứng, bình luận, chia sẻ, kiểm duyệt, hội thoại, playlist | Chrome render ba trang và đăng bài riêng tư kèm ảnh trên DB cô lập. Phiên khách bị từ chối tải ảnh. Django kiểm phạm vi bài và hội thoại. |
| KMG AI và AI Studio | Hỏi đáp/stream, đánh giá phản hồi, huấn luyện, kiểm định, export | Chrome kiểm phản hồi AI offline, âm xác nhận phát một lần khi hoàn tất, Studio trả 403 cho thành viên. Django kiểm API và quyền. |
| Music Coach và Research Lab | Camera/ảnh, hiệu chỉnh, CV, Audio Intelligence, Dataset Lab, annotation, thí nghiệm, export | Chrome render Music Coach, CV, audio và Dataset Lab khi bật flags. Hiệu chỉnh ảnh bằng bàn phím và kiểm trạng thái phân tích với mock. Django kiểm endpoint, quyền, dữ liệu và xử lý DSP theo fixture. |
| Quản trị hệ thống | Django Admin, quản lý tài khoản, nhật ký thao tác | Chrome Admin và quản lý tài khoản. Django kiểm thao tác và truy cập trái vai trò. |

Menu tiếp tục dùng điều kiện `PermissionEngine` và feature flags hiện hành. KMG AI công khai mở bằng liên kết trong thanh điều hướng, tới trang hỏi đáp hiện hữu. [Kết quả và giới hạn kiểm thử](REPORT.md)
