# Hệ thống hỗ trợ tổ chức sự kiện cho câu lạc bộ sinh viên

Đồ án môn **Công nghệ phần mềm** - Django 5 + MySQL.

Hệ thống hỗ trợ trọn vòng đời một sự kiện CLB: chuẩn bị (phân công công việc
BTC) → mở đăng ký / bán vé → check-in → thu phản hồi và thống kê. Có tích hợp
AI để gợi ý công việc và tóm tắt phản hồi, cùng một trợ lý tra cứu chạy nội bộ.

Bản hiện tại là **V8**. Tài liệu kỹ thuật (use case, UML, CSDL, phân quyền, API) nằm ở
[docs/v800](docs/v800/README.md). Phần chưa làm được hoặc còn vướng ghi ở
[V8_BLOCKERS.md](docs/V8_BLOCKERS.md).

---

> **Chỉ muốn tải về dùng thử?** Cài Python 3.10+, tải ZIP dự án, rồi nhấp đúp
> **`chay-thu.bat`** (Windows) hoặc chạy `bash chay-thu.sh` (macOS/Linux).
> Xem [HUONG-DAN-CHAY-THU.md](HUONG-DAN-CHAY-THU.md): tài khoản demo, kịch bản
> test 15 phút, cách báo lỗi.

## 1. Chạy dự án

### Cách nhanh nhất (không cần cài MySQL)

Dùng cho bạn làm frontend hoặc khi chỉ muốn xem giao diện.

```bash
pip install -r requirements.txt

# Tạo file .env
cp .env.example .env
# Mở .env, sửa dòng DB_ENGINE thành: DB_ENGINE=sqlite

python manage.py migrate
python manage.py seed_demo          # nạp dữ liệu demo
python manage.py runserver
```

Mở http://127.0.0.1:8000

### Chạy với MySQL (không bắt buộc)

SQLite đã đủ để chạy và demo mọi chức năng, **kể cả race condition**: SQLite
được cấu hình `transaction_mode=IMMEDIATE`, nên 2 người cùng đặt chỗ cuối thì
chỉ 1 người thành công, người kia nhận "hết chỗ" (đã đo 10/10 lần). Khác biệt
duy nhất khi trình bày: SQLite khoá cả file DB, còn MySQL khoá đúng dòng loại vé
bằng `SELECT ... FOR UPDATE`. Muốn demo đúng cơ chế khoá dòng thì dùng MySQL:

