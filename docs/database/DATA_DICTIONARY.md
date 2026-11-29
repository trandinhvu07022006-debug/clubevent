# DATA DICTIONARY — TỪ ĐIỂN DỮ LIỆU THỰC TẾ (SQLITE & MYSQL 8.4)

Tổng hợp từ 4 nguồn đối chiếu thực tế: **113 bảng vật lý** (`101` model tường minh, `111` model gồm M2M, `112` bảng MySQL 8.4 `InnoDB`).

## `accounts_accountstatushistory`
- **App / Model:** `accounts` · `accounts.AccountStatusHistory` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_AUDIT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `old_status` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `new_status` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `changed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `accounts_auditlog`
- **App / Model:** `accounts` · `accounts.AuditLog` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_AUDIT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `action` | `varchar(80)` | `varchar(80)` | NO | — | `MUL` | — |
| `target` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `user_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `ip_address` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `metadata` | `TEXT` | `json` | NO | `_utf8mb4\'{}\'` | `DEFAULT_GENERATED` | — |

## `accounts_emailotp`
- **App / Model:** `accounts` · `accounts.EmailOTP` | **Phân loại:** Bảng xác thực và phiên đăng nhập | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_SECRET`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code_hash` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `attempts` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `used_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `accounts_emailotp_chk_1` `(`attempts` >= 0)`

## `accounts_emailverificationtoken`
- **App / Model:** `accounts` · `accounts.EmailVerificationToken` | **Phân loại:** Bảng xác thực và phiên đăng nhập | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_SECRET`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `email` | `varchar(254)` | `varchar(254)` | NO | — | `—` | — |
| `token_hash` | `varchar(64)` | `varchar(64)` | NO | — | `UNI` | — |
| `expires_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `used_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `token_hash` (token_hash)

## `accounts_otpverificationchallenge`
- **App / Model:** `accounts` · `accounts.OTPVerificationChallenge` | **Phân loại:** Bảng xác thực và phiên đăng nhập | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_SECRET`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `channel` | `varchar(10)` | `varchar(10)` | NO | — | `MUL` | — |
| `destination` | `varchar(254)` | `varchar(254)` | NO | — | `—` | — |
| `code_hash` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `attempts` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `max_attempts` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `expires_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `used_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `invalidated_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `accounts_otpverificationchallenge_chk_1` `(`attempts` >= 0)`; `accounts_otpverificationchallenge_chk_2` `(`max_attempts` >= 0)`

## `accounts_user`
- **App / Model:** `accounts` · `accounts.User` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_PII_AUTH`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `password` | `varchar(128)` | `varchar(128)` | NO | — | `—` | — |
| `last_login` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `is_superuser` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `username` | `varchar(150)` | `varchar(150)` | NO | — | `UNI` | — |
| `first_name` | `varchar(150)` | `varchar(150)` | NO | — | `—` | — |
| `last_name` | `varchar(150)` | `varchar(150)` | NO | — | `—` | — |
| `email` | `varchar(254)` | `varchar(254)` | NO | — | `—` | — |
| `is_staff` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `date_joined` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `mssv` | `varchar(20)` | `varchar(20)` | YES | — | `UNI` | — |
| `full_name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `phone` | `varchar(20)` | `varchar(20)` | NO | — | `—` | — |
| `role` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `avatar` | `varchar(100)` | `varchar(100)` | YES | — | `—` | — |
| `is_locked` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `affiliation` | `varchar(6)` | `varchar(6)` | NO | — | `—` | — |
| `school` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `email_verified_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `email_canonical` | `varchar(254)` | `varchar(254)` | NO | — | `MUL` | — |
| `account_status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `authz_version` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `display_name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `normalized_email` | `varchar(254)` | `varchar(254)` | YES | — | `UNI` | — |
| `normalized_phone` | `varchar(24)` | `varchar(24)` | YES | — | `UNI` | — |
| `phone_verified_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |

- **Unique constraints:** `mssv` (mssv); `normalized_email` (normalized_email); `normalized_phone` (normalized_phone); `username` (username)
- **Check constraints:** `accounts_user_chk_1` `(`authz_version` >= 0)`

## `accounts_user_groups`
- **App / Model:** `accounts` · `accounts.User_groups` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `group_id` | `INTEGER` | `int` | NO | — | `MUL` | `auth_group.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `accounts_user_groups_user_id_group_id_59c0b32f_uniq` (user_id, group_id)

## `accounts_user_user_permissions`
- **App / Model:** `accounts` · `accounts.User_user_permissions` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `REMAP` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `permission_id` | `INTEGER` | `int` | NO | — | `MUL` | `auth_permission.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `accounts_user_user_permi_user_id_permission_id_2ab516c2_uniq` (user_id, permission_id)

## `accounts_userprofile`
- **App / Model:** `accounts` · `accounts.UserProfile` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_PII`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `stage_name` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `bio` | `TEXT` | `longtext` | NO | — | `—` | — |
| `faculty` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `cohort` | `varchar(40)` | `varchar(40)` | NO | — | `—` | — |
| `date_of_birth` | `date` | `date` | YES | — | `—` | — |
| `social_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `privacy_show_phone` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `privacy_show_email` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `privacy_show_dob` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `UNI` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `user_id` (user_id)

## `accounts_usersession`
- **App / Model:** `accounts` · `accounts.UserSession` | **Phân loại:** Bảng xác thực và phiên đăng nhập | **Chính sách:** `MIGRATE` | **Nhóm:** Tài khoản, hồ sơ & bảo mật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_SECRET`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `session_key` | `varchar(64)` | `varchar(64)` | NO | — | `MUL` | — |
| `device_label` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `ip_address` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `user_agent` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `last_seen_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `revoked_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `revoked_reason` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `aiassist_aiinteractionlog`
- **App / Model:** `aiassist` · `aiassist.AIInteractionLog` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Dữ liệu tri thức KMG AI & Học nhạc
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `question` | `varchar(500)` | `varchar(500)` | NO | — | `—` | — |
| `intent` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `source` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `answer_preview` | `TEXT` | `longtext` | NO | — | `—` | — |
| `feedback` | `varchar(8)` | `varchar(8)` | NO | — | `—` | — |
| `feedback_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `latency_ms` | `integer unsigned` | `int unsigned` | YES | — | `—` | — |
| `model_name` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `prompt_version` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `classification` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |

- **Check constraints:** `aiassist_aiinteractionlog_chk_1` `(`latency_ms` >= 0)`

## `aiassist_aipromptprofile`
- **App / Model:** `aiassist` · `aiassist.AIPromptProfile` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Dữ liệu tri thức KMG AI & Học nhạc
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `task_key` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `brand_voice` | `TEXT` | `longtext` | NO | — | `—` | — |
| `extra_instructions` | `TEXT` | `longtext` | NO | — | `—` | — |
| `few_shot_examples` | `TEXT` | `json` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |

- **Unique constraints:** `task_key` (task_key)

