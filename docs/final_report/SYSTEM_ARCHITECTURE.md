# Kiến trúc hệ thống tại Release Candidate

Django modular monolith dùng templates và static assets cho web, namespace API v1 cho nghiệp vụ nội bộ, ORM và services chia theo app. URL dispatcher tạo bề mặt web, API, admin và health. Hợp đồng dữ liệu hiện tại là MySQL ở Compose, SQLite ở bối cảnh test/dev hoặc làm nguồn chuyển đổi. [URL gốc](../../config/urls.py) · [Settings](../../config/settings.py) · [Settings test](../../config/settings_test.py).

```mermaid
flowchart TB
    U[Trình duyệt và client API] --> N[Nginx]
    N --> G[Gunicorn Django web]
    G --> H[Templates web REST JSON và SSE]
    H --> S[Services nghiệp vụ và PermissionEngine]
    S --> D[(MySQL 8.4)]
    S --> R[(Redis cache DB 1)]
    S --> M[(Media)]
    S --> V[(Private Vault)]
    N --> M
    J[Python scheduler] --> D
    J --> R
    L[Migrate job] --> D
    S --> A[Router RAG và cổng provider]
    A -. Provider cục bộ nếu cấu hình .-> O[Local LLM]
    A -. Chỉ khi chính sách cho phép .-> C[Cloud provider]
```

| Lớp | Trách nhiệm và bằng chứng |
|---|---|
| Trình duyệt | Templates, giao diện thành phần, static CSS/JS, PWA manifest và service worker. Web và API cùng vào Django. |
| Nginx và web | Compose đặt Nginx ở loopback `127.0.0.1:8080` mặc định. Nginx proxy đến web; media mount read-only cho proxy; Vault mount vào ứng dụng. Reverse proxy/TLS thực tế tùy hạ tầng. |
| Service nghiệp vụ | `organization` chịu trách nhiệm actor/phạm vi; `operations` công việc, sự kiện nội bộ; `events` và `registrations` là luồng công khai; `programs` tài liệu/đề xuất/đào tạo; `social`, `finance`, `evaluations` và các app bổ trợ giữ logic theo module. |
| Persistence | MySQL 8.4, `utf8mb4_0900_ai_ci`. Redis cache cho ứng dụng và các bộ đếm dùng cache. Media, Vault, DB và Redis có volume riêng. SQLite/LocMem được CI sử dụng ở job SQLite. |
| Scheduler | Tiến trình Python riêng dùng cùng image, bắt đầu sau web healthy, chạy công việc định kỳ và ghi file trạng thái cho healthcheck. Migration là job riêng chạy trước web trong Compose. |
| AI | Nhánh quy tắc, truy vấn backend và tri thức có lọc source sử dụng chung ứng dụng. Provider mock trong CI; Local/Cloud phụ thuộc cấu hình và egress. Foundation agent có feature flag mặc định tắt. |
| Khôi phục | Công cụ deployment hỗ trợ backup/restore có manifest, nhận diện đích và đối soát. Hồ sơ pilot còn chờ nghiệm thu hạ tầng. |

[Cấu hình Compose](../../compose.yaml) · [Nginx](../../deployment/nginx.conf.template) · [Scheduler](../../deployment/scheduler.py) · [Backup MySQL](../../deployment/mysql_backup.py) · [Thiết kế quyền](ACTOR_PERMISSION_MATRIX.md).
