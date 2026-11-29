# DATABASE INVENTORY — KIỂM KÊ TOÀN BỘ CƠ SỞ DỮ LIỆU KMG

**Phạm vi đối chiếu 4 nguồn:** Django Models (`include_auto_created=True`) + Django Migrations + SQLite Schema (fresh migrate & read-only `db.sqlite3`) + MySQL 8.4.13 Schema (`test_kmg_ci`).

## 1. Tổng hợp Số lượng

| Chỉ số | Giá trị thực tế | Ghi chú |
|---|---|---|
| **Django explicit models (`include_auto_created=False`)** | `101` | Tài liệu cũ ghi 99 là lỗi thời; thực tế hiện có 101 model tường minh |
| **Django all models (`include_auto_created=True`)** | `111` | Bao gồm `10` bảng trung gian ManyToMany tự sinh |
| **Bảng vật lý SQLite (fresh migrate)** | `113` | `111` bảng model + `django_migrations` + `sqlite_sequence` |
| **Bảng vật lý MySQL 8.4 (`test_kmg_ci`)** | `112` | `111` bảng model + `django_migrations` (100% `InnoDB`, `utf8mb4_0900_ai_ci`) |
| **Bảng vật lý `db.sqlite3` cục bộ (chỉ đọc)** | `111` | Thiếu `aiassist_musiclearningprofile`, `aiassist_musicpracticelog` (mới chạy tới `aiassist.0004`) |
| **Bảng chưa nhận diện (`BLOCKED_UNKNOWN`)** | `0` | Không có bảng mồ côi không rõ nguồn gốc |

## 2. Phân loại Bảng & Chính sách Chuyển đổi

| Phân loại bảng | Số lượng |
|---|---|
| Bảng Django system | `3` |
| Bảng chứa dữ liệu mã hóa | `3` |
| Bảng lịch sử và audit log | `10` |
| Bảng nghiệp vụ chính (Canonical) | `66` |
| Bảng nghiệp vụ cũ (Legacy) | `7` |
| Bảng phân quyền | `9` |
| Bảng trung gian ManyToMany | `10` |
| Bảng xác thực và phiên đăng nhập | `5` |

| Trạng thái chuyển đổi | Số lượng | Giải trình |
|---|---|---|
| `MIGRATE` | `105` | Chuyển toàn bộ bản ghi + đối soát PK, hash nội dung, FK, tài chính, ACL |
| `REMAP` | `5` | Ánh xạ natural key (`django_content_type`, `auth_permission` và các bảng tham chiếu FK tới chúng) |
| `EXCLUDED_APPROVED` | `3` | `sqlite_sequence`, `django_migrations`, `django_session` (có giải trình rõ ràng) |
| `BLOCKED_UNKNOWN` | `0` | Bắt buộc chặn nếu phát hiện bảng lạ ngoài danh mục |

## 3. Bảng bị Loại trừ & Bảng Ánh xạ Natural Key

| Bảng | Trạng thái | Lý do / Cơ chế xử lý |
|---|---|---|
| `sqlite_sequence` | `EXCLUDED_APPROVED` | Cơ chế `AUTOINCREMENT` riêng của SQLite; MySQL dùng `AUTO_INCREMENT` trên từng bảng và đồng bộ lại sau khi nạp PK |
| `django_migrations` | `EXCLUDED_APPROVED` | Quản lý lịch sử migration của MySQL đích (`manage.py migrate` tạo sẵn trên đích) |
| `django_session` | `EXCLUDED_APPROVED` | Phiên đăng nhập tạm thời (ephemeral) chứa session cookie; theo chính sách bảo mật yêu cầu đăng nhập lại sau cutover |
| `django_content_type` | `REMAP` | Đối chiếu natural key `(app_label, model)` giữa SQLite và MySQL đích; lỗi nếu thiếu hoặc mơ hồ |
| `auth_permission` | `REMAP` | Đối chiếu natural key `(mapped_content_type_id, codename)` giữa SQLite và MySQL đích; lỗi nếu thiếu hoặc mơ hồ |
| `django_admin_log`, `auth_group_permissions`, `accounts_user_user_permissions` | `REMAP` | Giữ dữ liệu hàng nhưng ánh xạ lại cột `content_type_id` / `permission_id` theo bảng map đã xác minh (cấm giữ ID cũ khi map thất bại) |