## `aiassist_clubknowledge`
- **App / Model:** `aiassist` · `aiassist.ClubKnowledge` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Dữ liệu tri thức KMG AI & Học nhạc
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `category` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `keywords` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `content` | `TEXT` | `longtext` | NO | — | `—` | — |
| `priority` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `visibility` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `approval_status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `effective_date` | `date` | `date` | YES | — | `—` | — |
| `is_admin_edited` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `knowledge_id` | `varchar(64)` | `varchar(64)` | YES | — | `UNI` | — |
| `owner_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `revision_history` | `TEXT` | `json` | NO | `_utf8mb4\'[]\'` | `DEFAULT_GENERATED` | — |
| `source_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `source_urls` | `TEXT` | `json` | NO | `_utf8mb4\'[]\'` | `DEFAULT_GENERATED` | — |
| `version` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |

- **Unique constraints:** `knowledge_id` (knowledge_id)
- **Check constraints:** `aiassist_clubknowledge_chk_1` `(`priority` >= 0)`

## `aiassist_musiclearningprofile`
- **App / Model:** `aiassist` · `aiassist.MusicLearningProfile` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Dữ liệu tri thức KMG AI & Học nhạc
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `personalization_enabled` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `instrument` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `level` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `goal` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `favorite_genres` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `daily_minutes` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `current_challenges` | `TEXT` | `longtext` | NO | — | `—` | — |
| `active_plan` | `TEXT` | `json` | NO | — | `—` | — |
| `mentor_notes` | `TEXT` | `longtext` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `UNI` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `user_id` (user_id)
- **Check constraints:** `aiassist_musiclearningprofile_chk_1` `(`daily_minutes` >= 0)`

## `aiassist_musicpracticelog`
- **App / Model:** `aiassist` · `aiassist.MusicPracticeLog` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Dữ liệu tri thức KMG AI & Học nhạc
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `practiced_at` | `date` | `date` | NO | — | `—` | — |
| `duration_minutes` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `focus_topic` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `completed_exercise` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `self_rating` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `notes` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `profile_id` | `bigint` | `bigint` | NO | — | `MUL` | `aiassist_musiclearningprofile.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `aiassist_musicpracticelog_chk_1` `(`duration_minutes` >= 0)`; `aiassist_musicpracticelog_chk_2` `(`self_rating` >= 0)`

## `auth_group`
- **App / Model:** `auth` · `auth.Group` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Phân quyền hệ thống Django
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `SYSTEM_META`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `int` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(150)` | `varchar(150)` | NO | — | `UNI` | — |

- **Unique constraints:** `name` (name)

## `auth_group_permissions`
- **App / Model:** `auth` · `auth.Group_permissions` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `REMAP` | **Nhóm:** Phân quyền hệ thống Django
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `group_id` | `INTEGER` | `int` | NO | — | `MUL` | `auth_group.id` (`ON DELETE NO ACTION`) |
| `permission_id` | `INTEGER` | `int` | NO | — | `MUL` | `auth_permission.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (group_id, permission_id)

## `auth_permission`
- **App / Model:** `auth` · `auth.Permission` | **Phân loại:** Bảng phân quyền | **Chính sách:** `REMAP` | **Nhóm:** Phân quyền hệ thống Django
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `SYSTEM_META`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `int` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `content_type_id` | `INTEGER` | `int` | NO | — | `MUL` | `django_content_type.id` (`ON DELETE NO ACTION`) |
| `codename` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |

- **Unique constraints:** `auth_permission_content_type_id_codename_01ab375a_uniq` (content_type_id, codename)

## `django_admin_log`
- **App / Model:** `admin` · `admin.LogEntry` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `REMAP` | **Nhóm:** Nhật ký Django Admin
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_AUDIT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `int` | NO | — | `PRI auto_increment` | — |
| `action_time` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `object_id` | `TEXT` | `longtext` | YES | — | `—` | — |
| `object_repr` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `action_flag` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `change_message` | `TEXT` | `longtext` | NO | — | `—` | — |
| `content_type_id` | `INTEGER` | `int` | YES | — | `MUL` | `django_content_type.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `django_admin_log_chk_1` `(`action_flag` >= 0)`

## `django_content_type`
- **App / Model:** `contenttypes` · `contenttypes.ContentType` | **Phân loại:** Bảng Django system | **Chính sách:** `REMAP` | **Nhóm:** Hệ thống Django ContentType
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `SYSTEM_META`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `int` | NO | — | `PRI auto_increment` | — |
| `app_label` | `varchar(100)` | `varchar(100)` | NO | — | `MUL` | — |
| `model` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |

- **Unique constraints:** `django_content_type_app_label_model_76bd3d3b_uniq` (app_label, model)

## `django_migrations`
- **App / Model:** `django_internal` · `migrations.Migration` | **Phân loại:** Bảng Django system | **Chính sách:** `EXCLUDED_APPROVED` | **Nhóm:** Hệ thống
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `SYSTEM_META`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `app` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `name` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `applied` | `datetime` | `datetime(6)` | NO | — | `—` | — |

## `django_session`
- **App / Model:** `sessions` · `sessions.Session` | **Phân loại:** Bảng xác thực và phiên đăng nhập | **Chính sách:** `EXCLUDED_APPROVED` | **Nhóm:** Phiên đăng nhập Django
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `session_key` | **Độ nhạy cảm:** `HIGH_SECRET`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `session_key` | `varchar(40)` | `varchar(40)` | NO | — | `PRI` | — |
| `session_data` | `TEXT` | `longtext` | NO | — | `—` | — |
| `expire_date` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |

## `evaluations_evaluationcriterionscore`
- **App / Model:** `evaluations` · `evaluations.EvaluationCriterionScore` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đánh giá thành viên 7 tiêu chí & Vinh danh
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `criterion` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `rating_level` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `auto_evidence` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `comment` | `varchar(500)` | `varchar(500)` | NO | — | `—` | — |
| `evaluation_id` | `bigint` | `bigint` | NO | — | `MUL` | `evaluations_memberevaluation.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_eval_criterion` (evaluation_id, criterion)
- **Check constraints:** `evaluations_evaluationcriterionscore_chk_1` `(`rating_level` >= 0)`

## `evaluations_evaluationcycle`
- **App / Model:** `evaluations` · `evaluations.EvaluationCycle` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đánh giá thành viên 7 tiêu chí & Vinh danh
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `name` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `starts_on` | `date` | `date` | NO | — | `—` | — |
| `ends_on` | `date` | `date` | NO | — | `—` | — |
| `response_deadline` | `date` | `date` | YES | — | `—` | — |
| `status` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `code` (code)

