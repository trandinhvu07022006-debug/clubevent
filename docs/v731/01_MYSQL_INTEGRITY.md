# Đối soát MySQL trước và sau

## Kiểm tra lại trước khi đồng bộ lên GitHub

Mốc trước sửa lấy từ snapshot giữ ngoài Git của lần làm V7.3.1, đã đối chiếu với manifest EFS phase01-20261222-164008. Ngày 23/12/2026, đọc lại bằng giao dịch chỉ đọc và so từng tên bảng, số dòng với cả hai nguồn. 128/128 bảng, 1.363 dòng tổng cộng, không có bảng mới hoặc thiếu. Bảng chi tiết bên dưới vẫn đúng với lần đo lại. Không tạo baseline từ kết quả sau sửa.

Đo lại 6 sự kiện OPEN, 4 vé có giá dương với 4 mã vé và 4 mã đặt khác nhau. 3 vé CANCELLED và 1 PENDING, 0 vé đã check-in. Trạng thái khớp lần đo chi tiết đã lưu trong đợt QA. Mốc thời gian của số liệu trạng thái vé khác với snapshot đếm dòng trước sửa. Không suy doanh thu hay giao dịch ngân hàng từ số mã đặt. Không có hồ sơ casting trong bảng recruitment_application tại hai lần đếm, nên không thể kiểm chứng nội dung hồ sơ lịch sử từ DB này.

Ngày 23/12/2026. Hai giao dịch START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY dùng cấu hình runtime đã cài. MySQL 8.4.13 cục bộ cổng 3306, schema c•••t, utf8mb4, utf8mb4_0900_ai_ci, SYSTEM theo SE Asia Standard Time, REPEATABLE-READ. 128 bảng InnoDB. foreign_key_checks bật. 274 quan hệ FK, không tìm thấy bản ghi mồ côi qua LEFT JOIN. 512 chỉ mục, gồm 92 unique ngoài PK. Không có bộ giá trị khác NULL trùng trên 92 ràng buộc đó. Đây không phải kiểm tra mọi khả năng trùng nghiệp vụ.

Redis cục bộ cổng 16379 trả PONG, cache production qua CACHE_URL. Test dùng LocMem hoặc Redis độc lập trên 19878 DB 1. Waitress dùng kho media và private_vault riêng ngoài checkout vá. So SHA-256 với backup cho 6 tệp media và 20 tệp vault, không chênh. 10 trường FileField/ImageField có 5 tham chiếu không rỗng, gồm một bìa và bốn phiên bản tài liệu. Cả 5 đều nằm trong thư mục tương ứng và tồn tại. Không coi tệp không được FileField tham chiếu là rác. Biên nhận phục hồi xác minh 3 tin đọc được bằng khóa hiện hành tại thời điểm backup.

## Cách đọc các nhóm nghiệp vụ

| Nhóm | Nguồn và số liệu | Đánh giá |
|---|---|---|
| 1–6 tài khoản, hồ sơ, CLB, BCN, Ban và quyền | 15 User, 15 UserProfile, 11 ClubMembership, 9 Appointment mọi cấp, 3 Department, 13 DepartmentMembership, 47 Permission nghiệp vụ, 5 PermissionGrant | Không đổi. Không đồng nhất số bổ nhiệm với số người BCN. |
| 7–9 gia nhập, casting, kết quả | 1 MembershipApplication, 0 recruitment.Application. Casting và kết quả theo trạng thái đơn | Không đổi |
| 10–19 sự kiện, show, loại vé, vé, đăng ký, thanh toán, giao dịch, check-in, QR, chuyển vé | 6 Event OPEN, 3 ClubEventProfile, 4 TicketType, 4 Ticket có giá dương, 4 code khác nhau, 4 booking_ref, 0 checked_in_at, 0 TicketTransfer. 3 vé hủy, 1 chờ. QR dựa trên mã vé. 11 EventAttendance nội bộ | Không đổi số dòng. Vé chờ không được tính đã thu. |
| 20–23 tài chính, quỹ và công việc | 4 FinancialTransaction, 8 FundCategory, 1 MemberContribution, 3 ClubTask và 4 ClubTaskAssignee | Không đổi |
| 24–29 lịch tập, khóa học, tài liệu, đánh giá, vinh danh, kỷ luật | 1 PracticeSession, 2 TrainingCourse, 4 DocumentVersion, 2 MemberEvaluation, 2 MemberRecognition, 1 DisciplineCase | Không đổi |
| 30–36 bài, bình luận, cảm xúc, hội thoại, tin, file, thông báo | 4 bài, 1 bình luận, 1 SocialReaction, 5 phòng, 3 tin, 0 file chat, 79 thông báo | Không đổi |
| 37–42 tri thức, đánh giá AI, tương tác, Music Coach, CV, kiểm toán | 55 ClubKnowledge, 17 AIInteractionLog, 68 AuditLog. Bộ 411 ở JSONL. Các bảng music_* ở dưới | Không đổi |

