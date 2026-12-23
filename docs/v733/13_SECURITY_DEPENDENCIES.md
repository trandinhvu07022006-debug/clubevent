# Bảo mật và phụ thuộc

**FAILED** cho pip-audit trên môi trường và lock. Pillow 13.0.0 được báo CVE-2026-137940. Kiểm tra [PyPI](https://pypi.org/pypi/Pillow/json) ngày 24/12/2026 chỉ có 13.0.0 thuộc nhánh 13 tại thời điểm đo. Chưa có bản 13.1.0 để cài và kiểm chứng. Tham chiếu [thông báo Pillow](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9). Không bỏ qua CVE, không hạ phiên bản, không dùng build không xác minh. Khi có bản sửa, cập nhật pin và hash, kiểm tra upload, xử lý ảnh, toàn suite và cả hai audit.

pip check và check --deploy trên cấu hình mô phỏng HTTPS đạt. CI tách job dependency audit để các job khác vẫn chạy độc lập. Vẫn phải đạt tất cả trước phát hành.

MySQL đang lắng nghe wildcard IPv6 tại 3306 và 33060. Firewall bật, chưa kiểm chứng truy cập từ máy ngoài. Tài khoản ứng dụng đang có quyền rộng trên 5 schema. Không thay quyền, service hay firewall.

| Vai trò đề xuất | Quyền giới hạn |
|---|---|
| Runtime | SELECT, INSERT, UPDATE, DELETE trên schema ứng dụng, không DDL |
| Migration | Tài khoản tạm theo cửa sổ bảo trì, thêm quyền DDL và index cần trong plan, thu hồi sau kiểm tra |
| Đối soát | SELECT với dữ liệu được phép |
| Backup | Đọc nhất quán, SHOW VIEW và TRIGGER nếu dump cần. Xác minh phục hồi bằng tài khoản riêng trên clone |

Đề xuất giới hạn bind loopback, rà cổng X Protocol, inbound firewall và kiểm thử từ máy khác sau duyệt. Đã rà diff, chỉ stage danh sách file chủ định. Không đưa env, dump, khóa, dữ liệu người dùng, ảnh hay log thô vào nhánh nghiệm thu. Chưa xác nhận quét secrets trên GitHub cho V7.3.3.
