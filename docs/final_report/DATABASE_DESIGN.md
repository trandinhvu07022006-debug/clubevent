# Thiết kế dữ liệu và nguồn chính thức

Django models và migrations tại RC là nguồn thiết kế vật lý. CI Docker đối soát **112 bảng, 255 khóa ngoại**, và hồ sơ audit ghi **468 index** trong mốc tích hợp. Con số vật lý gồm bảng hệ thống và bảng quan hệ. Sơ đồ mô tả các liên kết nghiệp vụ tiêu biểu. [Báo cáo CI và giới hạn](TEST_AND_EVALUATION.md) · [Kiến trúc MySQL](../MYSQL_ARCHITECTURE.md).

```mermaid
erDiagram
    USER ||--o| CLUB_MEMBERSHIP : holds
    USER ||--o{ DEPARTMENT_MEMBERSHIP : joins
    DEPARTMENT ||--o{ DEPARTMENT_MEMBERSHIP : has
    USER ||--o{ APPOINTMENT : holds
    POSITION ||--o{ APPOINTMENT : defines
    USER ||--o{ MEMBERSHIP_APPLICATION : submits
    EVENT ||--o{ TICKET_TYPE : offers
    EVENT ||--o| CLUB_EVENT_PROFILE : describes
    TICKET_TYPE ||--o{ TICKET : allocates
    EVENT ||--o{ TICKET : admits
    USER ||--o{ TICKET : owns
    CLUB_TASK ||--o{ CLUB_TASK_ASSIGNEE : assigns
    USER ||--o{ CLUB_TASK_ASSIGNEE : works
    DOCUMENT ||--o{ DOCUMENT_VERSION : versions
    DOCUMENT ||--o{ DOCUMENT_ACL_ENTRY : governs
    CONVERSATION ||--o{ CONVERSATION_MEMBER : includes
    CONVERSATION ||--o{ CHAT_MESSAGE : contains
    FUND_CATEGORY ||--o{ FINANCIAL_TRANSACTION : categorizes
    USER ||--o{ USER_SKILL : declares
    USER ||--o| MUSIC_LEARNING_PROFILE : owns
    MUSIC_LEARNING_PROFILE ||--o{ MUSIC_PRACTICE_LOG : records
```

| Miền | Nguồn và quy tắc |
|---|---|
| Danh tính | `accounts.User`, hồ sơ, session và token xác minh. `organization.ClubMembership` và `DepartmentMembership` lưu tư cách riêng. |
| D-01 | `organization.Department`, `operations.ClubTask`, `organization.MembershipApplication` là nguồn chính khi báo cáo hợp nhất. Các bảng `organizing.Department`, `organizing.Task` và `recruitment.Application` phục vụ contract cũ và bridge hiện có. |
| Sự kiện | `events.Event`, `TicketType` và `registrations.Ticket` phục vụ luồng vé công khai. `operations.ClubEventProfile`, vai trò ban, attendance và history phục vụ nội bộ. |
| Tài liệu | Document, version, ACL entry và audit log. DB giữ metadata/tham chiếu; lưu trữ file media/Vault là phần riêng của đối soát. |
| Tài chính | Transaction, category và contribution thuộc sổ cái. `organizing.Expense` dùng cho ngân sách sự kiện và đồng bộ qua service hiện có theo điều kiện. |
| Cộng tác, đào tạo, đánh giá | Membership hội thoại, post audience, playlist/share; Course/Enrollment và Session/Participant; Evaluation/Score/Response/Recognition. Quyền xếp theo người và scope ở service. |
| AI | ClubKnowledge có visibility, hiệu lực và trạng thái duyệt; AIPromptProfile, AIInteractionLog, hồ sơ học và log luyện tập là các nhóm dữ liệu khác. [Quản trị AI](AI_DATA_GOVERNANCE.md). |

## Chuyển đổi và đối soát

