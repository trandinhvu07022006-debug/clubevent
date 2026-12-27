# KMG DEMO · RUNBOOK

Trên laptop, chạy CHECK_KMG_DEMO.cmd trong deployment/presentation để xem trạng thái MySQL 18951, Redis 19951/1, PID và SHA origin 19851. Exit 2 nghĩa là phần local đã kiểm được nhưng chưa có phiếu nghiệm thu Access/connector cho đúng SHA. OPEN_LOCAL_BACKUP.cmd mở Chrome riêng tới https://localhost:18451/demo/. OPEN_KMG_DEMO.cmd khởi động các thành phần demo và chỉ mở URL online sau khi có phiếu xác minh. RESTART_KMG_DEMO.cmd và STOP_KMG_DEMO.cmd chỉ quản lý web, proxy TLS và connector demo. Không có lệnh tự migrate, git pull, thay Task Scheduler hoặc reboot.

Trước buổi báo cáo, thử từng vai, xác minh ngày hết hạn chứng thư localhost, thử dự phòng và chuẩn bị người xác nhận Android/iOS. Cổng 19852 dành riêng cho metrics connector trên loopback. Giữ máy cắm nguồn, mở launcher sau đăng nhập.