Không phát hiện thiếu model trong DB hoặc chênh số dòng so với backup gần nhất. Không có snapshot độc lập trước đợt chuyển MySQL ban đầu để chứng minh toàn bộ lịch sử. Số dòng bằng nhau không chứng minh từng giá trị giống nhau. Không lấy 112 làm mốc bắt buộc.

## Migration

Production có 71 migration và code có 82. 11 migration đã tồn tại ở baseline. Bản vá không sinh migration mới. Danh sách còn thiếu đối chiếu từ django_migrations và mã nguồn.

- `evaluations/0003_simplify_display_labels`
- `finance/0004_simplify_display_labels`
- `finance/0005_v72_display_labels`
- `notifications/0007_v72_display_labels`
- `operations/0003_simplify_display_labels`
- `operations/0004_v72_display_labels`
- `organization/0002_simplify_display_labels`
- `organization/0003_v72_display_labels`
- `programs/0002_simplify_display_labels`
- `programs/0003_v72_display_labels`
- `social/0002_chat_delivery`

MySQL test chạy từ DB trống, showmigrations, migrate --plan sau áp dụng không còn bước chờ. Đã xem SQL cho social.0002. Hai cột nullable client_nonce và edited_at, ràng buộc chat_send_once theo sender, conversation, client_nonce. Cần thử trên clone đủ dữ liệu trước phát hành. Không chạy migration trên production.

## Từng bảng

