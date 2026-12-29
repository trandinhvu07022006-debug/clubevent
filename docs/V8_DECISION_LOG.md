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
| 02 | BTC theo từng sự kiện | `EventStaff` (Quản lý, Check-in, Đối soát), `events/access.py`. Vai trò Trưởng BTC / TV BTC do Admin gán có phạm vi toàn CLB; Trưởng ban chỉ quản sự kiện mình tạo hoặc Ban mình chủ trì | Trước đây Trưởng ban xem và sửa được ngân sách, công việc của mọi sự kiện |
| 02 | Việc toàn CLB (cơ cấu Ban, đợt tuyển) dành cho Ban chủ nhiệm | `User.is_club_executive`, `executive_required` | `is_lead` bao gồm cả Trưởng ban nên quá rộng cho các việc này |
| — | Điều kiện chuyển trạng thái sự kiện | `Event.status_block_reason`, `change_event_status`; `run_periodic` tự đóng đăng ký và đánh dấu đã diễn ra | Trước đây mở đăng ký được khi chưa có vé, và đánh dấu đã diễn ra trước ngày tổ chức |
| 44 | Tối đa 4 vé mỗi người, đổi được theo sự kiện | `Event.max_tickets_per_user` | |
| 45 | Giữ chỗ vé có phí 15 phút, đổi được theo sự kiện | `Ticket.hold_until`, kiểm tra lúc xác nhận chứ không chờ chu trình dọn vé | Người được gọi từ danh sách chờ có 120 phút vì có thể không đang mở web |
| 45 | "Tôi đã chuyển khoản" giữ chỗ thêm 24 giờ | `claim_payment`, chỉ bấm được khi còn hạn và một lần mỗi lượt đặt | BTC đối soát thủ công không thể xong trong 15 phút |
| 46 | Đối soát thiếu, thừa, trùng, muộn, sai nội dung | `PaymentRecord`; giờ ngân hàng ghi nhận quyết định tiền có muộn hay không | Webhook gọi lại nhiều lần không ghi trùng nhờ mã giao dịch duy nhất |
| 47 | Người nhận phải đồng ý thì vé mới đổi chủ | `TicketTransfer.status`; lời mời có hạn 24 giờ, từ chối hoặc rút lại không tính là một lần chuyển | |
| 48 | Hoàn tiền: kiểm tra, duyệt, chuyển thủ công | `RefundRequest`, `advance_refund`; người duyệt khác người kiểm tra và khác người chuyển, không ai xử lý tiền của mình | Tiền hoàn về tài khoản đã thanh toán nên không lưu số tài khoản người mua |
| 18 | Một nguồn đếm công việc | `operations/worklist.py` gộp `ClubTask` và `organizing.Task`; việc cũ đã chuyển sang `ClubTask` chỉ tính một lần | Không gộp bảng ở bước này để không đụng dữ liệu thật; Tổng quan, tiến độ, báo cáo, huy hiệu đều đọc chung |
| 50 | Thu chi sự kiện lấy từ vé, khoản chi BTC và sổ quỹ | `budget_summary`: bỏ phiếu kết chuyển doanh thu vé và phiếu chi kết chuyển từ khoản chi BTC; tiền chờ hoàn không tính vào thu | Trước đây tài trợ và chi qua sổ quỹ không hiện ở ngân sách sự kiện |
| 38–39 | OTP 6 số, hiệu lực 5 phút, gửi lại sau 60 giây, sai tối đa 5 lần mỗi mã | Mọi giới hạn nằm ở `accounts/services.py`; `public_mail` chỉ giữ hạn mức chung của hộp thư | Bỏ mức "5 mã rồi khoá 1 giờ": từ lần thứ 6 trong một giờ, thời gian chờ tăng gấp đôi, tối đa 15 phút. Giới hạn 8 lần nhập sai trong 15 phút giữ nguyên để chống dò mã |
| — | Hai bảng OTP dùng chung một chính sách | Hai luồng cùng gọi `_check_issue_limits`, `_failure_budget_spent`; phát mã ở luồng này huỷ mã ở luồng kia | Không gộp bảng để không đụng dữ liệu cũ |
| 26–37 | KMG AI trả lời bằng luật, dữ liệu CLB và Kho tri thức trước; mặc định không gọi nhà cung cấp ngoài | `AI_PROVIDER` mặc định `mock`. Gemini và OpenAI chỉ chạy khi đặt `AI_ALLOW_EXTERNAL_PROVIDERS=1` | Bản đang chạy mà `.env` ghi `gemini` sẽ chuyển sang trả lời nội bộ cho tới khi bật cờ này |
| 30–33 | Một lớp hiểu câu hỏi chung: thời gian, Ban, sự kiện (`aiassist/understanding.py`) và bảng chủ đề (`aiassist/insights.py`) | Mỗi chủ đề gọi đúng dịch vụ và quyền mà trang web dùng, chỉ đọc. Việc cá nhân và việc của Ban đọc qua `operations/worklist.py` | Câu trả lời gần đúng được đánh dấu `weak`: có AI thì AI trả lời trọn câu, không có thì dùng tạm |
| 34 | Bộ câu hỏi V8 riêng 424 câu, chia dev và holdout | `aiassist/datasets/v3/questions.txt`, chạy trong `aiassist/test_v8_questions.py`. Holdout chỉ in tỷ lệ | Cùng một người soạn cả hai phần nên holdout chưa thay được câu hỏi thật của thành viên |
