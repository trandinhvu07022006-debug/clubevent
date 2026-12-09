# Ma trận bảo toàn chức năng

Các nhóm chức năng đối chiếu với baseline `092898f`. Chi tiết route, template và vai trò ở [Danh mục](FEATURE_INVENTORY.md). Giá trị kiểm thử cuối kỳ nằm trong [Test results](TEST_RESULTS.md).

| Chức năng | Phát hiện baseline | Truy cập sau thay đổi | Bằng chứng |
| --- | --- | --- | --- |
| Public, giới thiệu, liên hệ | Cổng thương hiệu khó tìm | Footer Khám phá → Cổng giới thiệu KMG, menu công khai → Giới thiệu và Tuyển thành viên | Ma trận Chromium public |
| Tổng quan và lịch | Lối tắt Desktop chỉ có trên Dashboard | Tab Trang chủ, rail Tổng quan, lịch trong Sự kiện và Vé | Ma trận, focus và thu gọn |
| Tạo / điều phối show | Đi qua danh sách; thống kê ở menu phụ | Sự kiện và Vé → Tạo show / Quản lý và thống kê show; chi tiết theo show | Ma trận vai trò Chủ nhiệm |
| Loại vé, đặt, hủy, chuyển, danh sách chờ | Theo ngữ cảnh show hoặc vé. Dataset thật thiếu lượt chờ | Sự kiện và Vé → Danh sách show / Vé của tôi; tab Người tham gia | Django ticketing và Playwright vé |
| VietQR / SePay / xác nhận | Phụ thuộc cấu hình; xác nhận nhóm tải lại trang | Sự kiện và Vé → Xác nhận thanh toán; QR chuyển khoản trong vé đang chờ; webhook hiện hành | Django và cổng MySQL, kiểm thử API xác nhận nhóm |
| Check-in, chứng nhận, phản hồi | Có ở show, âm beep camera khởi tạo độc lập | Show → Check-in, nhập tay hoặc camera. Vé → Chứng nhận và Đánh giá | Django check-in và kiểm thử camera mô phỏng |
| Tuyển thành viên, các Ban | Lối tắt phân tán | Không gian CLB → Tuyển thành viên / Các Ban; Quản lý → Duyệt tuyển thành viên | Django và Playwright |
| Quản trị, cố vấn, lịch sử | Phụ thuộc tìm trong Workspace | Quản lý → Quản trị tổ chức / Cổng giám sát, lịch sử từ hồ sơ đối tượng | Ma trận Chủ nhiệm/Cố vấn, quyền Django |
| Công việc và Kanban | Lối vào theo show, select tự lưu | Không gian CLB → Công việc CLB / Công việc BTC / Giao việc BTC. Show → Công việc. Kéo thả hoặc Lưu bằng phím | Kiểm UI, JSON phân quyền và thất bại |
| Sự kiện nội bộ và chuyên cần | Nằm trong Workspace | Không gian CLB → Sự kiện nội bộ, chuyên cần từ Workspace | Các ca quyền nghiệp vụ Django |
| Đào tạo, Band, kỹ năng, playlist | Nằm trong lối tắt và Âm nhạc | Đào tạo và Âm nhạc → Lịch tập, đào tạo và kỹ năng / Góc âm nhạc | Ma trận Thành viên, Django |
| Tài liệu, đề xuất | Thiếu trong điều hướng chính | Không gian CLB → Kho tài liệu / Đề xuất | Ma trận Thành viên, Django ACL |
| Tài chính, chứng từ, đánh giá, báo cáo | Link qua Workspace hoặc show | Quản lý → Tài chính / Đánh giá; chứng từ từ phiếu, báo cáo và ngân sách từ show | Ma trận Chủ nhiệm/Cố vấn, Django |
| Bảng tin, nhắn tin, thông báo | Lối tắt và các nút trên đầu trang | Cộng đồng → Bảng tin / Tin nhắn / Thông báo, chuông và tin nhắn trên đầu trang | Ma trận Thành viên, Django |
| AI chat và RAG | Status streaming mờ, chat nổi che vùng thao tác | KMG AI → Trò chuyện; status và kết quả phân biệt. Chat nổi chủ yếu ở trang chủ công khai desktop | Mock offline, Playwright và kiểm định AI |
| AI Studio và dữ liệu huấn luyện | Có trong chat theo engine, thiếu trong menu chung | KMG AI → AI Studio nếu backend cho phép. Dữ liệu và kiểm định ở các tab Studio | Thành viên thường bị 403; chức danh có quyền dù legacy role không là Lead vẫn vào được |
| Music Coach | Tắt theo cấu hình baseline | KMG AI → Phòng luyện đàn khi bật; camera theo luồng hiện hành | Django feature flag và kiểm thử trình duyệt cách ly |
| CV, WAV, Dataset Lab, nhãn, export và thực nghiệm | Bị chặn ở production; dữ liệu phụ thuộc môi trường | KMG AI → Phòng nghiên cứu → dãy công cụ theo Studio; tiếp tục chặn production | Fixture Research, kiểm quyền và dữ liệu mẫu |
| Tài khoản, phân quyền, phiên, nhật ký | Thiết bị/phiên phải đi qua hồ sơ | Menu Tài khoản → Thiết bị và phiên; Quản lý → Tài khoản và phân quyền / Nhật ký thao tác | Ma trận Admin, Django |