## `evaluations_evaluationresponse`
- **App / Model:** `evaluations` · `evaluations.EvaluationResponse` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đánh giá thành viên 7 tiêu chí & Vinh danh
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `is_member_response` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `message` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `author_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `evaluation_id` | `bigint` | `bigint` | NO | — | `MUL` | `evaluations_memberevaluation.id` (`ON DELETE NO ACTION`) |

## `evaluations_memberevaluation`
- **App / Model:** `evaluations` · `evaluations.MemberEvaluation` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đánh giá thành viên 7 tiêu chí & Vinh danh
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `status` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `overall_rating` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `strengths` | `TEXT` | `longtext` | NO | — | `—` | — |
| `growth_areas` | `TEXT` | `longtext` | NO | — | `—` | — |
| `development_plan` | `TEXT` | `longtext` | NO | — | `—` | — |
| `telemetry_snapshot` | `TEXT` | `json` | NO | — | `—` | — |
| `finalized_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `cycle_id` | `bigint` | `bigint` | NO | — | `MUL` | `evaluations_evaluationcycle.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `drafted_by_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `finalized_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `member_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_eval_cycle_member_department` (cycle_id, member_id, department_id)

## `evaluations_memberrecognition`
- **App / Model:** `evaluations` · `evaluations.MemberRecognition` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đánh giá thành viên 7 tiêu chí & Vinh danh
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `scope` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `title` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `citation` | `TEXT` | `longtext` | NO | — | `—` | — |
| `status` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `is_public` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `verified_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `cycle_id` | `bigint` | `bigint` | YES | — | `MUL` | `evaluations_evaluationcycle.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `proposed_by_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `recipient_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `verified_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `events_event`
- **App / Model:** `events` · `events.Event` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Sự kiện & Loại vé
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_PUBLIC`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `location` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `starts_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `register_deadline` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `capacity` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `cover` | `varchar(100)` | `varchar(100)` | YES | — | `—` | — |
| `status` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `budget` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `category` | `varchar(10)` | `varchar(10)` | NO | — | `MUL` | — |
| `ends_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `reminder_sent_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `require_id_check` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `visibility` | `varchar(12)` | `varchar(12)` | NO | — | `MUL` | — |

- **Check constraints:** `events_event_chk_1` `(`capacity` >= 0)`; `events_event_chk_2` `(`budget` >= 0)`

## `events_tickettype`
- **App / Model:** `events` · `events.TicketType` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Sự kiện & Loại vé
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_PUBLIC`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |
| `price` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `quota` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `sold` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `event_id` | `bigint` | `bigint` | NO | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `events_tickettype_chk_1` `(`price` >= 0)`; `events_tickettype_chk_2` `(`quota` >= 0)`; `events_tickettype_chk_3` `(`sold` >= 0)`

## `feedback_feedback`
- **App / Model:** `feedback` · `feedback.Feedback` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Phản hồi sau sự kiện
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `rating` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `content` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `event_id` | `bigint` | `bigint` | NO | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `unique_feedback_per_user_event` (event_id, user_id)
- **Check constraints:** `feedback_feedback_chk_1` `(`rating` >= 0)`

## `feedback_feedbacksummary`
- **App / Model:** `feedback` · `feedback.FeedbackSummary` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Phản hồi sau sự kiện
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `positive` | `TEXT` | `longtext` | NO | — | `—` | — |
| `negative` | `TEXT` | `longtext` | NO | — | `—` | — |
| `suggestion` | `TEXT` | `longtext` | NO | — | `—` | — |
| `feedback_count` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `generated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `event_id` | `bigint` | `bigint` | NO | — | `UNI` | `events_event.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `event_id` (event_id)
- **Check constraints:** `feedback_feedbacksummary_chk_1` `(`feedback_count` >= 0)`

## `finance_financialtransaction`
- **App / Model:** `finance` · `finance.FinancialTransaction` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Sổ cái Tài chính Bất biến & Đóng góp Quỹ
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_FINANCIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `tx_code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `tx_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `status` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `amount` | `bigint unsigned` | `bigint unsigned` | NO | — | `—` | — |
| `adjustment_direction` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `transaction_date` | `date` | `date` | NO | — | `MUL` | — |
| `receipt` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |
| `receipt_original_name` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `receipt_content_type` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `receipt_checksum_sha256` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `approved_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `rejection_reason` | `varchar(300)` | `varchar(300)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `adjusted_from_id` | `bigint` | `bigint` | YES | — | `MUL` | `finance_financialtransaction.id` (`ON DELETE NO ACTION`) |
| `approved_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `club_event_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_clubeventprofile.id` (`ON DELETE NO ACTION`) |
| `created_by_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `legacy_expense_id` | `bigint` | `bigint` | YES | — | `UNI` | `organizing_expense.id` (`ON DELETE NO ACTION`) |
| `category_id` | `bigint` | `bigint` | NO | — | `MUL` | `finance_fundcategory.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `legacy_expense_id` (legacy_expense_id); `tx_code` (tx_code)
- **Check constraints:** `finance_financialtransaction_chk_1` `(`amount` >= 0)`; `fin_confirmed_independent_checker` `((`status` <> _utf8mb4\'CONFIRMED\') or ((`approved_at` is not null) and (`approved_by_id` is not null) and ((`approved_by_id` <> `created_by_id`) or (`approved_by_id` is null))))`

## `finance_fundcategory`
- **App / Model:** `finance` · `finance.FundCategory` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Sổ cái Tài chính Bất biến & Đóng góp Quỹ
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `tx_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `description` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `display_order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |

- **Unique constraints:** `code` (code)
- **Check constraints:** `finance_fundcategory_chk_1` `(`display_order` >= 0)`

## `finance_membercontribution`
- **App / Model:** `finance` · `finance.MemberContribution` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Sổ cái Tài chính Bất biến & Đóng góp Quỹ
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_FINANCIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `period_label` | `varchar(60)` | `varchar(60)` | NO | — | `MUL` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `amount` | `bigint unsigned` | `bigint unsigned` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `paid_on` | `date` | `date` | YES | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `ledger_transaction_id` | `bigint` | `bigint` | YES | — | `UNI` | `finance_financialtransaction.id` (`ON DELETE NO ACTION`) |
| `member_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `recorded_by_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `ledger_transaction_id` (ledger_transaction_id)
- **Check constraints:** `finance_membercontribution_chk_1` `(`amount` >= 0)`

## `notifications_notification`
- **App / Model:** `notifications` · `notifications.Notification` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thông báo & Lịch nhắc tự động
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `kind` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `title` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `message` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `url` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `is_read` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `notifications_notificationpreference`
- **App / Model:** `notifications` · `notifications.NotificationPreference` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thông báo & Lịch nhắc tự động
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `email_important` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `email_task_deadline` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `email_event_rsvp` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `web_push_enabled` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `UNI` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `user_id` (user_id)

## `notifications_pushsubscription`
- **App / Model:** `notifications` · `notifications.PushSubscription` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thông báo & Lịch nhắc tự động
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `endpoint` | `varchar(500)` | `varchar(500)` | NO | — | `—` | — |
| `p256dh` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `auth` | `varchar(128)` | `varchar(128)` | NO | — | `—` | — |
| `user_agent` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_push_sub_user_endpoint` (user_id, endpoint)

## `notifications_scheduledreminder`
- **App / Model:** `notifications` · `notifications.ScheduledReminder` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thông báo & Lịch nhắc tự động
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `target_type` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `target_id` | `bigint unsigned` | `bigint unsigned` | NO | — | `—` | — |
| `stage` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `sent_in_app` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `sent_email` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `sent_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `email_category` | `varchar(32)` | `varchar(32)` | NO | — | `—` | — |
| `email_pending` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `email_attempts` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `email_last_attempt_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `email_last_error` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `notification_id` | `bigint` | `bigint` | YES | — | `UNI` | `notifications_notification.id` (`ON DELETE NO ACTION`) |
| `recipient_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `notification_id` (notification_id); `uniq_scheduled_reminder_once` (target_type, target_id, recipient_id, stage)
- **Check constraints:** `notifications_scheduledreminder_chk_1` `(`target_id` >= 0)`; `notifications_scheduledreminder_chk_2` `(`email_attempts` >= 0)`

