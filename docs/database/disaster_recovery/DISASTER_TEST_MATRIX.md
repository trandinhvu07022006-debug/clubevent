# Ma trận diễn tập DR

Standalone dùng hai instance MySQL 8.4 tạm, seed 2026 và các schema test_kmg_dr_*. Compose dùng canary tổng hợp trong stack CI. Phục hồi theo thành phần dùng các đích mới riêng và phục hồi nguyên bộ để giữ liên kết DB–tệp.

| Ca | Kích hoạt và hành vi cần đạt | Trạng thái persisted cần kiểm |
|---|---|---|
| DR-T01 | Đích mới thiếu DB, nhập SQL và storage | 112 bảng và ứng dụng smoke |
| DR-T02 | Đích mới thiếu Media, phục hồi ảnh gắn tài khoản | Tham chiếu và Media đọc được |
| DR-T03 | Đích mới thiếu Vault, phục hồi tài liệu và canary | Tham chiếu Vault và checksum trùng |
| DR-T04 | Mất toàn stack, khởi tạo đích mới | RECONCILED, đủ bảng, đọc chat và chữ ký |
| DR-T05 | Nối byte vào dump | Đích 0 bảng, 0 tệp |
| DR-T06 | Thiếu SQL hoặc manifest | Đích 0 bảng, 0 tệp |
| DR-T07 | Thiếu khóa hoặc sai CHAT_MASTER_KEK | Đích trắng. Compose kiểm project sai khóa không tạo volume |
| DR-T08 | Tạo bảng hoặc tệp canary trên đích | Bảng và tệp cũ còn nguyên |
| DR-T09 | Tiêm ENOSPC hoặc lỗi quyền, thử mất kết nối loopback | Đích trắng và gói tốt còn hợp lệ |
| DR-T10 | Ngắt export sau dump, ngắt restore sau import | Writer trở lại. Đích lỗi giữ 112 bảng, receipt FAILED và retry cùng đích bị từ chối |
| DR-T11 | Archive chứa đường dẫn thoát thư mục với checksum đã tính lại | Đích 0 bảng, 0 tệp |
| DR-T12 | DB còn tham chiếu nhưng giữ tệp khỏi nguồn tổng hợp | Gói lỗi thiếu manifest, writer và bản tốt bảo toàn |
| DR-T13 | Dùng cùng gói vào nhiều đích | Các đích độc lập qua đối soát và smoke |
| DR-T14 | Thay fingerprint mã hoặc migration | Đích 0 bảng, 0 tệp |
| DR-T15 | Sự cố tại recovery point cộng 24 giờ 1 giây | RPO 86.401 giây, quá hạn |

ENOSPC và quyền truy cập được tiêm trong kiểm thử. Mất kết nối dùng socket thật tại cổng không có MySQL. [RPO/RTO](RPO_RTO_DRILL_REPORT.md) · [Đối soát](RESTORE_RECONCILIATION_REPORT.md)
