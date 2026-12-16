# Triển khai và khôi phục pilot KMG

Runbook cập nhật 18/11/2026 cho Linux, Docker Engine + Compose v2 và Python 3.12 trên host. Stack gồm Django/Gunicorn, MySQL 8.4, Redis, Nginx và một scheduler. CI chứa kiểm tra container và restore drill; cần có kết quả chạy thực tế trước nghiệm thu. Máy phát triển Windows dùng trong đợt sửa này chưa có Docker.

## Chuẩn bị môi trường

1. Chọn host, domain và người vận hành. Dùng project `kmg` cho ví dụ dưới đây; giữ tên project nhất quán để không tạo nhầm bộ volume.
2. Từ một checkout đã review, tạo `.env.production` từ `.env.production.example` khi chưa tồn tại; không ghi đè file cấu hình đang dùng.
3. Sinh riêng ba khóa mạnh ≥32 ký tự cho `SECRET_KEY`, `CERT_SIGNING_KEY`, `CHAT_MASTER_KEK`; điền mật khẩu DB/root khác nhau. Lưu khóa trong kho bí mật có bản dự phòng. Không commit hoặc đưa chúng vào log.
4. Giữ `ALLOW_DEMO_SEED=False`. Điền SMTP thật, địa chỉ gửi, SITE_URL và CSRF_TRUSTED_ORIGINS. SMS chỉ mở khi gateway thật đã được kiểm tra.

Compose không publish MySQL/Redis/Gunicorn ra host. Nginx mặc định chỉ bind `127.0.0.1:8080` để một TLS terminator tin cậy trên host chuyển tiếp. Redis nằm trong mạng riêng của stack; không mở cổng Redis ra Internet.

## Khởi động và khởi tạo

```sh
docker compose --project-name kmg --env-file .env.production up --build -d --wait --wait-timeout 240
docker compose --project-name kmg --env-file .env.production exec web python manage.py bootstrap_kmg
docker compose --project-name kmg --env-file .env.production exec web python manage.py createsuperuser
curl --fail http://127.0.0.1:8080/health/
```

Service `migrate` chạy trước web. Bootstrap tạo danh mục, không tạo tài khoản mẫu. Admin Server bổ nhiệm cán bộ tại `/taikhoan/quanly/`. Không chạy seed demo để tạo tài khoản thật.

Trước khi nâng cấp DB cũ, thực hiện truy vấn kiểm tra phiếu đã ghi sổ trong [sổ tay quản trị](../ADMIN_HANDBOOK.md). Constraint mới sẽ từ chối phiếu thiếu người duyệt độc lập; không tự sửa dữ liệu sai để ép migration chạy.

## HTTPS

Cấu hình TLS terminator của host với chứng chỉ/domain thật, chuyển tiếp tới `http://127.0.0.1:8080`, giữ Host là domain. Chỉ sau khi TLS hoạt động mới đặt:

```dotenv
ALLOWED_HOSTS=ten-mien-thuc.example
SITE_URL=https://ten-mien-thuc.example
CSRF_TRUSTED_ORIGINS=https://ten-mien-thuc.example
PROXY_SCHEME=https
USE_HTTPS=True
```

Đây là placeholder, phải thay bằng domain thật. Giữ `BIND_ADDRESS=127.0.0.1`; không cho người dùng đi thẳng vào cổng HTTP nội bộ. Không dùng header client để tự quyết định HTTPS; template Nginx ghi đè header bằng cấu hình cố định. Nếu TLS terminator ở máy khác, thiết kế lại bind/firewall và chuỗi IP tin cậy trước khi mở.

Để áp dụng hạn mức theo IP qua hai lớp proxy, cấu hình TLS terminator ghi đè `X-Real-IP` bằng địa chỉ máy khách đã xác minh. Đặt `NGINX_TRUSTED_TLS_PROXY` thành đúng một địa chỉ nguồn của terminator mà Nginx trong container nhìn thấy. Địa chỉ này có thể là địa chỉ gateway của mạng Docker. Giữ cổng HTTP nội bộ trên loopback và chỉ cấp đường truy cập cho terminator tin cậy. Xác nhận hai máy khách có hai IP độc lập trong log giới hạn tần suất. Nếu bỏ trống biến, Nginx dùng địa chỉ kết nối TCP trực tiếp.

Chạy lại Compose để áp dụng env. Kiểm tra đăng nhập/form POST/CSRF, cookie Secure, OTP, upload/tải tệp và camera QR trên thiết bị thật. HTTPS termination và kênh gửi không được repo tự cấp hay tự cấu hình tài khoản.

## Scheduler và monitoring

Scheduler chạy `run_periodic` và `run_kmg_operations` mỗi 900 giây. Các bước lỗi trả exit code thất bại; heartbeat chỉ khỏe khi cả hai lệnh hoàn thành thành công và còn mới. Lệnh có timeout; lỗi SMTP/backlog khiến cần xử lý vận hành, không có nghĩa phải tạo thêm scheduler.