## `operations_appeal`
- **App / Model:** `operations` · `operations.Appeal` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `target_type` | `varchar(28)` | `varchar(28)` | NO | — | `—` | — |
| `reason` | `TEXT` | `longtext` | NO | — | `—` | — |
| `evidence_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `status` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `decided_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `decision_note` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `appellant_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `decided_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `original_actor_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `discipline_case_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_disciplinecase.id` (`ON DELETE NO ACTION`) |
| `task_review_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_taskreview.id` (`ON DELETE NO ACTION`) |

## `operations_clubannouncement`
- **App / Model:** `operations` · `operations.ClubAnnouncement` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `content` | `TEXT` | `longtext` | NO | — | `—` | — |
| `is_pinned` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `send_email` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `recipient_count` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `published_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `operations_clubannouncement_chk_1` `(`recipient_count` >= 0)`

## `operations_clubeventprofile`
- **App / Model:** `operations` · `operations.ClubEventProfile` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `event_scope` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `approval_status` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `require_club_rsvp` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `default_opt_out_rsvp` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `rsvp_freeze_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `rsvp_frozen_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `proposal_note` | `TEXT` | `longtext` | NO | — | `—` | — |
| `review_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `approved_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `published_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `approved_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `event_id` | `bigint` | `bigint` | NO | — | `UNI` | `events_event.id` (`ON DELETE NO ACTION`) |
| `lead_department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `policy_version_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_policyversion.id` (`ON DELETE NO ACTION`) |
| `proposed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `event_id` (event_id)

## `operations_clubtask`
- **App / Model:** `operations` · `operations.ClubTask` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `category_tag` | `varchar(60)` | `varchar(60)` | NO | — | `—` | — |
| `priority` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `workflow_status` | `varchar(24)` | `varchar(24)` | NO | — | `MUL` | — |
| `submission_mode` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `progress_percent` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `deadline` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `reassignment_needed` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `reassignment_reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `completed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `event_id` | `bigint` | `bigint` | YES | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |
| `recommended_skill_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_skill.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `operations_clubtask_chk_1` `(`progress_percent` >= 0)`

## `operations_clubtaskassignee`
- **App / Model:** `operations` · `operations.ClubTaskAssignee` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `role` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `personal_status` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `progress_percent` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `accepted_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `assigned_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `assigned_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `task_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_clubtask.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_club_task_assignee` (task_id, user_id)
- **Check constraints:** `operations_clubtaskassignee_chk_1` `(`progress_percent` >= 0)`

## `operations_disciplinecase`
- **App / Model:** `operations` · `operations.DisciplineCase` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `trigger_type` | `varchar(32)` | `varchar(32)` | NO | — | `MUL` | — |
| `term_label` | `varchar(40)` | `varchar(40)` | NO | — | `—` | — |
| `violation_count` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `threshold_applied` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `summary` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `evidence_snapshot` | `TEXT` | `json` | NO | — | `—` | — |
| `status` | `varchar(24)` | `varchar(24)` | NO | — | `MUL` | — |
| `reviewed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `resolution_note` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `policy_version_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_policyversion.id` (`ON DELETE NO ACTION`) |
| `reviewed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `target_user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `operations_disciplinecase_chk_1` `(`violation_count` >= 0)`; `operations_disciplinecase_chk_2` `(`threshold_applied` >= 0)`

## `operations_eventattendance`
- **App / Model:** `operations` · `operations.EventAttendance` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `rsvp_status` | `varchar(24)` | `varchar(24)` | NO | — | `MUL` | — |
| `decline_reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `exemption_reviewed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `exemption_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `checkin_status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `checked_in_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `responded_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `checked_in_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `club_event_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_clubeventprofile.id` (`ON DELETE NO ACTION`) |
| `exemption_reviewed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_club_event_attendance_user` (club_event_id, user_id)

## `operations_eventattendancehistory`
- **App / Model:** `operations` · `operations.EventAttendanceHistory` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `previous_rsvp_status` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `new_rsvp_status` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `actor_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `attendance_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_eventattendance.id` (`ON DELETE NO ACTION`) |

## `operations_eventdepartmentrole`
- **App / Model:** `operations` · `operations.EventDepartmentRole` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `role_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `responsibility_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `club_event_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_clubeventprofile.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_club_event_dept_role` (club_event_id, department_id)

## `operations_taskextensionrequest`
- **App / Model:** `operations` · `operations.TaskExtensionRequest` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `requested_deadline` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `reviewed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `review_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `requested_by_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `reviewed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `task_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_clubtask.id` (`ON DELETE NO ACTION`) |

## `operations_taskreview`
- **App / Model:** `operations` · `operations.TaskReview` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `decision` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `quality_score` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `feedback` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `reviewer_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `task_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_clubtask.id` (`ON DELETE NO ACTION`) |
| `submission_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_tasksubmission.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `operations_taskreview_chk_1` `(`quality_score` >= 0)`

## `operations_tasksubmission`
- **App / Model:** `operations` · `operations.TaskSubmission` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý công việc, Sự kiện nội bộ, Điểm danh RSVP & Kỷ luật
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `submission_note` | `TEXT` | `longtext` | NO | — | `—` | — |
| `evidence_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `attachment` | `varchar(100)` | `varchar(100)` | YES | — | `—` | — |
| `is_late` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `submitted_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `submitted_by_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `task_id` | `bigint` | `bigint` | NO | — | `MUL` | `operations_clubtask.id` (`ON DELETE NO ACTION`) |

## `organization_appointment`
- **App / Model:** `organization` · `organization.Appointment` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `scope_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `title_note` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `term_label` | `varchar(40)` | `varchar(40)` | NO | — | `—` | — |
| `started_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `ends_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `ended_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `ended_reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `singleton_active_key` | `varchar(120)` | `varchar(120)` | YES | — | `UNI` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `appointed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `event_id` | `bigint` | `bigint` | YES | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |
| `revoked_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `position_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_position.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `singleton_active_key` (singleton_active_key)

## `organization_clubmembership`
- **App / Model:** `organization` · `organization.ClubMembership` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `member_code` | `varchar(24)` | `varchar(24)` | NO | — | `UNI` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `joined_at` | `date` | `date` | NO | — | `—` | — |
| `left_at` | `date` | `date` | YES | — | `—` | — |
| `suspended_until` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `suspended_reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `is_featured` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `featured_title` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `approved_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `UNI` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `member_code` (member_code); `user_id` (user_id)

## `organization_department`
- **App / Model:** `organization` · `organization.Department` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `slug` | `varchar(80)` | `varchar(80)` | NO | — | `UNI` | — |
| `short_description` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `icon` | `varchar(60)` | `varchar(60)` | NO | — | `—` | — |
| `is_demo` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `custom_categories` | `TEXT` | `json` | NO | — | `—` | — |
| `display_order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |

- **Unique constraints:** `code` (code); `slug` (slug)
- **Check constraints:** `organization_department_chk_1` `(`display_order` >= 0)`

## `organization_departmentmembership`
- **App / Model:** `organization` · `organization.DepartmentMembership` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `joined_at` | `date` | `date` | NO | — | `—` | — |
| `left_at` | `date` | `date` | YES | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_dept_membership_user_dept` (user_id, department_id)

