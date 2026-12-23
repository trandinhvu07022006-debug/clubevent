# Backup và phục hồi

Backup mới trên D có hơn 177 GB trống trước khi chụp. Thư mục `D:\KMG-Backups\v732-20261223-011619` có EFS và ACL chủ tài khoản/SYSTEM. Quy trình [Windows](../../deployment/windows/backup_windows.py) dùng consistent snapshot InnoDB, single-transaction dump và kiểm tra EFS trước khi ghi dữ liệu. Source archive ghim 5352430 và kiểm tra trạng thái mã được theo dõi.

| Thành phần | Kích thước byte | Kiểm tra |
|---|---:|---|
| database.sql | 390985 | Dữ liệu, migration, index, FK và schema. Nguồn có 0 view, trigger, routine, event. |
| files.zip | 7617260 | 50 mục gồm media, vault, hai tệp cấu hình khóa được bảo vệ, runtime, task XML và model .task |
| source.zip | 6640267 | 1118 mục theo SHA production, có lockfile, mã và dataset trong Git |
| manifest.json và verification.json | ngoài Git | SHA-256 của 3 tệp, SHA code, 128 số đếm bảng, danh sách migration, kích thước và 59 mục từ pip list |

Cả hai lần phục hồi tạo **schema mới** ở instance 18932, kiểm UUID, datadir, bind, event scheduler, SHA-256, CRC, từng file khôi phục và số dòng từng bảng. Lần đầu 6,38 giây, lần hai 6,11 giây. Mỗi lần đọc được cả 3 tin bằng khóa đã sao lưu. Media có 6 tệp, private_vault có 20 tệp. Đã kiểm tra tham chiếu một poster và bốn phiên bản tài liệu. Các receipt ở vùng EFS.

Giới hạn gồm phục hồi cả Windows trên máy mới, chứng chỉ EFS sau sự cố mất máy và RTO dưới tải thực. Cần xác minh khả năng dùng chứng chỉ EFS được lưu an toàn bởi chủ máy trước khi phát hành. Không tạo thêm bản xuất khóa trong đợt này. [Công cụ phục hồi](../../deployment/v732/restore.py)
