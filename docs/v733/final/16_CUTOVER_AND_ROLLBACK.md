# Quy trình chuyển bản và phục hồi

WAITING FOR APPROVAL. Đây là hướng dẫn để xét duyệt, chưa thực hiện với production. Chủ dự án quyết định tiếp tục hoặc dừng. Người vận hành giữ nhật ký thời gian và SHA. DBA xác nhận số liệu trước mỗi lần đổi đích. Dừng ở bất kỳ bước nào khi mất quyền kiểm soát ghi, sai nguồn, thiếu khóa hoặc số liệu không khớp.

1. Đối chiếu commit đã được chủ dự án duyệt với manifest, branch và checkout sạch.
2. Mở Actions theo SHA đầy đủ, kiểm repo, nhánh và lần chạy cuối.
3. Đòi đủ 5/5 job thành công, xem cả audit, SQL và coverage. Dừng nếu lệch.
4. DBA đối chiếu UUID, datadir, schema, listener, grant, client và phiên đang kết nối.
5. Xác nhận bản backup mới, timestamp, dung lượng, ACL, khóa phục hồi và manifest.
6. Restore thử trên instance riêng. Đối chiếu checksum, mở thử dữ liệu mã hóa.
7. Đọc lại nhất quán, lập chênh lệch nghiệp vụ kể từ snapshot. Không bỏ qua ghi mới.
8. Chốt cửa sổ bảo trì, người quyết định dừng và thông báo.
9. Khi được duyệt mới khóa ghi web, job, scheduler và webhook. Giữ hàng đợi có thể đối chiếu.
10. Tạo backup cuối có định danh mới, kiểm manifest và khả năng phục hồi. Giữ bản trước.
11. So kế hoạch migration với 11 tên đã thử và trạng thái cột, index thực. Dừng nếu có DDL dở.
12. Sau duyệt DB riêng mới áp dụng đúng chuỗi, ghi mốc sau từng bước.
13. Đếm 128 bảng và mọi bảng mới. So PK, FK, orphan, index và trạng thái migration.
14. So hàng, vé, số tiền và từng nhóm nghiệp vụ theo snapshot cuối cả phần chênh đã chốt.
15. Collectstatic vào thư mục riêng gắn SHA, không ghi đè static cũ.
16. Chạy release tại cổng cách ly bằng interpreter và cấu hình đã duyệt. Chưa nhận traffic công khai.
17. Kiểm PID, port, phiên bản nội bộ, DB và Redis qua health, chặn chẩn đoán ở edge.
18. Dùng tài khoản nghiệm thu được phép kiểm đăng nhập, phiên, CSRF và đăng xuất.
19. Kiểm lại 6 show lịch sử và mọi show phát sinh, đặc biệt ngày và quyền xem.
20. So vé, thanh toán, QR và tổng thu chi. Không tạo giao dịch thật để thử.
21. So tài khoản, thành viên, Ban, quyền và tài liệu.
22. Xác minh đọc tin mã hóa tại chỗ bằng người có quyền, không sao chép nội dung.
23. Kiểm AI ở đúng cấu hình được duyệt, không tự kích hoạt tri thức.
24. Kiểm giao diện desktop và mobile, chat, đặt vé, sidebar và thiết bị theo kịch bản được phép.
25. Sau quyết định tiếp tục mới chuyển launcher sang release đã kiểm, giữ bản trước sẵn sàng.
26. Chỉ chuyển Cloudflare sau phê duyệt riêng. Kiểm đúng host và origin, cookie, offline, không phát lại POST.
27. Theo dõi lỗi, thời gian phản hồi, hàng đợi, xác thực, DB, quota và giao dịch trùng.
28. Khi đủ điều kiện và có xác nhận mới mở trang, mở ghi theo thứ tự, so lại hàng đợi và dữ liệu.

## Khi có lỗi nghiêm trọng

1. Dừng chuyển, duy trì bảo trì và cô lập nguồn ghi. Bảo toàn mọi ghi mới và lịch sử thanh toán, không retry yêu cầu ghi mù.
2. Chụp snapshot sự cố riêng, ghi nhận SHA, trạng thái dịch vụ, migration thực, file và mốc cuối nhất quán. Không công khai bí mật.
3. Xác định lỗi dữ liệu, hạ tầng, cấu hình hay ứng dụng. Nếu chỉ lỗi mã hoặc static, chỉ quay về SHA và static đã xác minh tương thích với schema hiện tại.
4. Nếu DB có vấn đề, phục hồi vào instance khác, đối chiếu mọi thay đổi kể từ backup, gồm vé, webhook, check-in, giao dịch, media và tin nhắn. DBA và chủ nghiệp vụ duyệt từng phần chênh. Không khôi phục đè dữ liệu mới.
5. Chỉ đổi đích sau phê duyệt và kiểm tra lại health, quyền, phiên, tổng tiền và khả năng giải mã. Giữ cả hai bản. Không tự đảo DDL, reset, fake migration hay quay lại SQLite.

| Sự cố | Phương án và mức đã thử |
| --- | --- |
| Máy chủ hỏng, chuyển máy Windows | NOT TESTED. Cần bản sao ngoài máy và khả năng phục hồi chứng thư EFS, khóa ứng dụng, media và vault. Không hứa khôi phục được nếu mất máy khi mới thử cùng máy |
| Checkout cũ hỏng | NOT TESTED. Chuẩn bị checkout song song từ SHA đã duyệt, xác thực manifest, tránh thay file đang chạy |
| Static sai | VERIFIED cho kiểm tra static trên QA. Nếu lỗi, dựng lại đúng phiên bản ở thư mục riêng và kiểm hash, không trộn bản |
| DDL bị ngắt | VERIFIED cho chặn trạng thái thử không nhất quán. Mất điện thật NOT TESTED. Đối chiếu schema và migration trước khi quyết định phục hồi song song |
| MySQL không lên | NOT TESTED. Giữ datadir, nhật ký và cấu hình. DBA kiểm ổ đĩa và service rồi diễn tập restore nơi khác |
| Không đọc được kho hoặc khóa | BLOCKED nếu mất khả năng giải mã. Kiểm quyền và bản sao khóa đã được bảo quản, không tạo khóa thay thế để mở dữ liệu cũ |
| Restore từ snapshot | VERIFIED trên clone mới của máy này. 6,88 giây chỉ là thời gian restore đo được, không phải cam kết thời gian phục hồi toàn site |

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
