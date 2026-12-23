# Chuyển production • Chưa được phép thực hiện

**BLOCKED**. Từng bước dưới cần người phụ trách ghi giờ, SHA, số liệu đối soát và kết quả vào nhật ký nội bộ. Dừng khi phát hiện sai khác. Không ghi bí mật.

1. Đối chiếu SHA của checkout sạch, nhánh đã duyệt và remote.
2. Yêu cầu toàn bộ CI chính SHA đó đạt, kể cả audit. Xử lý các thiếu sót nghiệm thu và ghi phê duyệt riêng.
3. Kiểm tra manifest, checksum, EFS, khóa đọc và dung lượng trống.
4. Phục hồi snapshot mới vào clone mới, thử đọc tệp và giải mã.
5. So toàn bộ bảng, tệp và bản ghi phát sinh với [mốc mới](03_MYSQL_RECONCILIATION.md). Các số dưới đây phải cập nhật theo snapshot cuối.
6. Chốt giờ bảo trì, người có quyền quyết định quay lại, điểm phục hồi, cổng riêng và release cũ. Chuẩn bị manifest cho bản đã duyệt và kế hoạch chặn truy cập ngoài.
7. Sau duyệt, chặn request ghi, dừng tác vụ ghi nền và đợi giao dịch hoàn tất. Dùng cờ maintenance cho launcher mới. Đảm bảo chặn cả đường vào bản cũ.
8. Sao lưu cuối DB, mã đang chạy, khóa, cấu hình, media và vault. Kiểm tra phục hồi trên clone. Giữ bản cũ nguyên vẹn.
9. Từ checkout và venv đã duyệt chạy python -B -m deployment.v733.release plan. So từng mục với [04](04_MIGRATION_READINESS.md) và xác minh không có bước ngược.
10. Chỉ sau duyệt migration riêng mới chuẩn bị migration-approval.json chứa sha, uuid và plan dạng danh sách app/name đúng thứ tự. Chạy action migrate khi cờ maintenance tồn tại. Không fake.
11. Kiểm tra 82 migration, 0 pending nếu mốc không đổi. Đối chiếu hàng, cột, FK, index, bản mã và tệp. Dừng khi có sai lệch.
12. Action prepare thu static vào thư mục theo SHA và kiểm tra manifest. Action check phải đạt.
13. Giữ chặn bên ngoài và tác vụ ghi. Tắt cờ nội bộ khi sẵn sàng thử, bật bản được chọn trên cổng loopback cách ly. Không chiếm cổng tiến trình cũ.
14. Kiểm tra health, chẩn đoán nội bộ, SHA, PID và listener.
15. Kiểm tra đăng nhập, CSRF, secure cookie theo đúng origin HTTPS được duyệt và quyền từng vai trò.
16. Đối chiếu MySQL theo UUID, datadir, schema và kết nối ứng dụng.
17. Kiểm tra Redis và phân vùng cache, loại trừ dữ liệu QA.
18. Xác nhận 6 show cùng quyền riêng tư và lịch sử.
19. Xác nhận 4 vé, chủ, trạng thái, giá và mã QR. Không quét tạo giao dịch thật.
20. Đối chiếu 4 bản ghi tài chính, tổng thu, chi, chờ và quyền xem.
21. Xác minh 5 phòng, 3 tin và khả năng giải mã mà không xuất nội dung.
22. Xác minh 55 tri thức, 9 active, không tự kích hoạt mục chờ.
23. Kiểm tra static, sidebar, poster, màn hình nhỏ, chat, camera và mic theo quyền.
24. Chỉ thay launcher và chuyển phiên bản sau phê duyệt. Giữ khả năng trở lại bản cũ.
25. Chỉ chuyển Cloudflare sau duyệt riêng. Kiểm tra URL thật, TLS và không lộ endpoint chẩn đoán.
26. Mở lại ghi có kiểm soát. Theo dõi 5xx, đăng nhập, truy vấn, hàng đợi, ghi trùng và dữ liệu ngay sau chuyển, sau 15 phút, một giờ và ngày tiếp theo. Nếu sai, áp dụng [19](19_ROLLBACK.md).