```sh
docker compose --project-name kmg --env-file .env.production ps
docker compose --project-name kmg --env-file .env.production logs --tail=100 scheduler
docker compose --project-name kmg --env-file .env.production exec -T scheduler python deployment/scheduler_healthcheck.py
docker compose --project-name kmg --env-file .env.production exec -T web python manage.py check --deploy
```

Kết nối cảnh báo bên ngoài cho web health, scheduler unhealthy, 5xx, disk và backup trễ. Healthcheck của Docker phát hiện lỗi nhưng không thay thế việc gửi thông báo cho người trực.

## Sao lưu đồng bộ

Gói v2 gồm `database.sql`, `media.tar.gz`, `private_vault.tar.gz`, manifest và trạng thái backup. Dừng writer ngoài stack trong cửa sổ bảo trì. Công cụ kiểm mount và volume, dừng Nginx/web/scheduler, từ chối khi migrate còn chạy, đối soát DB và tệp rồi khởi động lại đúng service ban đầu.

Tạo thư mục backup riêng có quyền hạn chế. Từ checkout đúng phiên bản:

```sh
python -m deployment.backup_restore backup --project kmg --env-file .env.production --output backups/backup-20261118-0100 --maintenance
```

Chọn thư mục đầu ra mới. Gói đạt khi có manifest v2, trạng thái COMPLETE và checksum khớp. Mã hóa có xác thực và lưu dự phòng ngoài host theo [chính sách lưu giữ](../database/disaster_recovery/BACKUP_RETENTION_POLICY.md).

Giữ riêng ba khóa gốc; manifest chỉ lưu fingerprint, không chứa khóa. Đề xuất chạy hằng ngày trong cửa sổ bảo trì, giữ 14 bản gần nhất sau khi xác nhận bản ngoài host và restore thành công. Chưa có tác vụ tự xóa backup để tránh mất bản duy nhất còn dùng được. Lập lịch và kiểm tra mã thoát của lệnh trên bằng scheduler host; không dùng scheduler nghiệp vụ của ứng dụng để backup chính nó.

## Khôi phục sang project mới

Giữ backup nguồn chỉ đọc. Chuẩn bị `.env.restore` với ba khóa gốc, mật khẩu DB mới, `KMG_DR_TARGET=true` và cổng HTTP riêng. Nạp đúng image đã ghi và dùng checkout tương thích.

```sh
python -m deployment.backup_restore restore --project kmg-dr-20261118 --env-file .env.restore --input backups/backup-20261118-0100 --state-dir backups/restore-receipt-20261118
```

Restore kiểm project mới, đích trống, đúng image, khóa, manifest, dung lượng và archive. Chỉ DB và Redis chạy khi nhập và đối soát. Receipt FAILED hoặc IN_PROGRESS yêu cầu cách ly đích và chọn project mới cho lần thử lại.

Kiểm tra sau RECONCILED và trước khi khởi động web.

```sh
docker compose --project-name kmg-dr-20261118 --env-file .env.restore run --rm --no-deps web python manage.py migrate --check
docker compose --project-name kmg-dr-20261118 --env-file .env.restore run --rm --no-deps web python manage.py check
```

Đối soát số bản ghi, các tệp đại diện, chứng từ, khóa chat và chứng nhận. Sau đó khởi động toàn stack, thử health và UAT khói. Chỉ chuyển domain/lưu lượng khi người phụ trách xác nhận. Không để hai scheduler của bản cũ và mới cùng phục vụ một nhóm người dùng trong lúc chuyển đổi.

## Rollback và nghiệm thu

Nếu chỉ lỗi code và schema tương thích, dùng image/commit trước đã lưu rồi kiểm tra lại. Nếu migration hoặc dữ liệu đã thay đổi không tương thích, khôi phục backup vào project mới và chuyển lưu lượng sau đối soát. Không tự chạy migration ngược trên dữ liệu thật khi chưa diễn tập.

Mục tiêu đề xuất RPO ≤24 giờ, RTO ≤2 giờ. Ghi thời điểm backup, bắt đầu restore, hoàn thành, số liệu đối soát, người xác nhận và sai lệch. Việc script tồn tại hoặc unit test đạt chưa chứng minh các mục tiêu này; phải diễn tập trên hạ tầng pilot.

> **Xác nhận SLA vận hành (`D-04` — 2026-11-29):** Chủ dự án đã chốt mục tiêu chính thức **`RPO <= 24 giờ`**, **`RTO <= 2 giờ`** (bám sát bản diễn tập container `BK-04` trong CI đạt `26s` cho dữ liệu mẫu). Trước cổng Go/No-Go (`REL-04`), vẫn bắt buộc chạy một lượt diễn tập backup/restore trên hạ tầng pilot thật và ghi lại đầy đủ số liệu đối soát.
