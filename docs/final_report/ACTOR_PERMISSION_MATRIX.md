# Ma trận tác nhân và quyền truy cập

Quyết định hiệu lực dựa vào danh tính backend, tài khoản, tư cách thành viên, chức vụ đang hiệu lực, quyền theo scope và trạng thái đối tượng. Các role kỹ thuật trong `accounts.Role` là GUEST, MEMBER, STAFF, LEAD, ADMIN. Cơ cấu CLB dùng `PositionCode` như CHAIRMAN, VICE_CHAIRMAN, ADVISOR, DEPT_HEAD, DEPUTY_HEAD, CORE_MEMBER. `is_staff` của Django Admin là cờ riêng. [Role và trạng thái tài khoản](../../accounts/models.py) · [Chức vụ và grant](../../organization/models.py) · [PermissionEngine](../../organization/permissions.py).

| Tác nhân | Có thể thực hiện khi đủ quyền | Ranh giới kiểm tra điển hình | Mã |
|---|---|---|---|
| Khách, ứng viên | Đọc nội dung công khai, gửi liên hệ, đăng ký/xác minh; tài khoản đăng nhập phù hợp nộp đơn | Chứng nhận kiểm tra theo đường dẫn tương ứng; đăng nhập trước Workspace và thao tác cá nhân; phân biệt xác minh tài khoản và tư cách CLB | PUB-01, ACC-01, ORG-02, EVT-01, EVT-02 |
| Người tham dự | Đặt/xem vé của mình, in/chuyển/hủy hoặc vào danh sách chờ theo điều kiện | Chủ vé, trạng thái vé, điều kiện sự kiện và quota; người ngoài booking bị từ chối | TKT-01 |
| BTC, trưởng BTC | Quản lý sự kiện, vé, check-in, phản hồi và tài nguyên theo sự kiện | Quyền và chủ sự kiện ở view/service tương ứng; hệ thống webhook có xác thực riêng | EVT-01, TKT-02, TKT-03, LEG-01, LEG-02 |
| Thành viên đang hoạt động | Workspace, công việc của mình, sự kiện đúng đối tượng, bảng tin, luyện tập, góp ý, hỗ trợ AI | Ban/đối tượng/hội thoại, đối tượng đánh giá, tài liệu ACL, phạm vi dữ liệu cá nhân | ORG-01, OPS-01/02, PRG-02, SOC-01/02, EVA-01, AI-01/02/03 |
| Trưởng/phó ban | Quản lý vận hành ban, lọc hồ sơ, xác minh kỹ năng, giao việc hoặc quản lý tài liệu nếu có scope | Cùng ban hay grant hợp lệ theo hành động; bổ nhiệm hoặc cấp quyền cần quyền riêng, chức danh chỉ là một đầu vào của quyết định | ORG-02/03/04, OPS-01, DOC-01, PRG-01/02 |
| Chủ nhiệm/phó chủ nhiệm, BCN | Duyệt theo quyền đã cấp, điều phối ban, thông báo, giám sát hoặc xử lý vòng đời | Mã quyền tách theo thao tác; quy tắc lớp tài liệu, maker-checker và scope tiếp tục áp dụng | ORG-01/02/04, NTF-01, FIN-01, OPS-03 |
| Cố vấn | Xem tổng quan theo quyền `club.overview.supervise` | Cố vấn thuần túy dùng danh sách trắng chỉ đọc INV-04. Nếu có kiêm nhiệm, kiểm chính sách riêng cho actor và hành động. | ORG-01, OPS-02/03, EVA-02 |
| Người lập và người duyệt tài chính | Lập phiếu/đọc trong scope, người có quyền duyệt phiếu hoặc điều chỉnh theo quy trình | Hai người độc lập; mục đã vào sổ xử lý theo điều chỉnh và các ràng buộc sổ; chứng từ và CSV có kiểm quyền khi tải | FIN-01/02 |
| Người xử lý moderation | Xem báo cáo, xử lý bài hoặc tin nhắn theo phạm vi | Hội thoại chỉ của người tham gia; luồng xử lý báo cáo có quyền service riêng và audit phù hợp | SOC-01/02 |
| Người quản trị tri thức | Studio, quản trị prompt, kiểm thử và xuất dữ liệu trong quyền | `_studio_required` kiểm `club.event.approve` hoặc `club.document.manage_confidential`. Nhánh confidential yêu cầu quyền thứ hai. Tri thức còn phụ thuộc trạng thái khi truy xuất. | AI-04 |
| Staff Django, superuser | Đăng nhập admin và thao tác theo model permission và các override | Chặn đăng nhập/rate limit; kiểm tra giao diện quản trị tri thức riêng FRZ-02 | ACC-03, OPS-07 |
| Vận hành và hệ thống tích hợp | Scheduler, import/restore, endpoint xác thực theo cấu hình | Xác thực đích DB, phạm vi phê duyệt, manifest, quyền CLI, secrets, môi trường cách ly hoặc được ký duyệt | OPS-04/05/06, TKT-02 |

## Kiểm quyền theo đối tượng

- `PermissionEngine` dùng phạm vi `CLUB`, `DEPARTMENT` và `EVENT`. Kiểm tra trạng thái tài khoản và membership khi áp dụng. Appointment, grant trong thời gian hiệu lực và tài nguyên mục tiêu cùng tham gia quyết định.
- `can_access_document` dùng quyền theo hành động `VIEW`, `DOWNLOAD`, `MANAGE`; `count_accessible_documents` dùng chung đánh giá VIEW với context nạp theo lượt đếm. Mọi ACL xét đối tượng `USER`, `POSITION`, `TASK` hoặc `DEPARTMENT`, hiệu lực và thu hồi. Kỹ năng là hồ sơ nghiệp vụ. [ACL](../../programs/services.py) · [Test ACL và hiệu năng](../../core/test_mysql_performance.py).
- Namespace `api_v1` dùng xác thực và guard theo API. Bản web có decorator và điều kiện service tương ứng. Xem [route thực tế](FUNCTION_CATALOG.md) trước khi kết luận từ tên vai trò. [Test ma trận quyền](../../organization/test_permission_matrix.py) · [Test UAT tự động](../../core/test_uat_e2e.py).
