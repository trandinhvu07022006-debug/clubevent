# Thiết kế bảo mật

Ranh giới tin cậy của RC gồm trình duyệt, ứng dụng Django, dịch vụ triển khai, file riêng và provider AI. Bảng dưới mô tả cơ chế và bằng chứng tự động; [ma trận quyền](ACTOR_PERMISSION_MATRIX.md) mô tả chủ thể.

| Bề mặt | Cơ chế tại baseline | Bằng chứng để kiểm duyệt |
|---|---|---|
| Danh tính và phiên | Throttle đăng nhập web và admin, OTP/email, CSRF, thu hồi session, khóa tài khoản; production settings kiểm secrets cần thiết khi DEBUG tắt | [Đăng nhập](../../accounts/test_login_throttle.py) · [OTP](../../accounts/test_otp.py) · [Secrets](../../core/test_secret_guard.py) |
| Scope nghiệp vụ | PermissionEngine lấy actor backend, đối chiếu lifecycle, appointment/grant, scope ban/sự kiện và quyền trên tài nguyên. Tách quyền xem, chỉnh sửa, duyệt và xuất | [Engine](../../organization/permissions.py) · [Ma trận tự động](../../organization/test_permission_matrix.py) |
| Tài liệu và file riêng | Kiểm quyền theo action, file qua route có xác thực/quyền, ACL có điều kiện hiệu lực; audit truy cập và cơ chế truy cập khẩn cấp | [Vault](../../programs/services.py) · [Kiểm thử Programs](../../programs/test_phase3_programs.py) · [Kiểm thử file](../../core/test_security_phase2.py) |
| Hội thoại | Kiểm membership và điều kiện dữ liệu, mã hóa nội dung theo crypto của app; kiểm giải mã bản sao trong diễn tập DR cùng khóa được phép | [Mô hình social](../../social/models.py) · [Social](../../social/test_phase4_social.py) · [DR](../../deployment/test_backup_restore.py) |
| Vé, thanh toán và tài chính | Quyền BTC theo sự kiện, webhook xác thực và đối chiếu thông tin đặt vé, transaction cho cạnh tranh. Sổ cái áp phân tách người lập/người duyệt, validation và ACL chứng từ | [Biên nghiệp vụ vé](../../registrations/test_security_boundaries.py) · [Cạnh tranh](../../registrations/test_rc1_concurrency.py) · [Sổ cái](../../finance/test_ledger_safety.py) |
| AI | Chặn/chuẩn hóa prompt, lọc tri thức trước tạo context, kiểm quyền trong Business Queries, phân loại payload và kiểm egress, redaction và log theo phân loại | [Router](../../aiassist/router.py) · [Egress](../../aiassist/egress.py) · [Tests RC AI](../../aiassist/test_rc1_security.py) |
| Triển khai và DR | Env và khóa tách khỏi repo; giới hạn đích môi trường, xác minh manifest, bảo toàn tham chiếu và khôi phục vào đích được phép. Pilot/off-host cần chứng cứ riêng | [Compose](../../compose.yaml) · [Rollback](../release/RELEASE_ROLLBACK_PLAN.md) · [DR](../audit/21_SQL_DISASTER_RECOVERY_REPORT.md) |

## Năm tầng tài liệu của Vault

| Tầng | Phạm vi đánh giá |
|---|---|
| `PUBLIC` | Công khai nội bộ CLB theo bề mặt và trạng thái được phép. |
| `CLUB_INTERNAL` | Phạm vi CLB và chính sách đối tượng. |
| `DEPT_INTERNAL` | Phạm vi ban, quyền chức vụ, sở hữu và ACL hợp lệ theo action. |
| `RESTRICTED` | Kiểm tra sở hữu, quyền quản lý hoặc ACL theo chính sách tài liệu. |
| `HIGHLY_RESTRICTED` | Trần quyền nghiêm ngặt. Chủ sở hữu, lãnh đạo phù hợp hoặc ACL USER đích danh theo code; kiểm điều kiện trước việc chuyển tiếp phạm vi. |

Bốn loại ACL `USER/POSITION/TASK/DEPARTMENT` áp theo hành động và phân loại, có thời hạn, trạng thái thu hồi và ràng buộc vòng đời. `can_access_document` là nguồn cho VIEW, DOWNLOAD, MANAGE. API/trang gọi các service tương ứng, Workspace bulk-load dữ liệu cho lượt đếm trong lần xử lý request. [Chính sách và bulk-load](../../programs/services.py) · [Kiểm thử tập ID](../../programs/test_phase3_programs.py).

FRZ-01 (nhánh submit tuning riêng) và FRZ-02 (hai bề mặt duyệt tri thức) nằm trong [danh sách phát hiện](SYSTEM_OVERVIEW.md). Trong đợt audit chỉ xác minh bằng đọc mã và bằng chứng test sẵn có.
