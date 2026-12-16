# Báo cáo tăng cường bảo mật KMG

Ngày 17/12/2026. **NO-GO cho production** cho đến khi có kết quả Redis 7 và Docker Compose trên bản ứng viên, audit thư viện thực tế của image phát hành, kiểm tra chuỗi TLS qua proxy, cùng phê duyệt chất lượng AI và nghiệm thu nghiệp vụ.

## Nguồn mã và baseline

| Mốc | Nhánh hoặc ref | Commit |
|---|---|---|
| Checkout gốc | `feature/music-coach-integration` | `69155f96a1f99b17e3f328affb569598fe1e5a1b` |
| Main sau fetch | `origin/main` | `315535c` |
| SQL production readiness sau fetch | `origin/feature/mysql-production-readiness` | `a2b12f8` |
| Nền giao diện và AI | `origin/feature/kmg-experience-3.0` | `d49bf229787b542ce41204dc2308fc39a3d07c89` |
| Nền SQL, khôi phục và AI recovery | `origin/fix/kmg-ai-mysql-data-recovery` | `cd06ad440aa93a7e1f49224c31d1196a1ba4558c` |
| Baseline tích hợp trước SEC-01–03 | `backup/kmg-security-integrated-baseline` | `0aa1c7f2b6cebe674a4dea078fc98306f063e5e2` |
| Ứng viên nghiệm thu | `fix/kmg-security-hardening` | `8b711f20cc96d9837bf5efea735d5d51a5813aef` là commit ứng dụng cuối trước bàn giao tài liệu. |

`d49bf22` chứa `main`, `a2b12f8`, `092898f` (UI Simplification), `1e5e4f2` (Experience 2.0), `8bea3ab` (Global Layout) và bản tích hợp AI-TASK-11 từ `20e2340`. `cd06ad4` kế thừa `7922824` (SQL-TASK-06) và nhánh SQL G8, data readiness, performance, disaster recovery. Mã nhập tri thức và test đồng hành AI của nhánh recovery trùng với mã đã tích hợp vào Experience 3.0.

Baseline dùng merge commit trên worktree riêng. Bốn xung đột ở quyền Workspace, view Workspace, template Workspace và Playwright đã được xử lý bằng cách dùng dữ liệu quyền nạp sẵn một lần của Experience, giữ đếm tài liệu theo lô và quyền điều hướng của SQL, áp dụng bố cục responsive của Experience cho phần việc ưu tiên và lối tắt của SQL, rồi giữ cả hai nhóm kiểm tra trình duyệt.

Hồ sơ SQL-TASK-06 xác nhận hai thay đổi pilot được đưa vào ứng viên là Workspace mobile và phản hồi AI khi lịch trống. Thử nghiệm cục bộ `38198c0` trả lời chung lịch và cách đặt vé vẫn nằm trên `feature/kmg-pilot-integration`. Lượt nâng cấp này lấy hành vi AI của Experience 3.0 và AI-TASK-11 làm chuẩn so sánh. [Hồ sơ tích hợp SQL-TASK-06](docs/release/BRANCH_INTEGRATION_REPORT.md)

Checkout gốc giữ năm tệp sửa dở `core/test_importers_and_migration.py`, `deployment/sqlite_to_mysql.py`, `docs/AI_DEVELOPMENT_STATE.md`, `docs/audit/18_SQL_INTEGRITY_REPORT.md`, `templates/finance/hub.html` và hai mục chưa theo dõi `.agents/`, `core/test_sqlite_to_mysql_additional.py`. Worktree UI Simplification giữ bản sửa cục bộ của `docs/AI_DEVELOPMENT_STATE.md`. Hai điểm phục hồi nguồn là `backup/kmg-security-local-original` và `backup/kmg-security-experience-3.0`. Các ref backup trỏ tới commit Git. Thay đổi chưa commit tiếp tục nằm tại worktree tương ứng.

## Vấn đề và bản sửa