## `organization_memberlifecycleevent`
- **App / Model:** `organization` · `organization.MemberLifecycleEvent` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `event_type` | `varchar(24)` | `varchar(24)` | NO | — | `MUL` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `metadata` | `TEXT` | `json` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `actor_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `organization_membershipapplication`
- **App / Model:** `organization` · `organization.MembershipApplication` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_PII`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `declared_skills_text` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `motivation` | `TEXT` | `longtext` | NO | — | `—` | — |
| `portfolio_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `screening_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `screened_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `reviewed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `decision_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `primary_department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `reviewed_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `screened_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `secondary_department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `organization_permission`
- **App / Model:** `organization` · `organization.Permission` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(64)` | `varchar(64)` | NO | — | `UNI` | — |
| `name` | `varchar(140)` | `varchar(140)` | NO | — | `—` | — |
| `module` | `varchar(40)` | `varchar(40)` | NO | — | `MUL` | — |
| `scope_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `is_mutation` | `bool` | `tinyint(1)` | NO | — | `—` | — |

- **Unique constraints:** `code` (code)

## `organization_permissiongrant`
- **App / Model:** `organization` · `organization.PermissionGrant` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `bundle_code` | `varchar(40)` | `varchar(40)` | NO | — | `—` | — |
| `scope_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `starts_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `expires_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `revoked_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `bound_appointment_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_appointment.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `granted_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `grantee_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `revoked_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `organization_permissiongrant_custom_permissions`
- **App / Model:** `organization` · `organization.PermissionGrant_custom_permissions` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `permissiongrant_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_permissiongrant.id` (`ON DELETE NO ACTION`) |
| `permission_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_permission.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `organization_permissiong_permissiongrant_id_permi_37645c65_uniq` (permissiongrant_id, permission_id)

## `organization_policyversion`
- **App / Model:** `organization` · `organization.PolicyVersion` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `policy_key` | `varchar(64)` | `varchar(64)` | NO | — | `MUL` | — |
| `version_number` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `title` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `config` | `TEXT` | `json` | NO | — | `—` | — |
| `is_current` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `effective_from` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `approved_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_policy_key_version` (policy_key, version_number)
- **Check constraints:** `organization_policyversion_chk_1` `(`version_number` >= 0)`

## `organization_position`
- **App / Model:** `organization` · `organization.Position` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `name` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `scope_type` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `is_officer` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `is_singleton` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `is_read_only` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `rank_order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |

- **Unique constraints:** `code` (code)
- **Check constraints:** `organization_position_chk_1` `(`rank_order` >= 0)`

## `organization_positionpermission`
- **App / Model:** `organization` · `organization.PositionPermission` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `permission_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_permission.id` (`ON DELETE NO ACTION`) |
| `position_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_position.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_position_permission` (position_id, permission_id)

## `organization_resourceaccessrule`
- **App / Model:** `organization` · `organization.ResourceAccessRule` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `resource_type` | `varchar(40)` | `varchar(40)` | NO | — | `—` | — |
| `resource_code` | `varchar(80)` | `varchar(80)` | NO | — | `UNI` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `classification` | `varchar(28)` | `varchar(28)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `recommended_skill_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_skill.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `resource_code` (resource_code)

## `organization_resourceaccessrule_allowed_positions`
- **App / Model:** `organization` · `organization.ResourceAccessRule_allowed_positions` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `resourceaccessrule_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_resourceaccessrule.id` (`ON DELETE NO ACTION`) |
| `position_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_position.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `organization_resourceacc_resourceaccessrule_id_po_552ad68e_uniq` (resourceaccessrule_id, position_id)

## `organization_resourceaccessrule_allowed_users`
- **App / Model:** `organization` · `organization.ResourceAccessRule_allowed_users` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `resourceaccessrule_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_resourceaccessrule.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `organization_resourceacc_resourceaccessrule_id_us_43e70e54_uniq` (resourceaccessrule_id, user_id)

## `organization_skill`
- **App / Model:** `organization` · `organization.Skill` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(40)` | `varchar(40)` | NO | — | `UNI` | — |
| `name` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `description` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `category_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_skillcategory.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `code` (code)

## `organization_skillcategory`
- **App / Model:** `organization` · `organization.SkillCategory` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `name` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `display_order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `code` (code)
- **Check constraints:** `organization_skillcategory_chk_1` `(`display_order` >= 0)`

## `organization_userskill`
- **App / Model:** `organization` · `organization.UserSkill` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Thành viên CLB, Ban, Nhiệm kỳ, Chức vụ, Ủy quyền & Kỹ năng
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `proficiency` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `verification_status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `experience_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `evidence_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `verified_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `review_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `skill_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_skill.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `verified_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_user_skill_pair` (user_id, skill_id)

## `organizing_department`
- **App / Model:** `organizing` · `organizing.Department` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý Ban/Công việc/Chi tiêu Legacy
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(80)` | `varchar(80)` | NO | — | `UNI` | — |
| `slug` | `varchar(80)` | `varchar(80)` | NO | — | `UNI` | — |
| `description` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `icon` | `varchar(40)` | `varchar(40)` | NO | — | `—` | — |
| `order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `lead_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `name` (name); `slug` (slug)
- **Check constraints:** `organizing_department_chk_1` `(`order` >= 0)`

## `organizing_department_members`
- **App / Model:** `organizing` · `organizing.Department_members` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý Ban/Công việc/Chi tiêu Legacy
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organizing_department.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `organizing_department_me_department_id_user_id_78573d6b_uniq` (department_id, user_id)

## `organizing_eventpostmortem`
- **App / Model:** `organizing` · `organizing.EventPostMortem` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý Ban/Công việc/Chi tiêu Legacy
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `executive_summary` | `TEXT` | `longtext` | NO | — | `—` | — |
| `highlights` | `TEXT` | `json` | NO | — | `—` | — |
| `financial_analysis` | `TEXT` | `longtext` | NO | — | `—` | — |
| `feedback_analysis` | `TEXT` | `longtext` | NO | — | `—` | — |
| `lessons_learned` | `TEXT` | `json` | NO | — | `—` | — |
| `action_items` | `TEXT` | `json` | NO | — | `—` | — |
| `stats_snapshot` | `TEXT` | `json` | NO | — | `—` | — |
| `markdown_content` | `TEXT` | `longtext` | NO | — | `—` | — |
| `generated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `event_id` | `bigint` | `bigint` | NO | — | `UNI` | `events_event.id` (`ON DELETE NO ACTION`) |
| `generated_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `event_id` (event_id)

## `organizing_expense`
- **App / Model:** `organizing` · `organizing.Expense` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý Ban/Công việc/Chi tiêu Legacy
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_FINANCIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `category` | `varchar(6)` | `varchar(6)` | NO | — | `—` | — |
| `amount` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `spent_on` | `date` | `date` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `receipt` | `varchar(100)` | `varchar(100)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `event_id` | `bigint` | `bigint` | NO | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |
| `paid_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `organizing_expense_chk_1` `(`amount` >= 0)`

## `organizing_task`
- **App / Model:** `organizing` · `organizing.Task` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Quản lý Ban/Công việc/Chi tiêu Legacy
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `deadline` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `status` | `varchar(6)` | `varchar(6)` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_by_ai` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `done_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `assignee_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `event_id` | `bigint` | `bigint` | YES | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `priority` | `varchar(6)` | `varchar(6)` | NO | — | `—` | — |
| `due_reminded_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `overdue_reminded_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organizing_department.id` (`ON DELETE NO ACTION`) |

## `pages_clubofficer`
- **App / Model:** `pages` · `pages.ClubOfficer` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Ban Quản trị hiển thị công khai
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_PUBLIC`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `position` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `term` | `varchar(20)` | `varchar(20)` | NO | — | `—` | — |
| `photo` | `varchar(100)` | `varchar(100)` | YES | — | `—` | — |
| `order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `is_current` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organizing_department.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | YES | — | `UNI` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `user_id` (user_id)
- **Check constraints:** `pages_clubofficer_chk_1` `(`order` >= 0)`

## `programs_confidentialdocument`
- **App / Model:** `programs` · `programs.ConfidentialDocument` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(48)` | `varchar(48)` | NO | — | `UNI` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `custom_category_label` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `classification` | `varchar(24)` | `varchar(24)` | NO | — | `MUL` | — |
| `is_archived` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `owner_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `category_id` | `bigint` | `bigint` | YES | — | `MUL` | `programs_documentcategory.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `code` (code)

