# Sao lưu và phục hồi

Bản đã phục hồi gần nhất khi kiểm tra là phase01-20261222-164008, ngày 22/12/2026. Bản trước là phase01-20261222-155808. Dùng [quy trình Windows](../deployment/06_BACKUP_AND_RECOVERY.md) và [công cụ hiện hữu](../../deployment/windows/backup_windows.py). Thư mục EFS và quyền riêng, ngoài Git. Không sao chép khóa vào repo.

Lần này kiểm tra lại EFS, SHA-256 của SQL, gói tệp, source và đối chiếu manifest với hai snapshot chỉ đọc. Khớp 128 bảng cùng toàn bộ 26 tệp media và vault. Biên nhận diễn tập trước trên MySQL độc lập cổng 18997 ghi 128 bảng, giải mã 3 tin, 5,91 giây. Đây là thời gian diễn tập dữ liệu. Chưa diễn tập phục hồi cả máy hay migration 11 bước trên bản sao production trong đợt này. Không tạo backup mới hay thay lịch Windows.

## Khi có phê duyệt phát hành

1. Tạm dừng luồng ghi trong cửa sổ bảo trì. Giữ bản đang hoạt động, ghi nhận SHA, cấu hình runtime, tác vụ, số bảng và số dòng. Chạy 04-SAO-LUU-KMG trên checkout deployment đã xác minh. Kiểm tra EFS, checksum và biên nhận mới trước khi tiếp tục.
2. Dùng bản sao cách ly và khóa gốc được bảo vệ để thử 11 migration còn thiếu. Kiểm tra thời gian khóa, chỉ mục chat, số vé bán, thanh toán, dữ liệu AI, tệp, quyền tải và khả năng đọc chat. Không tự áp dụng vào production.
3. Nếu sai lệch, dừng chuyển đổi. Bản vá cục bộ chưa đổi DB hay runtime nên chỉ cần dừng staging QA. Với lần phát hành được duyệt sau này, chuyển lại mã, static và cấu hình đã phê duyệt khi tương thích schema. Giữ cột mới để bảo toàn nonce. Không đảo migration phá dữ liệu.
4. Nếu dữ liệu thật hỏng, giữ snapshot hiện tại, phục hồi sang máy cách ly, đối soát các giao dịch mới sau backup và xin duyệt trước khi chuyển kết nối. Kiểm tra health, session, vé, kho tệp và chat. Nút rollback staging không phục hồi MySQL production.

RPO 24 giờ và RTO 2 giờ là mục tiêu vận hành chưa được chứng minh. Chưa đăng ký lịch backup tự động.
