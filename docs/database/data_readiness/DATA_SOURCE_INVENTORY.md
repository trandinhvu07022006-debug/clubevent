# Kiểm kê nguồn dữ liệu SQL-TASK-02

Danh mục được đối chiếu với inventory SQL-TASK-01, Django model và bảng đã migrate trong DB kiểm thử. Chủ sở hữu dưới đây là đầu mối đề xuất. Nguồn thật chờ cung cấp và xác nhận. Ba nguồn D-01 là organization.Department, operations.ClubTask và organization.MembershipApplication.
SQL-TASK-02 kiểm kê 112 bảng và 23 nhóm nguồn. Manifest của bản tích hợp Experience 3.0 có 128 bảng và 24 nhóm nguồn. Nhóm bổ sung `APP-MUSIC-COACH` gồm 16 bảng cần được sao lưu và đối soát khi khôi phục, nằm ngoài phạm vi nhập dữ liệu thành viên. Manifest JSON lưu đầu mối, phiên bản, ngày cập nhật, mức nhạy cảm, khóa và trạng thái phê duyệt.
| Bảng | Model Django | Phân loại | Nguồn | Chính sách |
|---|---|---|---|---|
| accounts_accountstatushistory | accounts.AccountStatusHistory | HISTORICAL | APP-ACCOUNTS | Bảo toàn lịch sử. Chỉ nhận nguồn có thời điểm và khóa đối chiếu. |
| accounts_auditlog | accounts.AuditLog | HISTORICAL | APP-ACCOUNTS | Bảo toàn lịch sử. Chỉ nhận nguồn có thời điểm và khóa đối chiếu. |
| accounts_emailotp | accounts.EmailOTP | EXCLUDED | APP-ACCOUNTS | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| accounts_emailverificationtoken | accounts.EmailVerificationToken | EXCLUDED | APP-ACCOUNTS | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| accounts_otpverificationchallenge | accounts.OTPVerificationChallenge | EXCLUDED | APP-ACCOUNTS | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| accounts_user | accounts.User | RESTRICTED | ORG-MEMBERS | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| accounts_user_groups | accounts.User_groups | EXCLUDED | APP-ACCOUNTS | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| accounts_user_user_permissions | accounts.User_user_permissions | EXCLUDED | APP-ACCOUNTS | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| accounts_userprofile | accounts.UserProfile | RESTRICTED | APP-ACCOUNTS | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| accounts_usersession | accounts.UserSession | EXCLUDED | APP-ACCOUNTS | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| aiassist_aiinteractionlog | aiassist.AIInteractionLog | EXCLUDED | APP-AIASSIST | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| aiassist_aipromptprofile | aiassist.AIPromptProfile | EXCLUDED | APP-AIASSIST | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| aiassist_clubknowledge | aiassist.ClubKnowledge | EXCLUDED | APP-AIASSIST | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| aiassist_musiclearningprofile | aiassist.MusicLearningProfile | EXCLUDED | APP-AIASSIST | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| aiassist_musicpracticelog | aiassist.MusicPracticeLog | EXCLUDED | APP-AIASSIST | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| auth_group | auth.Group | MASTER | APP-AUTH | Đối chiếu mã danh mục canonical trước khi tạo. |
| auth_group_permissions | auth.Group_permissions | EXCLUDED | APP-AUTH | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| auth_permission | auth.Permission | MASTER | APP-AUTH | Đối chiếu mã danh mục canonical trước khi tạo. |
| django_admin_log | admin.LogEntry | DERIVED | APP-DJANGO | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| django_content_type | contenttypes.ContentType | DERIVED | APP-DJANGO | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| django_migrations | migrations.Migration | DERIVED | APP-DJANGO | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| django_session | sessions.Session | EXCLUDED | APP-DJANGO | Chứng thực/quyền hệ thống hoặc KMG AI nằm ngoài gói import. |
| evaluations_evaluationcriterionscore | evaluations.EvaluationCriterionScore | OPERATIONAL | APP-EVALUATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| evaluations_evaluationcycle | evaluations.EvaluationCycle | OPERATIONAL | APP-EVALUATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| evaluations_evaluationresponse | evaluations.EvaluationResponse | OPERATIONAL | APP-EVALUATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| evaluations_memberevaluation | evaluations.MemberEvaluation | OPERATIONAL | APP-EVALUATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| evaluations_memberrecognition | evaluations.MemberRecognition | OPERATIONAL | APP-EVALUATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| events_event | events.Event | OPERATIONAL | APP-EVENTS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| events_tickettype | events.TicketType | OPERATIONAL | APP-EVENTS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| feedback_feedback | feedback.Feedback | OPERATIONAL | APP-FEEDBACK | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| feedback_feedbacksummary | feedback.FeedbackSummary | DERIVED | APP-FEEDBACK | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| finance_financialtransaction | finance.FinancialTransaction | RESTRICTED | APP-FINANCE | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| finance_fundcategory | finance.FundCategory | RESTRICTED | APP-FINANCE | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| finance_membercontribution | finance.MemberContribution | RESTRICTED | APP-FINANCE | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| notifications_notification | notifications.Notification | DERIVED | APP-NOTIFICATIONS | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| notifications_notificationpreference | notifications.NotificationPreference | DERIVED | APP-NOTIFICATIONS | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| notifications_pushsubscription | notifications.PushSubscription | DERIVED | APP-NOTIFICATIONS | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| notifications_scheduledreminder | notifications.ScheduledReminder | DERIVED | APP-NOTIFICATIONS | Hệ thống tái tạo qua migrations, tác vụ, notification hoặc workflow. |
| operations_appeal | operations.Appeal | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_clubannouncement | operations.ClubAnnouncement | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_clubeventprofile | operations.ClubEventProfile | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_clubtask | operations.ClubTask | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_clubtaskassignee | operations.ClubTaskAssignee | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_disciplinecase | operations.DisciplineCase | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_eventattendance | operations.EventAttendance | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_eventattendancehistory | operations.EventAttendanceHistory | HISTORICAL | APP-OPERATIONS | Bảo toàn lịch sử. Chỉ nhận nguồn có thời điểm và khóa đối chiếu. |
| operations_eventdepartmentrole | operations.EventDepartmentRole | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_taskextensionrequest | operations.TaskExtensionRequest | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_taskreview | operations.TaskReview | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| operations_tasksubmission | operations.TaskSubmission | OPERATIONAL | APP-OPERATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| organization_appointment | organization.Appointment | RESTRICTED | ORG-APPOINTMENTS | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_clubmembership | organization.ClubMembership | OPERATIONAL | ORG-MEMBERS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| organization_department | organization.Department | MASTER | ORG-STRUCTURE | Đối chiếu mã danh mục canonical trước khi tạo. |
| organization_departmentmembership | organization.DepartmentMembership | OPERATIONAL | ORG-MEMBERS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| organization_memberlifecycleevent | organization.MemberLifecycleEvent | HISTORICAL | ORG-HISTORY | Bảo toàn lịch sử. Chỉ nhận nguồn có thời điểm và khóa đối chiếu. |
| organization_membershipapplication | organization.MembershipApplication | OPERATIONAL | APP-ORGANIZATION | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| organization_permission | organization.Permission | RESTRICTED | APP-ORGANIZATION | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_permissiongrant | organization.PermissionGrant | RESTRICTED | APP-ORGANIZATION | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_permissiongrant_custom_permissions | organization.PermissionGrant_custom_permissions | RESTRICTED | APP-ORGANIZATION | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_policyversion | organization.PolicyVersion | OPERATIONAL | APP-ORGANIZATION | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| organization_position | organization.Position | MASTER | APP-ORGANIZATION | Đối chiếu mã danh mục canonical trước khi tạo. |
| organization_positionpermission | organization.PositionPermission | OPERATIONAL | APP-ORGANIZATION | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| organization_resourceaccessrule | organization.ResourceAccessRule | RESTRICTED | APP-ORGANIZATION | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_resourceaccessrule_allowed_positions | organization.ResourceAccessRule_allowed_positions | RESTRICTED | APP-ORGANIZATION | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_resourceaccessrule_allowed_users | organization.ResourceAccessRule_allowed_users | RESTRICTED | APP-ORGANIZATION | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| organization_skill | organization.Skill | MASTER | ORG-STRUCTURE | Đối chiếu mã danh mục canonical trước khi tạo. |
| organization_skillcategory | organization.SkillCategory | MASTER | ORG-STRUCTURE | Đối chiếu mã danh mục canonical trước khi tạo. |
| organization_userskill | organization.UserSkill | MASTER | ORG-SKILLS | Đối chiếu mã danh mục canonical trước khi tạo. |
| organizing_department | organizing.Department | LEGACY | APP-ORGANIZING | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| organizing_department_members | organizing.Department_members | LEGACY | APP-ORGANIZING | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| organizing_eventpostmortem | organizing.EventPostMortem | LEGACY | APP-ORGANIZING | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| organizing_expense | organizing.Expense | LEGACY | APP-ORGANIZING | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| organizing_task | organizing.Task | LEGACY | APP-ORGANIZING | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| pages_clubofficer | pages.ClubOfficer | LEGACY | APP-PAGES | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| programs_confidentialdocument | programs.ConfidentialDocument | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_confidentialdocument_recommended_skills | programs.ConfidentialDocument_recommended_skills | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_departmentproposal | programs.DepartmentProposal | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_departmentshowcaseitem | programs.DepartmentShowcaseItem | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_documentaccesslog | programs.DocumentAccessLog | HISTORICAL | APP-PROGRAMS | Bảo toàn lịch sử. Chỉ nhận nguồn có thời điểm và khóa đối chiếu. |
| programs_documentaclentry | programs.DocumentACLEntry | RESTRICTED | APP-PROGRAMS | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| programs_documentcategory | programs.DocumentCategory | RESTRICTED | APP-PROGRAMS | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| programs_documentversion | programs.DocumentVersion | RESTRICTED | APP-PROGRAMS | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| programs_practiceparticipant | programs.PracticeParticipant | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_practicesession | programs.PracticeSession | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_proposalcomment | programs.ProposalComment | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_proposalreview | programs.ProposalReview | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_trainingcourse | programs.TrainingCourse | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| programs_trainingenrollment | programs.TrainingEnrollment | OPERATIONAL | APP-PROGRAMS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| public_portal_contactsubmission | public_portal.ContactSubmission | OPERATIONAL | APP-PUBLIC | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| recruitment_application | recruitment.Application | LEGACY | APP-RECRUITMENT | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| recruitment_recruitmentround | recruitment.RecruitmentRound | LEGACY | APP-RECRUITMENT | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| recruitment_recruitmentround_departments | recruitment.RecruitmentRound_departments | LEGACY | APP-RECRUITMENT | Giữ tương thích và kiểm kê. Đối chiếu khóa tường minh nếu có đề xuất hợp nhất. |
| registrations_ticket | registrations.Ticket | OPERATIONAL | APP-REGISTRATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| registrations_tickettransfer | registrations.TicketTransfer | OPERATIONAL | APP-REGISTRATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| registrations_waitlistentry | registrations.WaitlistEntry | OPERATIONAL | APP-REGISTRATIONS | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_chatattachment | social.ChatAttachment | RESTRICTED | APP-SOCIAL | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| social_chatmessage | social.ChatMessage | RESTRICTED | APP-SOCIAL | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| social_chatreaction | social.ChatReaction | RESTRICTED | APP-SOCIAL | Đối chiếu tại services và kiểm tra quyền. Chỉ mở importer hiện có nếu có hợp đồng. |
| social_conversation | social.Conversation | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_conversationmember | social.ConversationMember | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_messageabusereport | social.MessageAbuseReport | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_musicplaylist | social.MusicPlaylist | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_musicshare | social.MusicShare | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_playlistitem | social.PlaylistItem | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialcomment | social.SocialComment | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialcomment_mentioned_users | social.SocialComment_mentioned_users | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialmoderationlog | social.SocialModerationLog | HISTORICAL | APP-SOCIAL | Bảo toàn lịch sử. Chỉ nhận nguồn có thời điểm và khóa đối chiếu. |
| social_socialpost | social.SocialPost | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialpostattachment | social.SocialPostAttachment | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialpostaudiencemember | social.SocialPostAudienceMember | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialreaction | social.SocialReaction | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
| social_socialreport | social.SocialReport | OPERATIONAL | APP-SOCIAL | Nguồn nghiệp vụ cần chủ sở hữu cung cấp và xác thực theo workflow hiện có. |