## `programs_confidentialdocument_recommended_skills`
- **App / Model:** `programs` · `programs.ConfidentialDocument_recommended_skills` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `confidentialdocument_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_confidentialdocument.id` (`ON DELETE NO ACTION`) |
| `skill_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_skill.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `programs_confidentialdoc_confidentialdocument_id__14af2e14_uniq` (confidentialdocument_id, skill_id)

## `programs_departmentproposal`
- **App / Model:** `programs` · `programs.DepartmentProposal` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(32)` | `varchar(32)` | NO | — | `UNI` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `proposal_type` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `scope` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `summary` | `TEXT` | `longtext` | NO | — | `—` | — |
| `objectives` | `TEXT` | `longtext` | NO | — | `—` | — |
| `estimated_budget` | `decimal` | `decimal(12,0)` | NO | — | `—` | — |
| `proposed_start_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `proposed_location` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `is_escalated_to_bcn` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `attachment` | `varchar(100)` | `varchar(100)` | YES | — | `—` | — |
| `submitted_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `approved_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `decision_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `approved_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `linked_event_id` | `bigint` | `bigint` | YES | — | `UNI` | `operations_clubeventprofile.id` (`ON DELETE NO ACTION`) |
| `proposer_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `linked_course_id` | `bigint` | `bigint` | YES | — | `UNI` | `programs_trainingcourse.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `code` (code); `linked_course_id` (linked_course_id); `linked_event_id` (linked_event_id)

## `programs_departmentshowcaseitem`
- **App / Model:** `programs` · `programs.DepartmentShowcaseItem` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `category_label` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `item_type` | `varchar(20)` | `varchar(20)` | NO | — | `—` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `summary` | `TEXT` | `longtext` | NO | — | `—` | — |
| `external_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `is_pinned` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `linked_document_id` | `bigint` | `bigint` | YES | — | `MUL` | `programs_confidentialdocument.id` (`ON DELETE NO ACTION`) |

## `programs_documentaccesslog`
- **App / Model:** `programs` · `programs.DocumentAccessLog` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_AUDIT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `action` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `ip_address` | `char(39)` | `char(39)` | YES | — | `—` | — |
| `user_agent` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `actor_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `document_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_confidentialdocument.id` (`ON DELETE NO ACTION`) |
| `version_id` | `bigint` | `bigint` | YES | — | `MUL` | `programs_documentversion.id` (`ON DELETE NO ACTION`) |

## `programs_documentaclentry`
- **App / Model:** `programs` · `programs.DocumentACLEntry` | **Phân loại:** Bảng phân quyền | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_ACL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `subject_type` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `permission_level` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `is_break_glass` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `expires_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `revoked_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `revoked_reason` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `bound_appointment_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_appointment.id` (`ON DELETE NO ACTION`) |
| `bound_dept_membership_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_departmentmembership.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `document_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_confidentialdocument.id` (`ON DELETE NO ACTION`) |
| `granted_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `position_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_position.id` (`ON DELETE NO ACTION`) |
| `position_department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `revoked_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `task_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_clubtask.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `programs_documentcategory`
- **App / Model:** `programs` · `programs.DocumentCategory` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(40)` | `varchar(40)` | NO | — | `UNI` | — |
| `name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `description` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `display_order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `is_active` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `code` (code)
- **Check constraints:** `programs_documentcategory_chk_1` `(`display_order` >= 0)`

## `programs_documentversion`
- **App / Model:** `programs` · `programs.DocumentVersion` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_PRIVATE_VAULT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `version_number` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `file` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |
| `original_filename` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `content_type` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `file_size` | `bigint unsigned` | `bigint unsigned` | NO | — | `—` | — |
| `checksum_sha256` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `change_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `is_current` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `document_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_confidentialdocument.id` (`ON DELETE NO ACTION`) |
| `uploaded_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_doc_version_num` (document_id, version_number)
- **Check constraints:** `programs_documentversion_chk_1` `(`version_number` >= 0)`; `programs_documentversion_chk_2` `(`file_size` >= 0)`

## `programs_practiceparticipant`
- **App / Model:** `programs` · `programs.PracticeParticipant` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `assigned_role` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `response_status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `skill_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_skill.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `session_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_practicesession.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_practice_part_sess_user` (session_id, user_id)

## `programs_practicesession`
- **App / Model:** `programs` · `programs.PracticeSession` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `repertoire_note` | `TEXT` | `longtext` | NO | — | `—` | — |
| `location` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `starts_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `ends_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `club_event_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_clubeventprofile.id` (`ON DELETE NO ACTION`) |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `lead_coordinator_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `programs_proposalcomment`
- **App / Model:** `programs` · `programs.ProposalComment` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `body` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `author_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `proposal_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_departmentproposal.id` (`ON DELETE NO ACTION`) |

## `programs_proposalreview`
- **App / Model:** `programs` · `programs.ProposalReview` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `stage` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `decision` | `varchar(20)` | `varchar(20)` | NO | — | `—` | — |
| `feedback` | `TEXT` | `longtext` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `proposal_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_departmentproposal.id` (`ON DELETE NO ACTION`) |
| `reviewer_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `programs_trainingcourse`
- **App / Model:** `programs` · `programs.TrainingCourse` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `custom_category` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `location` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `starts_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `ends_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `capacity` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `instructor_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `target_skill_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_skill.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `programs_trainingcourse_chk_1` `(`capacity` >= 0)`

## `programs_trainingenrollment`
- **App / Model:** `programs` · `programs.TrainingEnrollment` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đào tạo, Lịch tập Band, Đề xuất & Tài liệu ACL
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `attendance_count` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `completion_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `enrolled_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `completed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `course_id` | `bigint` | `bigint` | NO | — | `MUL` | `programs_trainingcourse.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_training_enroll_course_user` (course_id, user_id)
- **Check constraints:** `programs_trainingenrollment_chk_1` `(`attendance_count` >= 0)`

