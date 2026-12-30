<!-- Tệp sinh tự động bởi deployment/v800/docgen.py. Sửa mã nguồn rồi chạy lại, không sửa tay. -->

# Từ điển dữ liệu

119 bảng nghiệp vụ, chia theo 11 miền. Bảng của Django (phiên, quyền admin, lịch sử migration) không liệt kê. PK: khoá chính. FK: khoá ngoại. UQ: duy nhất. IX: có chỉ mục.

- [Tài khoản và phiên đăng nhập](#tài-khoản-và-phiên-đăng-nhập)
- [Tổ chức, chức vụ và quyền](#tổ-chức-chức-vụ-và-quyền)
- [Tuyển thành viên](#tuyển-thành-viên)
- [Sự kiện, vé, thanh toán và phản hồi](#sự-kiện-vé-thanh-toán-và-phản-hồi)
- [Công việc và sự kiện nội bộ](#công-việc-và-sự-kiện-nội-bộ)
- [Tài chính](#tài-chính)
- [Tài liệu, đề xuất và đào tạo](#tài-liệu-đề-xuất-và-đào-tạo)
- [Cộng đồng, nhắn tin và âm nhạc](#cộng-đồng-nhắn-tin-và-âm-nhạc)
- [Đánh giá và vinh danh](#đánh-giá-và-vinh-danh)
- [KMG AI](#kmg-ai)
- [Dữ liệu nghiên cứu Music Coach](#dữ-liệu-nghiên-cứu-music-coach)

## Tài khoản và phiên đăng nhập

### accounts_user

**Người dùng** (`accounts.User`). Người dùng hệ thống. Hỗ trợ đăng ký & đăng nhập qua Email, Số điện thoại hoặc Username.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| password | Char(128) |  | không | Mật khẩu |
| last_login | DateTime |  | có | Lần cuối đăng nhập |
| is_superuser | Boolean |  | không | trạng thái superuser. Định rằng người dùng này có tất cả các quyền mà không gán cho họ một cách cụ thể. |
| username | Char(150) | UQ | không | Tên đăng nhập. Yêu cầu. 150 ký tự hoặc ít hơn. Chỉ là chữ cái, chữ số và @/./+/-/_. |
| first_name | Char(150) |  | có | Tên |
| last_name | Char(150) |  | có | Họ |
| email | Email(254) |  | có | địa chỉ email |
| is_staff | Boolean |  | không | tình trạng nhân viên. Chỉ định người dùng nào được phép truy cập vào trang admin. |
| is_active | Boolean |  | không | Kích hoạt. Chỉ định xem người dùng này phải được coi là đang hoạt động. Bạn nên bỏ chọn này thay vì xóa tài khoản. |
| date_joined | DateTime |  | không | Ngày tham gia |
| affiliation | Char(6) |  | không | Đối tượng Giá trị: KMA, OTHER, PUBLIC. |
| mssv | Char(20) | UQ | có | MSSV |
| school | Char(120) |  | có | Trường / đơn vị |
| full_name | Char(120) |  | có | Họ tên |
| display_name | Char(120) |  | có | Tên hiển thị |
| phone | Char(20) |  | có | Số điện thoại |
| normalized_phone | Char(24) | UQ | có | Số điện thoại chuẩn hoá |
| normalized_email | Char(254) | UQ | có | Email chuẩn hoá |
| email_canonical | Char(254) | IX | có | Email dạng chuẩn |
| role | Char(10) |  | không | Vai trò sự kiện (BTC) Giá trị: GUEST, MEMBER, STAFF, LEAD, ADMIN. |
| account_status | Char(16) | IX | không | Trạng thái tài khoản Giá trị: UNVERIFIED, ACTIVE, LOCKED. |
| email_verified_at | DateTime |  | có | Xác minh email lúc |
| phone_verified_at | DateTime |  | có | Xác minh SĐT lúc |
| authz_version | PositiveInteger |  | không | Phiên bản phân quyền |
| avatar | Image(100) |  | có | Ảnh đại diện |
| is_locked | Boolean |  | không | Bị khoá |
| created_at | DateTime |  | có | Ngày tạo |
| groups | ↔ auth_group | FK | có | Các nhóm (bảng nối accounts_user_groups) |
| user_permissions | ↔ auth_permission | FK | có | quyền của người sử dụng (bảng nối accounts_user_user_permissions) |

### accounts_userprofile

**Hồ sơ mở rộng** (`accounts.UserProfile`). Hồ sơ cá nhân mở rộng & kiểm soát quyền riêng tư PII (Data Privacy).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK, UQ | không | Người dùng |
| stage_name | Char(80) |  | có | Nghệ danh sân khấu |
| bio | Text(1000) |  | có | Giới thiệu bản thân |
| faculty | Char(120) |  | có | Khoa / Viện |
| cohort | Char(40) |  | có | Khoá / Niên khoá |
| date_of_birth | Date |  | có | Ngày sinh |
| social_url | URL(200) |  | có | Liên kết mạng xã hội / Portfolio |
| privacy_show_phone | Boolean |  | không | Cho thành viên CLB xem SĐT |
| privacy_show_email | Boolean |  | không | Cho thành viên CLB xem Email |
| privacy_show_dob | Boolean |  | không | Cho thành viên CLB xem Ngày sinh |
| updated_at | DateTime |  | có | Cập nhật lúc |

### accounts_usersession

**Phiên thiết bị** (`accounts.UserSession`). Quản lý phiên đăng nhập theo thiết bị & hỗ trợ đăng xuất từ xa.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Người dùng |
| session_key | Char(64) | IX | không | Khoá phiên |
| device_label | Char(160) |  | có | Thiết bị / Trình duyệt |
| ip_address | Char(64) |  | có | Địa chỉ IP |
| user_agent | Char(255) |  | có | User-Agent |
| created_at | DateTime |  | có | Đăng nhập lúc |
| last_seen_at | DateTime |  | không | Hoạt động cuối |
| revoked_at | DateTime |  | có | Thu hồi lúc |
| revoked_reason | Char(160) |  | có | Lý do thu hồi |

### accounts_emailverificationtoken

**Token xác minh email** (`accounts.EmailVerificationToken`). Mã xác minh địa chỉ email có thời hạn và chỉ dùng một lần.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Người dùng |
| email | Email(254) |  | không | Email xác minh |
| token_hash | Char(64) | UQ | không | Mã băm token |
| expires_at | DateTime |  | không | Hết hạn lúc |
| used_at | DateTime |  | có | Đã xác minh lúc |
| created_at | DateTime |  | có | Tạo lúc |

### accounts_emailotp

**Mã OTP email** (`accounts.EmailOTP`). F1.7 - Mã OTP 6 số gửi qua email để xác minh tài khoản Khách.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Người dùng |
| code_hash | Char(64) |  | không | Mã (đã băm) |
| attempts | PositiveSmallInteger |  | không | Số lần nhập sai |
| created_at | DateTime | IX | có | Gửi lúc |
| used_at | DateTime |  | có | Dùng lúc |

### accounts_otpverificationchallenge

**Mã xác minh OTP** (`accounts.OTPVerificationChallenge`). Mã xác minh OTP 6 chữ số qua Email hoặc SMS: - Chỉ lưu mã băm HMAC-SHA256 (`code_hash`), tuyệt đối không lưu mã OTP thô. - Giới hạn số lần nhập sai (`attempts` / `max_attempts`) chống brute-force 6 chữ số. - Xác minh thành công chỉ kích hoạt tài khoản kỹ thuật (`AccountStatus.ACTIVE`), giữ nguyên chế độ mặc định là Khách (`club_status == 'GUEST'`) cho đến khi được Chủ nhiệm / Phó chủ nhiệm nâng role & phân Ban (hoặc Admin Server bổ nhiệm lãnh đạo).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Người dùng |
| channel | Char(10) | IX | không | Kênh nhận OTP Giá trị: EMAIL, SMS. |
| destination | Char(254) |  | không | Đích nhận (Email/SĐT) |
| code_hash | Char(64) |  | không | Mã băm OTP (HMAC-SHA256) |
| attempts | PositiveSmallInteger |  | không | Số lần nhập sai |
| max_attempts | PositiveSmallInteger |  | không | Số lần thử tối đa |
| expires_at | DateTime |  | không | Hết hạn lúc |
| used_at | DateTime |  | có | Đã sử dụng lúc |
| invalidated_at | DateTime |  | có | Đã vô hiệu hoá lúc |
| created_at | DateTime |  | có | Tạo lúc |

### accounts_accountstatushistory

**Lịch sử trạng thái tài khoản** (`accounts.AccountStatusHistory`). Lịch sử thay đổi trạng thái tài khoản kỹ thuật (bất biến).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Người dùng |
| old_status | Char(16) |  | có | Trạng thái cũ |
| new_status | Char(16) |  | không | Trạng thái mới |
| changed_by_id | → accounts_user | FK | có | Người thực hiện |
| reason | Char(255) |  | có | Lý do |
| created_at | DateTime |  | có | Thời gian |

### accounts_auditlog

**Nhật ký thao tác** (`accounts.AuditLog`). F0.2 - Nhật ký thao tác quản trị & kiểm toán bảo mật.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | có | Người thực hiện |
| action | Char(80) | IX | không | Hành động |
| target | Char(200) |  | có | Đối tượng |
| note | Char(255) |  | có | Ghi chú |
| ip_address | Char(64) |  | có | Địa chỉ IP |
| metadata | JSON |  | có | Chi tiết kiểm toán |
| created_at | DateTime | IX | có | Thời gian |

## Tổ chức, chức vụ và quyền

### organization_department

**Ban trực thuộc** (`organization.Department`). Một Ban chuyên môn/chức năng trực thuộc CLB KMG.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | Mã Ban |
| name | Char(120) |  | không | Tên Ban |
| slug | Slug(80) | UQ, IX | không | Slug đường dẫn |
| short_description | Char(255) |  | có | Mô tả ngắn |
| description | Text |  | có | Giới thiệu chi tiết |
| icon | Char(60) |  | không | Biểu tượng Bootstrap |
| is_demo | Boolean |  | không | Đang giai đoạn Demo. Ví dụ: Ban Kỹ thuật đang vận hành thử nghiệm. |
| is_active | Boolean |  | không | Đang hoạt động |
| custom_categories | JSON |  | có | Danh mục tuỳ biến theo Ban. Cho phép mỗi Ban mở rộng phân loại hoạt động/tài liệu mà không cần sửa code. |
| display_order | PositiveSmallInteger |  | không | Thứ tự hiển thị |
| created_at | DateTime |  | có | Tạo lúc |

### organization_clubmembership

**Hồ sơ Thành viên CLB** (`organization.ClubMembership`). Tư cách thành viên cấp CLB (độc lập với trạng thái tài khoản kỹ thuật `AccountStatus`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK, UQ | không | Thành viên |
| member_code | Char(24) | UQ | không | Mã thành viên (Member ID) |
| status | Char(16) | IX | không | Trạng thái tại CLB Giá trị: PENDING, ACTIVE, SUSPENDED, ALUMNI, LEFT. |
| standing | Char(12) |  | có | Phân loại Giá trị: LEAVE, DISCIPLINE, EXPELLED. |
| joined_at | Date |  | không | Ngày gia nhập |
| left_at | Date |  | có | Ngày rời CLB |
| suspended_until | DateTime |  | có | Tạm khoá đến |
| suspended_reason | Char(255) |  | có | Lý do tạm khoá |
| primary_department_id | → organization_department | FK | có | Ban chính. Mỗi thành viên có một Ban chính; các Ban còn lại là Ban kiêm nhiệm. |
| is_featured | Boolean |  | không | Thành viên tiêu biểu (Trang chủ) |
| featured_title | Char(120) |  | có | Danh hiệu vinh danh |
| approved_by_id | → accounts_user | FK | có | Người duyệt gia nhập |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### organization_departmentmembership

**Thành viên thuộc Ban** (`organization.DepartmentMembership`). Quan hệ M-N: Một thành viên có thể thuộc đồng thời một hoặc nhiều Ban.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Thành viên |
| department_id | → organization_department | FK | không | Ban |
| status | Char(16) | IX | không | Trạng thái trong Ban Giá trị: PENDING, ACTIVE, SUSPENDED, TRANSFERRED, LEFT. |
| joined_at | Date |  | không | Ngày vào Ban |
| left_at | Date |  | có | Ngày rời Ban |
| note | Char(255) |  | có | Ghi chú |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_dept_membership_user_dept`.

### organization_membershipapplication

**Đơn ứng tuyển CLB** (`organization.MembershipApplication`). Đơn đăng ký gia nhập CLB từ tài khoản Guest (`WF01`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Ứng viên |
| primary_department_id | → organization_department | FK | không | Ban nguyện vọng 1 |
| secondary_department_id | → organization_department | FK | có | Ban nguyện vọng 2 (tuỳ chọn) |
| declared_skills_text | Char(255) |  | có | Năng khiếu / Kỹ năng tự giới thiệu |
| motivation | Text(1500) |  | không | Lý do & mong muốn gia nhập KMG |
| portfolio_url | URL(200) |  | có | Link Demo / Video / Portfolio |
| status | Char(16) | IX | không | Trạng thái xét duyệt Giá trị: SUBMITTED, DEPT_SCREENED, APPROVED, REJECTED. |
| screening_note | Char(255) |  | có | Nhận xét sơ duyệt của Ban |
| screened_by_id | → accounts_user | FK | có | screened by |
| screened_at | DateTime |  | có | screened at |
| reviewed_by_id | → accounts_user | FK | có | reviewed by |
| reviewed_at | DateTime |  | có | reviewed at |
| decision_note | Char(255) |  | có | Phản hồi quyết định cuối |
| created_at | DateTime |  | có | Nộp lúc |

### organization_position

**Danh mục Chức vụ** (`organization.Position`). Danh mục chức vụ chính thức trong cơ cấu KMG.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | Mã chức vụ Giá trị: CHAIRMAN, VICE_CHAIRMAN, ADVISOR, DEPT_HEAD, DEPUTY_HEAD, CORE_MEMBER. |
| name | Char(80) |  | không | Tên chức vụ |
| scope_type | Char(16) |  | không | Cấp phạm vi chuẩn Giá trị: CLUB, DEPARTMENT, EVENT. |
| is_officer | Boolean |  | không | Là cán bộ điều hành |
| is_singleton | Boolean |  | không | Đơn nhiệm trong phạm vi. True đối với Chủ nhiệm (1 người/CLB) và Trưởng ban (1 người/Ban). |
| is_read_only | Boolean |  | không | Chế độ Giám sát Read-Only. Áp dụng quyền chỉ xem cho Cố vấn. |
| rank_order | PositiveSmallInteger |  | không | Thứ bậc hiển thị |

### organization_appointment

**Quyết định Bổ nhiệm** (`organization.Appointment`). Quyết định bổ nhiệm chức vụ gắn với phạm vi & nhiệm kỳ cụ thể.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Cán bộ được bổ nhiệm |
| position_id | → organization_position | FK | không | Chức vụ |
| scope_type | Char(16) |  | không | Phạm vi Giá trị: CLUB, DEPARTMENT, EVENT. |
| department_id | → organization_department | FK | có | Ban phụ trách |
| event_id | → events_event | FK | có | Sự kiện phụ trách |
| title_note | Char(120) |  | có | Ghi chú chức danh / mảng |
| term_label | Char(40) |  | không | Nhiệm kỳ |
| started_at | DateTime |  | không | Hiệu lực từ |
| ends_at | DateTime |  | có | Dự kiến kết thúc |
| ended_at | DateTime |  | có | Kết thúc thực tế |
| ended_reason | Char(255) |  | có | Lý do kết thúc |
| is_active | Boolean | IX | không | Đang đương nhiệm |
| singleton_active_key | Char(120) | UQ | có | Khoá đơn nhiệm đương nhiệm |
| appointed_by_id | → accounts_user | FK | có | Người bổ nhiệm |
| revoked_by_id | → accounts_user | FK | có | Người miễn nhiệm |
| created_at | DateTime |  | có | created at |

### organization_memberlifecycleevent

**Lịch sử Vòng đời Thành viên** (`organization.MemberLifecycleEvent`). Sổ cái bất biến (Append-only Ledger) lưu toàn bộ lịch sử thành viên (Chỉ thị 3.2).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Thành viên |
| event_type | Char(24) | IX | không | Loại sự kiện vòng đời |
| department_id | → organization_department | FK | có | Ban liên quan |
| actor_id | → accounts_user | FK | có | Người ra quyết định |
| title | Char(200) |  | không | Tiêu đề mốc lịch sử |
| note | Char(255) |  | có | Chi tiết / Lý do |
| metadata | JSON |  | có | Dữ liệu đối chiếu |
| created_at | DateTime | IX | có | Thời điểm ghi nhận |

### organization_skillcategory

**Nhóm Kỹ năng** (`organization.SkillCategory`). Nhóm kỹ năng nghệ thuật / chuyên môn / kỹ thuật / truyền thông.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | Mã nhóm |
| name | Char(80) |  | không | Tên nhóm kỹ năng |
| department_id | → organization_department | FK | có | Ban chủ quản gợi ý |
| display_order | PositiveSmallInteger |  | không | display order |

### organization_skill

**Kỹ năng** (`organization.Skill`). Một kỹ năng cụ thể (Guitar, Vocal, Piano, Drums, Sound Mixing, Media Design...).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| category_id | → organization_skillcategory | FK | không | Nhóm kỹ năng |
| code | Char(40) | UQ | không | Mã kỹ năng |
| name | Char(80) |  | không | Tên kỹ năng |
| description | Char(200) |  | có | Mô tả |
| is_active | Boolean |  | không | is active |

### organization_userskill

**Kỹ năng Thành viên** (`organization.UserSkill`). Hồ sơ kỹ năng của từng thành viên.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Thành viên |
| skill_id | → organization_skill | FK | không | Kỹ năng |
| proficiency | Char(16) |  | không | Mức độ thành thạo Giá trị: BEGINNER, INTERMEDIATE, ADVANCED, MASTER. |
| verification_status | Char(16) | IX | không | Trạng thái xác minh Giá trị: SELF_DECLARED, VERIFIED, REJECTED. |
| experience_note | Char(255) |  | có | Kinh nghiệm / Nhạc cụ sở hữu |
| evidence_url | URL(200) |  | có | Link Video / Bản thu minh chứng |
| verified_by_id | → accounts_user | FK | có | Người xác minh |
| verified_at | DateTime |  | có | Xác minh lúc |
| review_note | Char(255) |  | có | Nhận xét chuyên môn |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_user_skill_pair`.

### organization_permission

**Mã Quyền hệ thống** (`organization.Permission`). Mã quyền nguyên tử theo Ma trận Phân quyền Chuẩn `D04 v1.1`.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(64) | UQ | không | Mã quyền |
| name | Char(140) |  | không | Tên quyền |
| module | Char(40) | IX | không | Phân hệ |
| scope_type | Char(16) |  | không | Phạm vi áp dụng Giá trị: CLUB, DEPARTMENT, EVENT. |
| is_mutation | Boolean |  | không | Là quyền thay đổi dữ liệu / phê duyệt. Đánh dấu với quyền thêm, sửa, duyệt hoặc xóa. Cố vấn không được thực hiện các thao tác này. |

### organization_positionpermission

**Quyền mặc định theo Chức vụ** (`organization.PositionPermission`). Quyền mặc định gắn với từng chức vụ (`Position`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| position_id | → organization_position | FK | không | position |
| permission_id | → organization_permission | FK | không | permission |

Ràng buộc: `uniq_position_permission`.

### organization_permissiongrant

**Ủy quyền Chức năng** (`organization.PermissionGrant`). Bản ghi ủy quyền động / tạm thời gắn với nhiệm kỳ (`bound_appointment`) và thời hạn.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| grantee_id | → accounts_user | FK | không | Người nhận ủy quyền |
| bound_appointment_id | → organization_appointment | FK | không | Gắn với quyết định bổ nhiệm |
| bundle_code | Char(40) |  | không | Gói ủy quyền / Mảng phụ trách |
| scope_type | Char(16) |  | không | Phạm vi Giá trị: CLUB, DEPARTMENT, EVENT. |
| department_id | → organization_department | FK | có | Phạm vi Ban |
| reason | Char(255) |  | không | Lý do / Văn bản phân công |
| starts_at | DateTime |  | không | Hiệu lực từ |
| expires_at | DateTime |  | có | Hết hạn lúc |
| is_active | Boolean | IX | không | Đang hiệu lực |
| granted_by_id | → accounts_user | FK | có | Người cấp quyền |
| revoked_at | DateTime |  | có | Thu hồi lúc |
| revoked_by_id | → accounts_user | FK | có | Người thu hồi |
| created_at | DateTime |  | có | created at |
| custom_permissions | ↔ organization_permission | FK | có | Quyền lẻ bổ sung (bảng nối organization_permissiongrant_custom_permissions) |

### organization_resourceaccessrule

**Quy tắc truy cập tài nguyên** (`organization.ResourceAccessRule`). Danh sách kiểm soát truy cập cấp từng tài nguyên (Resource-level ACL — Chỉ thị 3.4).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| resource_type | Char(40) |  | không | Loại tài nguyên |
| resource_code | Char(80) | UQ | không | Mã định danh tài nguyên |
| title | Char(200) |  | không | Tên tài nguyên |
| department_id | → organization_department | FK | có | Ban sở hữu |
| classification | Char(28) |  | không | Mức phân loại bảo mật Giá trị: PUBLIC_CLUB, DEPARTMENT_INTERNAL, RESTRICTED_ACL, EXECUTIVE_CONFIDENTIAL. |
| recommended_skill_id | → organization_skill | FK | có | Kỹ năng gợi ý (chỉ dùng để lọc, KHÔNG cấp quyền) |
| created_by_id | → accounts_user | FK | có | created by |
| created_at | DateTime |  | có | created at |
| allowed_users | ↔ accounts_user | FK | có | Thành viên được cấp quyền đích danh (bảng nối organization_resourceaccessrule_allowed_users) |
| allowed_positions | ↔ organization_position | FK | có | Chức vụ được phép truy cập (bảng nối organization_resourceaccessrule_allowed_positions) |

### organization_policyversion

**Phiên bản Chính sách CLB** (`organization.PolicyVersion`). Cấu hình chính sách vận hành CLB có đánh phiên bản (Quyết định A3 & Ngưỡng kỷ luật).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| policy_key | Char(64) | IX | không | Mã chính sách |
| version_number | PositiveInteger |  | không | Phiên bản |
| title | Char(160) |  | không | Tên chính sách |
| config | JSON |  | không | Tham số cấu hình |
| is_current | Boolean | IX | không | Đang áp dụng |
| effective_from | DateTime |  | không | Hiệu lực từ |
| approved_by_id | → accounts_user | FK | có | approved by |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_policy_key_version`.

### organization_departmenttransferrequest

**Yêu cầu chuyển Ban** (`organization.DepartmentTransferRequest`). Yêu cầu đổi Ban chính do thành viên gửi, đi qua Ban cũ, Ban mới và Ban Chủ nhiệm.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| member_id | → accounts_user | FK | không | Thành viên |
| from_department_id | → organization_department | FK | không | Ban cũ |
| to_department_id | → organization_department | FK | không | Ban mới |
| keep_old | Boolean |  | không | Giữ Ban cũ là Ban kiêm nhiệm |
| reason | Char(500) |  | không | Lý do |
| status | Char(12) | IX | không | Trạng thái Giá trị: SUBMITTED, RELEASED, ACCEPTED, APPROVED, REJECTED, WITHDRAWN. |
| released_by_id | → accounts_user | FK | có | Người xác nhận bàn giao |
| released_at | DateTime |  | có | released at |
| released_note | Char(255) |  | có | Ghi chú bàn giao |
| accepted_by_id | → accounts_user | FK | có | Người tiếp nhận |
| accepted_at | DateTime |  | có | accepted at |
| accepted_note | Char(255) |  | có | Ghi chú tiếp nhận |
| decided_by_id | → accounts_user | FK | có | Người quyết định |
| decided_at | DateTime |  | có | decided at |
| decided_note | Char(255) |  | có | Ghi chú quyết định |
| created_at | DateTime |  | có | Gửi lúc |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `transfer_departments_differ`.

## Tuyển thành viên

### recruitment_recruitmentround

**Đợt tuyển** (`recruitment.RecruitmentRound`). Một đợt tuyển (vd: Tuyển thành viên học kỳ 1). Chỉ nhận đơn trong thời gian mở.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| name | Char(120) |  | không | Tên đợt tuyển |
| description | Text |  | có | Thông tin đợt tuyển. Yêu cầu, lịch casting/phỏng vấn, quyền lợi… Hiện trên trang Tuyển thành viên. |
| opens_at | DateTime |  | không | Mở nhận đơn |
| closes_at | DateTime |  | không | Hạn nộp đơn |
| created_by_id | → accounts_user | FK | có | created by |
| created_at | DateTime |  | có | created at |
| departments | ↔ organizing_department | FK | có | Ban nhận đơn (bảng nối recruitment_recruitmentround_departments) |

### recruitment_application

**Đơn ứng tuyển** (`recruitment.Application`). Đơn ứng tuyển của một Khách vào một Ban, trong một đợt tuyển.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| round_id | → recruitment_recruitmentround | FK | không | Đợt tuyển |
| user_id | → accounts_user | FK | không | Ứng viên |
| department_id | → organizing_department | FK | có | Ban mong muốn |
| strengths | Char(200) |  | không | Nhạc cụ / thế mạnh. Vd: Guitar đệm hát, Vocal; hoặc Thiết kế, Chụp ảnh, Dẫn chương trình |
| level | Char(6) |  | không | Trình độ Giá trị: NEW, BASIC, GOOD, STAGE. |
| portfolio_url | URL(200) |  | có | Link video / sản phẩm. Không bắt buộc: video cover, SoundCloud, Behance, Drive… |
| motivation | Text(1000) |  | không | Vì sao bạn muốn tham gia? |
| status | Char(10) | IX | không | Trạng thái Giá trị: PENDING, NEED_INFO, INTERVIEW, RESERVE, ACCEPTED, REJECTED, WITHDRAWN. |
| second_department_id | → organizing_department | FK | có | Ban nguyện vọng 2 |
| casting_absences | PositiveSmallInteger |  | không | Số lần vắng casting |
| interview_at | DateTime |  | có | Lịch casting / phỏng vấn |
| review_note | Char(255) |  | có | Lời nhắn cho ứng viên. Ứng viên sẽ đọc được: địa điểm casting, cần chuẩn bị gì… |
| reviewer_id | → accounts_user | FK | có | Người duyệt |
| reviewed_at | DateTime |  | có | Duyệt lúc |
| created_at | DateTime |  | có | Nộp lúc |

Ràng buộc: `uniq_application_per_round`.

### recruitment_castingscore

**Phiếu chấm casting** (`recruitment.CastingScore`). Phiếu chấm casting của một giám khảo, lưu kèm bộ tiêu chí đã dùng.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| application_id | → recruitment_application | FK | không | Đơn |
| department_id | → organizing_department | FK | có | Ban chấm |
| judge_id | → accounts_user | FK | không | Giám khảo |
| rubric | JSON |  | không | Bộ tiêu chí |
| marks | JSON |  | không | Điểm từng tiêu chí |
| total | Decimal(4,1) |  | không | Tổng điểm /100 |
| comment | Char(500) |  | có | Nhận xét |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_casting_score_judge`.

## Sự kiện, vé, thanh toán và phản hồi

### events_event

**Sự kiện** (`events.Event`). Một sự kiện của CLB.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| name | Char(200) |  | không | Tên sự kiện |
| description | Text |  | có | Mô tả |
| location | Char(200) |  | không | Địa điểm |
| category | Char(10) | IX | không | Danh mục Giá trị: MUSIC, ACADEMIC, VOLUNTEER, SPORT, SOCIAL, OTHER. |
| starts_at | DateTime |  | không | Thời gian diễn ra |
| ends_at | DateTime |  | có | Thời gian kết thúc |
| register_deadline | DateTime |  | không | Hạn đăng ký |
| capacity | PositiveInteger |  | không | Sức chứa |
| budget | PositiveInteger |  | không | Ngân sách dự kiến (VNĐ). Để 0 nếu chưa lập ngân sách. |
| cover | Image(100) |  | có | Ảnh bìa |
| status | Char(10) |  | không | Trạng thái Giá trị: DRAFT, OPEN, CLOSED, DONE, CANCELLED. |
| visibility | Char(12) | IX | không | Phạm vi hiển thị Giá trị: PUBLIC, INTERNAL. |
| created_by_id | → accounts_user | FK | có | Người tạo |
| reminder_sent_at | DateTime |  | có | Đã nhắc lịch lúc |
| require_id_check | Boolean |  | không | Vé ghi danh - đối chiếu giấy tờ khi check-in. Nên bật cho show đông, dễ bị phe vé. Người tham gia phải mang thẻ sinh viên hoặc CCCD trùng tên trên vé. |
| max_tickets_per_user | PositiveSmallInteger |  | có | Số vé tối đa mỗi người. Để trống thì dùng mức chung của CLB. |
| payment_hold_minutes | PositiveSmallInteger |  | có | Thời gian giữ vé chờ thanh toán (phút). Để trống thì dùng mức chung của CLB. |
| created_at | DateTime |  | có | created at |

### events_tickettype

**Loại vé** (`events.TicketType`). F2.2 - Loại vé của một sự kiện. Giá 0 nghĩa là vé miễn phí.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK | không | Sự kiện |
| name | Char(100) |  | không | Tên loại vé |
| price | PositiveInteger |  | không | Giá (VNĐ) |
| quota | PositiveInteger |  | không | Số lượng |
| sold | PositiveInteger |  | không | Đã bán |

### events_eventstaff

**Phân công BTC sự kiện** (`events.EventStaff`). Phân công BTC cho đúng một sự kiện, không kèm quyền ở sự kiện khác.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK | không | Sự kiện |
| user_id | → accounts_user | FK | không | Người phụ trách |
| duty | Char(10) |  | không | Nhiệm vụ Giá trị: MANAGER, CHECKIN, PAYMENT. |
| assigned_by_id | → accounts_user | FK | có | Người phân công |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_event_staff_duty`.

### registrations_ticket

**Vé** (`registrations.Ticket`). Một vé / một suất đăng ký tham gia.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(12) | UQ, IX | không | Mã vé |
| event_id | → events_event | FK | không | Sự kiện |
| ticket_type_id | → events_tickettype | FK | không | Loại vé |
| user_id | → accounts_user | FK | không | Người đăng ký |
| status | Char(11) |  | không | Trạng thái Giá trị: PENDING, CONFIRMED, CHECKED_IN, CANCELLED. |
| booking_ref | Char(8) | IX | có | Mã giao dịch |
| price | PositiveInteger |  | không | Giá lúc đặt (VNĐ) |
| created_at | DateTime |  | có | Ngày đặt |
| hold_until | DateTime | IX | có | Giữ chỗ đến |
| payment_claimed_at | DateTime |  | có | Người mua báo đã chuyển khoản lúc |
| confirmed_at | DateTime |  | có | Xác nhận lúc |
| checked_in_at | DateTime |  | có | Check-in lúc |
| checked_in_by_id | → accounts_user | FK | có | Người check-in |

### registrations_waitlistentry

**Lượt chờ** (`registrations.WaitlistEntry`). F4.8 - Một lượt chờ = 1 vé.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| ticket_type_id | → events_tickettype | FK | không | Loại vé |
| user_id | → accounts_user | FK | không | Người chờ |
| status | Char(10) |  | không | Trạng thái Giá trị: WAITING, PROMOTED, SKIPPED, CANCELLED, EXPIRED. |
| ticket_id | → registrations_ticket | FK, UQ | có | Vé được cấp |
| note | Char(255) |  | có | Ghi chú |
| created_at | DateTime | IX | có | Vào hàng lúc |
| resolved_at | DateTime |  | có | Kết thúc lúc |

### registrations_tickettransfer

**Chuyển nhượng vé** (`registrations.TicketTransfer`). F4.10 - Lời mời và lịch sử chuyển nhượng vé.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| ticket_id | → registrations_ticket | FK | không | Vé |
| from_user_id | → accounts_user | FK | không | Người chuyển |
| to_user_id | → accounts_user | FK | không | Người nhận |
| status | Char(10) | IX | không | Trạng thái Giá trị: PENDING, ACCEPTED, DECLINED, CANCELLED, EXPIRED. |
| expires_at | DateTime |  | có | Hạn trả lời |
| responded_at | DateTime |  | có | Trả lời lúc |
| old_code | Char(12) | IX | không | Mã vé cũ |
| created_at | DateTime |  | có | Chuyển lúc |

### registrations_paymentrecord

**Khoản tiền vé** (`registrations.PaymentRecord`). Một khoản tiền vào, kể cả khoản không khớp vé nào. Không xoá, chỉ đổi trạng thái đối soát.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| booking_ref | Char(8) | IX | có | Mã giao dịch |
| event_id | → events_event | FK | có | Sự kiện |
| user_id | → accounts_user | FK | có | Người mua |
| external_id | Char(64) | UQ | có | Mã giao dịch ngân hàng |
| amount | PositiveInteger |  | không | Số tiền nhận (VNĐ) |
| expected | PositiveInteger |  | không | Số tiền cần (VNĐ) |
| content | Char(160) |  | có | Nội dung chuyển khoản |
| state | Char(10) | IX | không | Đối soát Giá trị: MATCHED, UNDERPAID, OVERPAID, DUPLICATE, LATE, UNMATCHED, RESOLVED. |
| recorded_by_id | → accounts_user | FK | có | Người xác nhận |
| resolved_by_id | → accounts_user | FK | có | Người xử lý |
| note | Char(255) |  | có | Ghi chú xử lý |
| received_at | DateTime |  | không | Nhận lúc |
| resolved_at | DateTime |  | có | Xử lý lúc |

### registrations_refundrequest

**Yêu cầu hoàn tiền** (`registrations.RefundRequest`). Yêu cầu hoàn tiền: kiểm tra, duyệt độc lập, rồi ghi nhận việc chuyển tiền thủ công.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| ticket_id | → registrations_ticket | FK, UQ | có | Vé |
| payment_id | → registrations_paymentrecord | FK, UQ | có | Khoản tiền |
| event_id | → events_event | FK | có | Sự kiện |
| user_id | → accounts_user | FK | có | Người nhận |
| amount | PositiveInteger |  | không | Số tiền hoàn (VNĐ) |
| reason | Char(8) |  | không | Lý do Giá trị: BUYER, EVENT, EXCESS. |
| status | Char(10) | IX | không | Trạng thái Giá trị: REQUESTED, CHECKED, APPROVED, DONE, REJECTED. |
| checked_by_id | → accounts_user | FK | có | Người kiểm tra |
| approved_by_id | → accounts_user | FK | có | Người duyệt |
| executed_by_id | → accounts_user | FK | có | Người chuyển tiền |
| transfer_reference | Char(64) |  | có | Mã giao dịch chuyển hoàn |
| note | Char(255) |  | có | Ghi chú |
| created_at | DateTime |  | có | Yêu cầu lúc |
| updated_at | DateTime |  | có | updated at |
| executed_at | DateTime |  | có | Chuyển lúc |

### feedback_feedback

**Phản hồi** (`feedback.Feedback`). Một đánh giá của người tham gia.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK | không | Sự kiện |
| user_id | → accounts_user | FK | không | Người gửi |
| rating | PositiveSmallInteger |  | không | Số sao |
| content | Text |  | có | Góp ý |
| created_at | DateTime |  | có | Ngày gửi |

Ràng buộc: `unique_feedback_per_user_event`.

### feedback_feedbacksummary

**Tóm tắt phản hồi (AI)** (`feedback.FeedbackSummary`). Kết quả AI tóm tắt phản hồi (F6.2 + tích hợp AI).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK, UQ | không | Sự kiện |
| positive | Text |  | có | Điểm được khen |
| negative | Text |  | có | Điểm bị góp ý |
| suggestion | Text |  | có | Đề xuất cải thiện |
| feedback_count | PositiveInteger |  | không | Số phản hồi đã tóm tắt |
| generated_at | DateTime |  | có | Tạo lúc |

## Công việc và sự kiện nội bộ

### organizing_department

**Ban** (`organizing.Department`). Một BAN trong CLB (Truyền thông, Hậu cần, Đối ngoại...).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| name | Char(80) | UQ | không | Tên ban |
| slug | Slug(80) | UQ, IX | không | Đường dẫn. Chữ không dấu, nối bằng gạch ngang. Vd: truyen-thong |
| canonical_id | → organization_department | FK, UQ | có | Ban chính thức tương ứng. Danh sách thành viên và Trưởng ban được đồng bộ từ Ban chính thức. |
| description | Char(255) |  | có | Giới thiệu ngắn |
| icon | Char(40) |  | không | Icon. Tên icon Bootstrap Icons, vd bi-megaphone |
| lead_id | → accounts_user | FK | có | Trưởng ban |
| order | PositiveSmallInteger |  | không | Thứ tự hiển thị |
| created_at | DateTime |  | có | created at |
| members | ↔ accounts_user | FK | có | Thành viên (bảng nối organizing_department_members) |

### organizing_task

**Công việc** (`organizing.Task`). Một công việc giao cho 1 thành viên BTC, hoặc cho cả một Ban.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK | có | Sự kiện. Để trống nếu là việc chung của CLB. |
| department_id | → organizing_department | FK | có | Ban phụ trách. Giao cho cả Ban; để trống người phụ trách thì thành viên Ban tự nhận. |
| title | Char(200) |  | không | Tên công việc |
| description | Text |  | có | Mô tả |
| assignee_id | → accounts_user | FK | có | Người phụ trách |
| deadline | DateTime |  | có | Deadline |
| status | Char(6) |  | không | Trạng thái Giá trị: TODO, DOING, DONE. |
| priority | Char(6) |  | không | Mức ưu tiên Giá trị: LOW, NORMAL, HIGH, URGENT. |
| note | Char(255) |  | có | Ghi chú tiến độ |
| created_by_id | → accounts_user | FK | có | Người giao |
| created_by_ai | Boolean |  | không | Do AI gợi ý |
| created_at | DateTime |  | có | created at |
| done_at | DateTime |  | có | Hoàn thành lúc |
| due_reminded_at | DateTime |  | có | Đã nhắc sắp đến hạn |
| overdue_reminded_at | DateTime |  | có | Đã báo quá hạn |

### organizing_expense

**Khoản chi** (`organizing.Expense`). Ngân sách sự kiện - một khoản chi.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK | không | Sự kiện |
| title | Char(200) |  | không | Khoản chi |
| category | Char(6) |  | không | Hạng mục Giá trị: VENUE, EQUIP, PRINT, FOOD, GIFT, TRANS, OTHER. |
| amount | PositiveInteger |  | không | Số tiền (VNĐ) |
| paid_by_id | → accounts_user | FK | có | Người chi |
| spent_on | Date |  | không | Ngày chi |
| note | Char(255) |  | có | Ghi chú |
| receipt | Image(100) |  | có | Ảnh hoá đơn |
| created_by_id | → accounts_user | FK | có | Người ghi |
| created_at | DateTime |  | có | created at |

### organizing_eventpostmortem

**Báo cáo tổng kết sự kiện (AI)** (`organizing.EventPostMortem`). Báo cáo Tổng kết Sự kiện Tự động (Post-Mortem Executive Report) do AI phân tích. Tổng hợp 4 nguồn dữ liệu: vé/tham dự, tài chính (thu-chi), tiến độ công việc, phản hồi người tham gia.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK, UQ | không | Sự kiện |
| executive_summary | Text |  | có | Tóm tắt điều hành |
| highlights | JSON |  | có | Điểm nổi bật / Thành tựu |
| financial_analysis | Text |  | có | Đánh giá tài chính & ngân sách |
| feedback_analysis | Text |  | có | Phân tích phản hồi khán giả |
| lessons_learned | JSON |  | có | Bài học kinh nghiệm |
| action_items | JSON |  | có | Khuyến nghị cho sự kiện kế tiếp |
| stats_snapshot | JSON |  | có | Số liệu tổng hợp tại thời điểm tạo |
| markdown_content | Text |  | có | Nội dung Markdown hoàn chỉnh |
| generated_by_id | → accounts_user | FK | có | Người tạo |
| generated_at | DateTime |  | có | Tạo lúc |

### operations_clubtask

**Nhiệm vụ CLB** (`operations.ClubTask`). Nhiệm vụ nội bộ cấp Ban hoặc gắn với Sự kiện CLB (tách rời `organizing.Task` legacy).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| title | Char(200) |  | không | Tên nhiệm vụ |
| description | Text |  | có | Mô tả & yêu cầu đầu ra |
| department_id | → organization_department | FK | không | Ban chủ quản |
| event_id | → events_event | FK | có | Sự kiện liên quan |
| recommended_skill_id | → organization_skill | FK | có | Kỹ năng gợi ý nhân sự |
| category_tag | Char(60) |  | có | Nhãn phân loại Ban |
| priority | Char(12) |  | không | Độ ưu tiên Giá trị: LOW, MEDIUM, HIGH, URGENT. |
| workflow_status | Char(24) | IX | không | Trạng thái quy trình Giá trị: DRAFT, ASSIGNED, ACCEPTED, IN_PROGRESS, SUBMITTED, UNDER_REVIEW, REVISION_REQUESTED, APPROVED, REJECTED, CANCELLED. |
| submission_mode | Char(16) |  | không | Chế độ nộp nhóm Giá trị: ANY_ONE, ALL_ASSIGNEES. |
| progress_percent | PositiveSmallInteger |  | không | Tiến độ (%) |
| deadline | DateTime | IX | không | Hạn hoàn thành |
| reassignment_needed | Boolean | IX | không | Cần phân công lại. Tự động bật khi người nhận việc chuyển Ban, bị tạm khoá hoặc rời CLB. |
| reassignment_reason | Char(255) |  | có | Lý do cần giao lại |
| created_by_id | → accounts_user | FK | có | Người giao việc |
| completed_at | DateTime |  | có | Hoàn tất lúc |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### operations_clubtaskassignee

**Phân công Nhiệm vụ CLB** (`operations.ClubTaskAssignee`). Bảng phân công cá nhân / nhóm cho một `ClubTask` (`CM-02`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| task_id | → operations_clubtask | FK | không | Nhiệm vụ |
| user_id | → accounts_user | FK | không | Người nhận việc |
| role | Char(16) |  | không | Vai trò thực hiện Giá trị: LEAD, COLLABORATOR. |
| personal_status | Char(24) |  | không | Trạng thái cá nhân Giá trị: DRAFT, ASSIGNED, ACCEPTED, IN_PROGRESS, SUBMITTED, UNDER_REVIEW, REVISION_REQUESTED, APPROVED, REJECTED, CANCELLED. |
| progress_percent | PositiveSmallInteger |  | không | Tiến độ cá nhân (%) |
| is_active | Boolean |  | không | Đang phụ trách |
| accepted_at | DateTime |  | có | Tiếp nhận lúc |
| assigned_by_id | → accounts_user | FK | có | Người phân công |
| assigned_at | DateTime |  | có | assigned at |

Ràng buộc: `uniq_club_task_assignee`.

### operations_tasksubmission

**Bài nộp Nhiệm vụ** (`operations.TaskSubmission`). Bài nộp / minh chứng kết quả thực hiện nhiệm vụ (`WF14`). Tệp đính kèm bắt buộc lưu tại `private_vault_storage` ngoài `/media/` (`SEC-01`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| task_id | → operations_clubtask | FK | không | Nhiệm vụ |
| submitted_by_id | → accounts_user | FK | không | Người nộp |
| submission_note | Text |  | không | Báo cáo kết quả thực hiện |
| evidence_url | URL(200) |  | có | Liên kết sản phẩm / Demo / Drive |
| attachment | File(100) |  | có | Tệp đính kèm bảo mật (Private Vault) |
| is_late | Boolean |  | không | Nộp trễ sau hạn |
| submitted_at | DateTime |  | có | Thời điểm nộp |

### operations_taskextensionrequest

**Yêu cầu Gia hạn Nhiệm vụ** (`operations.TaskExtensionRequest`). Yêu cầu xin gia hạn deadline nhiệm vụ minh bạch trước khi chốt đánh giá.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| task_id | → operations_clubtask | FK | không | Nhiệm vụ |
| requested_by_id | → accounts_user | FK | không | Người xin gia hạn |
| requested_deadline | DateTime |  | không | Hạn mới đề xuất |
| reason | Char(255) |  | không | Lý do xin gia hạn |
| status | Char(16) |  | không | Trạng thái Giá trị: PENDING, APPROVED, REJECTED. |
| reviewed_by_id | → accounts_user | FK | có | Người xét duyệt |
| reviewed_at | DateTime |  | có | reviewed at |
| review_note | Char(255) |  | có | Phản hồi của cán bộ |
| created_at | DateTime |  | có | created at |

### operations_taskreview

**Biên bản Nghiệm thu Nhiệm vụ** (`operations.TaskReview`). Sổ cái nghiệm thu nhiệm vụ BẤT BIẾN (Append-only Immutable Ledger — `WF15`, `PA-04`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| task_id | → operations_clubtask | FK | không | Nhiệm vụ |
| submission_id | → operations_tasksubmission | FK | có | Bài nộp được chấm |
| reviewer_id | → accounts_user | FK | không | Cán bộ nghiệm thu |
| decision | Char(24) |  | không | Quyết định nghiệm thu Giá trị: APPROVED, REVISION_REQUESTED, REJECTED. |
| quality_score | PositiveSmallInteger |  | không | Điểm chất lượng (1–5) |
| feedback | Text |  | không | Nhận xét nghiệm thu |
| created_at | DateTime |  | có | Thời điểm nghiệm thu |

### operations_clubeventprofile

**Hồ sơ Quản trị Sự kiện CLB** (`operations.ClubEventProfile`). Hồ sơ quản trị sự kiện nội bộ & công khai mở rộng `events.Event` (`OneToOne`), bảo toàn 100% luồng bán vé/QR check-in cũ (`INT-01`, `CM-04`, `BE-08`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| event_id | → events_event | FK, UQ | không | Sự kiện gốc |
| event_scope | Char(20) | IX | không | Cấp sự kiện Giá trị: DEPT_INTERNAL, CLUB_WIDE, PUBLIC_SHOW. |
| approval_status | Char(20) | IX | không | Trạng thái phê duyệt Giá trị: DRAFT, SUBMITTED, UNDER_REVIEW, APPROVED, REJECTED, PUBLISHED, ONGOING, COMPLETED, CANCELLED, ARCHIVED. |
| lead_department_id | → organization_department | FK | không | Ban chủ trì |
| require_club_rsvp | Boolean |  | không | Yêu cầu thành viên xác nhận tham gia |
| default_opt_out_rsvp | Boolean |  | không | Sau hạn chốt mặc định tính tham gia (Quyết định A3) |
| rsvp_freeze_at | DateTime |  | có | Hạn xác nhận |
| rsvp_frozen_at | DateTime |  | có | Đã chốt danh sách lúc |
| policy_version_id | → organization_policyversion | FK | có | Phiên bản chính sách áp dụng |
| proposal_note | Text |  | có | Tờ trình kế hoạch / Mục tiêu |
| review_note | Char(255) |  | có | Ý kiến phê duyệt BCN / Trưởng ban |
| proposed_by_id | → accounts_user | FK | có | Người đề xuất |
| approved_by_id | → accounts_user | FK | có | Người phê duyệt |
| approved_at | DateTime |  | có | approved at |
| published_at | DateTime |  | có | published at |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### operations_eventdepartmentrole

**Vai trò Ban trong Sự kiện** (`operations.EventDepartmentRole`). Phân công trách nhiệm phối hợp đa Ban cho một sự kiện (`CF-05`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| club_event_id | → operations_clubeventprofile | FK | không | Sự kiện CLB |
| department_id | → organization_department | FK | không | Ban tham gia |
| role_type | Char(16) |  | không | Vai trò của Ban Giá trị: LEAD, CO_ORGANIZER, SUPPORT. |
| responsibility_note | Char(255) |  | có | Đầu việc phụ trách |

Ràng buộc: `uniq_club_event_dept_role`.

### operations_eventattendance

**Điểm danh và xác nhận tham gia** (`operations.EventAttendance`). Sổ theo dõi RSVP & Điểm danh thành viên nội bộ CLB (`CM-04`, `BE-03`, `CF-02`). Tách biệt hoàn toàn với `registrations.Ticket` để không bao giờ ăn vào quota vé khán giả.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| club_event_id | → operations_clubeventprofile | FK | không | Sự kiện CLB |
| user_id | → accounts_user | FK | không | Thành viên |
| rsvp_status | Char(24) | IX | không | Phản hồi tham gia Giá trị: PENDING_RESPONSE, CONFIRMED_ATTENDING, AUTO_COMMITTED, DECLINED_PENDING, DECLINED_EXEMPTED, DECLINED_UNEXCUSED, EXEMPT_SUSPENDED. |
| decline_reason | Char(255) |  | có | Lý do xin vắng |
| exemption_reviewed_by_id | → accounts_user | FK | có | Người duyệt đơn xin vắng |
| exemption_reviewed_at | DateTime |  | có | exemption reviewed at |
| exemption_note | Char(255) |  | có | Phản hồi duyệt lý do vắng |
| checkin_status | Char(16) | IX | không | Điểm danh thực tế Giá trị: NOT_YET, PRESENT, LATE, NO_SHOW. |
| checked_in_by_id | → accounts_user | FK | có | Người điểm danh |
| checked_in_at | DateTime |  | có | checked in at |
| responded_at | DateTime |  | có | Phản hồi lúc |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_club_event_attendance_user`.

### operations_eventattendancehistory

**Lịch sử phản hồi** (`operations.EventAttendanceHistory`). Nhật ký thay đổi phản hồi RSVP & chốt danh sách tự động (`WF12`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| attendance_id | → operations_eventattendance | FK | không | attendance |
| previous_rsvp_status | Char(24) |  | có | previous rsvp status |
| new_rsvp_status | Char(24) |  | không | new rsvp status |
| actor_id | → accounts_user | FK | có | actor |
| note | Char(255) |  | có | note |
| created_at | DateTime |  | có | created at |

### operations_disciplinecase

**Hồ sơ Cảnh báo & Kỷ luật** (`operations.DisciplineCase`). Hồ sơ cảnh báo chuyên cần / kỷ luật minh bạch (`R04`, `CF-03`, `BE-08`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| target_user_id | → accounts_user | FK | không | Thành viên liên quan |
| department_id | → organization_department | FK | có | Ban liên quan |
| trigger_type | Char(32) | IX | không | Nguồn phát sinh Giá trị: EVENT_ATTENDANCE_THRESHOLD, EVENT_TASK_THRESHOLD, MANUAL_PROPOSAL. |
| term_label | Char(40) |  | không | Học kỳ / Nhiệm kỳ xét |
| violation_count | PositiveSmallInteger |  | không | Số lần vi phạm ghi nhận |
| threshold_applied | PositiveSmallInteger |  | không | Ngưỡng chính sách (> N) |
| policy_version_id | → organization_policyversion | FK | có | Phiên bản chính sách |
| summary | Char(255) |  | không | Tóm tắt cảnh báo |
| evidence_snapshot | JSON |  | có | Bằng chứng đối chiếu minh bạch |
| status | Char(24) | IX | không | Trạng thái xử lý Giá trị: FLAGGED, UNDER_REVIEW, EXEMPTED_DISMISSED, WARNING_ISSUED, SUSPENSION_APPLIED. |
| created_by_id | → accounts_user | FK | có | Người lập hồ sơ (Trống nếu hệ thống tự gắn cờ) |
| reviewed_by_id | → accounts_user | FK | có | Lãnh đạo BCN xử lý |
| reviewed_at | DateTime |  | có | reviewed at |
| resolution_note | Text |  | có | Kết luận xem xét của Ban Chủ nhiệm |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### operations_appeal

**Đơn Khiếu nại & Giải trình** (`operations.Appeal`). Hệ thống Khiếu nại & Giải trình Độc lập (`WF24`, `CF-04`, Chỉ thị 3.3).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| appellant_id | → accounts_user | FK | không | Người gửi khiếu nại |
| target_type | Char(28) |  | không | Loại khiếu nại Giá trị: MEMBERSHIP_SUSPENSION, DISCIPLINE_CASE, TASK_REVIEW. |
| discipline_case_id | → operations_disciplinecase | FK | có | Hồ sơ kỷ luật liên quan |
| task_review_id | → operations_taskreview | FK | có | Biên bản nghiệm thu bị khiếu nại |
| original_actor_id | → accounts_user | FK | có | Người ra quyết định ban đầu |
| reason | Text |  | không | Nội dung giải trình & khiếu nại |
| evidence_url | URL(200) |  | có | Liên kết minh chứng đính kèm |
| status | Char(20) | IX | không | Trạng thái giải quyết Giá trị: SUBMITTED, UNDER_REVIEW, UPHELD, OVERTURNED. |
| decided_by_id | → accounts_user | FK | có | Người thụ lý & phán quyết độc lập |
| decided_at | DateTime |  | có | decided at |
| decision_note | Text |  | có | Kết luận giải quyết khiếu nại |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### operations_clubannouncement

**Thông báo Chính thức CLB** (`operations.ClubAnnouncement`). Thông báo điều hành chính thức phát tới Toàn CLB hoặc một Ban cụ thể.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| title | Char(160) |  | không | Tiêu đề thông báo |
| content | Text |  | không | Nội dung thông báo |
| department_id | → organization_department | FK | có | Phạm vi Ban (Để trống = Toàn CLB) |
| is_pinned | Boolean |  | không | Ghim nổi bật |
| send_email | Boolean |  | không | Gửi kèm Email quan trọng |
| published_by_id | → accounts_user | FK | có | Người phát thông báo |
| recipient_count | PositiveInteger |  | không | Số thành viên nhận |
| created_at | DateTime |  | có | Phát lúc |

## Tài chính

### finance_fundcategory

**Danh mục quỹ CLB** (`finance.FundCategory`). Danh mục thu / chi / điều chỉnh chuẩn của CLB KMG.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | Mã danh mục |
| name | Char(120) |  | không | Tên danh mục |
| tx_type | Char(16) |  | không | Loại giao dịch Giá trị: INCOME, EXPENSE, ADJUSTMENT. |
| description | Char(255) |  | có | Mô tả |
| is_active | Boolean |  | không | Đang sử dụng |
| display_order | PositiveSmallInteger |  | không | Thứ tự |
| created_at | DateTime |  | có | created at |

### finance_fundperiod

**Kỳ quỹ thành viên** (`finance.FundPeriod`). Một kỳ thu quỹ thành viên, ví dụ cả năm học hoặc một học kỳ, với mức quỹ quy định chung.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| name | Char(60) | UQ | không | Tên kỳ quỹ |
| standard_amount | PositiveBigInteger |  | không | Mức quỹ quy định (VND) |
| starts_on | Date |  | không | Bắt đầu thu |
| due_on | Date |  | có | Hạn nộp |
| status | Char(8) |  | không | Trạng thái Giá trị: OPEN, CLOSED. |
| note | Char(255) |  | có | Ghi chú |
| created_by_id | → accounts_user | FK | không | Người mở kỳ |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `fin_period_amount_positive`, `fin_period_due_after_start`.

### finance_financialtransaction

**Giao dịch Quỹ CLB** (`finance.FinancialTransaction`). Sổ cái Giao dịch Tài chính Bất biến (`WF22`, `INV-03`, `CM-03`, `SEC-01`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| tx_code | Char(32) | UQ | không | Mã phiếu |
| tx_type | Char(16) |  | không | Loại phiếu Giá trị: INCOME, EXPENSE, ADJUSTMENT. |
| status | Char(20) |  | không | Trạng thái Giá trị: PENDING_APPROVAL, CONFIRMED, REJECTED. |
| category_id | → finance_fundcategory | FK | không | Danh mục |
| department_id | → organization_department | FK | có | Ban liên quan |
| club_event_id | → operations_clubeventprofile | FK | có | Sự kiện CLB |
| legacy_expense_id | → organizing_expense | FK, UQ | có | Khoản chi sự kiện cũ |
| title | Char(200) |  | không | Nội dung giao dịch |
| description | Text |  | có | Diễn giải chi tiết |
| amount | PositiveBigInteger |  | không | Số tiền (VND) |
| adjustment_direction | Char(10) |  | có | Chiều điều chỉnh Giá trị: CREDIT, DEBIT. |
| adjusted_from_id | → finance_financialtransaction | FK | có | Điều chỉnh cho phiếu gốc |
| transaction_date | Date |  | không | Ngày phát sinh |
| receipt | File(100) |  | có | Chứng từ / Hóa đơn bảo mật |
| receipt_original_name | Char(255) |  | có | receipt original name |
| receipt_content_type | Char(120) |  | có | receipt content type |
| receipt_checksum_sha256 | Char(64) |  | có | receipt checksum sha256 |
| created_by_id | → accounts_user | FK | không | Người lập phiếu |
| handled_by_id | → accounts_user | FK | có | Người phụ trách. Người trực tiếp thu hoặc chi khoản này, có thể khác người lập phiếu. |
| approved_by_id | → accounts_user | FK | có | Người phê duyệt |
| approved_at | DateTime |  | có | Thời điểm duyệt |
| rejection_reason | Char(300) |  | có | Lý do từ chối |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `fin_confirmed_independent_checker`.

### finance_membercontribution

**Đóng góp Quỹ Thành viên** (`finance.MemberContribution`). Theo dõi khoản đóng góp quỹ định kỳ của từng thành viên.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| member_id | → accounts_user | FK | không | Thành viên |
| department_id | → organization_department | FK | có | Ban trực thuộc |
| period_id | → finance_fundperiod | FK | có | Kỳ quỹ. Để trống với khoản đóng góp ngoài kỳ quỹ và với dữ liệu có trước bảng kỳ quỹ. |
| period_label | Char(60) |  | không | Tên kỳ ghi trên phiếu |
| title | Char(200) |  | không | Khoản đóng góp |
| amount | PositiveBigInteger |  | không | Số tiền (VND) |
| status | Char(16) |  | không | Trạng thái Giá trị: PENDING, CONFIRMED, WAIVED, CANCELLED. |
| ledger_transaction_id | → finance_financialtransaction | FK, UQ | có | Phiếu thu liên kết |
| paid_on | Date |  | có | Ngày nộp |
| note | Char(255) |  | có | Ghi chú |
| recorded_by_id | → accounts_user | FK | không | Người ghi nhận |
| created_at | DateTime |  | có | created at |

### finance_funddue

**Mức quỹ của thành viên** (`finance.FundDue`). Mức quỹ một thành viên phải nộp trong một kỳ.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| period_id | → finance_fundperiod | FK | không | Kỳ quỹ |
| member_id | → accounts_user | FK | không | Thành viên |
| department_id | → organization_department | FK | có | Ban trong kỳ |
| is_executive | Boolean |  | không | Thuộc Ban Chủ nhiệm |
| amount | PositiveBigInteger |  | không | Mức phải nộp (VND) |
| is_exempt | Boolean |  | không | Miễn quỹ |
| exempt_reason | Char(255) |  | có | Lý do miễn |
| exempted_by_id | → accounts_user | FK | có | Người duyệt miễn |
| note | Char(255) |  | có | Ghi chú |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_fin_due_period_member`, `fin_due_amount_positive`, `fin_due_exempt_has_reason`, `fin_due_no_self_exemption`.

## Tài liệu, đề xuất và đào tạo

### programs_documentcategory

**Danh mục Tài liệu** (`programs.DocumentCategory`). Danh mục phân loại tài liệu (hỗ trợ mở rộng theo từng Ban).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| department_id | → organization_department | FK | có | Ban chủ quản |
| code | Char(40) | UQ | không | Mã danh mục |
| name | Char(120) |  | không | Tên danh mục |
| description | Char(255) |  | có | Mô tả |
| display_order | PositiveSmallInteger |  | không | display order |
| is_active | Boolean |  | không | is active |

### programs_confidentialdocument

**Tài liệu Bảo mật** (`programs.ConfidentialDocument`). Hồ sơ tài liệu trong Kho Tài liệu Bảo mật KMG.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(48) | UQ | không | Mã tài liệu |
| title | Char(200) |  | không | Tiêu đề tài liệu |
| description | Text |  | có | Mô tả tóm tắt |
| department_id | → organization_department | FK | có | Ban sở hữu |
| category_id | → programs_documentcategory | FK | có | Danh mục tài liệu |
| custom_category_label | Char(80) |  | có | Phân loại tuỳ biến theo Ban |
| classification | Char(24) | IX | không | Mức độ bảo mật Giá trị: PUBLIC, CLUB_INTERNAL, DEPT_INTERNAL, RESTRICTED, HIGHLY_RESTRICTED. |
| owner_id | → accounts_user | FK | có | Người khởi tạo / Chủ sở hữu |
| is_archived | Boolean | IX | không | Đã lưu trữ |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |
| recommended_skills | ↔ organization_skill | FK | có | Kỹ năng gợi ý (chỉ dùng để lọc, không cấp quyền) (bảng nối programs_confidentialdocument_recommended_skills) |

### programs_documentversion

**Phiên bản Tài liệu** (`programs.DocumentVersion`). Phiên bản tệp vật lý lưu trong `PrivateVaultStorage` kèm mã băm SHA-256 (`SEC-01`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| document_id | → programs_confidentialdocument | FK | không | Tài liệu |
| version_number | PositiveInteger |  | không | Phiên bản số |
| file | File(100) |  | không | Tệp trong Kho Mật |
| original_filename | Char(255) |  | không | Tên tệp gốc |
| content_type | Char(120) |  | không | Kiểu MIME |
| file_size | PositiveBigInteger |  | không | Dung lượng (bytes) |
| checksum_sha256 | Char(64) |  | không | Mã băm SHA-256 |
| change_note | Char(255) |  | có | Ghi chú phiên bản |
| uploaded_by_id | → accounts_user | FK | có | Người tải lên |
| is_current | Boolean | IX | không | Là bản mới nhất |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_doc_version_num`.

### programs_documentaclentry

**Mục Phân quyền Tài liệu** (`programs.DocumentACLEntry`). Danh sách kiểm soát truy cập chi tiết theo từng tài nguyên (`Resource-level ACL`). Gắn vòng đời (`bound_dept_membership`, `bound_appointment`) để tự động thu hồi khi chuyển Ban / hết nhiệm kỳ / tạm khoá (`PA-02`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| document_id | → programs_confidentialdocument | FK | không | Tài liệu |
| subject_type | Char(16) | IX | không | Loại đối tượng được cấp quyền Giá trị: USER, POSITION, TASK, DEPARTMENT. |
| user_id | → accounts_user | FK | có | Thành viên được cấp |
| position_id | → organization_position | FK | có | Chức vụ được cấp |
| position_department_id | → organization_department | FK | có | Ban của chức vụ |
| task_id | → operations_clubtask | FK | có | Nhiệm vụ liên kết |
| department_id | → organization_department | FK | có | Ban được cấp |
| permission_level | Char(12) |  | không | Mức quyền Giá trị: VIEW, DOWNLOAD, MANAGE. |
| is_break_glass | Boolean |  | không | Cấp quyền khẩn cấp |
| bound_dept_membership_id | → organization_departmentmembership | FK | có | Tư cách thành viên Ban |
| bound_appointment_id | → organization_appointment | FK | có | Quyết định bổ nhiệm |
| reason | Char(255) |  | có | Lý do cấp quyền |
| expires_at | DateTime |  | có | Hết hạn lúc |
| is_active | Boolean | IX | không | Đang hiệu lực |
| granted_by_id | → accounts_user | FK | có | Người cấp quyền |
| revoked_at | DateTime |  | có | Thu hồi lúc |
| revoked_by_id | → accounts_user | FK | có | Người thu hồi |
| revoked_reason | Char(255) |  | có | Lý do thu hồi |
| created_at | DateTime |  | có | created at |

### programs_documentaccesslog

**Nhật ký Truy cập Tài liệu** (`programs.DocumentAccessLog`). Sổ cái kiểm toán truy cập tài liệu mật (Bất biến — Append-only Ledger).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| document_id | → programs_confidentialdocument | FK | không | Tài liệu |
| version_id | → programs_documentversion | FK | có | Phiên bản |
| actor_id | → accounts_user | FK | có | Người thao tác |
| action | Char(20) | IX | không | Hành động Giá trị: VIEW, DOWNLOAD, DENIED_ATTEMPT, BREAK_GLASS, ACL_GRANT, ACL_REVOKE, VERSION_UPLOAD. |
| ip_address | GenericIPAddress(39) |  | có | Địa chỉ IP |
| user_agent | Char(255) |  | có | Thiết bị / Trình duyệt |
| reason | Char(255) |  | có | Lý do / Ghi chú |
| created_at | DateTime | IX | có | created at |

### programs_departmentproposal

**Đề xuất Hoạt động & Sáng kiến** (`programs.DepartmentProposal`). Đề xuất hoạt động/sáng kiến từ thành viên & Ban hướng tới triển khai Sự kiện/Đào tạo.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | Mã đề xuất |
| title | Char(200) |  | không | Tên đề xuất |
| proposal_type | Char(24) |  | không | Loại đề xuất Giá trị: EVENT, TRAINING, PURCHASE_EQUIPMENT, MEDIA_CAMPAIGN, PROCESS_IMPROVEMENT, OTHER. |
| scope | Char(16) | IX | không | Phạm vi ảnh hưởng Giá trị: DEPARTMENT, CLUB. |
| department_id | → organization_department | FK | không | Ban chủ quản đề xuất |
| proposer_id | → accounts_user | FK | không | Người đề xuất |
| summary | Text |  | không | Nội dung & Kế hoạch chi tiết |
| objectives | Text |  | có | Mục tiêu & Kết quả kỳ vọng |
| estimated_budget | Decimal(12,0) |  | không | Dự trù kinh phí (VNĐ) |
| proposed_start_at | DateTime |  | có | Thời gian dự kiến |
| proposed_location | Char(200) |  | có | Địa điểm dự kiến |
| status | Char(16) | IX | không | Trạng thái vòng đời Giá trị: DRAFT, SUBMITTED, UNDER_REVIEW, APPROVED, REJECTED, IN_PROGRESS, COMPLETED. |
| is_escalated_to_bcn | Boolean |  | không | Đã trình lên Ban Chủ nhiệm |
| attachment | File(100) |  | có | Tệp kế hoạch đính kèm |
| linked_event_id | → operations_clubeventprofile | FK, UQ | có | Sự kiện được khởi tạo |
| linked_course_id | → programs_trainingcourse | FK, UQ | có | Khóa đào tạo được khởi tạo |
| submitted_at | DateTime |  | có | Gửi duyệt lúc |
| approved_by_id | → accounts_user | FK | có | Người ra quyết định cuối |
| approved_at | DateTime |  | có | Phê duyệt lúc |
| decision_note | Char(255) |  | có | Kết luận phê duyệt |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### programs_proposalreview

**Biên bản Thẩm định Đề xuất** (`programs.ProposalReview`). Biên bản thẩm định đề xuất bất biến (`WF17`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| proposal_id | → programs_departmentproposal | FK | không | Đề xuất |
| reviewer_id | → accounts_user | FK | không | Người thẩm định |
| stage | Char(16) |  | không | Cấp thẩm định |
| decision | Char(20) |  | không | Quyết định Giá trị: ESCALATE_BCN, REQUEST_REVISION, APPROVE, REJECT. |
| feedback | Text |  | không | Nhận xét & Phản hồi |
| created_at | DateTime |  | có | created at |

### programs_proposalcomment

**Góp ý Đề xuất** (`programs.ProposalComment`). Thảo luận đóng góp ý kiến trên đề xuất (Cố vấn Hard Read-Only bị chặn).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| proposal_id | → programs_departmentproposal | FK | không | Đề xuất |
| author_id | → accounts_user | FK | không | Người bình luận |
| body | Text |  | không | Nội dung góp ý |
| created_at | DateTime |  | có | created at |

### programs_trainingcourse

**Khóa Đào tạo Chuyên môn** (`programs.TrainingCourse`). Khóa / Buổi Đào tạo Chuyên môn tại Ban (Thanh nhạc, Nhạc cụ, FOH, Media).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| department_id | → organization_department | FK | không | Ban tổ chức |
| title | Char(200) |  | không | Tên khóa / buổi đào tạo |
| description | Text |  | có | Nội dung giáo trình & Mục tiêu |
| custom_category | Char(80) |  | có | Chuyên đề / Phân loại Ban |
| target_skill_id | → organization_skill | FK | có | Kỹ năng mục tiêu (chỉ gợi ý UX) |
| instructor_id | → accounts_user | FK | có | Giảng viên / Người hướng dẫn |
| location | Char(200) |  | không | Phòng tập / Địa điểm |
| starts_at | DateTime |  | không | Thời gian bắt đầu |
| ends_at | DateTime |  | không | Thời gian kết thúc |
| capacity | PositiveInteger |  | không | Sĩ số tối đa |
| status | Char(16) | IX | không | Trạng thái Giá trị: DRAFT, OPEN, ONGOING, COMPLETED, CANCELLED. |
| created_by_id | → accounts_user | FK | có | created by |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### programs_trainingenrollment

**Học viên Khóa Đào tạo** (`programs.TrainingEnrollment`). Ghi danh tham gia Khóa đào tạo (có danh sách chờ khi đủ sĩ số).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| course_id | → programs_trainingcourse | FK | không | Khóa đào tạo |
| user_id | → accounts_user | FK | không | Học viên |
| status | Char(16) | IX | không | Trạng thái Giá trị: ENROLLED, WAITLIST, COMPLETED, DROPPED. |
| attendance_count | PositiveSmallInteger |  | không | Số buổi có mặt |
| completion_note | Char(255) |  | có | Nhận xét hoàn thành |
| enrolled_at | DateTime |  | có | enrolled at |
| completed_at | DateTime |  | có | completed at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_training_enroll_course_user`.

### programs_practicesession

**Buổi Tập luyện / Rehearsal** (`programs.PracticeSession`). Lịch tập luyện Band / Ghép tiết mục (`BE-04` tách rời khỏi `Event` sự kiện chính thức).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| department_id | → organization_department | FK | không | Ban tổ chức |
| club_event_id | → operations_clubeventprofile | FK | có | Chuẩn bị cho Sự kiện (tuỳ chọn) |
| title | Char(200) |  | không | Tên buổi tập luyện / Rehearsal |
| repertoire_note | Text |  | có | Danh sách bài tập & Tempo / Phân đoạn |
| location | Char(200) |  | không | Phòng tập / Studio |
| starts_at | DateTime |  | không | Bắt đầu tập |
| ends_at | DateTime |  | không | Kết thúc tập |
| lead_coordinator_id | → accounts_user | FK | có | Band Leader / Điều phối buổi tập |
| status | Char(16) | IX | không | Trạng thái buổi tập Giá trị: SCHEDULED, ONGOING, COMPLETED, CANCELLED. |
| created_by_id | → accounts_user | FK | có | created by |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### programs_practiceparticipant

**Nhân sự Buổi tập** (`programs.PracticeParticipant`). Nhân sự & vai trò nhạc cụ tham gia buổi tập Band (`BE-04`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| session_id | → programs_practicesession | FK | không | Buổi tập |
| user_id | → accounts_user | FK | không | Thành viên |
| assigned_role | Char(80) |  | không | Vai trò / Nhạc cụ phụ trách |
| skill_id | → organization_skill | FK | có | Kỹ năng liên quan |
| response_status | Char(16) | IX | không | Phản hồi & Điểm danh Giá trị: INVITED, CONFIRMED, EXCUSED, ATTENDED, ABSENT. |
| note | Char(255) |  | có | Ghi chú |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_practice_part_sess_user`.

### programs_departmentshowcaseitem

**Mục Chuyên môn / Showcase Ban** (`programs.DepartmentShowcaseItem`). Bảng nội dung chuyên biệt theo danh mục động (`Department.custom_categories`) của từng Ban.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| department_id | → organization_department | FK | không | Ban chủ quản |
| category_label | Char(80) |  | không | Danh mục chuyên biệt của Ban |
| item_type | Char(20) |  | không | Loại nội dung Giá trị: MEDIA_PORTFOLIO, REPERTOIRE, EQUIPMENT_SPEC, SOP_GUIDE. |
| title | Char(200) |  | không | Tiêu đề mục |
| summary | Text |  | không | Mô tả / Thông số kỹ thuật / Kịch bản |
| external_url | URL(200) |  | có | Liên kết tham khảo / Drive / Recap |
| linked_document_id | → programs_confidentialdocument | FK | có | Tài liệu liên kết trong Kho (nếu có) |
| is_pinned | Boolean |  | không | Ghim nổi bật ở Cổng Ban |
| created_by_id | → accounts_user | FK | có | created by |
| created_at | DateTime |  | có | created at |

## Cộng đồng, nhắn tin và âm nhạc

### social_socialpost

**Bài viết MXH nội bộ** (`social.SocialPost`). Bài viết trên Mạng xã hội Nội bộ KMG.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| author_id | → accounts_user | FK | không | Tác giả |
| department_id | → organization_department | FK | có | Ban sở hữu |
| visibility | Char(16) | IX | không | Phạm vi hiển thị Giá trị: PERSONAL, CLUB, DEPARTMENT, CUSTOM_GROUP. |
| content | Text(5000) |  | có | Nội dung bài viết |
| shared_post_id | → social_socialpost | FK | có | Bài viết gốc được chia sẻ |
| link_url | URL(300) |  | có | Liên kết tham khảo |
| moderation_status | Char(16) | IX | không | Trạng thái kiểm duyệt Giá trị: PUBLISHED, PENDING_REVIEW, HIDDEN. |
| is_deleted | Boolean | IX | không | Đã xoá mềm |
| deleted_at | DateTime |  | có | Xoá lúc |
| created_at | DateTime |  | có | Đăng lúc |
| updated_at | DateTime |  | có | Cập nhật lúc |

### social_socialpostaudiencemember

**Thành viên xem bài viết tùy chọn** (`social.SocialPostAudienceMember`). Danh sách thành viên được phép xem bài đăng phạm vi `CUSTOM_GROUP` (`PA-05`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| post_id | → social_socialpost | FK | không | post |
| user_id | → accounts_user | FK | không | user |
| added_at | DateTime |  | có | added at |

Ràng buộc: `uniq_soc_post_aud_user`.

### social_socialpostattachment

**Tệp đính kèm bài đăng MXH** (`social.SocialPostAttachment`). Tệp/ảnh đính kèm bài đăng MXH lưu an toàn trong `PrivateVaultStorage` (`SEC-01`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| post_id | → social_socialpost | FK | không | post |
| attachment_type | Char(10) |  | không | Loại tệp Giá trị: IMAGE, FILE. |
| file | File(100) |  | không | Tệp lưu trữ bảo mật |
| original_filename | Char(255) |  | không | Tên tệp gốc |
| content_type | Char(120) |  | có | MIME Type |
| file_size | PositiveInteger |  | không | Dung lượng (bytes) |
| checksum_sha256 | Char(64) |  | có | SHA-256 |
| created_at | DateTime |  | có | created at |

### social_socialcomment

**Bình luận MXH** (`social.SocialComment`). Bình luận & phản hồi phân cấp (threaded reply + `@mention`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| post_id | → social_socialpost | FK | không | post |
| author_id | → accounts_user | FK | không | author |
| parent_id | → social_socialcomment | FK | có | parent |
| content | Text(2000) |  | không | Nội dung bình luận |
| is_deleted | Boolean |  | không | is deleted |
| created_at | DateTime |  | có | created at |
| mentioned_users | ↔ accounts_user | FK | có | mentioned users (bảng nối social_socialcomment_mentioned_users) |

### social_socialreaction

**Cảm xúc MXH** (`social.SocialReaction`). Cảm xúc duy nhất mỗi người dùng trên một bài viết hoặc một bình luận.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| post_id | → social_socialpost | FK | có | post |
| comment_id | → social_socialcomment | FK | có | comment |
| user_id | → accounts_user | FK | không | user |
| reaction_type | Char(10) |  | không | Loại cảm xúc Giá trị: LIKE, LOVE, FIRE, CLAP, MUSIC. |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_soc_react_post_u`, `uniq_soc_react_cmt_u`.

### social_socialreport

**Báo cáo bài viết MXH** (`social.SocialReport`). Phiếu báo cáo bài viết vi phạm phân tuyến theo đúng phạm vi Ban / CLB (`WF19`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| post_id | → social_socialpost | FK | không | post |
| reporter_id | → accounts_user | FK | không | reporter |
| reason | Text(1000) |  | không | Lý do báo cáo |
| status | Char(20) | IX | không | Trạng thái xử lý Giá trị: OPEN, RESOLVED_HIDDEN, RESOLVED_KEPT, DISMISSED. |
| handled_by_id | → accounts_user | FK | có | handled by |
| resolution_note | Char(255) |  | có | Ghi chú xử lý |
| resolved_at | DateTime |  | có | resolved at |
| created_at | DateTime |  | có | created at |

### social_socialmoderationlog

**Nhật ký kiểm duyệt MXH** (`social.SocialModerationLog`). Sổ cái kiểm duyệt MXH bất biến (Append-only Ledger — chặn sửa/xoá).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| post_id | → social_socialpost | FK | không | post |
| report_id | → social_socialreport | FK | có | report |
| actor_id | → accounts_user | FK | không | actor |
| action | Char(16) |  | không | Hành động kiểm duyệt Giá trị: HIDE, RESTORE, KEEP, DISMISS. |
| note | Char(255) |  | có | Ghi chú |
| created_at | DateTime |  | có | created at |

### social_conversation

**Hội thoại nội bộ** (`social.Conversation`). Hội thoại nội bộ bảo mật: - Chứa DEK riêng đã bọc AES-256-GCM (`encrypted_dek`) bằng `CHAT_MASTER_KEK`. - `direct_pair_key` (`UNIQUE NULL`) chống tạo trùng hội thoại 1-1 trên MySQL 8.4. - `channel_scope_key` (`UNIQUE NULL`) đảm bảo duy nhất 1 kênh cho Toàn CLB / mỗi Ban / Sự kiện / Task.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| conv_type | Char(16) | IX | không | Loại hội thoại Giá trị: DIRECT_1ON1, DEPARTMENT, CLUB_WIDE, EVENT, TASK, CUSTOM_GROUP. |
| title | Char(140) |  | có | Tên hội thoại |
| department_id | → organization_department | FK | có | department |
| club_event_id | → operations_clubeventprofile | FK | có | club event |
| task_id | → operations_clubtask | FK | có | task |
| direct_pair_key | Char(48) | UQ | có | Khóa cặp 1-1 duy nhất |
| channel_scope_key | Char(64) | UQ | có | Khóa kênh theo đối tượng |
| encrypted_dek | Text |  | không | Khóa hội thoại AES-256-GCM đã bọc |
| created_by_id | → accounts_user | FK | có | created by |
| last_message_at | DateTime | IX | có | last message at |
| created_at | DateTime |  | có | created at |

### social_conversationmember

**Thành viên hội thoại** (`social.ConversationMember`). Bảng chân lý duy nhất cho Bất biến `INV-05` (`Zero-Admin-Read`) & Hook rời Ban `PA-02`. Chỉ thành viên có `left_at IS NULL` mới có quyền đọc/gửi tin nhắn trong hội thoại này.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| conversation_id | → social_conversation | FK | không | conversation |
| user_id | → accounts_user | FK | không | user |
| member_role | Char(12) |  | không | Vai trò trong hội thoại Giá trị: OWNER, MEMBER. |
| joined_at | DateTime |  | có | joined at |
| left_at | DateTime | IX | có | Rời hội thoại lúc |
| last_read_message_id | PositiveBigInteger |  | có | last read message id |
| last_read_at | DateTime |  | có | last read at |
| is_muted | Boolean |  | không | is muted |

Ràng buộc: `uniq_conv_member_user`.

### social_chatmessage

**Tin nhắn mã hóa** (`social.ChatMessage`). Bản tin nhắn nội bộ đã mã hóa AES-256-GCM. TUYỆT ĐỐI KHÔNG chứa cột văn bản rõ `plaintext`!

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| conversation_id | → social_conversation | FK | không | conversation |
| sender_id | → accounts_user | FK | không | sender |
| reply_to_id | → social_chatmessage | FK | có | reply to |
| client_nonce | UUID(32) |  | có | client nonce |
| edited_at | DateTime |  | có | edited at |
| ciphertext | Binary |  | không | Bản mã AES-256-GCM |
| iv_nonce | Binary(16) |  | không | Nonce 96-bit |
| has_attachment | Boolean |  | không | has attachment |
| is_recalled | Boolean |  | không | Đã thu hồi |
| recalled_at | DateTime |  | có | recalled at |
| created_at | DateTime | IX | có | created at |

Ràng buộc: `chat_send_once`.

### social_chatattachment

**Tệp đính kèm tin nhắn** (`social.ChatAttachment`). Tệp/ảnh đính kèm tin nhắn lưu trong `PrivateVaultStorage` (`SEC-01`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| message_id | → social_chatmessage | FK | không | message |
| file | File(100) |  | không | Tệp đính kèm bảo mật |
| original_filename | Char(255) |  | không | Tên tệp gốc |
| content_type | Char(120) |  | có | MIME Type |
| file_size | PositiveInteger |  | không | file size |
| checksum_sha256 | Char(64) |  | có | checksum sha256 |
| created_at | DateTime |  | có | created at |

### social_chatreaction

**Cảm xúc tin nhắn** (`social.ChatReaction`). Cảm xúc của một người trên một tin nhắn.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| message_id | → social_chatmessage | FK | không | message |
| user_id | → accounts_user | FK | không | user |
| emoji | Char(16) |  | không | emoji Giá trị: LIKE, LOVE, LAUGH, FIRE, CLAP. |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_chat_react_msg_u`.

### social_messageabusereport

**Tố cáo vi phạm tin nhắn** (`social.MessageAbuseReport`). Báo cáo tin nhắn quấy rối/vi phạm dưới kiến trúc `Zero-Admin-Read` (`BE-07`, `DB-08`): - Chỉ chụp duy nhất nội dung tin nhắn bị tố cáo + chữ ký `HMAC-SHA256` của máy chủ để người tố cáo không thể ngụy tạo lời khai, đồng thời Ban Chủ nhiệm Nhân sự vẫn KHÔNG xem được các tin nhắn còn lại trong hộp thư riêng!

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| reporter_id | → accounts_user | FK | không | reporter |
| reported_user_id | → accounts_user | FK | không | reported user |
| conversation_id | → social_conversation | FK | không | conversation |
| message_id | → social_chatmessage | FK | không | message |
| reason | Text(1000) |  | không | Mô tả hành vi vi phạm |
| verified_plaintext_snapshot | Text |  | không | Bản chụp nguyên văn được xác thực HMAC |
| hmac_proof | Char(64) |  | không | Chữ ký HMAC-SHA256 |
| status | Char(16) | IX | không | Trạng thái xử lý Giá trị: OPEN, UNDER_REVIEW, ACTION_TAKEN, DISMISSED. |
| handled_by_id | → accounts_user | FK | có | handled by |
| resolution_note | Char(255) |  | có | Kết luận xử lý |
| resolved_at | DateTime |  | có | resolved at |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_msg_abuse_rep_msg`.

### social_musicplaylist

**Playlist âm nhạc** (`social.MusicPlaylist`). Danh sách nhạc cá nhân: - Mặc định `PRIVATE`: tuân thủ `INV-05`, không một ai khác (kể cả Chủ nhiệm / Admin) được xem. - Cho phép chuyển sang `CLUB_SHARED` để chia sẻ gu âm nhạc với thành viên trong CLB.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| owner_id | → accounts_user | FK | không | Chủ sở hữu |
| title | Char(120) |  | không | Tên playlist |
| description | Char(300) |  | có | Mô tả ngắn |
| visibility | Char(16) | IX | không | Chế độ hiển thị Giá trị: PRIVATE, CLUB_SHARED. |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

### social_playlistitem

**Bài hát trong Playlist** (`social.PlaylistItem`). Bài hát trong playlist (CHỈ lưu liên kết & metadata, chống vi phạm bản quyền `R07` & chống SSRF `SEC-05`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| playlist_id | → social_musicplaylist | FK | không | playlist |
| source_provider | Char(16) |  | không | Nền tảng nguồn Giá trị: YOUTUBE, SPOTIFY, SOUNDCLOUD, EXTERNAL. |
| external_track_id | Char(80) |  | có | Track/Video ID |
| track_url | URL(400) |  | không | Đường dẫn bài hát |
| title | Char(160) |  | không | Tên bài hát |
| artist_name | Char(120) |  | có | Nghệ sĩ / Ban nhạc |
| duration_seconds | PositiveInteger |  | có | Thời lượng (giây) |
| sort_order | PositiveSmallInteger |  | không | sort order |
| added_at | DateTime |  | có | added at |

### social_musicshare

**Lời tặng âm nhạc** (`social.MusicShare`). Tặng bài hát cho thành viên trong CLB qua xác thực định danh (`BE-05`, `SEC-04`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| sender_id | → accounts_user | FK | không | sender |
| recipient_id | → accounts_user | FK | không | recipient |
| source_playlist_item_id | → social_playlistitem | FK | có | source playlist item |
| source_provider | Char(16) |  | không | Nền tảng nguồn Giá trị: YOUTUBE, SPOTIFY, SOUNDCLOUD, EXTERNAL. |
| track_url | URL(400) |  | không | Đường dẫn bài hát |
| title | Char(160) |  | không | Tên bài hát |
| artist_name | Char(120) |  | có | Nghệ sĩ / Ban nhạc |
| personal_message | Char(300) |  | có | Lời nhắn gửi tặng |
| is_saved_to_playlist | Boolean |  | không | is saved to playlist |
| saved_item_id | → social_playlistitem | FK | có | saved item |
| created_at | DateTime |  | có | created at |

### notifications_notification

**Thông báo** (`notifications.Notification`). Một thông báo của một người dùng, có đường dẫn mở đúng trang liên quan và trạng thái đã đọc.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | user |
| kind | Char(16) |  | không | kind |
| title | Char(120) |  | không | title |
| message | Char(255) |  | không | message |
| url | Char(255) |  | có | url |
| is_read | Boolean |  | không | is read |
| created_at | DateTime |  | có | created at |

### notifications_notificationpreference

**Cài đặt thông báo** (`notifications.NotificationPreference`). Tùy chọn nhận thông báo đa kênh của từng thành viên (Chỉ thị 3.5 & DB-06).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK, UQ | không | Người dùng |
| email_important | Boolean |  | không | Email thông báo quan trọng |
| email_task_deadline | Boolean |  | không | Email nhắc hạn công việc |
| email_event_rsvp | Boolean |  | không | Email nhắc phản hồi sự kiện |
| web_push_enabled | Boolean |  | không | Thông báo đẩy PWA trên thiết bị |
| updated_at | DateTime |  | có | updated at |

### notifications_pushsubscription

**Đăng ký Push PWA** (`notifications.PushSubscription`). Đăng ký nhận Web Push Notification chuẩn W3C VAPID / PWA (DB-06).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | Người dùng |
| endpoint | Char(500) |  | không | Push Endpoint |
| p256dh | Char(255) |  | không | Khóa P-256DH |
| auth | Char(128) |  | không | Khóa Auth |
| user_agent | Char(255) |  | có | Thiết bị / Trình duyệt |
| is_active | Boolean |  | không | Đang kích hoạt |
| created_at | DateTime |  | có | created at |

Ràng buộc: `uniq_push_sub_user_endpoint`.

### notifications_scheduledreminder

**Lịch sử nhắc việc tự động** (`notifications.ScheduledReminder`). Sổ cái chống gửi trùng lịch nhắc tự động (`idempotency` — DB-06).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| target_type | Char(20) |  | không | Loại đối tượng Giá trị: CLUB_TASK, EVENT_RSVP, TRAINING_SESSION, PRACTICE_SESSION. |
| target_id | PositiveBigInteger |  | không | ID đối tượng |
| recipient_id | → accounts_user | FK | không | Người nhận |
| stage | Char(16) |  | không | Mốc nhắc Giá trị: ASSIGNED, T_48H, T_12H, OVERDUE, FROZEN. |
| sent_in_app | Boolean |  | không | Đã gửi trên web |
| sent_email | Boolean |  | không | Đã gửi email |
| sent_at | DateTime |  | có | Gửi lúc |
| notification_id | → notifications_notification | FK, UQ | có | notification |
| email_category | Char(32) |  | có | email category |
| email_pending | Boolean | IX | không | email pending |
| email_attempts | PositiveInteger |  | không | email attempts |
| email_last_attempt_at | DateTime |  | có | email last attempt at |
| email_last_error | Char(80) |  | có | email last error |

Ràng buộc: `uniq_scheduled_reminder_once`.

### pages_clubofficer

**Thành viên Ban Quản trị** (`pages.ClubOfficer`). Một người trong Ban Quản trị (Chủ nhiệm, Phó chủ nhiệm, Trưởng ban…).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| name | Char(120) |  | không | Họ tên |
| position | Char(80) |  | không | Chức vụ. Vd: Chủ nhiệm, Phó chủ nhiệm, Trưởng ban Chuyên môn |
| department_id | → organizing_department | FK | có | Ban phụ trách |
| term | Char(20) |  | không | Nhiệm kỳ |
| photo | Image(100) |  | có | Ảnh |
| user_id | → accounts_user | FK, UQ | có | Tài khoản |
| order | PositiveSmallInteger |  | không | Thứ tự |
| is_current | Boolean |  | không | Đương nhiệm |

### public_portal_contactsubmission

**Liên hệ từ Trang chủ** (`public_portal.ContactSubmission`). Tin nhắn liên hệ từ khách truy cập trang chủ KMG.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| full_name | Char(120) |  | không | Họ tên |
| email | Email(254) |  | không | Email liên hệ |
| phone | Char(20) |  | có | Số điện thoại |
| topic | Char(24) |  | không | Chủ đề Giá trị: RECRUITMENT, COLLABORATION, SPONSORSHIP, GENERAL. |
| message | Text(2000) |  | không | Nội dung liên hệ |
| status | Char(16) | IX | không | Trạng thái xử lý Giá trị: NEW, IN_PROGRESS, RESOLVED. |
| ip_hash | Char(64) |  | có | Mã băm IP (chống spam) |
| created_at | DateTime |  | có | Gửi lúc |

## Đánh giá và vinh danh

### evaluations_evaluationcycle

**Kỳ đánh giá** (`evaluations.EvaluationCycle`). Một kỳ đánh giá: khoảng thời gian, hạn phản hồi và trạng thái mở hay đã khóa.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | Mã kỳ |
| name | Char(160) |  | không | Tên kỳ đánh giá |
| starts_on | Date |  | không | Từ ngày |
| ends_on | Date |  | không | Đến ngày |
| response_deadline | Date |  | có | Hạn phản hồi của thành viên |
| status | Char(10) |  | không | Trạng thái Giá trị: OPEN, CLOSED. |
| created_by_id | → accounts_user | FK | có | created by |
| created_at | DateTime |  | có | created at |

### evaluations_memberevaluation

**Phiếu đánh giá thành viên** (`evaluations.MemberEvaluation`). Phiếu đánh giá một thành viên trong một Ban ở một kỳ, kèm số liệu hoạt động chụp lại lúc lập.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| cycle_id | → evaluations_evaluationcycle | FK | không | cycle |
| member_id | → accounts_user | FK | không | member |
| department_id | → organization_department | FK | không | department |
| status | Char(12) |  | không | Trạng thái Giá trị: DRAFT, CONFIRMED. |
| overall_rating | Char(16) |  | có | Nhận định tổng quát Giá trị: NEEDS_SUPPORT, DEVELOPING, MEETS, STRONG, EXEMPLARY. |
| strengths | Text |  | có | Điểm mạnh ghi nhận |
| growth_areas | Text |  | có | Định hướng cải thiện mang tính xây dựng |
| development_plan | Text |  | có | Kế hoạch phát triển kỳ tới |
| telemetry_snapshot | JSON |  | có | Số liệu hoạt động tự động |
| drafted_by_id | → accounts_user | FK | không | drafted by |
| finalized_by_id | → accounts_user | FK | có | finalized by |
| finalized_at | DateTime |  | có | finalized at |
| created_at | DateTime |  | có | created at |
| updated_at | DateTime |  | có | updated at |

Ràng buộc: `uniq_eval_cycle_member_department`.

### evaluations_evaluationcriterionscore

**Điểm tiêu chí** (`evaluations.EvaluationCriterionScore`). Mức đánh giá cho từng tiêu chí, gồm bằng chứng hệ thống tự lấy và nhận xét của người đánh giá.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| evaluation_id | → evaluations_memberevaluation | FK | không | evaluation |
| criterion | Char(24) |  | không | Tiêu chí Giá trị: TASK_COMPLETION, ATTENDANCE, PROFESSIONAL_SKILL, TRAINING_GROWTH, TEAMWORK, INITIATIVE, CULTURE. |
| rating_level | PositiveSmallInteger |  | không | Mức độ (1-5) Giá trị: 1, 2, 3, 4, 5. |
| auto_evidence | Char(255) |  | có | Minh chứng tự động |
| comment | Char(500) |  | có | Nhận xét |

Ràng buộc: `uniq_eval_criterion`.

### evaluations_evaluationresponse

**Phản hồi đánh giá** (`evaluations.EvaluationResponse`). Phản hồi hai chiều về phiếu đánh giá (`BE-06`) — KHÔNG phải đơn khiếu nại.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| evaluation_id | → evaluations_memberevaluation | FK | không | evaluation |
| author_id | → accounts_user | FK | không | author |
| is_member_response | Boolean |  | không | is member response |
| message | Text |  | không | Nội dung phản hồi |
| created_at | DateTime |  | có | created at |

### evaluations_memberrecognition

**Vinh danh thành viên** (`evaluations.MemberRecognition`). Một lượt vinh danh: do người này đề cử và phải có người khác xác nhận.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| recipient_id | → accounts_user | FK | không | recipient |
| scope | Char(12) |  | không | scope Giá trị: CLUB, DEPARTMENT. |
| department_id | → organization_department | FK | có | department |
| cycle_id | → evaluations_evaluationcycle | FK | có | cycle |
| title | Char(160) |  | không | Danh hiệu |
| citation | Text |  | không | Lời vinh danh |
| status | Char(12) |  | không | status Giá trị: PROPOSED, VERIFIED, REJECTED. |
| is_public | Boolean |  | không | Hiển thị trên Trang chủ công khai |
| proposed_by_id | → accounts_user | FK | không | proposed by |
| verified_by_id | → accounts_user | FK | có | verified by |
| verified_at | DateTime |  | có | verified at |
| created_at | DateTime |  | có | created at |

## KMG AI

### aiassist_clubknowledge

**Tri thức CLB (RAG)** (`aiassist.ClubKnowledge`). Một mục tri thức/FAQ của CLB dùng làm dữ liệu nền (RAG) cho trợ lý AI.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| knowledge_id | Char(64) | UQ, IX | có | Mã định danh. Mã duy nhất (vd: K01, MUSIC-K01) để đồng bộ không trùng lặp. |
| title | Char(160) |  | không | Tiêu đề |
| category | Char(16) |  | không | Danh mục Giá trị: GENERAL, EVENT, RECRUITMENT, FINANCE, RULE, MUSIC, STUDENT_LIFE, TRAINING, TECH. |
| visibility | Char(16) | IX | không | Phân loại truy cập Giá trị: PUBLIC, INTERNAL, CONFIDENTIAL. |
| approval_status | Char(16) | IX | không | Trạng thái phê duyệt Giá trị: DRAFT, PENDING, APPROVED, ARCHIVED. |
| keywords | Char(255) |  | có | Từ khoá gợi nhớ. Phân cách bằng dấu phẩy, vd: tuyen quan, casting, ban truyen thong |
| content | Text |  | không | Nội dung tri thức |
| source_urls | JSON |  | có | Nguồn tham chiếu |
| source_note | Char(255) |  | có | Ghi chú nguồn |
| version | Char(24) |  | không | Phiên bản |
| effective_date | Date |  | có | Ngày hiệu lực |
| owner_id | → accounts_user | FK | có | Người phụ trách |
| is_admin_edited | Boolean |  | không | Đã được quản trị chỉnh sửa |
| revision_history | JSON |  | có | Lịch sử chỉnh sửa |
| priority | PositiveSmallInteger |  | không | Độ ưu tiên. Số càng nhỏ càng ưu tiên khi ngữ cảnh dài. |
| is_active | Boolean |  | không | Đang áp dụng |
| updated_at | DateTime |  | có | Cập nhật lúc |

### aiassist_aipromptprofile

**Cấu hình Prompt AI** (`aiassist.AIPromptProfile`). Cấu hình giọng văn, chỉ dẫn bổ sung và ví dụ Few-Shot cho từng tác vụ AI. Cho phép Ban Chủ nhiệm tinh chỉnh hành vi AI ngay trên Admin/Studio mà không sửa code.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| task_key | Char(32) | UQ | không | Tác vụ AI Giá trị: chatbot, suggest_tasks, event_marketing, screen_application, postmortem, proposal_review, operations_analytics, social_digest. |
| brand_voice | Text |  | có | Giọng văn thương hiệu (Brand Voice). Mô tả phong cách trả lời mong muốn của CLB. |
| extra_instructions | Text |  | có | Chỉ dẫn bổ sung. Các quy tắc riêng áp dụng thêm vào prompt gốc. |
| few_shot_examples | JSON |  | có | Ví dụ mẫu Few-Shot. Danh sách JSON các cặp mẫu: [{"input": "...", "output": "..."}] |
| is_active | Boolean |  | không | Đang kích hoạt |
| updated_at | DateTime |  | có | Cập nhật lúc |

### aiassist_aiinteractionlog

**Nhật ký tương tác AI** (`aiassist.AIInteractionLog`). Nhật ký hỏi đáp phục vụ đánh giá chất lượng. Không có trường user/IP. Nội dung được che PII theo mẫu (aiassist/privacy.py, xem giới hạn ở đó); câu trả lời cá nhân (vé, công việc) không được lưu.

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| question | Char(500) |  | không | Câu hỏi (đã che PII) |
| intent | Char(64) |  | có | Ý định nhận diện |
| source | Char(16) |  | không | Nguồn trả lời |
| answer_preview | Text |  | có | Câu trả lời |
| feedback | Char(8) |  | không | Đánh giá người dùng Giá trị: NONE, UP, DOWN. |
| feedback_note | Char(255) |  | có | Góp ý ngắn |
| classification | Char(16) | IX | không | Phân loại dữ liệu Giá trị: PUBLIC, INTERNAL, CONFIDENTIAL, PRIVATE_PII. |
| latency_ms | PositiveInteger |  | có | Thời gian xử lý (ms) |
| model_name | Char(64) |  | có | Model AI |
| prompt_version | Char(12) |  | có | Phiên bản prompt |
| created_at | DateTime |  | có | Thời gian |

### aiassist_musiclearningprofile

**Hồ sơ học nhạc AI** (`aiassist.MusicLearningProfile`). Hồ sơ học nhạc cá nhân hóa của thành viên/sinh viên (cho phép bật/tắt/xóa).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK, UQ | không | Người học |
| personalization_enabled | Boolean |  | không | Cho phép cá nhân hóa AI |
| instrument | Char(64) |  | không | Nhạc cụ / Bộ môn chính |
| level | Char(16) |  | không | Trình độ hiện tại Giá trị: NEWBIE, BASIC, INTERMEDIATE, ADVANCED. |
| goal | Char(200) |  | có | Mục tiêu học tập |
| favorite_genres | Char(160) |  | có | Thể loại yêu thích |
| daily_minutes | PositiveSmallInteger |  | không | Thời gian tập mỗi ngày (phút) |
| current_challenges | Text |  | có | Khó khăn hiện tại |
| active_plan | JSON |  | có | Lộ trình luyện tập hiện tại |
| mentor_notes | Text |  | có | Nhận xét của mentor |
| updated_at | DateTime |  | có | Cập nhật lúc |

### aiassist_musicpracticelog

**Nhật ký luyện tập** (`aiassist.MusicPracticeLog`). Nhật ký luyện tập nhạc thực tế để tính tiến độ (không tự sinh % giả).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| profile_id | → aiassist_musiclearningprofile | FK | không | Hồ sơ học nhạc |
| practiced_at | Date |  | có | Ngày tập |
| duration_minutes | PositiveSmallInteger |  | không | Thời lượng (phút) |
| focus_topic | Char(160) |  | không | Nội dung luyện tập |
| completed_exercise | Boolean |  | không | Hoàn thành bài tập |
| self_rating | PositiveSmallInteger |  | không | Tự đánh giá (1-5) |
| notes | Char(255) |  | có | Ghi chú |
| created_at | DateTime |  | có | Ghi nhận lúc |

## Dữ liệu nghiên cứu Music Coach

### music_instrument

**instrument** (`music_coach_data.Instrument`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(32) | UQ | không | code |
| name | Char(120) |  | không | name |
| string_count | PositiveInteger |  | không | string count |
| tuning | JSON |  | có | tuning |
| enabled | Boolean |  | không | enabled |

### music_chord

**chord** (`music_coach_data.Chord`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| instrument_id | → music_instrument | FK | không | instrument |
| symbol | Char(24) |  | không | symbol |
| name | Char(120) |  | không | name |
| root_pc | PositiveInteger |  | không | root pc |
| intervals | JSON |  | có | intervals |
| status | Char(16) |  | không | status |

Ràng buộc: `mc_chord_symbol_uq`.

### music_voicing

**voicing** (`music_coach_data.Voicing`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| chord_id | → music_chord | FK | không | chord |
| code | Char(48) |  | không | code |
| frets | JSON |  | có | frets |
| source | Char(160) |  | không | source |
| status | Char(16) |  | không | status |
| notes | Text |  | có | notes |

Ràng buộc: `mc_voicing_code_uq`.

### music_finger_position

**finger position** (`music_coach_data.FingerPosition`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| voicing_id | → music_voicing | FK | không | voicing |
| string | PositiveInteger |  | không | string |
| fret | SmallInteger |  | không | fret |
| finger | PositiveSmallInteger |  | có | finger |

Ràng buộc: `mc_position_string_uq`, `mc_position_range_ck`, `mc_finger_range_ck`.

### music_error_type

**error type** (`music_coach_data.ErrorType`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(48) | UQ | không | code |
| name | Char(120) |  | không | name |
| modality | Char(24) |  | không | modality |
| guidance | Text |  | có | guidance |
| status | Char(16) |  | không | status |

### music_exercise

**exercise** (`music_coach_data.Exercise`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(48) | UQ | không | code |
| instrument_id | → music_instrument | FK | không | instrument |
| title | Char(160) |  | không | title |
| level | PositiveInteger |  | không | level |
| kind | Char(32) |  | không | kind |
| targets | JSON |  | có | targets |
| instructions | Text |  | có | instructions |
| status | Char(16) |  | không | status |

### music_metric_definition

**metric definition** (`music_coach_data.MetricDefinition`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(48) | UQ | không | code |
| name | Char(120) |  | không | name |
| unit | Char(32) |  | không | unit |
| definition | Text |  | có | definition |

### music_model_version

**model version** (`music_coach_data.ModelVersion`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(64) |  | không | code |
| version | Char(40) |  | không | version |
| modality | Char(24) |  | không | modality |
| artifact_ref | Char(255) |  | có | artifact ref |
| sha256 | Char(64) |  | có | sha256 |
| config | JSON |  | có | config |
| status | Char(16) |  | không | status |
| created_at | DateTime |  | có | created at |

Ràng buộc: `mc_model_version_uq`.

### music_dataset

**dataset** (`music_coach_data.Dataset`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(64) |  | không | code |
| version | Char(40) |  | không | version |
| title | Char(180) |  | không | title |
| source_url | URL(500) |  | có | source url |
| modality | Char(32) |  | không | modality |
| license_note | Text |  | có | license note |
| status | Char(24) |  | không | status |
| owner_id | → accounts_user | FK | có | owner |
| reviewer_id | → accounts_user | FK | có | reviewer |
| research_config | JSON |  | có | research config |
| created_at | DateTime |  | có | created at |

Ràng buộc: `mc_dataset_version_uq`.

### music_dataset_subject

**dataset subject** (`music_coach_data.DatasetSubject`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| dataset_id | → music_dataset | FK | không | dataset |
| subject_code | Char(64) |  | không | subject code |
| split | Char(16) |  | không | split |
| consent_ref | Char(160) |  | có | consent ref |
| consent_status | Char(16) |  | không | consent status |

Ràng buộc: `mc_subject_code_uq`.

### music_dataset_sample

**dataset sample** (`music_coach_data.DatasetSample`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| subject_id | → music_dataset_subject | FK | không | subject |
| sample_key | Char(96) |  | không | sample key |
| media_ref | Char(255) |  | không | media ref |
| sha256 | Char(64) |  | có | sha256 |
| annotation | JSON |  | có | annotation |
| review_status | Char(16) |  | không | review status |
| created_at | DateTime |  | có | created at |

Ràng buộc: `mc_sample_key_uq`.

### music_learning_profile

**learning profile** (`music_coach_data.LearningProfile`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK, UQ | không | user |
| level | PositiveInteger |  | không | level |
| preferences | JSON |  | có | preferences |
| updated_at | DateTime |  | có | updated at |

### music_practice_session

**practice session** (`music_coach_data.PracticeSession`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| user_id | → accounts_user | FK | không | user |
| exercise_id | → music_exercise | FK | có | exercise |
| instrument_id | → music_instrument | FK | không | instrument |
| client_key | Char(64) |  | không | client key |
| started_at | DateTime |  | có | started at |
| ended_at | DateTime |  | có | ended at |

Ràng buộc: `mc_session_client_uq`.

### music_analysis_result

**analysis result** (`music_coach_data.AnalysisResult`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| session_id | → music_practice_session | FK | không | session |
| model_version_id | → music_model_version | FK | không | model version |
| target_chord_id | → music_chord | FK | không | target chord |
| client_key | Char(64) |  | không | client key |
| status | Char(32) |  | không | status |
| schema_version | PositiveInteger |  | không | schema version |
| evidence | JSON |  | có | evidence |
| created_at | DateTime |  | có | created at |

Ràng buộc: `mc_result_client_uq`.

### music_analysis_error

**analysis error** (`music_coach_data.AnalysisError`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| result_id | → music_analysis_result | FK | không | result |
| error_type_id | → music_error_type | FK | không | error type |
| detail | JSON |  | có | detail |

Ràng buộc: `mc_result_error_uq`.

### music_evaluation_run

**evaluation run** (`music_coach_data.EvaluationRun`).

| Cột | Kiểu | Khoá | Bỏ trống | Ý nghĩa |
|---|---|---|---|---|
| id | BigAuto | PK | có | ID |
| code | Char(80) | UQ | không | code |
| model_version_id | → music_model_version | FK | không | model version |
| dataset_id | → music_dataset | FK | không | dataset |
| split | Char(16) |  | không | split |
| protocol | JSON |  | có | protocol |
| metrics | JSON |  | có | metrics |
| status | Char(16) |  | không | status |
| created_at | DateTime |  | có | created at |