- SQLite → MySQL đã có nhận diện đúng DB, hàng rào môi trường, kiểm tra FK, rollback, kiểm tra file reference và báo cáo manifest. Đối chiếu fingerprint và key nghiệp vụ dành cho nhóm auth; ba ngoại lệ được ghi là `django_migrations`, `django_session` và `sqlite_sequence` theo vai trò hệ thống/phiên/metadata nguồn.
- Importer vận hành hỗ trợ đúng năm loại hiện có gồm tổ chức, thành viên, kỹ năng, bổ nhiệm và lịch sử. Bộ workbook mô tả từng cột, nguồn và thứ tự nghiệp vụ. Dry-run, manifest duyệt, đối soát field và rollback batch bảo vệ ghi dữ liệu. Dữ liệu thật còn `AWAITING_DATA`.
- Khôi phục SQL dump và các tệp media/Vault phải đối soát thực thể quan trọng, private files, giải mã hội thoại, xác minh chứng nhận và khóa phù hợp. Kết quả lab tách khỏi nghiệm thu pilot.

[Mã migration](../../deployment/sqlite_to_mysql.py) · [Ma trận SQL](../database/SQL_TEST_MATRIX.md) · [Biểu mẫu dữ liệu](../database/real_data_preparation/README.md).

## Chỉ mục model nghiệp vụ

Chỉ mục lấy từ registry Django tại RC. Bảng vật lý còn gồm model hệ thống, bảng quan hệ tự tạo và các đối tượng nội bộ của hệ quản trị. Trường, chỉ mục và constraint chi tiết nằm trong model/migrations theo app.

| App | Model đã đăng ký |
|---|---|
| [accounts](../../accounts/models.py) | `User`, `UserProfile`, `UserSession`, `EmailVerificationToken`, `EmailOTP`, `OTPVerificationChallenge`, `AccountStatusHistory`, `AuditLog` |
| [organization](../../organization/models.py) | `Department`, `ClubMembership`, `DepartmentMembership`, `MembershipApplication`, `Position`, `Appointment`, `MemberLifecycleEvent`, `SkillCategory`, `Skill`, `UserSkill`, `Permission`, `PositionPermission`, `PermissionGrant`, `ResourceAccessRule`, `PolicyVersion` |
| [operations](../../operations/models.py) | `ClubTask`, `ClubTaskAssignee`, `TaskSubmission`, `TaskExtensionRequest`, `TaskReview`, `ClubEventProfile`, `EventDepartmentRole`, `EventAttendance`, `EventAttendanceHistory`, `DisciplineCase`, `Appeal`, `ClubAnnouncement` |
| [events](../../events/models.py) | `Event`, `TicketType` |
| [registrations](../../registrations/models.py) | `Ticket`, `WaitlistEntry`, `TicketTransfer` |
| [programs](../../programs/models.py) | `DocumentCategory`, `ConfidentialDocument`, `DocumentVersion`, `DocumentACLEntry`, `DocumentAccessLog`, `DepartmentProposal`, `ProposalReview`, `ProposalComment`, `TrainingCourse`, `TrainingEnrollment`, `PracticeSession`, `PracticeParticipant`, `DepartmentShowcaseItem` |
| [social](../../social/models.py) | `SocialPost`, `SocialPostAudienceMember`, `SocialPostAttachment`, `SocialComment`, `SocialReaction`, `SocialReport`, `SocialModerationLog`, `Conversation`, `ConversationMember`, `ChatMessage`, `ChatAttachment`, `ChatReaction`, `MessageAbuseReport`, `MusicPlaylist`, `PlaylistItem`, `MusicShare` |
| [finance](../../finance/models.py) | `FundCategory`, `FinancialTransaction`, `MemberContribution` |
| [evaluations](../../evaluations/models.py) | `EvaluationCycle`, `MemberEvaluation`, `EvaluationCriterionScore`, `EvaluationResponse`, `MemberRecognition` |
| [notifications](../../notifications/models.py) | `Notification`, `NotificationPreference`, `PushSubscription`, `ScheduledReminder` |
| [aiassist](../../aiassist/models.py) | `ClubKnowledge`, `AIPromptProfile`, `AIInteractionLog`, `MusicLearningProfile`, `MusicPracticeLog` |
| [pages](../../pages/models.py) | `ClubOfficer` |
| [public_portal](../../public_portal/models.py) | `ContactSubmission` |
| [feedback](../../feedback/models.py) | `Feedback`, `FeedbackSummary` |
| [organizing](../../organizing/models.py) | `Department`, `Task`, `Expense`, `EventPostMortem` |
| [recruitment](../../recruitment/models.py) | `RecruitmentRound`, `Application` |
