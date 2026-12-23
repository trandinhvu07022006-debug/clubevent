# Launcher Windows và cách mở đúng bản

**QA** từ thư mục gốc kmg-v733, chạy PowerShell với tài khoản sở hữu EFS.

~~~powershell
.\deployment\v733\qa.ps1 -Action Start
.\deployment\v733\qa.ps1 -Action Status
.\deployment\v733\qa.ps1 -Action Open
~~~

Chỉ mở http://127.0.0.1:19833/ khi kiểm tra đạt. Có thể dừng web QA bằng -Action Stop. Không dừng MySQL hoặc Redis dùng chung với QA cũ. Pin lấy từ release.sha trong kmg-v733-qa cạnh worktree. Phải khớp HEAD sạch, profile MYSQL QA, đúng nhánh và PID. Không tự cập nhật pin khi gặp sai lệch. Cần venv dự án, các gói runtime cục bộ, đường dẫn EFS và fixture có sẵn của QA V7.3.2. Tách cache prefix, tên cookie và static-v733. Đã thử Start hai lần cùng PID, Stop và Start lại nhận PID mới, 250 static hợp lệ và health đạt. Chưa thử khởi động nguội toàn máy.

**PROD** chỉ chuẩn bị tại deployment/v733, chưa cài vào launcher hiện tại. Tám tệp bat 01–08 lần lượt bật, mở, kiểm tra, backup, khởi động lại, tắt, bật/tắt bảo trì và chọn bản rollback. Cấu hình duyệt lưu ngoài repo trong approved-release của runtime Windows. current.json cần sha, checkout, profile PROD, port, url, mysql_uuid và mysql_datadir. Không tự sinh manifest này. Thiếu nó thì Status bị chặn như đã thử.

control.ps1 dùng mutex, xác minh checkout, PID và SHA. release.py kiểm tra interpreter, MySQL thật, schema, UUID, datadir, Redis, media, vault, migration và static theo SHA. Với HTTPS cần edge đã kiểm chứng. Bảo trì chỉ điều khiển web mới, không tự dừng các tác vụ ghi nền hay website cũ. Backup dùng EFS và lưu mã của checkout được chọn. Rollback chỉ dành cho bản tương thích có manifest phê duyệt riêng. Chưa chạy bất kỳ thao tác thay đổi PROD nào.