| Mã | Xác nhận trên baseline | Bản sửa |
|---|---|---|
| SEC-01 | Ba danh sách API nội bộ mới kiểm tra đăng nhập. Trạng thái phản hồi buổi tập cũng có nhánh tự phục vụ cần ràng buộc tư cách trước khi đọc đối tượng. | Dùng `has_active_club_access` và từ chối trạng thái `PENDING` ở lớp API. Quyền đọc của cố vấn đương nhiệm và quyền quản trị hợp lệ theo chính sách hiện hữu. Quyền ghi theo dịch vụ nghiệp vụ. 401 cho người chưa đăng nhập và CSRF đầy đủ với request ghi đã đăng nhập. |
| SEC-02 | Compose đã cấp cùng Redis URL cho app. Nginx ghi đè forwarded headers. Trong cấu hình hai proxy, `$remote_addr` có thể là IP của TLS terminator cho mọi máy khách. | Bổ sung nguồn TLS terminator tin cậy cấu hình theo hạ tầng. Nginx dùng `X-Real-IP` do terminator ghi đè khi peer khớp nguồn được cấu hình, sau đó chuyển tiếp IP đã xác thực. Cấu hình mặc định chỉ nhận IP TCP trực tiếp. Bổ sung kiểm tra Redis chia sẻ giữa tiến trình và canary Docker. [Nginx Real IP](https://nginx.org/en/docs/http/ngx_http_realip_module.html) |
| SEC-03 | Kiểm tra nền đã từ chối khóa rỗng, dưới 32 ký tự, yếu hoặc trùng nhau. Mẫu `SECRET_KEY` tiếng Việt của `.env.example` còn qua được. `ALLOWED_HOSTS` chưa nhận diện wildcard dạng `.domain` hoặc các giá trị URL sai định dạng. | Từ chối khóa mẫu đã công bố và tiền tố `django-insecure-`. Xác thực cú pháp hostname/IP, giữ cờ opt-in wildcard hiện có. Đồng bộ file mẫu với ba khóa độc lập và giữ nguyên khóa vận hành. [Thiết lập Django 5.2](https://docs.djangoproject.com/en/5.2/ref/settings/#allowed-hosts) |
| Hồi quy tích hợp SQL | Danh mục và diễn tập DR mong đợi 112 bảng, bản tích hợp Experience 3.0 có 128. | Bổ sung chính xác 16 bảng Music Coach trong manifest, đồng bộ số đếm CI và xác minh bản ghi Music Coach sau restore. Mọi bảng vẫn được đối chiếu theo tên, migration, khóa ngoại và checksum. |

Chế độ `GET /api/v1/recognitions/?public_only=1` tiếp tục dành cho người dùng đã đăng nhập và chỉ trả vinh danh đã xác nhận, có cờ công khai. Cổng công khai vẫn hiển thị phần nội dung đó cho người xem ẩn danh. Các danh sách đào tạo và tập ban nhạc giữ phạm vi đọc toàn CLB theo trang KMG hiện hữu. Thao tác quản lý vẫn kiểm tra vai trò và phạm vi của Ban.

Tư cách CLB dựa vào hồ sơ thành viên, Ban đang hoạt động và bổ nhiệm hợp lệ. Trường `User.role` tiếp tục biểu thị vai trò của tài khoản trong nghiệp vụ sự kiện và BTC.

Các bảo vệ đã có gồm throttle đăng nhập web và admin, bộ đếm Redis nguyên tử theo đồng hồ Redis, phân biệt hạn mức theo IP và tài khoản, bảo vệ Forwarded Host, cookie Secure và HSTS khi bật HTTPS. Bản vá không thay đổi migration schema hoặc dữ liệu vận hành.

Chuỗi thay đổi ứng dụng là `eb85bbb` (quyền API), `80a1571` (production settings), `2339055` (proxy và kiểm tra cache), `f0a76d6` (kiểm kê và restore) và `8b711f2` (thứ tự xác thực/CSRF).

## Tệp thay đổi kể từ baseline

| Nhóm | Tệp |
|---|---|
| Quyền và CSRF | `organization/permissions.py`, `evaluations/api_views.py`, `programs/api_views.py`, `core/test_internal_api_access.py` |
| Cấu hình production | `config/settings.py`, `.env.example`, `.env.production.example`, `core/test_secret_guard.py` |
| Redis và proxy | `compose.yaml`, `deployment/nginx.conf.template`, `core/test_rate_limit_concurrency.py`, `core/test_security_phase2.py`, `docs/deployment/DEPLOYMENT_AND_BACKUP.md` |
| Kiểm kê và khôi phục | `.github/workflows/ci.yml`, `deployment/drill_recovery.py`, `core/test_operational_data_readiness.py`, `docs/database/data_readiness/DATA_SOURCE_INVENTORY.md`, `docs/database/data_readiness/data_source_manifest.json`, `docs/database/performance/benchmark.py` |
| Bàn giao | `docs/AI_DEVELOPMENT_STATE.md`, `SECURITY_HARDENING_REPORT.md`, `REGRESSION_TEST_REPORT.md`, `FEATURE_PRESERVATION_MATRIX.md`, `ROLLBACK_PLAN.md` |

Kết quả đo và giới hạn môi trường nằm trong [báo cáo hồi quy](REGRESSION_TEST_REPORT.md). Phạm vi được kiểm chứng theo module nằm trong [ma trận bảo toàn](FEATURE_PRESERVATION_MATRIX.md). Lệnh bàn giao và cách phục hồi nằm trong [kế hoạch rollback](ROLLBACK_PLAN.md).