## `public_portal_contactsubmission`
- **App / Model:** `public_portal` · `public_portal.ContactSubmission` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Liên hệ công khai Public Portal
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_PII`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `full_name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `email` | `varchar(254)` | `varchar(254)` | NO | — | `—` | — |
| `phone` | `varchar(20)` | `varchar(20)` | NO | — | `—` | — |
| `topic` | `varchar(24)` | `varchar(24)` | NO | — | `—` | — |
| `message` | `TEXT` | `longtext` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `ip_hash` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |

## `recruitment_application`
- **App / Model:** `recruitment` · `recruitment.Application` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Tuyển thành viên theo đợt (Legacy)
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `MEDIUM_PII`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `strengths` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `level` | `varchar(6)` | `varchar(6)` | NO | — | `—` | — |
| `portfolio_url` | `varchar(200)` | `varchar(200)` | NO | — | `—` | — |
| `motivation` | `TEXT` | `longtext` | NO | — | `—` | — |
| `status` | `varchar(10)` | `varchar(10)` | NO | — | `MUL` | — |
| `interview_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `review_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `reviewed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organizing_department.id` (`ON DELETE NO ACTION`) |
| `reviewer_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `round_id` | `bigint` | `bigint` | NO | — | `MUL` | `recruitment_recruitmentround.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_application_per_round` (round_id, user_id)

## `recruitment_recruitmentround`
- **App / Model:** `recruitment` · `recruitment.RecruitmentRound` | **Phân loại:** Bảng nghiệp vụ cũ (Legacy) | **Chính sách:** `MIGRATE` | **Nhóm:** Tuyển thành viên theo đợt (Legacy)
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `description` | `TEXT` | `longtext` | NO | — | `—` | — |
| `opens_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `closes_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `recruitment_recruitmentround_departments`
- **App / Model:** `recruitment` · `recruitment.RecruitmentRound_departments` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Tuyển thành viên theo đợt (Legacy)
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `recruitmentround_id` | `bigint` | `bigint` | NO | — | `MUL` | `recruitment_recruitmentround.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | NO | — | `MUL` | `organizing_department.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `recruitment_recruitmentr_recruitmentround_id_depa_24a7ce9a_uniq` (recruitmentround_id, department_id)

## `registrations_ticket`
- **App / Model:** `registrations` · `registrations.Ticket` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đăng ký vé, Thanh toán & Check-in
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `code` | `varchar(12)` | `varchar(12)` | NO | — | `UNI` | — |
| `status` | `varchar(11)` | `varchar(11)` | NO | — | `—` | — |
| `price` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `confirmed_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `checked_in_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `checked_in_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `event_id` | `bigint` | `bigint` | NO | — | `MUL` | `events_event.id` (`ON DELETE NO ACTION`) |
| `ticket_type_id` | `bigint` | `bigint` | NO | — | `MUL` | `events_tickettype.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `booking_ref` | `varchar(8)` | `varchar(8)` | NO | — | `MUL` | — |

- **Unique constraints:** `code` (code)
- **Check constraints:** `registrations_ticket_chk_1` `(`price` >= 0)`

## `registrations_tickettransfer`
- **App / Model:** `registrations` · `registrations.TicketTransfer` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đăng ký vé, Thanh toán & Check-in
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `old_code` | `varchar(12)` | `varchar(12)` | NO | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `from_user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `ticket_id` | `bigint` | `bigint` | NO | — | `MUL` | `registrations_ticket.id` (`ON DELETE NO ACTION`) |
| `to_user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `registrations_waitlistentry`
- **App / Model:** `registrations` · `registrations.WaitlistEntry` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Đăng ký vé, Thanh toán & Check-in
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `status` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `resolved_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `ticket_id` | `bigint` | `bigint` | YES | — | `UNI` | `registrations_ticket.id` (`ON DELETE NO ACTION`) |
| `ticket_type_id` | `bigint` | `bigint` | NO | — | `MUL` | `events_tickettype.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `ticket_id` (ticket_id)

## `social_chatattachment`
- **App / Model:** `social` · `social.ChatAttachment` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_PRIVATE_VAULT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `file` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |
| `original_filename` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `content_type` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `file_size` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `checksum_sha256` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `message_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_chatmessage.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `social_chatattachment_chk_1` `(`file_size` >= 0)`

## `social_chatmessage`
- **App / Model:** `social` · `social.ChatMessage` | **Phân loại:** Bảng chứa dữ liệu mã hóa | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_ENCRYPTED_CONTENT`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `ciphertext` | `BLOB` | `longblob` | NO | — | `—` | — |
| `iv_nonce` | `BLOB` | `longblob` | NO | — | `—` | — |
| `has_attachment` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `is_recalled` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `recalled_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `MUL` | — |
| `reply_to_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_chatmessage.id` (`ON DELETE NO ACTION`) |
| `sender_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `conversation_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_conversation.id` (`ON DELETE NO ACTION`) |

## `social_chatreaction`
- **App / Model:** `social` · `social.ChatReaction` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `emoji` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `message_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_chatmessage.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_chat_react_msg_u` (message_id, user_id)

## `social_conversation`
- **App / Model:** `social` · `social.Conversation` | **Phân loại:** Bảng chứa dữ liệu mã hóa | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CRYPTO_KEY`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `conv_type` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `title` | `varchar(140)` | `varchar(140)` | NO | — | `—` | — |
| `direct_pair_key` | `varchar(48)` | `varchar(48)` | YES | — | `UNI` | — |
| `channel_scope_key` | `varchar(64)` | `varchar(64)` | YES | — | `UNI` | — |
| `encrypted_dek` | `TEXT` | `longtext` | NO | — | `—` | — |
| `last_message_at` | `datetime` | `datetime(6)` | YES | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `club_event_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_clubeventprofile.id` (`ON DELETE NO ACTION`) |
| `created_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `task_id` | `bigint` | `bigint` | YES | — | `MUL` | `operations_clubtask.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `channel_scope_key` (channel_scope_key); `direct_pair_key` (direct_pair_key)

## `social_conversationmember`
- **App / Model:** `social` · `social.ConversationMember` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `member_role` | `varchar(12)` | `varchar(12)` | NO | — | `—` | — |
| `joined_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `left_at` | `datetime` | `datetime(6)` | YES | — | `MUL` | — |
| `last_read_message_id` | `bigint unsigned` | `bigint unsigned` | YES | — | `—` | — |
| `last_read_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `is_muted` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `conversation_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_conversation.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_conv_member_user` (conversation_id, user_id)
- **Check constraints:** `social_conversationmember_chk_1` `(`last_read_message_id` >= 0)`

