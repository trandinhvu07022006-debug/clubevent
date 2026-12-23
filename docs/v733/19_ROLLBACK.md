# Quay lại an toàn khi bản mới gặp sự cố

Chưa thực hiện trên production. Người vận hành phải khóa ghi và giữ nguyên bằng chứng ngay khi có sai lệch. Ghi lại SHA cũ và mới, mốc thời gian, trạng thái migration, số hàng và giao dịch phát sinh. Chụp snapshot mới kể cả khi bản vừa chuyển bị lỗi. Không ghi đè DB, không xóa bản cũ.

| Sự cố | Phản ứng |
|---|---|
| Không khởi động, sai static, không đăng nhập | Cô lập cổng mới, kiểm tra đúng PID, manifest, host, cookie và static theo SHA. Chọn mã cũ khi đã xác nhận tương thích |
| Migration lỗi hoặc trỏ sai DB | Dừng ngay, xác định UUID thật và DDL đã commit. Không tự chạy ngược. Diễn tập sửa hoặc phục hồi trên clone mới |
| Sai quyền, mất show, thiếu vé, lệch tài chính | Chặn truy cập và ghi liên quan. So tập khóa, trạng thái và tiền trước/sau. Không seed bù |
| Không đọc được tin | Giữ nguyên bản mã, cấu hình và khóa cũ. Thử giải mã trên clone. Không xoay khóa |
| Cloudflare lỗi | Giữ trang bảo trì, kiểm tra loopback trước. Chỉ trả route về origin trước khi được phép. Không phát lại POST |
| AI trả sai hoặc vượt quyền | Chặn tính năng theo phạm vi được duyệt, so cấu hình, nguồn và quyền. Không tự đổi provider |
| Bất kỳ lệch dữ liệu nào | Bảo toàn phần phát sinh, đối chiếu từng bảng và tệp, xin quyết định trước mọi phục hồi |

Với hai bản dùng launcher mới, chỉ dùng 08 khi đã có maintenance và rollback-approved.json cho checkout sạch, cùng UUID, cổng và schema tương thích. Công cụ chỉ đổi lựa chọn sau khi dừng đúng tiến trình, lưu manifest trước và giữ bảo trì. Kiểm tra lại trước khi Start. Bản đang chạy trước đợt này dùng launcher cũ nên cần phương án riêng đã diễn tập. Không coi nút 08 là khôi phục DB.

Nếu có ghi mới sau chuyển, phục hồi snapshot cuối trước chuyển sang DB khác, lập danh sách chênh lệch theo khóa và quan hệ, áp dụng phần phát sinh có kiểm soát trên clone, kiểm tra số dư, tính duy nhất và tệp. Yêu cầu duyệt riêng trước đổi nguồn hoặc nhập. Chỉ mở lại khi health và đối soát nghiệp vụ cùng đạt.
