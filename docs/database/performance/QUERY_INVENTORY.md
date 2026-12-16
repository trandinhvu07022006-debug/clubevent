# Luồng truy vấn trọng yếu

| Nhóm | Điểm đo | Truy vấn và điểm cần theo dõi |
|---|---|---|
| Tổng quan | pages:dashboard, organization:workspace_home | Cá nhân hóa, đếm vé/công việc/điểm danh, Vault. Kiểm tra query budget ở UAT gốc. |
| Thành viên / Ban / quyền | accounts:user_list, organization:department_detail, summarize_actor_context | Phân trang danh sách, lọc membership, chức vụ và grant. Trang chi tiết Ban còn tải Vault và nhiều dữ liệu liên quan. |
| Sự kiện và vé | events:list, registrations:my_tickets, suite registrations | Danh mục, vé, tồn vé, hủy/hàng đợi, thanh toán, scan QR và chuyển quyền sở hữu. |
| Công việc, điểm danh, đánh giá | operations:task_list, operations:event_hub, evaluations:hub | Lọc đối tượng được cấp quyền, trạng thái, hạn công việc, RSVP và tổng hợp đánh giá. |
| Tài chính | finance:hub, compute_club_fund_summary | Tổng hợp trạng thái và nhóm Ban/danh mục, đối chiếu sổ cái qua transaction services. |
| Hội thoại, thông báo, lịch sử | social:messaging_inbox, list_conversations_for_user, notifications:list, accounts:audit_log | Tin nhắn cuối, membership còn hiệu lực, đọc/đã đọc, phân trang thông báo và audit. |
| Trợ lý nội bộ | aiassist.business_queries.query_finance_summary | Truy vấn tổng hợp có kiểm tra quyền. Chạy provider mock và không gửi dữ liệu ra ngoài. |

Django request dùng test client và render thực tế. Service gọi hàm nghiệp vụ trực tiếp. HTTP qua Django WSGI loopback chỉ đo endpoint events công khai. Các khóa và ghi đồng thời được kiểm tra riêng trong TransactionTestCase. [Kết quả baseline](PERFORMANCE_BASELINE.md)
