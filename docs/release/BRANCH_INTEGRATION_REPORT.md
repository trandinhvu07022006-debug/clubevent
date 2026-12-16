# Tích hợp nhánh Release Candidate

Baseline a916b4b08f31dc2acb9320d41086c589a1e1d01f. Hai commit được chỉ định đều có cha trực tiếp 499a398. Áp dụng theo diff tệp, với lịch sử tích hợp riêng trên feature/sql-task-06-final-integration.

| Nguồn | Phần đã tích hợp | Xử lý khi chồng lấn |
|---|---|---|
| b4c450772cdaa951407a929435c855620296f35f | Phản hồi khi thiếu lịch dẫn tới mục Sự kiện, bốn test xác minh API/truy xuất và ghi chú hàng đợi 46 mục. | Hồ sơ tiến độ dùng baseline RC. Các test dùng cấu hình AI mock, 46 mục vẫn chờ phê duyệt. |
| 36a855ac28634a876d1d801eb7bdeb16fd1bf05c | Bố cục ưu tiên công việc và RSVP, lối tắt có phân quyền, phiếu diễn tập UAT. | Bản mobile gốc bỏ lượt đếm Vault và các chỉ số cá nhân. Bản tích hợp giữ count_accessible_documents, playlist, bài viết, đóng góp, đánh giá, thông báo và đường dẫn hiện có. Quyền sự kiện và phân tích dùng dữ liệu nạp trong request từ PermissionEngine. |

Hai bản cập nhật AI_DEVELOPMENT_STATE.md trên nhánh cũ được thay bằng bản đóng TASK 05 và trạng thái RC. D-01 giữ Department, ClubTask và MembershipApplication là nguồn chính. Migration, importer, workbook TASK 03 và công cụ backup v2 kế thừa baseline. [AI](../audit/17_AI_46_KNOWLEDGE_REVIEW_QUEUE.md) · [UAT](../UAT_PILOT_MATRIX.md)