```bash
# 1. Tạo database trong MySQL
mysql -u root -p
CREATE DATABASE clubevent CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
exit

# 2. Cấu hình .env
cp .env.example .env
# Sửa DB_NAME, DB_USER, DB_PASSWORD cho khớp máy mình

# 3. Migrate và nạp dữ liệu
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Tài khoản demo

Mật khẩu chung: **`demo1234`**

| Tên đăng nhập | Vai trò | Dùng để demo |
|---|---|---|
| `admin` | Admin | Quản lý tài khoản, gán role, xem nhật ký |
| `truongbtc` | Trưởng BTC | Tạo sự kiện, phân công việc, xem thống kê |
| `btc1`, `btc2` | Thành viên BTC | Nhận việc, xác nhận thanh toán, check-in |
| `thanhvien`, `thanhvien2` | Thành viên | Đăng ký vé, gửi đánh giá |

### Dữ liệu demo

| Sự kiện | Trạng thái | Dùng để demo |
|---|---|---|
| Acoustic Night #5 | Mở đăng ký, còn nhiều chỗ | Đặt vé, giới hạn 4 vé, công việc BTC |
| Workshop Guitar | Mở đăng ký, **còn đúng 1 chỗ** | **Race condition** - 2 người cùng đặt chỗ cuối |
| Minishow Tròn | Đã diễn ra | Thống kê, phản hồi, AI tóm tắt, ngân sách, giấy chứng nhận (`thanhvien` đã check-in) |
| Giao lưu Guitar liên CLB | Mở đăng ký, **hết vé** | Danh sách chờ (đã có 3 người chờ) |

Nạp lại từ đầu: `python manage.py seed_demo --reset`

---

## Tính năng chính

| Nhóm | Chức năng |
|---|---|
| Sự kiện | Máy trạng thái, loại vé, **danh mục** + lọc kết hợp, **lịch tháng**, giờ kết thúc, **tải file lịch `.ics`**, chia sẻ link |
| Vé | Đặt vé chống race condition, **mã giao dịch nhóm + VietQR** chuyển khoản, **danh sách chờ tự cấp vé**, in vé / lưu PDF, huỷ vé |
| BTC | Xác nhận thanh toán **theo nhóm** (tìm theo nội dung CK), check-in bằng **camera QR** + bảng điểm danh cập nhật 5 giây, công việc Kanban + AI gợi ý, **ngân sách thu–chi** + CSV |
| Thông báo | **Chuông trong app** + email: đặt vé, xác nhận, hết hạn, huỷ sự kiện, cấp vé từ danh sách chờ, **nhắc lịch 24h**, giao việc |
| Thành viên | Hồ sơ + **lịch sử tham gia**, **giấy chứng nhận** in A4 có QR xác thực công khai, gửi đánh giá |
| Quyền & Bảo mật | Phân quyền đa chiều `PermissionEngine` (Ban Chủ nhiệm / Cố vấn `INV-04` / Trưởng ban / Phó ban / Thành viên), Maker-Checker tài chính & kho chứng từ `PRIVATE_VAULT_ROOT`, Argon2id + fail-closed `DEBUG=False`, headers Nginx/CSP |
| KMG AI Platform | Egress Policy tập trung (`PUBLIC` lên Cloud, `INTERNAL`/`CONFIDENTIAL`/`PRIVATE_PII` chỉ Local LLM, cấm fallback từ Local sang Cloud), RAG phân cấp quyền, session re-authorization, tách biệt Eval & Fine-tune JSONL |

---

## 2. Cấu hình AI (không bắt buộc)

KMG AI mặc định trả lời bằng luật, dữ liệu CLB và Kho tri thức nên không tốn phí. Muốn dùng mô
hình chạy trên máy, đặt `AI_PROVIDER=local` (xem `docs/LOCAL_LLM_READINESS.md`).

Gemini và OpenAI có thể tính phí nên bị chặn cho tới khi chủ hệ thống bật rõ ràng trong `.env`:

```
AI_ALLOW_EXTERNAL_PROVIDERS=1
AI_PROVIDER=gemini
AI_API_KEY=<key của bạn>
AI_MODEL=gemini-3.6-flash
```

Hoặc dùng OpenAI: `AI_PROVIDER=openai`, `AI_MODEL=gpt-4o-mini`.

**Không commit file `.env` lên Git.** File `.gitignore` đã chặn sẵn.

---

## 3. Cấu trúc code

Mỗi thư mục dưới đây là một app Django hoặc một nhóm tệp. Cách đặt tên biến và chú thích xem ở
[QUY_UOC_DAT_TEN.md](docs/QUY_UOC_DAT_TEN.md).

```
config/          Cấu hình, URL gốc
core/            Phần dùng chung: biểu tượng, lệnh quản trị, dữ liệu trình diễn
accounts/        Tài khoản, vai trò, OTP, nhật ký thao tác
organization/    Ban, chức vụ, ủy quyền, duyệt thành viên, tìm kiếm, bảng việc cần làm
events/          Sự kiện, loại vé, lịch
registrations/   Đặt vé, giữ chỗ, danh sách chờ, chuyển nhượng, đối soát tiền vé, check-in
finance/         Thu chi, quyết toán, kỳ thu quỹ
operations/      Công việc của Ban, họp, tập luyện, kỷ luật
organizing/      Công việc và ngân sách theo sự kiện
programs/        Đề xuất, đào tạo, kho tài liệu mật
recruitment/     Tuyển thành viên
evaluations/     Đánh giá, vinh danh
feedback/        Phản hồi sau sự kiện
notifications/   Thông báo trong web và email
social/          Tin nhắn, bài đăng, playlist
pages/           Trang giới thiệu, tổng quan
public_portal/   Trang công khai của CLB
aiassist/        KMG AI và Music Coach
music_coach_data/  Dữ liệu nghiên cứu Music Coach
deployment/      Sao lưu, khôi phục, chạy bản trình diễn, kiểm tra tự động
trinh-dien/      Các tệp .bat bấm để chạy
templates/       Giao diện
static/          CSS, JS, ảnh; thư viện nằm trong static/vendor/, KHÔNG dùng CDN
docs/            Tài liệu, xem mục 8
```

Vì sao Bootstrap và Chart.js để trong `static/vendor/` chứ không lấy từ CDN:
wifi phòng học chập chờn là mất sạch giao diện giữa lúc demo. Để sẵn trong
dự án thì rút mạng vẫn chạy.

Kiến trúc tách 3 tầng theo MVC:

- **View** (`views.py`) chỉ nhận request và trả response.
- **Service** (`services.py`) chứa toàn bộ quy tắc nghiệp vụ.
- **Model** (`models.py`) truy cập dữ liệu và máy trạng thái.

Nhờ tách Service mà quy tắc nghiệp vụ test được bằng unit test, không cần
dựng HTTP request.

### Các file nên đọc trước khi bảo vệ

| File | Nội dung |
|---|---|
| `registrations/services.py` | Đặt vé có transaction, check-in - phần kỹ thuật quan trọng nhất |
| `accounts/permissions.py` | Phân quyền kiểm tra ở server |
| `events/models.py` | Máy trạng thái sự kiện (`ALLOWED_TRANSITIONS`) |
| `aiassist/services.py` | Gọi AI có fallback khi lỗi |
| `aiassist/chatbot.py` | Trợ lý tra cứu: nhận diện ý định, không gọi API ngoài |
| `config/settings.py` | Các quy tắc nghiệp vụ tập trung ở cuối file |

---

## 4. Kiểm thử

```bash
python manage.py check --settings=config.settings_test
python manage.py makemigrations --check --dry-run --settings=config.settings_test
python manage.py test --settings=config.settings_test                 # toàn bộ test tự động (cô lập)
python manage.py test registrations finance --settings=config.settings_test
python manage.py test aiassist --settings=config.settings_test
python manage.py evaluate_ai --with-migrate --settings=config.settings_test
python -m unittest deployment/test_backup_restore.py deployment/test_scheduler.py -v
```

Kết quả lần chạy gần nhất: [V8_TEST_MATRIX.md](docs/V8_TEST_MATRIX.md).

Test chạy hơi lâu (khoảng 2–3 phút cho toàn bộ suite) vì băm mật khẩu Argon2id/bcrypt và kiểm thử concurrency đa luồng — đây là hành vi bảo mật có chủ đích.

Mã test khớp với bảng test case trong báo cáo (`TC07-x`, `TC10-x`) để điền
RTM. Test đáng chú ý:

- `RaceConditionTests` - 2 thread cùng đặt chỗ cuối, đúng 1 người thành công.
- `CheckInTests` - 3 kết quả check-in theo đặc tả UC10.
- `UrlPermissionTests` - gõ URL không đúng quyền thì bị 403.
- `SuggestTasksFallbackTests` - AI lỗi thì hệ thống vẫn chạy.
- `AnswerTests` - trợ lý tra cứu, gồm cả test không được lộ vé của người khác.

---

## 5. Quy tắc nghiệp vụ chính

Đặt tập trung ở cuối `config/settings.py` cho dễ sửa và dễ test:

| Hằng số | Giá trị | Ý nghĩa |
|---|---|---|
| `MAX_TICKETS_PER_USER_PER_EVENT` | 4 | Tối đa 4 vé/người/sự kiện, đổi được theo từng sự kiện |
| `PAYMENT_HOLD_MINUTES` | 15 | Giữ chỗ vé có phí trong 15 phút |
| `PAYMENT_DEADLINE_HOURS` | 24 | Sau khi báo đã chuyển khoản, giữ thêm 24h để BTC đối soát |
| `WAITLIST_HOLD_MINUTES` | 120 | Người được gọi từ danh sách chờ có 120 phút |
| `TRANSFER_OFFER_HOURS` | 24 | Người nhận vé chuyển nhượng phải đồng ý trong 24h |
| `CANCEL_BEFORE_HOURS` | 24 | Huỷ vé trước giờ diễn ra 24h |
| `FEEDBACK_WINDOW_DAYS` | 7 | Gửi đánh giá trong 7 ngày sau sự kiện |

Máy trạng thái:

- **Sự kiện:** Đang chuẩn bị → Mở đăng ký → Đóng đăng ký → Đã diễn ra, hoặc → Đã huỷ
- **Vé:** Chờ thanh toán → Đã xác nhận → Đã check-in, hoặc → Đã huỷ
- **Công việc:** Chưa làm → Đang làm → Xong

---

## 6. Lệnh quản trị

```bash
python manage.py seed_demo            # nạp dữ liệu demo
python manage.py seed_demo --reset    # xoá hết rồi nạp lại
python manage.py run_periodic         # tác vụ định kỳ: huỷ vé quá hạn, dọn danh sách chờ,
                                      # nhắc lịch 24h, xoá thông báo cũ (chạy mỗi 15 phút)
