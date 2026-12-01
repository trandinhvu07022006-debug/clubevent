# Ma trận concurrency và tính toàn vẹn

| Tình huống | Kiểm thử và đối soát |
|---|---|
| Đăng ký đồng thời, chạm giới hạn theo người và vé cuối | Suite registrations có 50 worker trên 30 vé. Ca MySQL mới cho hai tài khoản tranh một vé, đối soát sold và bản ghi CONFIRMED. |
| Hủy và hàng chờ, xác nhận thanh toán, webhook | Suite RC1 kiểm tra tồn vé sau hai lần hủy, số hàng chờ đã chuyển, một checker thắng, webhook lặp. |
| Check-in hoặc chuyển vé đồng thời | Suite RC1 xác minh một lần check-in được chấp nhận và chủ sở hữu persisted của hai lượt chuyển. |
| Deadlock 1213 và lock wait timeout 1205 | Hai kết nối MySQL riêng thực sự tranh khóa, retry transaction và đối chiếu đủ hai cập nhật sau commit. |
| Sổ cái | Hai lệnh tạo có mã phiếu duy nhất. Hai checker chỉ có một lần xác nhận. Maker tự duyệt bị chặn. |
| Thu hồi grant | Đọc quyền trước khi thu hồi grant, chờ giao dịch thu hồi commit rồi đọc lại. Quyền đã thu hồi không còn hiệu lực. |
| Công việc và điểm danh | Cập nhật tiến độ và RSVP đồng thời. Bản ghi assignee, RSVP và lịch sử đều được đọc lại sau khi worker kết thúc. |

Test bổ sung dùng TransactionTestCase, hai session DB, barrier có timeout, session lock timeout giới hạn và đóng kết nối trong finally. SQLite chạy các ca hiện hữu và skip các ca khóa InnoDB riêng.

Test cửa sổ rate-limit mô phỏng đồng hồ trong unit test LocMem. Ca tích hợp Redis xác minh đồng hồ server, hết hạn cửa sổ và thao tác chỉ kiểm tra giữ nguyên ngân sách.