| Model | Bảng | Trước | Sau | Chênh lệch |
|---|---|---:|---:|---:|
| accounts.AccountStatusHistory | accounts_accountstatushistory | 0 | 0 | 0 |
| accounts.AuditLog | accounts_auditlog | 68 | 68 | 0 |
| accounts.EmailOTP | accounts_emailotp | 0 | 0 | 0 |
| accounts.EmailVerificationToken | accounts_emailverificationtoken | 0 | 0 | 0 |
| accounts.OTPVerificationChallenge | accounts_otpverificationchallenge | 0 | 0 | 0 |
| accounts.User | accounts_user | 15 | 15 | 0 |
| accounts.User_groups | accounts_user_groups | 0 | 0 | 0 |
| accounts.User_user_permissions | accounts_user_user_permissions | 0 | 0 | 0 |
| accounts.UserProfile | accounts_userprofile | 15 | 15 | 0 |
| accounts.UserSession | accounts_usersession | 12 | 12 | 0 |
| aiassist.AIInteractionLog | aiassist_aiinteractionlog | 17 | 17 | 0 |
| aiassist.AIPromptProfile | aiassist_aipromptprofile | 8 | 8 | 0 |
| aiassist.ClubKnowledge | aiassist_clubknowledge | 55 | 55 | 0 |
| aiassist.MusicLearningProfile | aiassist_musiclearningprofile | 0 | 0 | 0 |
| aiassist.MusicPracticeLog | aiassist_musicpracticelog | 0 | 0 | 0 |
| auth.Group | auth_group | 0 | 0 | 0 |
| auth.Group_permissions | auth_group_permissions | 0 | 0 | 0 |
| auth.Permission | auth_permission | 468 | 468 | 0 |
| admin.LogEntry | django_admin_log | 0 | 0 | 0 |
| contenttypes.ContentType | django_content_type | 117 | 117 | 0 |
| Django migration recorder | django_migrations | 71 | 71 | 0 |
| sessions.Session | django_session | 4 | 4 | 0 |
| evaluations.EvaluationCriterionScore | evaluations_evaluationcriterionscore | 14 | 14 | 0 |
| evaluations.EvaluationCycle | evaluations_evaluationcycle | 1 | 1 | 0 |
| evaluations.EvaluationResponse | evaluations_evaluationresponse | 1 | 1 | 0 |
| evaluations.MemberEvaluation | evaluations_memberevaluation | 2 | 2 | 0 |
| evaluations.MemberRecognition | evaluations_memberrecognition | 2 | 2 | 0 |
| events.Event | events_event | 6 | 6 | 0 |
| events.TicketType | events_tickettype | 4 | 4 | 0 |
| feedback.Feedback | feedback_feedback | 0 | 0 | 0 |
| feedback.FeedbackSummary | feedback_feedbacksummary | 0 | 0 | 0 |
| finance.FinancialTransaction | finance_financialtransaction | 4 | 4 | 0 |
| finance.FundCategory | finance_fundcategory | 8 | 8 | 0 |
| finance.MemberContribution | finance_membercontribution | 1 | 1 | 0 |
| music_coach_data.AnalysisError | music_analysis_error | 0 | 0 | 0 |
| music_coach_data.AnalysisResult | music_analysis_result | 0 | 0 | 0 |
| music_coach_data.Chord | music_chord | 0 | 0 | 0 |
| music_coach_data.Dataset | music_dataset | 0 | 0 | 0 |
| music_coach_data.DatasetSample | music_dataset_sample | 0 | 0 | 0 |
| music_coach_data.DatasetSubject | music_dataset_subject | 0 | 0 | 0 |
| music_coach_data.ErrorType | music_error_type | 0 | 0 | 0 |
| music_coach_data.EvaluationRun | music_evaluation_run | 0 | 0 | 0 |
| music_coach_data.Exercise | music_exercise | 0 | 0 | 0 |
| music_coach_data.FingerPosition | music_finger_position | 0 | 0 | 0 |
| music_coach_data.Instrument | music_instrument | 0 | 0 | 0 |
| music_coach_data.LearningProfile | music_learning_profile | 0 | 0 | 0 |
| music_coach_data.MetricDefinition | music_metric_definition | 0 | 0 | 0 |
| music_coach_data.ModelVersion | music_model_version | 0 | 0 | 0 |
| music_coach_data.PracticeSession | music_practice_session | 0 | 0 | 0 |
| music_coach_data.Voicing | music_voicing | 0 | 0 | 0 |
| notifications.Notification | notifications_notification | 79 | 79 | 0 |
| notifications.NotificationPreference | notifications_notificationpreference | 11 | 11 | 0 |
| notifications.PushSubscription | notifications_pushsubscription | 0 | 0 | 0 |
| notifications.ScheduledReminder | notifications_scheduledreminder | 14 | 14 | 0 |
| operations.Appeal | operations_appeal | 0 | 0 | 0 |
| operations.ClubAnnouncement | operations_clubannouncement | 1 | 1 | 0 |
| operations.ClubEventProfile | operations_clubeventprofile | 3 | 3 | 0 |
| operations.ClubTask | operations_clubtask | 3 | 3 | 0 |
| operations.ClubTaskAssignee | operations_clubtaskassignee | 4 | 4 | 0 |
| operations.DisciplineCase | operations_disciplinecase | 1 | 1 | 0 |
| operations.EventAttendance | operations_eventattendance | 11 | 11 | 0 |
| operations.EventAttendanceHistory | operations_eventattendancehistory | 0 | 0 | 0 |
| operations.EventDepartmentRole | operations_eventdepartmentrole | 7 | 7 | 0 |
| operations.TaskExtensionRequest | operations_taskextensionrequest | 0 | 0 | 0 |
| operations.TaskReview | operations_taskreview | 1 | 1 | 0 |
| operations.TaskSubmission | operations_tasksubmission | 1 | 1 | 0 |
| organization.Appointment | organization_appointment | 9 | 9 | 0 |
| organization.ClubMembership | organization_clubmembership | 11 | 11 | 0 |
| organization.Department | organization_department | 3 | 3 | 0 |
| organization.DepartmentMembership | organization_departmentmembership | 13 | 13 | 0 |
| organization.MemberLifecycleEvent | organization_memberlifecycleevent | 38 | 38 | 0 |
| organization.MembershipApplication | organization_membershipapplication | 1 | 1 | 0 |
| organization.Permission | organization_permission | 47 | 47 | 0 |
| organization.PermissionGrant | organization_permissiongrant | 5 | 5 | 0 |
| organization.PermissionGrant_custom_permissions | organization_permissiongrant_custom_permissions | 0 | 0 | 0 |
| organization.PolicyVersion | organization_policyversion | 2 | 2 | 0 |
| organization.Position | organization_position | 6 | 6 | 0 |
| organization.PositionPermission | organization_positionpermission | 88 | 88 | 0 |
| organization.ResourceAccessRule | organization_resourceaccessrule | 3 | 3 | 0 |
| organization.ResourceAccessRule_allowed_positions | organization_resourceaccessrule_allowed_positions | 0 | 0 | 0 |
| organization.ResourceAccessRule_allowed_users | organization_resourceaccessrule_allowed_users | 1 | 1 | 0 |
| organization.Skill | organization_skill | 16 | 16 | 0 |
| organization.SkillCategory | organization_skillcategory | 4 | 4 | 0 |
| organization.UserSkill | organization_userskill | 3 | 3 | 0 |
| organizing.Department | organizing_department | 0 | 0 | 0 |
| organizing.Department_members | organizing_department_members | 0 | 0 | 0 |
| organizing.EventPostMortem | organizing_eventpostmortem | 0 | 0 | 0 |
| organizing.Expense | organizing_expense | 0 | 0 | 0 |
| organizing.Task | organizing_task | 0 | 0 | 0 |
| pages.ClubOfficer | pages_clubofficer | 0 | 0 | 0 |
| programs.ConfidentialDocument | programs_confidentialdocument | 4 | 4 | 0 |
| programs.ConfidentialDocument_recommended_skills | programs_confidentialdocument_recommended_skills | 1 | 1 | 0 |
| programs.DepartmentProposal | programs_departmentproposal | 2 | 2 | 0 |
| programs.DepartmentShowcaseItem | programs_departmentshowcaseitem | 3 | 3 | 0 |
| programs.DocumentAccessLog | programs_documentaccesslog | 5 | 5 | 0 |
| programs.DocumentACLEntry | programs_documentaclentry | 1 | 1 | 0 |
| programs.DocumentCategory | programs_documentcategory | 4 | 4 | 0 |
| programs.DocumentVersion | programs_documentversion | 4 | 4 | 0 |
| programs.PracticeParticipant | programs_practiceparticipant | 3 | 3 | 0 |
| programs.PracticeSession | programs_practicesession | 1 | 1 | 0 |
| programs.ProposalComment | programs_proposalcomment | 0 | 0 | 0 |
| programs.ProposalReview | programs_proposalreview | 2 | 2 | 0 |
| programs.TrainingCourse | programs_trainingcourse | 2 | 2 | 0 |
| programs.TrainingEnrollment | programs_trainingenrollment | 2 | 2 | 0 |
| public_portal.ContactSubmission | public_portal_contactsubmission | 0 | 0 | 0 |
| recruitment.Application | recruitment_application | 0 | 0 | 0 |
| recruitment.RecruitmentRound | recruitment_recruitmentround | 0 | 0 | 0 |
| recruitment.RecruitmentRound_departments | recruitment_recruitmentround_departments | 0 | 0 | 0 |
| registrations.Ticket | registrations_ticket | 4 | 4 | 0 |
| registrations.TicketTransfer | registrations_tickettransfer | 0 | 0 | 0 |
| registrations.WaitlistEntry | registrations_waitlistentry | 0 | 0 | 0 |
| social.ChatAttachment | social_chatattachment | 0 | 0 | 0 |
| social.ChatMessage | social_chatmessage | 3 | 3 | 0 |
| social.ChatReaction | social_chatreaction | 0 | 0 | 0 |
| social.Conversation | social_conversation | 5 | 5 | 0 |
| social.ConversationMember | social_conversationmember | 26 | 26 | 0 |
| social.MessageAbuseReport | social_messageabusereport | 0 | 0 | 0 |
| social.MusicPlaylist | social_musicplaylist | 2 | 2 | 0 |
| social.MusicShare | social_musicshare | 1 | 1 | 0 |
| social.PlaylistItem | social_playlistitem | 2 | 2 | 0 |
| social.SocialComment | social_socialcomment | 1 | 1 | 0 |
| social.SocialComment_mentioned_users | social_socialcomment_mentioned_users | 1 | 1 | 0 |
| social.SocialModerationLog | social_socialmoderationlog | 0 | 0 | 0 |
| social.SocialPost | social_socialpost | 4 | 4 | 0 |
| social.SocialPostAttachment | social_socialpostattachment | 0 | 0 | 0 |
| social.SocialPostAudienceMember | social_socialpostaudiencemember | 0 | 0 | 0 |
| social.SocialReaction | social_socialreaction | 1 | 1 | 0 |
| social.SocialReport | social_socialreport | 0 | 0 | 0 |