python manage.py release_expired      # chỉ huỷ vé quá hạn thanh toán, trả lại chỗ
python manage.py send_reminders       # chỉ gửi nhắc lịch
python manage.py createsuperuser      # tạo tài khoản vào /admin/
python manage.py collectstatic        # gom file static, chỉ cần khi deploy
```

Khi deploy thật, đưa `run_periodic` vào cron chạy mỗi 15 phút:

```
*/15 * * * * cd /duong/dan/du-an && python manage.py run_periodic
```

> **Cảnh báo:** đổi `SECRET_KEY` sẽ làm **mọi giấy chứng nhận đã cấp mất hiệu
> lực xác thực** (mã xác thực là chữ ký theo khoá này). Không đổi khoá tuỳ tiện.

---

## 7. Phân công và quy ước Git

| Người | Phụ trách |
|---|---|
| Trần Đình Vũ (leader) | PM, SRS, review PR, deploy; `aiassist/` (trợ lý AI); thanh toán VietQR + webhook SePay |
| Trần Quốc Huy | `accounts/`: tài khoản, phân quyền, quên mật khẩu, nhật ký thao tác; rà soát bảo mật |
| Trần Xuân Tiến | `events/`: sự kiện, loại vé, danh mục, lịch tháng, file .ics, giấy chứng nhận |
| Trần Văn Tùng | `registrations/`: đặt vé chống race condition, huỷ vé, danh sách chờ, check-in |
| Hoàng Mạnh Cường | `organizing/`, `feedback/`, `notifications/`: giao việc, ngân sách, phản hồi, thông báo |
| Nguyễn Văn Nam | `templates/`, `static/`: giao diện, điện thoại, chế độ tối; bảng test case, seed data |

Mỗi người viết test cho module mình phụ trách.

Quy ước:

- Nhánh `main` luôn phải chạy được. Không push thẳng vào `main`.
- Code trên nhánh `feature/<tên-chức-năng>`, merge qua Pull Request, cần 1
  người review.
- Comment và biến trong hàm viết bằng tiếng Việt, xem `docs/QUY_UOC_DAT_TEN.md`.
- Đổi model thì phải chạy `makemigrations` và commit cả file migration.

---

## 8. Tài liệu

| Cần gì | Đọc ở đâu |
|---|---|
| Kiến trúc, use case, UML, CSDL, phân quyền, API | [docs/v800](docs/v800/README.md) |
| Kịch bản trình diễn, câu hỏi phản biện, phương án dự phòng | `docs/v800/demo` |
| Yêu cầu, quyết định, tiến độ, vướng mắc của V8 | `docs/REQUIREMENTS_TRACEABILITY_MATRIX.csv`, `docs/V8_DECISION_LOG.md`, `docs/V8_PROGRESS.md`, `docs/V8_BLOCKERS.md` |
| Script SQL và truy vấn theo dõi quỹ | [docs/sql](docs/sql/README.md) |
| Ôn bảo vệ, bảng test case | `docs/giai-thich-code.md`, `docs/bang-test-case.md` |
| Khai báo sử dụng AI | `docs/khai-bao-su-dung-ai.md` |
| Đưa lên máy chủ thật, sao lưu và khôi phục | `docs/huong-dan-deploy.md`, `docs/deployment/DEPLOYMENT_AND_BACKUP.md`, `docs/BACKUP_RESTORE_GUIDE.md` |
| Hướng dẫn người dùng, quản trị, nhập dữ liệu | `docs/USER_GUIDE.md`, `docs/ADMIN_HANDBOOK.md`, `docs/IMPORT_GUIDE.md` |

Tài liệu của các bản trước V8 đã gỡ khỏi nhánh này. Xem lại bằng `git show e8f77b2:<đường dẫn>`.