## `social_messageabusereport`
- **App / Model:** `social` · `social.MessageAbuseReport` | **Phân loại:** Bảng chứa dữ liệu mã hóa | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `HIGH_CONFIDENTIAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `reason` | `TEXT` | `longtext` | NO | — | `—` | — |
| `verified_plaintext_snapshot` | `TEXT` | `longtext` | NO | — | `—` | — |
| `hmac_proof` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `resolution_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `resolved_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `conversation_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_conversation.id` (`ON DELETE NO ACTION`) |
| `handled_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `message_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_chatmessage.id` (`ON DELETE NO ACTION`) |
| `reported_user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `reporter_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_msg_abuse_rep_msg` (reporter_id, message_id)

## `social_musicplaylist`
- **App / Model:** `social` · `social.MusicPlaylist` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `title` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `description` | `varchar(300)` | `varchar(300)` | NO | — | `—` | — |
| `visibility` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `owner_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `social_musicshare`
- **App / Model:** `social` · `social.MusicShare` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `source_provider` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `track_url` | `varchar(400)` | `varchar(400)` | NO | — | `—` | — |
| `title` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `artist_name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `personal_message` | `varchar(300)` | `varchar(300)` | NO | — | `—` | — |
| `is_saved_to_playlist` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `recipient_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `sender_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `saved_item_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_playlistitem.id` (`ON DELETE NO ACTION`) |
| `source_playlist_item_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_playlistitem.id` (`ON DELETE NO ACTION`) |

## `social_playlistitem`
- **App / Model:** `social` · `social.PlaylistItem` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `source_provider` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `external_track_id` | `varchar(80)` | `varchar(80)` | NO | — | `—` | — |
| `track_url` | `varchar(400)` | `varchar(400)` | NO | — | `—` | — |
| `title` | `varchar(160)` | `varchar(160)` | NO | — | `—` | — |
| `artist_name` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `duration_seconds` | `integer unsigned` | `int unsigned` | YES | — | `—` | — |
| `sort_order` | `smallint unsigned` | `smallint unsigned` | NO | — | `—` | — |
| `added_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `playlist_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_musicplaylist.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `social_playlistitem_chk_1` `(`duration_seconds` >= 0)`; `social_playlistitem_chk_2` `(`sort_order` >= 0)`

## `social_socialcomment`
- **App / Model:** `social` · `social.SocialComment` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `content` | `TEXT` | `longtext` | NO | — | `—` | — |
| `is_deleted` | `bool` | `tinyint(1)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `author_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `parent_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_socialcomment.id` (`ON DELETE NO ACTION`) |
| `post_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |

## `social_socialcomment_mentioned_users`
- **App / Model:** `social` · `social.SocialComment_mentioned_users` | **Phân loại:** Bảng trung gian ManyToMany | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `socialcomment_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_socialcomment.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `social_socialcomment_men_socialcomment_id_user_id_adc28a73_uniq` (socialcomment_id, user_id)

## `social_socialmoderationlog`
- **App / Model:** `social` · `social.SocialModerationLog` | **Phân loại:** Bảng lịch sử và audit log | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `action` | `varchar(16)` | `varchar(16)` | NO | — | `—` | — |
| `note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `actor_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `post_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |
| `report_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_socialreport.id` (`ON DELETE NO ACTION`) |

## `social_socialpost`
- **App / Model:** `social` · `social.SocialPost` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `visibility` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `content` | `TEXT` | `longtext` | NO | — | `—` | — |
| `link_url` | `varchar(300)` | `varchar(300)` | NO | — | `—` | — |
| `moderation_status` | `varchar(16)` | `varchar(16)` | NO | — | `MUL` | — |
| `is_deleted` | `bool` | `tinyint(1)` | NO | — | `MUL` | — |
| `deleted_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `updated_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `author_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `department_id` | `bigint` | `bigint` | YES | — | `MUL` | `organization_department.id` (`ON DELETE NO ACTION`) |
| `shared_post_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |

## `social_socialpostattachment`
- **App / Model:** `social` · `social.SocialPostAttachment` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `attachment_type` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `file` | `varchar(100)` | `varchar(100)` | NO | — | `—` | — |
| `original_filename` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `content_type` | `varchar(120)` | `varchar(120)` | NO | — | `—` | — |
| `file_size` | `integer unsigned` | `int unsigned` | NO | — | `—` | — |
| `checksum_sha256` | `varchar(64)` | `varchar(64)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `post_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |

- **Check constraints:** `social_socialpostattachment_chk_1` `(`file_size` >= 0)`

## `social_socialpostaudiencemember`
- **App / Model:** `social` · `social.SocialPostAudienceMember` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `added_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `post_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_soc_post_aud_user` (post_id, user_id)

## `social_socialreaction`
- **App / Model:** `social` · `social.SocialReaction` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `reaction_type` | `varchar(10)` | `varchar(10)` | NO | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `comment_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_socialcomment.id` (`ON DELETE NO ACTION`) |
| `post_id` | `bigint` | `bigint` | YES | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |
| `user_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

- **Unique constraints:** `uniq_soc_react_cmt_u` (comment_id, user_id); `uniq_soc_react_post_u` (post_id, user_id)

## `social_socialreport`
- **App / Model:** `social` · `social.SocialReport` | **Phân loại:** Bảng nghiệp vụ chính (Canonical) | **Chính sách:** `MIGRATE` | **Nhóm:** Mạng xã hội nội bộ, Tin nhắn mã hóa AES-256-GCM & Music Hub
- **Engine / Collation:** `InnoDB` / `utf8mb4_0900_ai_ci` | **PK:** `id` | **Độ nhạy cảm:** `LOW_INTERNAL`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | `bigint` | NO | — | `PRI auto_increment` | — |
| `reason` | `TEXT` | `longtext` | NO | — | `—` | — |
| `status` | `varchar(20)` | `varchar(20)` | NO | — | `MUL` | — |
| `resolution_note` | `varchar(255)` | `varchar(255)` | NO | — | `—` | — |
| `resolved_at` | `datetime` | `datetime(6)` | YES | — | `—` | — |
| `created_at` | `datetime` | `datetime(6)` | NO | — | `—` | — |
| `handled_by_id` | `bigint` | `bigint` | YES | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |
| `post_id` | `bigint` | `bigint` | NO | — | `MUL` | `social_socialpost.id` (`ON DELETE NO ACTION`) |
| `reporter_id` | `bigint` | `bigint` | NO | — | `MUL` | `accounts_user.id` (`ON DELETE NO ACTION`) |

## `sqlite_sequence`
- **App / Model:** `sqlite_internal` · `(SQLite internal)` | **Phân loại:** Bảng Django system | **Chính sách:** `EXCLUDED_APPROVED` | **Nhóm:** Hệ thống
- **Engine / Collation:** `N/A (SQLite only)` / `BINARY/NOCASE (SQLite)` | **PK:** `` | **Độ nhạy cảm:** `SYSTEM_META`

| Cột | Kiểu SQLite | Kiểu MySQL | Nullable | Default | Key / Extra | FK tham chiếu |
|---|---|---|---|---|---|---|
| `name` | `` | `—` | YES | — | `—` | — |
| `seq` | `` | `—` | YES | — | `—` | — |