## 4. Danh mục Chi tiết Toàn bộ 113 Bảng Vật lý

Xem chi tiết cột/kiểu dữ liệu tại [DATA_DICTIONARY.md](file:///D:/clubevent/clubevent/docs/database/DATA_DICTIONARY.md), báo cáo JSON tại [database_inventory.json](file:///D:/clubevent/clubevent/docs/database/database_inventory.json) và CSV tại [database_inventory.csv](file:///D:/clubevent/clubevent/docs/database/database_inventory.csv).

| # | Bảng vật lý | App | Model | Phân loại | Cột | PK | FK | Unique | Check | Index | Engine / Collation | SQLite / MySQL rows | Độ nhạy cảm | Trạng thái | Chính sách |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `accounts_accountstatushistory` | `accounts` | `accounts.AccountStatusHistory` | Bảng lịch sử và audit log | 7 | `id` | 2 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_AUDIT` | `CANONICAL` | `MIGRATE` |
| 2 | `accounts_auditlog` | `accounts` | `accounts.AuditLog` | Bảng lịch sử và audit log | 8 | `id` | 1 | 0 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_AUDIT` | `CANONICAL` | `MIGRATE` |
| 3 | `accounts_emailotp` | `accounts` | `accounts.EmailOTP` | Bảng xác thực và phiên đăng nhập | 6 | `id` | 1 | 0 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_SECRET` | `CANONICAL` | `MIGRATE` |
| 4 | `accounts_emailverificationtoken` | `accounts` | `accounts.EmailVerificationToken` | Bảng xác thực và phiên đăng nhập | 7 | `id` | 1 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_SECRET` | `CANONICAL` | `MIGRATE` |
| 5 | `accounts_otpverificationchallenge` | `accounts` | `accounts.OTPVerificationChallenge` | Bảng xác thực và phiên đăng nhập | 11 | `id` | 1 | 0 | 2 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_SECRET` | `CANONICAL` | `MIGRATE` |
| 6 | `accounts_user` | `accounts` | `accounts.User` | Bảng nghiệp vụ chính (Canonical) | 28 | `id` | 0 | 4 | 1 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_PII_AUTH` | `CANONICAL` | `MIGRATE` |
| 7 | `accounts_user_groups` | `accounts` | `accounts.User_groups` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 8 | `accounts_user_user_permissions` | `accounts` | `accounts.User_user_permissions` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `REMAP` |
| 9 | `accounts_userprofile` | `accounts` | `accounts.UserProfile` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 1 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_PII` | `CANONICAL` | `MIGRATE` |
| 10 | `accounts_usersession` | `accounts` | `accounts.UserSession` | Bảng xác thực và phiên đăng nhập | 10 | `id` | 1 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_SECRET` | `CANONICAL` | `MIGRATE` |
| 11 | `aiassist_aiinteractionlog` | `aiassist` | `aiassist.AIInteractionLog` | Bảng lịch sử và audit log | 12 | `id` | 0 | 0 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 12 | `aiassist_aipromptprofile` | `aiassist` | `aiassist.AIPromptProfile` | Bảng nghiệp vụ chính (Canonical) | 7 | `id` | 0 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 13 | `aiassist_clubknowledge` | `aiassist` | `aiassist.ClubKnowledge` | Bảng nghiệp vụ chính (Canonical) | 18 | `id` | 1 | 1 | 1 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 14 | `aiassist_musiclearningprofile` | `aiassist` | `aiassist.MusicLearningProfile` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 1 | 1 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 15 | `aiassist_musicpracticelog` | `aiassist` | `aiassist.MusicPracticeLog` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 1 | 0 | 2 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 16 | `auth_group` | `auth` | `auth.Group` | Bảng phân quyền | 2 | `id` | 0 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `SYSTEM_META` | `SYSTEM` | `MIGRATE` |
| 17 | `auth_group_permissions` | `auth` | `auth.Group_permissions` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `SYSTEM` | `REMAP` |
| 18 | `auth_permission` | `auth` | `auth.Permission` | Bảng phân quyền | 4 | `id` | 1 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 404 / 404 | `SYSTEM_META` | `SYSTEM` | `REMAP` |
| 19 | `django_admin_log` | `admin` | `admin.LogEntry` | Bảng lịch sử và audit log | 8 | `id` | 2 | 0 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_AUDIT` | `SYSTEM` | `REMAP` |
| 20 | `django_content_type` | `contenttypes` | `contenttypes.ContentType` | Bảng Django system | 3 | `id` | 0 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 101 / 101 | `SYSTEM_META` | `SYSTEM` | `REMAP` |
| 21 | `django_migrations` | `django_internal` | `migrations.Migration` | Bảng Django system | 4 | `id` | 0 | 0 | 0 | 1 | InnoDB / utf8mb4_0900_ai_ci | 69 / 69 | `SYSTEM_META` | `SYSTEM` | `EXCLUDED_APPROVED` |
| 22 | `django_session` | `sessions` | `sessions.Session` | Bảng xác thực và phiên đăng nhập | 3 | `session_key` | 0 | 0 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_SECRET` | `SYSTEM` | `EXCLUDED_APPROVED` |
| 23 | `evaluations_evaluationcriterionscore` | `evaluations` | `evaluations.EvaluationCriterionScore` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 1 | 1 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 24 | `evaluations_evaluationcycle` | `evaluations` | `evaluations.EvaluationCycle` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 1 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 25 | `evaluations_evaluationresponse` | `evaluations` | `evaluations.EvaluationResponse` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 2 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 26 | `evaluations_memberevaluation` | `evaluations` | `evaluations.MemberEvaluation` | Bảng nghiệp vụ chính (Canonical) | 15 | `id` | 5 | 1 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 27 | `evaluations_memberrecognition` | `evaluations` | `evaluations.MemberRecognition` | Bảng nghiệp vụ chính (Canonical) | 13 | `id` | 5 | 0 | 0 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 28 | `events_event` | `events` | `events.Event` | Bảng nghiệp vụ chính (Canonical) | 17 | `id` | 1 | 0 | 2 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_PUBLIC` | `CANONICAL` | `MIGRATE` |
| 29 | `events_tickettype` | `events` | `events.TicketType` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 1 | 0 | 3 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_PUBLIC` | `CANONICAL` | `MIGRATE` |
| 30 | `feedback_feedback` | `feedback` | `feedback.Feedback` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 2 | 1 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 31 | `feedback_feedbacksummary` | `feedback` | `feedback.FeedbackSummary` | Bảng nghiệp vụ chính (Canonical) | 7 | `id` | 1 | 1 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 32 | `finance_financialtransaction` | `finance` | `finance.FinancialTransaction` | Bảng nghiệp vụ chính (Canonical) | 24 | `id` | 7 | 2 | 2 | 12 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_FINANCIAL` | `CANONICAL` | `MIGRATE` |
| 33 | `finance_fundcategory` | `finance` | `finance.FundCategory` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 0 | 1 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 34 | `finance_membercontribution` | `finance` | `finance.MemberContribution` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 4 | 1 | 1 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_FINANCIAL` | `CANONICAL` | `MIGRATE` |
| 35 | `notifications_notification` | `notifications` | `notifications.Notification` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 1 | 0 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 36 | `notifications_notificationpreference` | `notifications` | `notifications.NotificationPreference` | Bảng nghiệp vụ chính (Canonical) | 7 | `id` | 1 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 37 | `notifications_pushsubscription` | `notifications` | `notifications.PushSubscription` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 1 | 1 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 38 | `notifications_scheduledreminder` | `notifications` | `notifications.ScheduledReminder` | Bảng nghiệp vụ chính (Canonical) | 14 | `id` | 2 | 2 | 2 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 39 | `operations_appeal` | `operations` | `operations.Appeal` | Bảng nghiệp vụ chính (Canonical) | 14 | `id` | 5 | 0 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 40 | `operations_clubannouncement` | `operations` | `operations.ClubAnnouncement` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 2 | 0 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 41 | `operations_clubeventprofile` | `operations` | `operations.ClubEventProfile` | Bảng nghiệp vụ chính (Canonical) | 18 | `id` | 5 | 1 | 0 | 8 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 42 | `operations_clubtask` | `operations` | `operations.ClubTask` | Bảng nghiệp vụ chính (Canonical) | 18 | `id` | 4 | 0 | 1 | 9 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 43 | `operations_clubtaskassignee` | `operations` | `operations.ClubTaskAssignee` | Bảng nghiệp vụ chính (Canonical) | 10 | `id` | 3 | 1 | 1 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 44 | `operations_disciplinecase` | `operations` | `operations.DisciplineCase` | Bảng nghiệp vụ chính (Canonical) | 17 | `id` | 5 | 0 | 2 | 8 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 45 | `operations_eventattendance` | `operations` | `operations.EventAttendance` | Bảng nghiệp vụ chính (Canonical) | 13 | `id` | 4 | 1 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 46 | `operations_eventattendancehistory` | `operations` | `operations.EventAttendanceHistory` | Bảng lịch sử và audit log | 7 | `id` | 2 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 47 | `operations_eventdepartmentrole` | `operations` | `operations.EventDepartmentRole` | Bảng nghiệp vụ chính (Canonical) | 5 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 48 | `operations_taskextensionrequest` | `operations` | `operations.TaskExtensionRequest` | Bảng nghiệp vụ chính (Canonical) | 10 | `id` | 3 | 0 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 49 | `operations_taskreview` | `operations` | `operations.TaskReview` | Bảng lịch sử và audit log | 8 | `id` | 3 | 0 | 1 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 50 | `operations_tasksubmission` | `operations` | `operations.TaskSubmission` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 2 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 51 | `organization_appointment` | `organization` | `organization.Appointment` | Bảng phân quyền | 17 | `id` | 6 | 1 | 0 | 9 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 52 | `organization_clubmembership` | `organization` | `organization.ClubMembership` | Bảng nghiệp vụ chính (Canonical) | 13 | `id` | 2 | 2 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 53 | `organization_department` | `organization` | `organization.Department` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 0 | 2 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 54 | `organization_departmentmembership` | `organization` | `organization.DepartmentMembership` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 2 | 1 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 55 | `organization_memberlifecycleevent` | `organization` | `organization.MemberLifecycleEvent` | Bảng lịch sử và audit log | 9 | `id` | 3 | 0 | 0 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 56 | `organization_membershipapplication` | `organization` | `organization.MembershipApplication` | Bảng nghiệp vụ chính (Canonical) | 15 | `id` | 5 | 0 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_PII` | `CANONICAL` | `MIGRATE` |
| 57 | `organization_permission` | `organization` | `organization.Permission` | Bảng phân quyền | 6 | `id` | 0 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 58 | `organization_permissiongrant` | `organization` | `organization.PermissionGrant` | Bảng phân quyền | 14 | `id` | 5 | 0 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 59 | `organization_permissiongrant_custom_permissions` | `organization` | `organization.PermissionGrant_custom_permissions` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 60 | `organization_policyversion` | `organization` | `organization.PolicyVersion` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 1 | 1 | 1 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 61 | `organization_position` | `organization` | `organization.Position` | Bảng phân quyền | 8 | `id` | 0 | 1 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 62 | `organization_positionpermission` | `organization` | `organization.PositionPermission` | Bảng phân quyền | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 63 | `organization_resourceaccessrule` | `organization` | `organization.ResourceAccessRule` | Bảng phân quyền | 9 | `id` | 3 | 1 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 64 | `organization_resourceaccessrule_allowed_positions` | `organization` | `organization.ResourceAccessRule_allowed_positions` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 65 | `organization_resourceaccessrule_allowed_users` | `organization` | `organization.ResourceAccessRule_allowed_users` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 66 | `organization_skill` | `organization` | `organization.Skill` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 1 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 67 | `organization_skillcategory` | `organization` | `organization.SkillCategory` | Bảng nghiệp vụ chính (Canonical) | 5 | `id` | 1 | 1 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 68 | `organization_userskill` | `organization` | `organization.UserSkill` | Bảng nghiệp vụ chính (Canonical) | 11 | `id` | 3 | 1 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 69 | `organizing_department` | `organizing` | `organizing.Department` | Bảng nghiệp vụ cũ (Legacy) | 8 | `id` | 1 | 2 | 1 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `LEGACY` | `MIGRATE` |
| 70 | `organizing_department_members` | `organizing` | `organizing.Department_members` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `LEGACY` | `MIGRATE` |
| 71 | `organizing_eventpostmortem` | `organizing` | `organizing.EventPostMortem` | Bảng nghiệp vụ cũ (Legacy) | 12 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `LEGACY` | `MIGRATE` |
| 72 | `organizing_expense` | `organizing` | `organizing.Expense` | Bảng nghiệp vụ cũ (Legacy) | 11 | `id` | 3 | 0 | 1 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_FINANCIAL` | `LEGACY` | `MIGRATE` |
| 73 | `organizing_task` | `organizing` | `organizing.Task` | Bảng nghiệp vụ cũ (Legacy) | 16 | `id` | 4 | 0 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `LEGACY` | `MIGRATE` |
| 74 | `pages_clubofficer` | `pages` | `pages.ClubOfficer` | Bảng nghiệp vụ cũ (Legacy) | 9 | `id` | 2 | 1 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 4 / 0 | `LOW_PUBLIC` | `LEGACY` | `MIGRATE` |
| 75 | `programs_confidentialdocument` | `programs` | `programs.ConfidentialDocument` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 3 | 1 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 76 | `programs_confidentialdocument_recommended_skills` | `programs` | `programs.ConfidentialDocument_recommended_skills` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 77 | `programs_departmentproposal` | `programs` | `programs.DepartmentProposal` | Bảng nghiệp vụ chính (Canonical) | 23 | `id` | 5 | 3 | 0 | 9 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 78 | `programs_departmentshowcaseitem` | `programs` | `programs.DepartmentShowcaseItem` | Bảng nghiệp vụ chính (Canonical) | 11 | `id` | 3 | 0 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 79 | `programs_documentaccesslog` | `programs` | `programs.DocumentAccessLog` | Bảng lịch sử và audit log | 9 | `id` | 3 | 0 | 0 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_AUDIT` | `CANONICAL` | `MIGRATE` |
| 80 | `programs_documentaclentry` | `programs` | `programs.DocumentACLEntry` | Bảng phân quyền | 20 | `id` | 10 | 0 | 0 | 13 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_ACL` | `CANONICAL` | `MIGRATE` |
| 81 | `programs_documentcategory` | `programs` | `programs.DocumentCategory` | Bảng nghiệp vụ chính (Canonical) | 7 | `id` | 1 | 1 | 1 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 82 | `programs_documentversion` | `programs` | `programs.DocumentVersion` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 2 | 1 | 2 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_PRIVATE_VAULT` | `CANONICAL` | `MIGRATE` |
| 83 | `programs_practiceparticipant` | `programs` | `programs.PracticeParticipant` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 3 | 1 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 84 | `programs_practicesession` | `programs` | `programs.PracticeSession` | Bảng nghiệp vụ chính (Canonical) | 13 | `id` | 4 | 0 | 0 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 85 | `programs_proposalcomment` | `programs` | `programs.ProposalComment` | Bảng nghiệp vụ chính (Canonical) | 5 | `id` | 2 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 86 | `programs_proposalreview` | `programs` | `programs.ProposalReview` | Bảng lịch sử và audit log | 7 | `id` | 2 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 87 | `programs_trainingcourse` | `programs` | `programs.TrainingCourse` | Bảng nghiệp vụ chính (Canonical) | 15 | `id` | 4 | 0 | 1 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 88 | `programs_trainingenrollment` | `programs` | `programs.TrainingEnrollment` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 2 | 1 | 1 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 89 | `public_portal_contactsubmission` | `public_portal` | `public_portal.ContactSubmission` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 0 | 0 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_PII` | `CANONICAL` | `MIGRATE` |
| 90 | `recruitment_application` | `recruitment` | `recruitment.Application` | Bảng nghiệp vụ cũ (Legacy) | 14 | `id` | 4 | 1 | 0 | 6 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `MEDIUM_PII` | `LEGACY` | `MIGRATE` |
| 91 | `recruitment_recruitmentround` | `recruitment` | `recruitment.RecruitmentRound` | Bảng nghiệp vụ cũ (Legacy) | 7 | `id` | 1 | 0 | 0 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `LEGACY` | `MIGRATE` |
| 92 | `recruitment_recruitmentround_departments` | `recruitment` | `recruitment.RecruitmentRound_departments` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `LEGACY` | `MIGRATE` |
| 93 | `registrations_ticket` | `registrations` | `registrations.Ticket` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 4 | 1 | 1 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 94 | `registrations_tickettransfer` | `registrations` | `registrations.TicketTransfer` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 3 | 0 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 95 | `registrations_waitlistentry` | `registrations` | `registrations.WaitlistEntry` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 3 | 1 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 96 | `social_chatattachment` | `social` | `social.ChatAttachment` | Bảng nghiệp vụ chính (Canonical) | 8 | `id` | 1 | 0 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_PRIVATE_VAULT` | `CANONICAL` | `MIGRATE` |
| 97 | `social_chatmessage` | `social` | `social.ChatMessage` | Bảng chứa dữ liệu mã hóa | 10 | `id` | 3 | 0 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_ENCRYPTED_CONTENT` | `CANONICAL` | `MIGRATE` |
| 98 | `social_chatreaction` | `social` | `social.ChatReaction` | Bảng nghiệp vụ chính (Canonical) | 5 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 99 | `social_conversation` | `social` | `social.Conversation` | Bảng chứa dữ liệu mã hóa | 12 | `id` | 4 | 2 | 0 | 9 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CRYPTO_KEY` | `CANONICAL` | `MIGRATE` |
| 100 | `social_conversationmember` | `social` | `social.ConversationMember` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 2 | 1 | 1 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 101 | `social_messageabusereport` | `social` | `social.MessageAbuseReport` | Bảng chứa dữ liệu mã hóa | 13 | `id` | 5 | 1 | 0 | 7 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `HIGH_CONFIDENTIAL` | `CANONICAL` | `MIGRATE` |
| 102 | `social_musicplaylist` | `social` | `social.MusicPlaylist` | Bảng nghiệp vụ chính (Canonical) | 7 | `id` | 1 | 0 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 103 | `social_musicshare` | `social` | `social.MusicShare` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 4 | 0 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 104 | `social_playlistitem` | `social` | `social.PlaylistItem` | Bảng nghiệp vụ chính (Canonical) | 10 | `id` | 1 | 0 | 2 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 105 | `social_socialcomment` | `social` | `social.SocialComment` | Bảng nghiệp vụ chính (Canonical) | 7 | `id` | 3 | 0 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 106 | `social_socialcomment_mentioned_users` | `social` | `social.SocialComment_mentioned_users` | Bảng trung gian ManyToMany | 3 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 107 | `social_socialmoderationlog` | `social` | `social.SocialModerationLog` | Bảng lịch sử và audit log | 7 | `id` | 3 | 0 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 108 | `social_socialpost` | `social` | `social.SocialPost` | Bảng nghiệp vụ chính (Canonical) | 12 | `id` | 3 | 0 | 0 | 8 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 109 | `social_socialpostattachment` | `social` | `social.SocialPostAttachment` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 1 | 0 | 1 | 2 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 110 | `social_socialpostaudiencemember` | `social` | `social.SocialPostAudienceMember` | Bảng nghiệp vụ chính (Canonical) | 4 | `id` | 2 | 1 | 0 | 3 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 111 | `social_socialreaction` | `social` | `social.SocialReaction` | Bảng nghiệp vụ chính (Canonical) | 6 | `id` | 3 | 2 | 0 | 4 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 112 | `social_socialreport` | `social` | `social.SocialReport` | Bảng nghiệp vụ chính (Canonical) | 9 | `id` | 3 | 0 | 0 | 5 | InnoDB / utf8mb4_0900_ai_ci | 0 / 0 | `LOW_INTERNAL` | `CANONICAL` | `MIGRATE` |
| 113 | `sqlite_sequence` | `sqlite_internal` | `(SQLite internal)` | Bảng Django system | 2 | `` | 0 | 0 | 0 | 0 | N/A (SQLite only) / BINARY/NOCASE (SQLite) | 38 / 0 | `SYSTEM_META` | `SYSTEM` | `EXCLUDED_APPROVED` |
