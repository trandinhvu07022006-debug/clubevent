# Kế hoạch chuyển production chờ xét duyệt

**Trạng thái BLOCKED.** Chuẩn bị một release riêng có thể mở theo SHA. Các bước sau dành cho cửa sổ chuyển đổi được chủ dự án duyệt.

1. Chốt SHA, kết quả độc lập, CI bốn job trên chính SHA, kết quả dependency, các luồng còn thiếu, rủi ro AI và yêu cầu thiết bị vật lý. Xác nhận người duyệt kỹ thuật và người chịu trách nhiệm dữ liệu.
2. Lập lịch bảo trì, thống nhất việc tạm dừng ghi và scheduler. Ghi PID, port, SHA code, settings, static, media, vault, Redis profile cùng mốc migration. Xác minh người trực phục hồi truy cập được vùng EFS.
3. So trạng thái hiện tại với snapshot V7.3.2. Thu các thay đổi phát sinh hợp lệ, đặc biệt vé, thanh toán, check-in, chat, tài chính và knowledge. Backup cuối ra thư mục mới sau khi ngừng ghi. Diễn tập restore và so tất cả bảng cùng media trên clone thứ hai.
4. Kiểm tra migrate --plan đúng graph. Nếu baseline hoặc migration đã đổi, chạy lại diễn tập với bản backup cuối. Kiểm thời gian khóa, phiên DB và tài khoản DBA. Mười migration metadata cùng ba DDL social đã được thử trên bản sao.
5. Trong cửa sổ duyệt, apply đúng graph lên đích đã định danh. Đối soát từng bảng cùng FK/index, giá trị tài chính, liên kết media, lịch sử vé, quyền và giải mã tin trên mẫu được phép. Ghi thời điểm và SHA.
6. Collectstatic vào thư mục riêng theo release, bật release mới ở port kiểm chứng, đúng interpreter và cấu hình production. Kiểm health, login, logout, phân quyền theo phòng, danh sách show, vé, thanh toán an toàn, AI có kiểm soát chi phí, tệp, Redis và CSRF.
7. Sau khi chủ dự án chấp nhận smoke, cập nhật launcher/task tới release cố định. Thay đổi Worker/Tunnel/DNS chỉ khi được duyệt riêng. Duy trì một listener cho mỗi mục đích, kiểm tra URL/version từ mạng được phép.
8. Mở ghi có theo dõi, giám sát 5xx, độ trễ, số vé, xác nhận trùng, chat/permission và scheduler. Ghi mọi giao dịch sau mốc mở ghi để hỗ trợ rollback. Nếu có sai khác, dừng mở rộng và thực hiện [runbook](22_ROLLBACK_RUNBOOK.md).
