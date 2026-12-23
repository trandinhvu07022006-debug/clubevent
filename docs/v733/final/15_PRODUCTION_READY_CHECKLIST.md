# Điều kiện xét đưa vào vận hành

**BLOCKED**. Chưa mở cửa sổ triển khai. Không có phê duyệt mới nào được suy ra từ phê duyệt push 9716d18.

| Hạng mục | Trạng thái | Điều kiện tiếp theo |
| --- | --- | --- |
| Backup, phục hồi và đối chiếu clone | VERIFIED | Lặp lại trước cutover, so mọi thay đổi phát sinh |
| 11 migration | VERIFIED | Chỉ trên clone. Cần duyệt riêng đích thật |
| QR, vé, quyền, hợp đồng HTTP | VERIFIED | Trong giới hạn ca thử, giữ kiểm tra canary riêng |
| Dependency audit | FAILED | Có bản chính thức đã vá và cả hai audit đạt |
| Coverage toàn cây | FAILED | Làm rõ chênh số đo, xác minh workflow cùng SHA và đủ ngưỡng |
| KMG AI | FAILED | 222/411. Xử lý lỗi, kiểm quyền, đánh giá độc lập, duyệt nguồn từng mục |
| MySQL listener và grant | BLOCKED | Xác nhận client và duyệt kế hoạch giới hạn quyền, kiểm tra sau thay đổi |
| Android và iPhone, camera và mic thật | NOT TESTED | Chủ thiết bị kết nối và cấp quyền cần thiết, thử trên QA |
| Cloudflare và Windows | BLOCKED | Kiểm tra staging online/offline/khôi phục và vòng đời Windows có giám sát |
| Docker local | BLOCKED | Cần môi trường có Docker hoặc build CI đúng SHA |
| Commit mới và CI | WAITING FOR APPROVAL | Cho phép push riêng nhánh rồi theo dõi đủ 5 job, không merge |
| Lịch sử và tri thức | WAITING FOR APPROVAL | Chủ sở hữu xác minh 3 vé, 1 hồ sơ và 46 mục tri thức trước quyết định riêng |

### Quyết định cần tách riêng

1. Duyệt push SHA tài liệu cuối của nhánh hiện tại để có CI và nghiệm thu độc lập. Không bao gồm merge.
2. Cho phép thử thiết bị cụ thể và khung giờ thử khởi động, sleep, khôi phục hoặc staging. Không cấp quyền ngầm cho mic, camera, USB, cài đặt hay thay service.
3. Xét riêng thay đổi MySQL, quyền, firewall, backup ngoài máy và Windows sau khi có đối chiếu client, chủ sở hữu khóa và kế hoạch đảo ngược.
4. Xét nhập dữ liệu có căn cứ và xét tri thức theo từng ID. Không gộp vào phê duyệt migration.
5. Chỉ sau khi đóng các rào cản mới xét SHA, bảo trì, dừng ghi, backup cuối, migration thật, chuyển launcher, Cloudflare và mở website. Giữ nguyên main, dữ liệu, DNS và dịch vụ đến khi được duyệt.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
