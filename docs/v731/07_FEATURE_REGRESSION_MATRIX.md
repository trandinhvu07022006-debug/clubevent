# Ma trận hồi quy V7.3.1

Đơn vị đếm chức năng là một URL pattern, kể cả API và admin sinh tự động. 641 URL và 89 API, tổng 730. Không đếm lại 254 định nghĩa view công khai trong các tệp views, 176 template, 127 model gồm bảng nối và 25 lệnh hoặc tác vụ phát hiện. Đối chiếu resolver Django, callback, tên, AST Python, git ls-files và model registry của cả hai checkout. Danh mục tĩnh trùng nhau. Không phát hiện route mất. Một route có thể chứa nhiều hành động, nên không suy ra tất cả quy trình còn nguyên.

**450 PASS**, **280 NOT TESTED** theo ca HTTP thành công, 0 FAIL được xác nhận ở cấp route đang bật. Không có route chủ ý gỡ hay đổi hợp đồng được phân loại CHANGED WITH APPROVAL. Các điều chỉnh hành vi và giới hạn trong [chat](03_CHAT_REGRESSION.md), [UI](08_DESKTOP_MOBILE_QA.md), [AI](06_AI_DATA_AND_EVALUATION.md) và [kiểm thử](11_TEST_RESULTS.md) vẫn được tính khi nghiệm thu. Không gộp điểm AI với mã phản hồi HTTP.

So sánh 1.119 GET mỗi bản bằng Django client, cùng fixture smoke và 7 vai trò. HTTP 200 có 681 lượt, 302 có 89, 400 có 6, 401 có 31, 403 có 155, 404 có 30, 405 có 127. Không có 5xx hay khác biệt về mã phản hồi. Kiểm tra body không rỗng, HTML hoàn chỉnh hoặc JSON/JSONL đọc được khi phù hợp. Không gửi POST trên luồng so sánh này. JSONL tương tác tổng hợp có 17 dòng, xuất eval trống ở cả hai fixture. Không tự coi file rỗng là xác nhận dữ liệu đầy đủ.

PASS giới hạn ở phương thức và fixture được nêu. Bảy dòng bổ sung đã kiểm tra thay đổi dữ liệu sau POST dù phản hồi là 302. Các dòng khác có bằng chứng là GET 200 hợp lệ cả hai bản, một test Django thành công thực sự gọi route với HTTP 2xx hoặc Chrome tới đúng URL, HTTP 200. Trích vết lần chạy riêng 887 test SQLite, không ghi payload hay định danh. Không suy từ sự có mặt của mã. Các ca chỉ thấy redirect, 403 hoặc chưa có bằng chứng dương để NOT TESTED, kể cả khi kiểm tra từ chối đạt. Các dòng phụ lục View, Model, Job, Template không tính vào mẫu số và chưa đánh giá độc lập từng thành phần. Task scheduler, backup, nhập liệu và quyền có kiểm thử riêng.

## Phạm vi nghiệp vụ

A tài khoản qua accounts. B tổ chức, lịch sử và quyền qua organization. C casting qua recruitment và đơn gia nhập. D show và lịch qua events, operations. E vé, đặt chỗ, thanh toán, check-in và chuyển nhượng qua registrations. F tài chính qua finance. G tác vụ, phân công và kỷ luật qua operations. H đào tạo, lịch tập, tài liệu, Studio và Coach qua programs, aiassist, music_coach_data. I cộng đồng và playlist qua social. J đánh giá và vinh danh qua evaluations. K dashboard, thông báo, đăng nhập admin, nhập xuất và job qua pages, notifications, core, deployment và django.contrib.admin. Chưa chứng thực in vật lý, đối soát ngân hàng thật, gửi email thật hay mọi tổ hợp vai trò.

| Feature ID | Module | Chức năng | Vai trò | Baseline | V7.3.1 | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| F0001 | organization | `api_v1:admin_assign_leadership api/v1/admin/leadership/` | Theo fixture của test | Có | Có | PASS | organization.test_rc1_api_coverage.OrganizationGovernanceApiCoverageTests.test_leadership_promotion_appointments_grants_lifecycle_and_resources | API POST 201 |
| F0002 | evaluations | `api_v1:analytics_export_csv api/v1/analytics/export/` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0003 | evaluations | `api_v1:analytics_summary api/v1/analytics/summary/` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0004 | operations | `api_v1:announcements api/v1/announcements/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0005 | operations | `api_v1:appeals api/v1/appeals/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0006 | operations | `api_v1:appeal_adjudicate api/v1/appeals/<int:pk>/adjudicate/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0007 | organization | `api_v1:appointments_create api/v1/appointments/` | Theo fixture của test | Có | Có | PASS | organization.test_permission_matrix.CanonicalPermissionMatrixV11Tests.test_singleton_active_key_prevents_dual_dept_heads_and_allows_succession_after_term_end | API POST 201 |
| F0008 | organization | `api_v1:appointment_end api/v1/appointments/<int:pk>/end/` | Theo fixture của test | Có | Có | PASS | organization.test_permission_matrix.CanonicalPermissionMatrixV11Tests.test_singleton_active_key_prevents_dual_dept_heads_and_allows_succession_after_term_end | API POST 200 |
| F0009 | organization | `api_v1:auth_me api/v1/auth/me/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0010 | organization | `api_v1:auth_otp_send api/v1/auth/otp/send/` | Theo fixture của test | Có | Có | PASS | organization.test_phase6_api_coverage.OrganizationAuthAndDeptApiTests.test_auth_register_otp_and_me_flow | API POST 200 |
| F0011 | organization | `api_v1:auth_otp_verify api/v1/auth/otp/verify/` | Theo fixture của test | Có | Có | PASS | organization.test_phase6_api_coverage.OrganizationAuthAndDeptApiTests.test_auth_register_otp_and_me_flow | API POST 200 |
| F0012 | organization | `api_v1:auth_register api/v1/auth/register/` | Theo fixture của test | Có | Có | PASS | organization.test_phase6_api_coverage.OrganizationAuthAndDeptApiTests.test_auth_register_otp_and_me_flow | API POST 201 |
| F0013 | organization | `api_v1:auth_sessions api/v1/auth/sessions/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0014 | organization | `api_v1:auth_session_revoke api/v1/auth/sessions/<int:pk>/revoke/` | Theo fixture của test | Có | Có | PASS | organization.test_phase6_api_coverage.OrganizationAuthAndDeptApiTests.test_sessions_list_revoke_and_departments_acl | API POST 200 |
| F0015 | operations | `api_v1:club_events api/v1/club-events/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0016 | operations | `api_v1:club_event_review api/v1/club-events/<int:pk>/review/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0017 | operations | `api_v1:club_event_rsvp api/v1/club-events/<int:pk>/rsvp/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0018 | organization | `api_v1:departments_list api/v1/departments/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0019 | organization | `api_v1:department_detail api/v1/departments/<slug:slug>/` | Theo fixture của test | Có | Có | PASS | organization.test_rc1_api_coverage.OrganizationGovernanceApiCoverageTests.test_leadership_promotion_appointments_grants_lifecycle_and_resources | API GET 200 |
| F0020 | organization | `api_v1:department_members api/v1/departments/<slug:slug>/members/` | Theo fixture của test | Có | Có | PASS | organization.test_permission_matrix.CanonicalPermissionMatrixV11Tests.test_guest_blocked_from_workspace_and_full_wf01_onboarding_to_member | API GET 200 |
| F0021 | operations | `api_v1:discipline_cases api/v1/discipline-cases/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0022 | operations | `api_v1:discipline_case_resolve api/v1/discipline-cases/<int:pk>/resolve/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0023 | programs | `api_v1:documents api/v1/documents/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0024 | programs | `api_v1:document_detail api/v1/documents/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0025 | programs | `api_v1:document_acl api/v1/documents/<int:pk>/acl/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0026 | programs | `api_v1:document_break_glass api/v1/documents/<int:pk>/break-glass/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0027 | programs | `api_v1:document_download api/v1/documents/<int:pk>/download/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0028 | evaluations | `api_v1:evaluations_list api/v1/evaluations/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0029 | evaluations | `api_v1:evaluations_detail api/v1/evaluations/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0030 | evaluations | `api_v1:evaluations_finalize api/v1/evaluations/<int:pk>/finalize/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0031 | evaluations | `api_v1:evaluations_response api/v1/evaluations/<int:pk>/response/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0032 | evaluations | `api_v1:evaluations_my api/v1/evaluations/my/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0033 | finance | `api_v1:finance_contributions api/v1/finance/contributions/` | Theo fixture của test | Có | Có | PASS | finance.test_phase6_coverage.FinanceViewsAndApiCoverageTests.test_finance_json_api_endpoints | API POST 201 |
| F0034 | finance | `api_v1:finance_ledger_export api/v1/finance/export/` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0035 | finance | `api_v1:finance_my_contributions api/v1/finance/my-contributions/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0036 | finance | `api_v1:finance_summary api/v1/finance/summary/` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0037 | finance | `api_v1:finance_transactions api/v1/finance/transactions/` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0038 | finance | `api_v1:finance_transaction_detail api/v1/finance/transactions/<int:pk>/` | Theo fixture của test | Có | Có | PASS | finance.test_phase6_coverage.FinanceViewsAndApiCoverageTests.test_finance_json_api_endpoints | API GET 200 |
| F0039 | finance | `api_v1:finance_transaction_adjust api/v1/finance/transactions/<int:pk>/adjust/` | Theo fixture của test | Có | Có | PASS | finance.test_phase6_coverage.FinanceViewsAndApiCoverageTests.test_finance_json_api_endpoints | API POST 201 |
| F0040 | finance | `api_v1:finance_transaction_review api/v1/finance/transactions/<int:pk>/review/` | Theo fixture của test | Có | Có | PASS | finance.test_phase6_coverage.FinanceViewsAndApiCoverageTests.test_finance_json_api_endpoints | API POST 200 |
| F0041 | organization | `api_v1:member_lifecycle api/v1/members/<int:user_id>/lifecycle/` | Theo fixture của test | Có | Có | PASS | organization.test_rc1_api_coverage.OrganizationGovernanceApiCoverageTests.test_leadership_promotion_appointments_grants_lifecycle_and_resources | API GET 200 |
| F0042 | organization | `api_v1:members_promote api/v1/members/promote/` | Theo fixture của test | Có | Có | PASS | organization.test_rc1_api_coverage.OrganizationGovernanceApiCoverageTests.test_leadership_promotion_appointments_grants_lifecycle_and_resources | API POST 201 |
| F0043 | social | `api_v1:message_react api/v1/messages/<int:pk>/react/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0044 | social | `api_v1:message_recall api/v1/messages/<int:pk>/recall/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4EncryptedMessagingTests.test_recall_window_and_cryptographic_wipe | API POST 200 |
| F0045 | social | `api_v1:message_report api/v1/messages/<int:pk>/report/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0046 | social | `api_v1:message_abuse_reports api/v1/messages/abuse-reports/` | Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0047 | social | `api_v1:message_abuse_report_review api/v1/messages/abuse-reports/<int:pk>/review/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0048 | social | `api_v1:chat_attachment_download api/v1/messages/attachments/<int:pk>/download/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0049 | social | `api_v1:conversations api/v1/messages/conversations/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0050 | social | `api_v1:conversation_leave api/v1/messages/conversations/<int:pk>/leave/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4PortalSmokeTests.test_web_views_and_flows_render_cleanly_for_member_hr_and_advisor | API POST 200 |
| F0051 | social | `api_v1:conversation_messages api/v1/messages/conversations/<int:pk>/messages/` | Theo fixture của test | Có | Có | PASS | social.test_chat_sync.ChatSyncTests.test_retry_posts_once | API POST 201 |
| F0052 | social | `api_v1:music_playlist_remove_item api/v1/music/items/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0053 | social | `api_v1:music_playlists api/v1/music/playlists/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0054 | social | `api_v1:music_playlist_detail api/v1/music/playlists/<int:pk>/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4MusicPlaylistAndGiftingTests.test_private_playlist_inv05_strict_isolation | API GET 200 |
| F0055 | social | `api_v1:music_playlist_add_item api/v1/music/playlists/<int:pk>/items/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0056 | social | `api_v1:music_recipients_search api/v1/music/recipients/search/` | Thành viên, Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0057 | social | `api_v1:music_shares api/v1/music/shares/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0058 | social | `api_v1:music_share_save api/v1/music/shares/<int:pk>/save/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4MusicPlaylistAndGiftingTests.test_disambiguation_search_zero_pii_cap10_rate_limit_and_gifting | API POST 200 |
| F0059 | operations | `api_v1:notification_preferences api/v1/notifications/preferences/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0060 | operations | `api_v1:push_subscribe api/v1/notifications/push-subscribe/` | Theo fixture của test | Có | Có | PASS | operations.test_phase2_operations.RemindersPwaAndDashboardTests.test_notification_preferences_web_and_api | API POST 201 |
| F0061 | organization | `api_v1:permission_grants api/v1/permission-grants/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0062 | organization | `api_v1:permission_grant_revoke api/v1/permission-grants/<int:pk>/revoke/` | Theo fixture của test | Có | Có | PASS | organization.test_rc1_api_coverage.OrganizationGovernanceApiCoverageTests.test_leadership_promotion_appointments_grants_lifecycle_and_resources | API POST 200 |
| F0063 | programs | `api_v1:practice_sessions api/v1/practice-sessions/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0064 | programs | `api_v1:practice_attendance api/v1/practice-sessions/<int:pk>/attendance/` | Theo fixture của test | Có | Có | PASS | core.test_internal_api_access.InternalApiAccessTests.test_writes_preserve_self_service_read_only_and_management_scope | API POST 200 |
| F0065 | programs | `api_v1:proposals api/v1/proposals/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0066 | programs | `api_v1:proposal_detail api/v1/proposals/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0067 | programs | `api_v1:proposal_convert api/v1/proposals/<int:pk>/convert/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0068 | programs | `api_v1:proposal_review api/v1/proposals/<int:pk>/review/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0069 | public_portal | `api_v1:public_contact api/v1/public/contact/` | Theo fixture của test | Có | Có | PASS | public_portal.tests.PublicPortalAndEventIsolationTests.test_public_contact_api_and_honeypot_and_rate_limit | API POST 201 |
| F0070 | evaluations | `api_v1:recognitions api/v1/recognitions/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0071 | evaluations | `api_v1:recognition_verify api/v1/recognitions/<int:pk>/verify/` | Theo fixture của test | Có | Có | PASS | core.test_internal_api_access.InternalApiAccessTests.test_writes_preserve_self_service_read_only_and_management_scope | API POST 200 |
| F0072 | organization | `api_v1:resource_access_check api/v1/resources/<str:resource_code>/access-check/` | Theo fixture của test | Có | Có | PASS | organization.test_permission_matrix.CanonicalPermissionMatrixV11Tests.test_inv01_skill_never_grants_permission_on_restricted_acl_resources | API GET 200 |
| F0073 | organization | `api_v1:my_skills api/v1/skills/me/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0074 | organization | `api_v1:verify_user_skill api/v1/skills/user-skills/<int:pk>/verify/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0075 | social | `api_v1:social_attachment_download api/v1/social/attachments/<int:pk>/download/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0076 | social | `api_v1:social_moderation_queue api/v1/social/moderation/queue/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0077 | social | `api_v1:social_posts api/v1/social/posts/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0078 | social | `api_v1:social_post_detail api/v1/social/posts/<int:pk>/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4InternalSocialTests.test_advisor_hard_read_only_social_inv04 | API GET 200 |
| F0079 | social | `api_v1:social_post_comments api/v1/social/posts/<int:pk>/comments/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4InternalSocialTests.test_comments_mentions_reactions_and_soft_delete | API POST 201 |
| F0080 | social | `api_v1:social_post_moderate api/v1/social/posts/<int:pk>/moderate/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4InternalSocialTests.test_scoped_moderation_immutable_ledger_and_inv03 | API POST 200 |
| F0081 | social | `api_v1:social_post_react api/v1/social/posts/<int:pk>/react/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4InternalSocialTests.test_comments_mentions_reactions_and_soft_delete | API POST 200 |
| F0082 | social | `api_v1:social_post_report api/v1/social/posts/<int:pk>/report/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0083 | operations | `api_v1:tasks api/v1/tasks/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0084 | operations | `api_v1:task_detail api/v1/tasks/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0085 | operations | `api_v1:task_progress api/v1/tasks/<int:pk>/progress/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0086 | operations | `api_v1:task_review api/v1/tasks/<int:pk>/review/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0087 | operations | `api_v1:task_submit api/v1/tasks/<int:pk>/submit/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | API |
| F0088 | programs | `api_v1:training_courses api/v1/training-courses/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | API smoke |
| F0089 | programs | `api_v1:training_enroll api/v1/training-courses/<int:pk>/enroll/` | Theo fixture của test | Có | Có | PASS | core.test_internal_api_access.InternalApiAccessTests.test_anonymous_writes_return_401_and_authenticated_writes_require_csrf | API POST 201 |
| F0090 | aiassist | `aiassist/management/commands/evaluate_ai.py evaluate_ai` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0091 | aiassist | `aiassist/management/commands/evaluate_kmg_ai.py evaluate_kmg_ai` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0092 | aiassist | `aiassist/management/commands/export_eval_dataset.py export_eval_dataset` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0093 | aiassist | `aiassist/management/commands/export_finetune_dataset.py export_finetune_dataset` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0094 | aiassist | `aiassist/management/commands/import_ai_dataset.py import_ai_dataset` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0095 | aiassist | `aiassist/management/commands/run_training_pipeline.py run_training_pipeline` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0096 | aiassist | `aiassist/management/commands/seed_ai_knowledge.py seed_ai_knowledge` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0097 | core | `core/management/commands/audit_unified_business.py audit_unified_business` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0098 | core | `core/management/commands/migrate_sqlite_to_mysql.py migrate_sqlite_to_mysql` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0099 | deployment | `deployment/scheduler.py` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0100 | deployment | `deployment/scheduler_healthcheck.py` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0101 | events | `events/management/commands/run_periodic.py run_periodic` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0102 | events | `events/management/commands/send_reminders.py send_reminders` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0103 | music_coach_data | `music_coach_data/management/commands/check_music_coach.py check_music_coach` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0104 | music_coach_data | `music_coach_data/management/commands/intake_music_coach_images.py intake_music_coach_images` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0105 | music_coach_data | `music_coach_data/management/commands/music_coach_research_dataset.py music_coach_research_dataset` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0106 | music_coach_data | `music_coach_data/management/commands/run_music_coach_research.py run_music_coach_research` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0107 | music_coach_data | `music_coach_data/management/commands/seed_music_coach.py seed_music_coach` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0108 | operations | `operations/management/commands/run_kmg_operations.py run_kmg_operations` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0109 | organization | `organization/management/commands/bootstrap_kmg.py bootstrap_kmg` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0110 | organization | `organization/management/commands/kmg_import_org.py kmg_import_org` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0111 | organization | `organization/management/commands/seed_kmg.py seed_kmg` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0112 | organization | `organization/management/commands/seed_staging.py seed_staging` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0113 | registrations | `registrations/management/commands/release_expired.py release_expired` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0114 | registrations | `registrations/management/commands/seed_demo.py seed_demo` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Job |
| F0115 | accounts | `accounts_accountstatushistory accounts.AccountStatusHistory` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0116 | accounts | `accounts_auditlog accounts.AuditLog` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0117 | accounts | `accounts_emailotp accounts.EmailOTP` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0118 | accounts | `accounts_emailverificationtoken accounts.EmailVerificationToken` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0119 | accounts | `accounts_otpverificationchallenge accounts.OTPVerificationChallenge` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0120 | accounts | `accounts_user accounts.User` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0121 | accounts | `accounts_user_groups accounts.User_groups` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0122 | accounts | `accounts_user_user_permissions accounts.User_user_permissions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0123 | accounts | `accounts_userprofile accounts.UserProfile` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0124 | accounts | `accounts_usersession accounts.UserSession` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0125 | aiassist | `aiassist_aiinteractionlog aiassist.AIInteractionLog` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0126 | aiassist | `aiassist_aipromptprofile aiassist.AIPromptProfile` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0127 | aiassist | `aiassist_clubknowledge aiassist.ClubKnowledge` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0128 | aiassist | `aiassist_musiclearningprofile aiassist.MusicLearningProfile` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0129 | aiassist | `aiassist_musicpracticelog aiassist.MusicPracticeLog` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0130 | auth | `auth_group auth.Group` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0131 | auth | `auth_group_permissions auth.Group_permissions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0132 | auth | `auth_permission auth.Permission` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0133 | admin | `django_admin_log admin.LogEntry` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0134 | contenttypes | `django_content_type contenttypes.ContentType` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0135 | sessions | `django_session sessions.Session` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0136 | evaluations | `evaluations_evaluationcriterionscore evaluations.EvaluationCriterionScore` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0137 | evaluations | `evaluations_evaluationcycle evaluations.EvaluationCycle` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0138 | evaluations | `evaluations_evaluationresponse evaluations.EvaluationResponse` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0139 | evaluations | `evaluations_memberevaluation evaluations.MemberEvaluation` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0140 | evaluations | `evaluations_memberrecognition evaluations.MemberRecognition` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0141 | events | `events_event events.Event` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0142 | events | `events_tickettype events.TicketType` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0143 | feedback | `feedback_feedback feedback.Feedback` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0144 | feedback | `feedback_feedbacksummary feedback.FeedbackSummary` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0145 | finance | `finance_financialtransaction finance.FinancialTransaction` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0146 | finance | `finance_fundcategory finance.FundCategory` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0147 | finance | `finance_membercontribution finance.MemberContribution` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0148 | music_coach_data | `music_analysis_error music_coach_data.AnalysisError` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0149 | music_coach_data | `music_analysis_result music_coach_data.AnalysisResult` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0150 | music_coach_data | `music_chord music_coach_data.Chord` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0151 | music_coach_data | `music_dataset music_coach_data.Dataset` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0152 | music_coach_data | `music_dataset_sample music_coach_data.DatasetSample` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0153 | music_coach_data | `music_dataset_subject music_coach_data.DatasetSubject` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0154 | music_coach_data | `music_error_type music_coach_data.ErrorType` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0155 | music_coach_data | `music_evaluation_run music_coach_data.EvaluationRun` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0156 | music_coach_data | `music_exercise music_coach_data.Exercise` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0157 | music_coach_data | `music_finger_position music_coach_data.FingerPosition` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0158 | music_coach_data | `music_instrument music_coach_data.Instrument` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0159 | music_coach_data | `music_learning_profile music_coach_data.LearningProfile` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0160 | music_coach_data | `music_metric_definition music_coach_data.MetricDefinition` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0161 | music_coach_data | `music_model_version music_coach_data.ModelVersion` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0162 | music_coach_data | `music_practice_session music_coach_data.PracticeSession` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0163 | music_coach_data | `music_voicing music_coach_data.Voicing` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0164 | notifications | `notifications_notification notifications.Notification` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0165 | notifications | `notifications_notificationpreference notifications.NotificationPreference` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0166 | notifications | `notifications_pushsubscription notifications.PushSubscription` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0167 | notifications | `notifications_scheduledreminder notifications.ScheduledReminder` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0168 | operations | `operations_appeal operations.Appeal` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0169 | operations | `operations_clubannouncement operations.ClubAnnouncement` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0170 | operations | `operations_clubeventprofile operations.ClubEventProfile` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0171 | operations | `operations_clubtask operations.ClubTask` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0172 | operations | `operations_clubtaskassignee operations.ClubTaskAssignee` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0173 | operations | `operations_disciplinecase operations.DisciplineCase` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0174 | operations | `operations_eventattendance operations.EventAttendance` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0175 | operations | `operations_eventattendancehistory operations.EventAttendanceHistory` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0176 | operations | `operations_eventdepartmentrole operations.EventDepartmentRole` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0177 | operations | `operations_taskextensionrequest operations.TaskExtensionRequest` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0178 | operations | `operations_taskreview operations.TaskReview` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0179 | operations | `operations_tasksubmission operations.TaskSubmission` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0180 | organization | `organization_appointment organization.Appointment` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0181 | organization | `organization_clubmembership organization.ClubMembership` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0182 | organization | `organization_department organization.Department` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0183 | organization | `organization_departmentmembership organization.DepartmentMembership` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0184 | organization | `organization_memberlifecycleevent organization.MemberLifecycleEvent` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0185 | organization | `organization_membershipapplication organization.MembershipApplication` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0186 | organization | `organization_permission organization.Permission` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0187 | organization | `organization_permissiongrant organization.PermissionGrant` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0188 | organization | `organization_permissiongrant_custom_permissions organization.PermissionGrant_custom_permissions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0189 | organization | `organization_policyversion organization.PolicyVersion` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0190 | organization | `organization_position organization.Position` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0191 | organization | `organization_positionpermission organization.PositionPermission` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0192 | organization | `organization_resourceaccessrule organization.ResourceAccessRule` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0193 | organization | `organization_resourceaccessrule_allowed_positions organization.ResourceAccessRule_allowed_positions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0194 | organization | `organization_resourceaccessrule_allowed_users organization.ResourceAccessRule_allowed_users` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0195 | organization | `organization_skill organization.Skill` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0196 | organization | `organization_skillcategory organization.SkillCategory` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0197 | organization | `organization_userskill organization.UserSkill` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0198 | organizing | `organizing_department organizing.Department` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0199 | organizing | `organizing_department_members organizing.Department_members` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0200 | organizing | `organizing_eventpostmortem organizing.EventPostMortem` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0201 | organizing | `organizing_expense organizing.Expense` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0202 | organizing | `organizing_task organizing.Task` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0203 | pages | `pages_clubofficer pages.ClubOfficer` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0204 | programs | `programs_confidentialdocument programs.ConfidentialDocument` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0205 | programs | `programs_confidentialdocument_recommended_skills programs.ConfidentialDocument_recommended_skills` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0206 | programs | `programs_departmentproposal programs.DepartmentProposal` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0207 | programs | `programs_departmentshowcaseitem programs.DepartmentShowcaseItem` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0208 | programs | `programs_documentaccesslog programs.DocumentAccessLog` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0209 | programs | `programs_documentaclentry programs.DocumentACLEntry` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0210 | programs | `programs_documentcategory programs.DocumentCategory` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0211 | programs | `programs_documentversion programs.DocumentVersion` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0212 | programs | `programs_practiceparticipant programs.PracticeParticipant` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0213 | programs | `programs_practicesession programs.PracticeSession` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0214 | programs | `programs_proposalcomment programs.ProposalComment` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0215 | programs | `programs_proposalreview programs.ProposalReview` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0216 | programs | `programs_trainingcourse programs.TrainingCourse` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0217 | programs | `programs_trainingenrollment programs.TrainingEnrollment` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0218 | public_portal | `public_portal_contactsubmission public_portal.ContactSubmission` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0219 | recruitment | `recruitment_application recruitment.Application` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0220 | recruitment | `recruitment_recruitmentround recruitment.RecruitmentRound` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0221 | recruitment | `recruitment_recruitmentround_departments recruitment.RecruitmentRound_departments` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0222 | registrations | `registrations_ticket registrations.Ticket` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0223 | registrations | `registrations_tickettransfer registrations.TicketTransfer` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0224 | registrations | `registrations_waitlistentry registrations.WaitlistEntry` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0225 | social | `social_chatattachment social.ChatAttachment` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0226 | social | `social_chatmessage social.ChatMessage` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0227 | social | `social_chatreaction social.ChatReaction` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0228 | social | `social_conversation social.Conversation` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0229 | social | `social_conversationmember social.ConversationMember` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0230 | social | `social_messageabusereport social.MessageAbuseReport` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0231 | social | `social_musicplaylist social.MusicPlaylist` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0232 | social | `social_musicshare social.MusicShare` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0233 | social | `social_playlistitem social.PlaylistItem` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0234 | social | `social_socialcomment social.SocialComment` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0235 | social | `social_socialcomment_mentioned_users social.SocialComment_mentioned_users` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0236 | social | `social_socialmoderationlog social.SocialModerationLog` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0237 | social | `social_socialpost social.SocialPost` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0238 | social | `social_socialpostattachment social.SocialPostAttachment` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0239 | social | `social_socialpostaudiencemember social.SocialPostAudienceMember` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0240 | social | `social_socialreaction social.SocialReaction` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0241 | social | `social_socialreport social.SocialReport` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Model |
| F0242 | docs | `docs/database/data_readiness/templates/appointments.csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0243 | docs | `docs/database/data_readiness/templates/appointments.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0244 | docs | `docs/database/data_readiness/templates/history.csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0245 | docs | `docs/database/data_readiness/templates/history.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0246 | docs | `docs/database/data_readiness/templates/members.csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0247 | docs | `docs/database/data_readiness/templates/members.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0248 | docs | `docs/database/data_readiness/templates/skills.csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0249 | docs | `docs/database/data_readiness/templates/skills.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0250 | docs | `docs/database/data_readiness/templates/structure.csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0251 | docs | `docs/database/data_readiness/templates/structure.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0252 | docs | `docs/database/real_data_preparation/templates/blank/bo-nhiem.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0253 | docs | `docs/database/real_data_preparation/templates/blank/cau-truc.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0254 | docs | `docs/database/real_data_preparation/templates/blank/ky-nang.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0255 | docs | `docs/database/real_data_preparation/templates/blank/lich-su.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0256 | docs | `docs/database/real_data_preparation/templates/blank/thanh-vien.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0257 | docs | `docs/database/real_data_preparation/templates/synthetic/bo-nhiem-minh-hoa.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0258 | docs | `docs/database/real_data_preparation/templates/synthetic/cau-truc-minh-hoa.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0259 | docs | `docs/database/real_data_preparation/templates/synthetic/ky-nang-minh-hoa.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0260 | docs | `docs/database/real_data_preparation/templates/synthetic/lich-su-minh-hoa.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0261 | docs | `docs/database/real_data_preparation/templates/synthetic/thanh-vien-minh-hoa.xlsx` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0262 | templates | `templates/403.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0263 | templates | `templates/404.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0264 | templates | `templates/500.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0265 | templates | `templates/accounts/audit_log.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0266 | templates | `templates/accounts/login.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0267 | templates | `templates/accounts/membership_status.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0268 | templates | `templates/accounts/password_change.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0269 | templates | `templates/accounts/password_reset_complete.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0270 | templates | `templates/accounts/password_reset_confirm.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0271 | templates | `templates/accounts/password_reset_done.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0272 | templates | `templates/accounts/password_reset_form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0273 | templates | `templates/accounts/profile.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0274 | templates | `templates/accounts/register.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0275 | templates | `templates/accounts/sessions.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0276 | templates | `templates/accounts/user_list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0277 | templates | `templates/accounts/user_role.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0278 | templates | `templates/accounts/verify_email.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0279 | templates | `templates/accounts/verify_otp.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0280 | templates | `templates/admin/base_site.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0281 | templates | `templates/admin/color_theme_toggle.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0282 | templates | `templates/aiassist/chat.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0283 | templates | `templates/aiassist/music_coach.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0284 | templates | `templates/aiassist/music_profile.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0285 | templates | `templates/aiassist/research/annotation.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0286 | templates | `templates/aiassist/research/audio_demo.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0287 | templates | `templates/aiassist/research/base.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0288 | templates | `templates/aiassist/research/dataset.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0289 | templates | `templates/aiassist/research/datasets.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0290 | templates | `templates/aiassist/research/debug.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0291 | templates | `templates/aiassist/research/demo.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0292 | templates | `templates/aiassist/research/experiments.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0293 | templates | `templates/aiassist/research/pagination.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0294 | templates | `templates/aiassist/research/synthetic_demo.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0295 | templates | `templates/aiassist/studio.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0296 | templates | `templates/base.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0297 | templates | `templates/components/icon.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0298 | templates | `templates/emails/notice.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0299 | templates | `templates/emails/notice.txt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0300 | templates | `templates/emails/notice_subject.txt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0301 | templates | `templates/emails/password_reset.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0302 | templates | `templates/emails/password_reset.txt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0303 | templates | `templates/emails/password_reset_subject.txt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0304 | templates | `templates/evaluations/analytics.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0305 | templates | `templates/evaluations/detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0306 | templates | `templates/evaluations/hub.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0307 | templates | `templates/events/calendar.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0308 | templates | `templates/events/certificate.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0309 | templates | `templates/events/certificate_verify.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0310 | templates | `templates/events/dashboard.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0311 | templates | `templates/events/detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0312 | templates | `templates/events/form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0313 | templates | `templates/events/list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0314 | templates | `templates/events/media_ai.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0315 | templates | `templates/events/partials/event_tabs.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0316 | templates | `templates/events/ticket_type_form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0317 | templates | `templates/feedback/form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0318 | templates | `templates/feedback/list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0319 | templates | `templates/finance/hub.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0320 | templates | `templates/finance/transaction_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0321 | templates | `templates/notifications/list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0322 | templates | `templates/operations/_task_table.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0323 | templates | `templates/operations/discipline_center.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0324 | templates | `templates/operations/event_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0325 | templates | `templates/operations/event_hub.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0326 | templates | `templates/operations/task_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0327 | templates | `templates/operations/task_list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0328 | templates | `templates/organization/advisor_overview.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0329 | templates | `templates/organization/apply_membership.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0330 | templates | `templates/organization/department_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0331 | templates | `templates/organization/governance_center.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0332 | templates | `templates/organization/member_lifecycle.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0333 | templates | `templates/organization/workspace_home.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0334 | templates | `templates/organizing/ai_suggest.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0335 | templates | `templates/organizing/assign.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0336 | templates | `templates/organizing/board.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0337 | templates | `templates/organizing/budget.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0338 | templates | `templates/organizing/department_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0339 | templates | `templates/organizing/department_form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0340 | templates | `templates/organizing/department_list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0341 | templates | `templates/organizing/event_report.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0342 | templates | `templates/organizing/expense_form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0343 | templates | `templates/organizing/form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0344 | templates | `templates/organizing/my_tasks.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0345 | templates | `templates/organizing/partials/task_card.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0346 | templates | `templates/pages/about.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0347 | templates | `templates/pages/dashboard.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0348 | templates | `templates/pages/design_system.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0349 | templates | `templates/pages/for_members.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0350 | templates | `templates/pages/for_organizers.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0351 | templates | `templates/pages/home.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0352 | templates | `templates/pages/nhip_showcase.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0353 | templates | `templates/pages/partials/mini_event.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0354 | templates | `templates/pages/partials/officer.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0355 | templates | `templates/partials/app_header.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0356 | templates | `templates/partials/app_menu.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0357 | templates | `templates/partials/app_notifications.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0358 | templates | `templates/partials/avatar.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0359 | templates | `templates/partials/chat_layer.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0360 | templates | `templates/partials/empty_state.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0361 | templates | `templates/partials/experience_settings.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0362 | templates | `templates/partials/floating_chat.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0363 | templates | `templates/partials/pagination.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0364 | templates | `templates/partials/public_footer.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0365 | templates | `templates/partials/public_nav.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0366 | templates | `templates/partials/stage/add.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0367 | templates | `templates/partials/stage/advisor.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0368 | templates | `templates/partials/stage/audit.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0369 | templates | `templates/partials/stage/bell.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0370 | templates | `templates/partials/stage/board.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0371 | templates | `templates/partials/stage/calendar.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0372 | templates | `templates/partials/stage/chart.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0373 | templates | `templates/partials/stage/finance.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0374 | templates | `templates/partials/stage/info.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0375 | templates | `templates/partials/stage/key.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0376 | templates | `templates/partials/stage/lab.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0377 | templates | `templates/partials/stage/member.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0378 | templates | `templates/partials/stage/mic.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0379 | templates | `templates/partials/stage/music.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0380 | templates | `templates/partials/stage/payment.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0381 | templates | `templates/partials/stage/playlist.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0382 | templates | `templates/partials/stage/proposal.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0383 | templates | `templates/partials/stage/rating.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0384 | templates | `templates/partials/stage/save.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0385 | templates | `templates/partials/stage/security.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0386 | templates | `templates/partials/stage/spark.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0387 | templates | `templates/partials/stage/stage.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0388 | templates | `templates/partials/stage/studio.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0389 | templates | `templates/partials/stage/users.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0390 | templates | `templates/partials/turntable.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0391 | templates | `templates/partials/workspace_task_links.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0392 | templates | `templates/programs/document_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0393 | templates | `templates/programs/document_vault.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0394 | templates | `templates/programs/proposal_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0395 | templates | `templates/programs/proposal_hub.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0396 | templates | `templates/programs/training_practice_hub.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0397 | templates | `templates/public_portal/home.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0398 | templates | `templates/recruitment/apply.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0399 | templates | `templates/recruitment/home.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0400 | templates | `templates/recruitment/my_application.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0401 | templates | `templates/recruitment/review_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0402 | templates | `templates/recruitment/review_list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0403 | templates | `templates/recruitment/round_form.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0404 | templates | `templates/registrations/checkin.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0405 | templates | `templates/registrations/my_tickets.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0406 | templates | `templates/registrations/partials/payment_rows.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0407 | templates | `templates/registrations/participants.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0408 | templates | `templates/registrations/payment_list.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0409 | templates | `templates/registrations/ticket_print.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0410 | templates | `templates/registrations/transfer.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0411 | templates | `templates/social/abuse_reports.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0412 | templates | `templates/social/feed.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0413 | templates | `templates/social/messaging.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0414 | templates | `templates/social/music_hub.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0415 | templates | `templates/social/partials/post_card.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0416 | templates | `templates/social/playlist_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0417 | templates | `templates/social/post_detail.html` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | Template |
| F0418 | pages | `pages:home` | Khách | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0419 | django | `^media/(?P<path>.*)$` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0420 | django | `admin:index admin/` | Admin | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0421 | django | `admin: admin/(?P<url>.*)$` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0422 | django | `admin:app_list admin/^(?P<app_label>auth&#124;accounts&#124;events&#124;finance&#124;organizing&#124;registrations&#124;feedback&#124;aiassist&#124;notifications&#124;pages&#124;recruitment&#124;organization&#124;operations&#124;programs&#124;evaluations&#124;public_portal&#124;music_coach_data)/$` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0423 | django | `admin:accounts_auditlog_changelist admin/accounts/auditlog/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0424 | django | `admin: admin/accounts/auditlog/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0425 | django | `admin:accounts_auditlog_change admin/accounts/auditlog/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0426 | django | `admin:accounts_auditlog_delete admin/accounts/auditlog/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0427 | django | `admin:accounts_auditlog_history admin/accounts/auditlog/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0428 | django | `admin:accounts_auditlog_add admin/accounts/auditlog/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0429 | django | `admin:accounts_user_changelist admin/accounts/user/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0430 | django | `admin:auth_user_password_change admin/accounts/user/<id>/password/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0431 | django | `admin: admin/accounts/user/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0432 | django | `admin:accounts_user_change admin/accounts/user/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0433 | django | `admin:accounts_user_delete admin/accounts/user/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0434 | django | `admin:accounts_user_history admin/accounts/user/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0435 | django | `admin:accounts_user_add admin/accounts/user/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0436 | django | `admin:aiassist_aiinteractionlog_changelist admin/aiassist/aiinteractionlog/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0437 | django | `admin: admin/aiassist/aiinteractionlog/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0438 | django | `admin:aiassist_aiinteractionlog_change admin/aiassist/aiinteractionlog/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0439 | django | `admin:aiassist_aiinteractionlog_delete admin/aiassist/aiinteractionlog/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0440 | django | `admin:aiassist_aiinteractionlog_history admin/aiassist/aiinteractionlog/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0441 | django | `admin:aiassist_aiinteractionlog_add admin/aiassist/aiinteractionlog/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0442 | django | `admin:aiassist_aipromptprofile_changelist admin/aiassist/aipromptprofile/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0443 | django | `admin: admin/aiassist/aipromptprofile/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0444 | django | `admin:aiassist_aipromptprofile_change admin/aiassist/aipromptprofile/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0445 | django | `admin:aiassist_aipromptprofile_delete admin/aiassist/aipromptprofile/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0446 | django | `admin:aiassist_aipromptprofile_history admin/aiassist/aipromptprofile/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0447 | django | `admin:aiassist_aipromptprofile_add admin/aiassist/aipromptprofile/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0448 | django | `admin:aiassist_clubknowledge_changelist admin/aiassist/clubknowledge/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0449 | django | `admin: admin/aiassist/clubknowledge/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0450 | django | `admin:aiassist_clubknowledge_change admin/aiassist/clubknowledge/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0451 | django | `admin:aiassist_clubknowledge_delete admin/aiassist/clubknowledge/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0452 | django | `admin:aiassist_clubknowledge_history admin/aiassist/clubknowledge/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0453 | django | `admin:aiassist_clubknowledge_add admin/aiassist/clubknowledge/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0454 | django | `admin:auth_group_changelist admin/auth/group/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0455 | django | `admin: admin/auth/group/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0456 | django | `admin:auth_group_change admin/auth/group/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0457 | django | `admin:auth_group_delete admin/auth/group/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0458 | django | `admin:auth_group_history admin/auth/group/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0459 | django | `admin:auth_group_add admin/auth/group/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0460 | django | `admin:autocomplete admin/autocomplete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0461 | django | `admin:evaluations_evaluationcycle_changelist admin/evaluations/evaluationcycle/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0462 | django | `admin: admin/evaluations/evaluationcycle/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0463 | django | `admin:evaluations_evaluationcycle_change admin/evaluations/evaluationcycle/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0464 | django | `admin:evaluations_evaluationcycle_delete admin/evaluations/evaluationcycle/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0465 | django | `admin:evaluations_evaluationcycle_history admin/evaluations/evaluationcycle/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0466 | django | `admin:evaluations_evaluationcycle_add admin/evaluations/evaluationcycle/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0467 | django | `admin:evaluations_evaluationresponse_changelist admin/evaluations/evaluationresponse/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0468 | django | `admin: admin/evaluations/evaluationresponse/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0469 | django | `admin:evaluations_evaluationresponse_change admin/evaluations/evaluationresponse/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0470 | django | `admin:evaluations_evaluationresponse_delete admin/evaluations/evaluationresponse/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0471 | django | `admin:evaluations_evaluationresponse_history admin/evaluations/evaluationresponse/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0472 | django | `admin:evaluations_evaluationresponse_add admin/evaluations/evaluationresponse/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0473 | django | `admin:evaluations_memberevaluation_changelist admin/evaluations/memberevaluation/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0474 | django | `admin: admin/evaluations/memberevaluation/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0475 | django | `admin:evaluations_memberevaluation_change admin/evaluations/memberevaluation/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0476 | django | `admin:evaluations_memberevaluation_delete admin/evaluations/memberevaluation/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0477 | django | `admin:evaluations_memberevaluation_history admin/evaluations/memberevaluation/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0478 | django | `admin:evaluations_memberevaluation_add admin/evaluations/memberevaluation/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0479 | django | `admin:evaluations_memberrecognition_changelist admin/evaluations/memberrecognition/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0480 | django | `admin: admin/evaluations/memberrecognition/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0481 | django | `admin:evaluations_memberrecognition_change admin/evaluations/memberrecognition/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0482 | django | `admin:evaluations_memberrecognition_delete admin/evaluations/memberrecognition/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0483 | django | `admin:evaluations_memberrecognition_history admin/evaluations/memberrecognition/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0484 | django | `admin:evaluations_memberrecognition_add admin/evaluations/memberrecognition/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0485 | django | `admin:events_event_changelist admin/events/event/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0486 | django | `admin: admin/events/event/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0487 | django | `admin:events_event_change admin/events/event/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0488 | django | `admin:events_event_delete admin/events/event/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0489 | django | `admin:events_event_history admin/events/event/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0490 | django | `admin:events_event_add admin/events/event/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0491 | django | `admin:events_tickettype_changelist admin/events/tickettype/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0492 | django | `admin: admin/events/tickettype/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0493 | django | `admin:events_tickettype_change admin/events/tickettype/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0494 | django | `admin:events_tickettype_delete admin/events/tickettype/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0495 | django | `admin:events_tickettype_history admin/events/tickettype/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0496 | django | `admin:events_tickettype_add admin/events/tickettype/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0497 | django | `admin:feedback_feedback_changelist admin/feedback/feedback/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0498 | django | `admin: admin/feedback/feedback/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0499 | django | `admin:feedback_feedback_change admin/feedback/feedback/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0500 | django | `admin:feedback_feedback_delete admin/feedback/feedback/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0501 | django | `admin:feedback_feedback_history admin/feedback/feedback/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0502 | django | `admin:feedback_feedback_add admin/feedback/feedback/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0503 | django | `admin:feedback_feedbacksummary_changelist admin/feedback/feedbacksummary/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0504 | django | `admin: admin/feedback/feedbacksummary/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0505 | django | `admin:feedback_feedbacksummary_change admin/feedback/feedbacksummary/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0506 | django | `admin:feedback_feedbacksummary_delete admin/feedback/feedbacksummary/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0507 | django | `admin:feedback_feedbacksummary_history admin/feedback/feedbacksummary/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0508 | django | `admin:feedback_feedbacksummary_add admin/feedback/feedbacksummary/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0509 | django | `admin:finance_financialtransaction_changelist admin/finance/financialtransaction/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0510 | django | `admin: admin/finance/financialtransaction/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0511 | django | `admin:finance_financialtransaction_change admin/finance/financialtransaction/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0512 | django | `admin:finance_financialtransaction_delete admin/finance/financialtransaction/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0513 | django | `admin:finance_financialtransaction_history admin/finance/financialtransaction/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0514 | django | `admin:finance_financialtransaction_add admin/finance/financialtransaction/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0515 | django | `admin:finance_fundcategory_changelist admin/finance/fundcategory/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0516 | django | `admin: admin/finance/fundcategory/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0517 | django | `admin:finance_fundcategory_change admin/finance/fundcategory/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0518 | django | `admin:finance_fundcategory_delete admin/finance/fundcategory/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0519 | django | `admin:finance_fundcategory_history admin/finance/fundcategory/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0520 | django | `admin:finance_fundcategory_add admin/finance/fundcategory/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0521 | django | `admin:finance_membercontribution_changelist admin/finance/membercontribution/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0522 | django | `admin: admin/finance/membercontribution/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0523 | django | `admin:finance_membercontribution_change admin/finance/membercontribution/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0524 | django | `admin:finance_membercontribution_delete admin/finance/membercontribution/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0525 | django | `admin:finance_membercontribution_history admin/finance/membercontribution/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0526 | django | `admin:finance_membercontribution_add admin/finance/membercontribution/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0527 | django | `admin:jsi18n admin/jsi18n/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0528 | django | `admin/login/` | Theo fixture của test | Có | Có | PASS | accounts.test_login_throttle.LoginThrottleTests.test_admin_and_web_share_one_account_budget | URL POST 200 |
| F0529 | django | `admin:login admin/login/` | Theo fixture của test | Có | Có | PASS | accounts.test_login_throttle.LoginThrottleTests.test_admin_and_web_share_one_account_budget | URL POST 200 |
| F0530 | django | `admin:logout admin/logout/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0531 | django | `admin:music_coach_data_chord_changelist admin/music_coach_data/chord/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0532 | django | `admin: admin/music_coach_data/chord/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0533 | django | `admin:music_coach_data_chord_change admin/music_coach_data/chord/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0534 | django | `admin:music_coach_data_chord_delete admin/music_coach_data/chord/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0535 | django | `admin:music_coach_data_chord_history admin/music_coach_data/chord/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0536 | django | `admin:music_coach_data_chord_add admin/music_coach_data/chord/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0537 | django | `admin:music_coach_data_dataset_changelist admin/music_coach_data/dataset/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0538 | django | `admin: admin/music_coach_data/dataset/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0539 | django | `admin:music_coach_data_dataset_change admin/music_coach_data/dataset/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0540 | django | `admin:music_coach_data_dataset_delete admin/music_coach_data/dataset/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0541 | django | `admin:music_coach_data_dataset_history admin/music_coach_data/dataset/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0542 | django | `admin:music_coach_data_dataset_add admin/music_coach_data/dataset/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0543 | django | `admin:music_coach_data_errortype_changelist admin/music_coach_data/errortype/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0544 | django | `admin: admin/music_coach_data/errortype/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0545 | django | `admin:music_coach_data_errortype_change admin/music_coach_data/errortype/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0546 | django | `admin:music_coach_data_errortype_delete admin/music_coach_data/errortype/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0547 | django | `admin:music_coach_data_errortype_history admin/music_coach_data/errortype/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0548 | django | `admin:music_coach_data_errortype_add admin/music_coach_data/errortype/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0549 | django | `admin:music_coach_data_exercise_changelist admin/music_coach_data/exercise/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0550 | django | `admin: admin/music_coach_data/exercise/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0551 | django | `admin:music_coach_data_exercise_change admin/music_coach_data/exercise/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0552 | django | `admin:music_coach_data_exercise_delete admin/music_coach_data/exercise/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0553 | django | `admin:music_coach_data_exercise_history admin/music_coach_data/exercise/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0554 | django | `admin:music_coach_data_exercise_add admin/music_coach_data/exercise/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0555 | django | `admin:music_coach_data_fingerposition_changelist admin/music_coach_data/fingerposition/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0556 | django | `admin: admin/music_coach_data/fingerposition/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0557 | django | `admin:music_coach_data_fingerposition_change admin/music_coach_data/fingerposition/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0558 | django | `admin:music_coach_data_fingerposition_delete admin/music_coach_data/fingerposition/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0559 | django | `admin:music_coach_data_fingerposition_history admin/music_coach_data/fingerposition/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0560 | django | `admin:music_coach_data_fingerposition_add admin/music_coach_data/fingerposition/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0561 | django | `admin:music_coach_data_instrument_changelist admin/music_coach_data/instrument/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0562 | django | `admin: admin/music_coach_data/instrument/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0563 | django | `admin:music_coach_data_instrument_change admin/music_coach_data/instrument/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0564 | django | `admin:music_coach_data_instrument_delete admin/music_coach_data/instrument/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0565 | django | `admin:music_coach_data_instrument_history admin/music_coach_data/instrument/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0566 | django | `admin:music_coach_data_instrument_add admin/music_coach_data/instrument/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0567 | django | `admin:music_coach_data_metricdefinition_changelist admin/music_coach_data/metricdefinition/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0568 | django | `admin: admin/music_coach_data/metricdefinition/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0569 | django | `admin:music_coach_data_metricdefinition_change admin/music_coach_data/metricdefinition/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0570 | django | `admin:music_coach_data_metricdefinition_delete admin/music_coach_data/metricdefinition/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0571 | django | `admin:music_coach_data_metricdefinition_history admin/music_coach_data/metricdefinition/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0572 | django | `admin:music_coach_data_metricdefinition_add admin/music_coach_data/metricdefinition/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0573 | django | `admin:music_coach_data_modelversion_changelist admin/music_coach_data/modelversion/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0574 | django | `admin: admin/music_coach_data/modelversion/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0575 | django | `admin:music_coach_data_modelversion_change admin/music_coach_data/modelversion/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0576 | django | `admin:music_coach_data_modelversion_delete admin/music_coach_data/modelversion/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0577 | django | `admin:music_coach_data_modelversion_history admin/music_coach_data/modelversion/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0578 | django | `admin:music_coach_data_modelversion_add admin/music_coach_data/modelversion/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0579 | django | `admin:music_coach_data_voicing_changelist admin/music_coach_data/voicing/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0580 | django | `admin: admin/music_coach_data/voicing/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0581 | django | `admin:music_coach_data_voicing_change admin/music_coach_data/voicing/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0582 | django | `admin:music_coach_data_voicing_delete admin/music_coach_data/voicing/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0583 | django | `admin:music_coach_data_voicing_history admin/music_coach_data/voicing/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0584 | django | `admin:music_coach_data_voicing_add admin/music_coach_data/voicing/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0585 | django | `admin:notifications_notification_changelist admin/notifications/notification/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0586 | django | `admin: admin/notifications/notification/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0587 | django | `admin:notifications_notification_change admin/notifications/notification/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0588 | django | `admin:notifications_notification_delete admin/notifications/notification/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0589 | django | `admin:notifications_notification_history admin/notifications/notification/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0590 | django | `admin:notifications_notification_add admin/notifications/notification/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0591 | django | `admin:operations_appeal_changelist admin/operations/appeal/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0592 | django | `admin: admin/operations/appeal/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0593 | django | `admin:operations_appeal_change admin/operations/appeal/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0594 | django | `admin:operations_appeal_delete admin/operations/appeal/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0595 | django | `admin:operations_appeal_history admin/operations/appeal/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0596 | django | `admin:operations_appeal_add admin/operations/appeal/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0597 | django | `admin:operations_clubannouncement_changelist admin/operations/clubannouncement/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0598 | django | `admin: admin/operations/clubannouncement/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0599 | django | `admin:operations_clubannouncement_change admin/operations/clubannouncement/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0600 | django | `admin:operations_clubannouncement_delete admin/operations/clubannouncement/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0601 | django | `admin:operations_clubannouncement_history admin/operations/clubannouncement/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0602 | django | `admin:operations_clubannouncement_add admin/operations/clubannouncement/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0603 | django | `admin:operations_clubeventprofile_changelist admin/operations/clubeventprofile/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0604 | django | `admin: admin/operations/clubeventprofile/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0605 | django | `admin:operations_clubeventprofile_change admin/operations/clubeventprofile/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0606 | django | `admin:operations_clubeventprofile_delete admin/operations/clubeventprofile/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0607 | django | `admin:operations_clubeventprofile_history admin/operations/clubeventprofile/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0608 | django | `admin:operations_clubeventprofile_add admin/operations/clubeventprofile/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0609 | django | `admin:operations_clubtask_changelist admin/operations/clubtask/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0610 | django | `admin: admin/operations/clubtask/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0611 | django | `admin:operations_clubtask_change admin/operations/clubtask/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0612 | django | `admin:operations_clubtask_delete admin/operations/clubtask/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0613 | django | `admin:operations_clubtask_history admin/operations/clubtask/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0614 | django | `admin:operations_clubtask_add admin/operations/clubtask/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0615 | django | `admin:operations_clubtaskassignee_changelist admin/operations/clubtaskassignee/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0616 | django | `admin: admin/operations/clubtaskassignee/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0617 | django | `admin:operations_clubtaskassignee_change admin/operations/clubtaskassignee/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0618 | django | `admin:operations_clubtaskassignee_delete admin/operations/clubtaskassignee/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0619 | django | `admin:operations_clubtaskassignee_history admin/operations/clubtaskassignee/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0620 | django | `admin:operations_clubtaskassignee_add admin/operations/clubtaskassignee/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0621 | django | `admin:operations_disciplinecase_changelist admin/operations/disciplinecase/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0622 | django | `admin: admin/operations/disciplinecase/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0623 | django | `admin:operations_disciplinecase_change admin/operations/disciplinecase/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0624 | django | `admin:operations_disciplinecase_delete admin/operations/disciplinecase/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0625 | django | `admin:operations_disciplinecase_history admin/operations/disciplinecase/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0626 | django | `admin:operations_disciplinecase_add admin/operations/disciplinecase/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0627 | django | `admin:operations_eventattendance_changelist admin/operations/eventattendance/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0628 | django | `admin: admin/operations/eventattendance/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0629 | django | `admin:operations_eventattendance_change admin/operations/eventattendance/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0630 | django | `admin:operations_eventattendance_delete admin/operations/eventattendance/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0631 | django | `admin:operations_eventattendance_history admin/operations/eventattendance/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0632 | django | `admin:operations_eventattendance_add admin/operations/eventattendance/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0633 | django | `admin:operations_eventdepartmentrole_changelist admin/operations/eventdepartmentrole/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0634 | django | `admin: admin/operations/eventdepartmentrole/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0635 | django | `admin:operations_eventdepartmentrole_change admin/operations/eventdepartmentrole/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0636 | django | `admin:operations_eventdepartmentrole_delete admin/operations/eventdepartmentrole/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0637 | django | `admin:operations_eventdepartmentrole_history admin/operations/eventdepartmentrole/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0638 | django | `admin:operations_eventdepartmentrole_add admin/operations/eventdepartmentrole/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0639 | django | `admin:operations_taskextensionrequest_changelist admin/operations/taskextensionrequest/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0640 | django | `admin: admin/operations/taskextensionrequest/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0641 | django | `admin:operations_taskextensionrequest_change admin/operations/taskextensionrequest/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0642 | django | `admin:operations_taskextensionrequest_delete admin/operations/taskextensionrequest/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0643 | django | `admin:operations_taskextensionrequest_history admin/operations/taskextensionrequest/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0644 | django | `admin:operations_taskextensionrequest_add admin/operations/taskextensionrequest/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0645 | django | `admin:operations_taskreview_changelist admin/operations/taskreview/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0646 | django | `admin: admin/operations/taskreview/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0647 | django | `admin:operations_taskreview_change admin/operations/taskreview/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0648 | django | `admin:operations_taskreview_delete admin/operations/taskreview/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0649 | django | `admin:operations_taskreview_history admin/operations/taskreview/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0650 | django | `admin:operations_taskreview_add admin/operations/taskreview/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0651 | django | `admin:operations_tasksubmission_changelist admin/operations/tasksubmission/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0652 | django | `admin: admin/operations/tasksubmission/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0653 | django | `admin:operations_tasksubmission_change admin/operations/tasksubmission/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0654 | django | `admin:operations_tasksubmission_delete admin/operations/tasksubmission/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0655 | django | `admin:operations_tasksubmission_history admin/operations/tasksubmission/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0656 | django | `admin:operations_tasksubmission_add admin/operations/tasksubmission/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0657 | django | `admin:organization_appointment_changelist admin/organization/appointment/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0658 | django | `admin: admin/organization/appointment/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0659 | django | `admin:organization_appointment_change admin/organization/appointment/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0660 | django | `admin:organization_appointment_delete admin/organization/appointment/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0661 | django | `admin:organization_appointment_history admin/organization/appointment/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0662 | django | `admin:organization_appointment_add admin/organization/appointment/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0663 | django | `admin:organization_clubmembership_changelist admin/organization/clubmembership/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0664 | django | `admin: admin/organization/clubmembership/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0665 | django | `admin:organization_clubmembership_change admin/organization/clubmembership/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0666 | django | `admin:organization_clubmembership_delete admin/organization/clubmembership/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0667 | django | `admin:organization_clubmembership_history admin/organization/clubmembership/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0668 | django | `admin:organization_clubmembership_add admin/organization/clubmembership/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0669 | django | `admin:organization_department_changelist admin/organization/department/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0670 | django | `admin: admin/organization/department/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0671 | django | `admin:organization_department_change admin/organization/department/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0672 | django | `admin:organization_department_delete admin/organization/department/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0673 | django | `admin:organization_department_history admin/organization/department/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0674 | django | `admin:organization_department_add admin/organization/department/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0675 | django | `admin:organization_departmentmembership_changelist admin/organization/departmentmembership/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0676 | django | `admin: admin/organization/departmentmembership/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0677 | django | `admin:organization_departmentmembership_change admin/organization/departmentmembership/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0678 | django | `admin:organization_departmentmembership_delete admin/organization/departmentmembership/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0679 | django | `admin:organization_departmentmembership_history admin/organization/departmentmembership/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0680 | django | `admin:organization_departmentmembership_add admin/organization/departmentmembership/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0681 | django | `admin:organization_memberlifecycleevent_changelist admin/organization/memberlifecycleevent/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0682 | django | `admin: admin/organization/memberlifecycleevent/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0683 | django | `admin:organization_memberlifecycleevent_change admin/organization/memberlifecycleevent/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0684 | django | `admin:organization_memberlifecycleevent_delete admin/organization/memberlifecycleevent/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0685 | django | `admin:organization_memberlifecycleevent_history admin/organization/memberlifecycleevent/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0686 | django | `admin:organization_memberlifecycleevent_add admin/organization/memberlifecycleevent/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0687 | django | `admin:organization_membershipapplication_changelist admin/organization/membershipapplication/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0688 | django | `admin: admin/organization/membershipapplication/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0689 | django | `admin:organization_membershipapplication_change admin/organization/membershipapplication/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0690 | django | `admin:organization_membershipapplication_delete admin/organization/membershipapplication/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0691 | django | `admin:organization_membershipapplication_history admin/organization/membershipapplication/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0692 | django | `admin:organization_membershipapplication_add admin/organization/membershipapplication/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0693 | django | `admin:organization_permission_changelist admin/organization/permission/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0694 | django | `admin: admin/organization/permission/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0695 | django | `admin:organization_permission_change admin/organization/permission/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0696 | django | `admin:organization_permission_delete admin/organization/permission/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0697 | django | `admin:organization_permission_history admin/organization/permission/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0698 | django | `admin:organization_permission_add admin/organization/permission/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0699 | django | `admin:organization_permissiongrant_changelist admin/organization/permissiongrant/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0700 | django | `admin: admin/organization/permissiongrant/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0701 | django | `admin:organization_permissiongrant_change admin/organization/permissiongrant/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0702 | django | `admin:organization_permissiongrant_delete admin/organization/permissiongrant/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0703 | django | `admin:organization_permissiongrant_history admin/organization/permissiongrant/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0704 | django | `admin:organization_permissiongrant_add admin/organization/permissiongrant/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0705 | django | `admin:organization_policyversion_changelist admin/organization/policyversion/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0706 | django | `admin: admin/organization/policyversion/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0707 | django | `admin:organization_policyversion_change admin/organization/policyversion/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0708 | django | `admin:organization_policyversion_delete admin/organization/policyversion/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0709 | django | `admin:organization_policyversion_history admin/organization/policyversion/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0710 | django | `admin:organization_policyversion_add admin/organization/policyversion/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0711 | django | `admin:organization_position_changelist admin/organization/position/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0712 | django | `admin: admin/organization/position/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0713 | django | `admin:organization_position_change admin/organization/position/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0714 | django | `admin:organization_position_delete admin/organization/position/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0715 | django | `admin:organization_position_history admin/organization/position/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0716 | django | `admin:organization_position_add admin/organization/position/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0717 | django | `admin:organization_resourceaccessrule_changelist admin/organization/resourceaccessrule/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0718 | django | `admin: admin/organization/resourceaccessrule/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0719 | django | `admin:organization_resourceaccessrule_change admin/organization/resourceaccessrule/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0720 | django | `admin:organization_resourceaccessrule_delete admin/organization/resourceaccessrule/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0721 | django | `admin:organization_resourceaccessrule_history admin/organization/resourceaccessrule/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0722 | django | `admin:organization_resourceaccessrule_add admin/organization/resourceaccessrule/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0723 | django | `admin:organization_skill_changelist admin/organization/skill/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0724 | django | `admin: admin/organization/skill/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0725 | django | `admin:organization_skill_change admin/organization/skill/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0726 | django | `admin:organization_skill_delete admin/organization/skill/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0727 | django | `admin:organization_skill_history admin/organization/skill/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0728 | django | `admin:organization_skill_add admin/organization/skill/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0729 | django | `admin:organization_skillcategory_changelist admin/organization/skillcategory/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0730 | django | `admin: admin/organization/skillcategory/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0731 | django | `admin:organization_skillcategory_change admin/organization/skillcategory/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0732 | django | `admin:organization_skillcategory_delete admin/organization/skillcategory/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0733 | django | `admin:organization_skillcategory_history admin/organization/skillcategory/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0734 | django | `admin:organization_skillcategory_add admin/organization/skillcategory/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0735 | django | `admin:organization_userskill_changelist admin/organization/userskill/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0736 | django | `admin: admin/organization/userskill/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0737 | django | `admin:organization_userskill_change admin/organization/userskill/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0738 | django | `admin:organization_userskill_delete admin/organization/userskill/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0739 | django | `admin:organization_userskill_history admin/organization/userskill/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0740 | django | `admin:organization_userskill_add admin/organization/userskill/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0741 | django | `admin:organizing_department_changelist admin/organizing/department/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0742 | django | `admin: admin/organizing/department/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0743 | django | `admin:organizing_department_change admin/organizing/department/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0744 | django | `admin:organizing_department_delete admin/organizing/department/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0745 | django | `admin:organizing_department_history admin/organizing/department/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0746 | django | `admin:organizing_department_add admin/organizing/department/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0747 | django | `admin:organizing_eventpostmortem_changelist admin/organizing/eventpostmortem/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0748 | django | `admin: admin/organizing/eventpostmortem/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0749 | django | `admin:organizing_eventpostmortem_change admin/organizing/eventpostmortem/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0750 | django | `admin:organizing_eventpostmortem_delete admin/organizing/eventpostmortem/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0751 | django | `admin:organizing_eventpostmortem_history admin/organizing/eventpostmortem/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0752 | django | `admin:organizing_eventpostmortem_add admin/organizing/eventpostmortem/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0753 | django | `admin:organizing_expense_changelist admin/organizing/expense/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0754 | django | `admin: admin/organizing/expense/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0755 | django | `admin:organizing_expense_change admin/organizing/expense/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0756 | django | `admin:organizing_expense_delete admin/organizing/expense/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0757 | django | `admin:organizing_expense_history admin/organizing/expense/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0758 | django | `admin:organizing_expense_add admin/organizing/expense/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0759 | django | `admin:organizing_task_changelist admin/organizing/task/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0760 | django | `admin: admin/organizing/task/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0761 | django | `admin:organizing_task_change admin/organizing/task/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0762 | django | `admin:organizing_task_delete admin/organizing/task/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0763 | django | `admin:organizing_task_history admin/organizing/task/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0764 | django | `admin:organizing_task_add admin/organizing/task/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0765 | django | `admin:pages_clubofficer_changelist admin/pages/clubofficer/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0766 | django | `admin: admin/pages/clubofficer/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0767 | django | `admin:pages_clubofficer_change admin/pages/clubofficer/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0768 | django | `admin:pages_clubofficer_delete admin/pages/clubofficer/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0769 | django | `admin:pages_clubofficer_history admin/pages/clubofficer/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0770 | django | `admin:pages_clubofficer_add admin/pages/clubofficer/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0771 | django | `admin:password_change admin/password_change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0772 | django | `admin:password_change_done admin/password_change/done/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0773 | django | `admin:programs_confidentialdocument_changelist admin/programs/confidentialdocument/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0774 | django | `admin: admin/programs/confidentialdocument/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0775 | django | `admin:programs_confidentialdocument_change admin/programs/confidentialdocument/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0776 | django | `admin:programs_confidentialdocument_delete admin/programs/confidentialdocument/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0777 | django | `admin:programs_confidentialdocument_history admin/programs/confidentialdocument/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0778 | django | `admin:programs_confidentialdocument_add admin/programs/confidentialdocument/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0779 | django | `admin:programs_departmentproposal_changelist admin/programs/departmentproposal/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0780 | django | `admin: admin/programs/departmentproposal/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0781 | django | `admin:programs_departmentproposal_change admin/programs/departmentproposal/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0782 | django | `admin:programs_departmentproposal_delete admin/programs/departmentproposal/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0783 | django | `admin:programs_departmentproposal_history admin/programs/departmentproposal/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0784 | django | `admin:programs_departmentproposal_add admin/programs/departmentproposal/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0785 | django | `admin:programs_departmentshowcaseitem_changelist admin/programs/departmentshowcaseitem/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0786 | django | `admin: admin/programs/departmentshowcaseitem/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0787 | django | `admin:programs_departmentshowcaseitem_change admin/programs/departmentshowcaseitem/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0788 | django | `admin:programs_departmentshowcaseitem_delete admin/programs/departmentshowcaseitem/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0789 | django | `admin:programs_departmentshowcaseitem_history admin/programs/departmentshowcaseitem/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0790 | django | `admin:programs_departmentshowcaseitem_add admin/programs/departmentshowcaseitem/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0791 | django | `admin:programs_documentaccesslog_changelist admin/programs/documentaccesslog/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0792 | django | `admin: admin/programs/documentaccesslog/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0793 | django | `admin:programs_documentaccesslog_change admin/programs/documentaccesslog/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0794 | django | `admin:programs_documentaccesslog_delete admin/programs/documentaccesslog/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0795 | django | `admin:programs_documentaccesslog_history admin/programs/documentaccesslog/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0796 | django | `admin:programs_documentaccesslog_add admin/programs/documentaccesslog/add/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0797 | django | `admin:programs_documentaclentry_changelist admin/programs/documentaclentry/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0798 | django | `admin: admin/programs/documentaclentry/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0799 | django | `admin:programs_documentaclentry_change admin/programs/documentaclentry/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0800 | django | `admin:programs_documentaclentry_delete admin/programs/documentaclentry/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0801 | django | `admin:programs_documentaclentry_history admin/programs/documentaclentry/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0802 | django | `admin:programs_documentaclentry_add admin/programs/documentaclentry/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0803 | django | `admin:programs_documentcategory_changelist admin/programs/documentcategory/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0804 | django | `admin: admin/programs/documentcategory/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0805 | django | `admin:programs_documentcategory_change admin/programs/documentcategory/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0806 | django | `admin:programs_documentcategory_delete admin/programs/documentcategory/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0807 | django | `admin:programs_documentcategory_history admin/programs/documentcategory/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0808 | django | `admin:programs_documentcategory_add admin/programs/documentcategory/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0809 | django | `admin:programs_documentversion_changelist admin/programs/documentversion/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0810 | django | `admin: admin/programs/documentversion/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0811 | django | `admin:programs_documentversion_change admin/programs/documentversion/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0812 | django | `admin:programs_documentversion_delete admin/programs/documentversion/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0813 | django | `admin:programs_documentversion_history admin/programs/documentversion/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0814 | django | `admin:programs_documentversion_add admin/programs/documentversion/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0815 | django | `admin:programs_practiceparticipant_changelist admin/programs/practiceparticipant/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0816 | django | `admin: admin/programs/practiceparticipant/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0817 | django | `admin:programs_practiceparticipant_change admin/programs/practiceparticipant/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0818 | django | `admin:programs_practiceparticipant_delete admin/programs/practiceparticipant/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0819 | django | `admin:programs_practiceparticipant_history admin/programs/practiceparticipant/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0820 | django | `admin:programs_practiceparticipant_add admin/programs/practiceparticipant/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0821 | django | `admin:programs_practicesession_changelist admin/programs/practicesession/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0822 | django | `admin: admin/programs/practicesession/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0823 | django | `admin:programs_practicesession_change admin/programs/practicesession/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0824 | django | `admin:programs_practicesession_delete admin/programs/practicesession/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0825 | django | `admin:programs_practicesession_history admin/programs/practicesession/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0826 | django | `admin:programs_practicesession_add admin/programs/practicesession/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0827 | django | `admin:programs_proposalcomment_changelist admin/programs/proposalcomment/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0828 | django | `admin: admin/programs/proposalcomment/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0829 | django | `admin:programs_proposalcomment_change admin/programs/proposalcomment/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0830 | django | `admin:programs_proposalcomment_delete admin/programs/proposalcomment/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0831 | django | `admin:programs_proposalcomment_history admin/programs/proposalcomment/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0832 | django | `admin:programs_proposalcomment_add admin/programs/proposalcomment/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0833 | django | `admin:programs_proposalreview_changelist admin/programs/proposalreview/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0834 | django | `admin: admin/programs/proposalreview/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0835 | django | `admin:programs_proposalreview_change admin/programs/proposalreview/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0836 | django | `admin:programs_proposalreview_delete admin/programs/proposalreview/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0837 | django | `admin:programs_proposalreview_history admin/programs/proposalreview/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0838 | django | `admin:programs_proposalreview_add admin/programs/proposalreview/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0839 | django | `admin:programs_trainingcourse_changelist admin/programs/trainingcourse/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0840 | django | `admin: admin/programs/trainingcourse/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0841 | django | `admin:programs_trainingcourse_change admin/programs/trainingcourse/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0842 | django | `admin:programs_trainingcourse_delete admin/programs/trainingcourse/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0843 | django | `admin:programs_trainingcourse_history admin/programs/trainingcourse/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0844 | django | `admin:programs_trainingcourse_add admin/programs/trainingcourse/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0845 | django | `admin:programs_trainingenrollment_changelist admin/programs/trainingenrollment/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0846 | django | `admin: admin/programs/trainingenrollment/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0847 | django | `admin:programs_trainingenrollment_change admin/programs/trainingenrollment/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0848 | django | `admin:programs_trainingenrollment_delete admin/programs/trainingenrollment/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0849 | django | `admin:programs_trainingenrollment_history admin/programs/trainingenrollment/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0850 | django | `admin:programs_trainingenrollment_add admin/programs/trainingenrollment/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0851 | django | `admin:public_portal_contactsubmission_changelist admin/public_portal/contactsubmission/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0852 | django | `admin: admin/public_portal/contactsubmission/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0853 | django | `admin:public_portal_contactsubmission_change admin/public_portal/contactsubmission/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0854 | django | `admin:public_portal_contactsubmission_delete admin/public_portal/contactsubmission/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0855 | django | `admin:public_portal_contactsubmission_history admin/public_portal/contactsubmission/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0856 | django | `admin:public_portal_contactsubmission_add admin/public_portal/contactsubmission/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0857 | django | `admin:view_on_site admin/r/<path:content_type_id>/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0858 | django | `admin:recruitment_application_changelist admin/recruitment/application/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0859 | django | `admin: admin/recruitment/application/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0860 | django | `admin:recruitment_application_change admin/recruitment/application/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0861 | django | `admin:recruitment_application_delete admin/recruitment/application/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0862 | django | `admin:recruitment_application_history admin/recruitment/application/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0863 | django | `admin:recruitment_application_add admin/recruitment/application/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0864 | django | `admin:recruitment_recruitmentround_changelist admin/recruitment/recruitmentround/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0865 | django | `admin: admin/recruitment/recruitmentround/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0866 | django | `admin:recruitment_recruitmentround_change admin/recruitment/recruitmentround/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0867 | django | `admin:recruitment_recruitmentround_delete admin/recruitment/recruitmentround/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0868 | django | `admin:recruitment_recruitmentround_history admin/recruitment/recruitmentround/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0869 | django | `admin:recruitment_recruitmentround_add admin/recruitment/recruitmentround/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0870 | django | `admin:registrations_ticket_changelist admin/registrations/ticket/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0871 | django | `admin: admin/registrations/ticket/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0872 | django | `admin:registrations_ticket_change admin/registrations/ticket/<path:object_id>/change/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0873 | django | `admin:registrations_ticket_delete admin/registrations/ticket/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0874 | django | `admin:registrations_ticket_history admin/registrations/ticket/<path:object_id>/history/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0875 | django | `admin:registrations_ticket_add admin/registrations/ticket/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0876 | django | `admin:registrations_tickettransfer_changelist admin/registrations/tickettransfer/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0877 | django | `admin: admin/registrations/tickettransfer/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0878 | django | `admin:registrations_tickettransfer_change admin/registrations/tickettransfer/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0879 | django | `admin:registrations_tickettransfer_delete admin/registrations/tickettransfer/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0880 | django | `admin:registrations_tickettransfer_history admin/registrations/tickettransfer/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0881 | django | `admin:registrations_tickettransfer_add admin/registrations/tickettransfer/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0882 | django | `admin:registrations_waitlistentry_changelist admin/registrations/waitlistentry/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0883 | django | `admin: admin/registrations/waitlistentry/<path:object_id>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0884 | django | `admin:registrations_waitlistentry_change admin/registrations/waitlistentry/<path:object_id>/change/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0885 | django | `admin:registrations_waitlistentry_delete admin/registrations/waitlistentry/<path:object_id>/delete/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0886 | django | `admin:registrations_waitlistentry_history admin/registrations/waitlistentry/<path:object_id>/history/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0887 | django | `admin:registrations_waitlistentry_add admin/registrations/waitlistentry/add/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0888 | events | `events:certificate chungnhan/<int:pk>/` | Theo fixture của test | Có | Có | PASS | events.test_features.CertificateTests.test_certificate_page | URL GET 200 |
| F0889 | events | `events:cert_verify chungnhan/xacthuc/<str:code>/<str:token>/` | Theo fixture của test | Có | Có | PASS | events.test_features.CertificateTests.test_t8_2_4_tampered_token | URL GET 200 |
| F0890 | organizing | `organizing:claim congviec/<int:pk>/nhan/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0891 | organizing | `organizing:update congviec/<int:pk>/sua/` | Theo fixture của test | Có | Có | PASS | organizing.test_assign.AssignTests.test_update_and_delete_club_task | URL GET 200 |
| F0892 | organizing | `organizing:set_status congviec/<int:pk>/trangthai/` | Theo fixture của test | Có | Có | PASS | organizing.tests.TaskTests.test_kanban_move_returns_only_confirmed_status_and_preserves_permissions | URL POST 200 |
| F0893 | organizing | `organizing:delete congviec/<int:pk>/xoa/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0894 | organizing | `organizing:department_list congviec/ban/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0895 | organizing | `organizing:department_detail congviec/ban/<slug:slug>/` | Theo fixture của test | Có | Có | PASS | organizing.test_departments.DepartmentPermissionTests.test_create_department_autoslug_keeps_d | URL GET 200 |
| F0896 | organizing | `organizing:department_update congviec/ban/<slug:slug>/sua/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0897 | organizing | `organizing:department_delete congviec/ban/<slug:slug>/xoa/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0898 | organizing | `organizing:department_create congviec/ban/tao/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0899 | organizing | `organizing:assign congviec/giao-viec/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0900 | organizing | `organizing:expense_receipt congviec/khoanchi/<int:pk>/hoadon/` | Theo fixture của test | Có | Có | PASS | core.test_security_phase1.Phase1SecurityHardeningTests.test_sec01_expense_receipt_stored_in_private_vault_and_protected | URL GET 200 |
| F0901 | organizing | `organizing:expense_update congviec/khoanchi/<int:pk>/sua/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0902 | organizing | `organizing:expense_delete congviec/khoanchi/<int:pk>/xoa/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0903 | organizing | `organizing:private_vault_receipt congviec/private-vault/<path:rel_path>` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0904 | organizing | `organizing:board congviec/sukien/<int:event_id>/` | Theo fixture của test | Có | Có | PASS | notifications.test_views.SmokeTests.test_pages | URL GET 200 |
| F0905 | organizing | `organizing:ai_suggest congviec/sukien/<int:event_id>/ai/` | Theo fixture của test | Có | Có | PASS | aiassist.test_phase2_features.LeadAiRateLimitTests.test_organizing_ai_suggest_rate_limited | URL GET 200 |
| F0906 | organizing | `organizing:report congviec/sukien/<int:event_id>/baocao/` | Theo fixture của test | Có | Có | PASS | organizing.test_report.EventPostMortemTests.test_event_report_generate_view | URL GET 200 |
| F0907 | organizing | `organizing:report_markdown congviec/sukien/<int:event_id>/baocao/markdown/` | Theo fixture của test | Có | Có | PASS | organizing.test_report.EventPostMortemTests.test_event_report_markdown_download | URL GET 200 |
| F0908 | organizing | `organizing:report_generate congviec/sukien/<int:event_id>/baocao/tao/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0909 | organizing | `organizing:budget congviec/sukien/<int:event_id>/ngansach/` | Theo fixture của test | Có | Có | PASS | events.test_features.BudgetTests.test_lead_crud_and_csv | URL GET 200 |
| F0910 | organizing | `organizing:budget_csv congviec/sukien/<int:event_id>/ngansach/csv/` | Theo fixture của test | Có | Có | PASS | core.test_security_phase1.Phase1SecurityHardeningTests.test_sec02_csv_formula_injection_neutralized_while_preserving_numbers | URL GET 200 |
| F0911 | organizing | `organizing:expense_create congviec/sukien/<int:event_id>/ngansach/them/` | Theo fixture của test | Có | Có | PASS | notifications.test_views.SmokeTests.test_pages | URL GET 200 |
| F0912 | organizing | `organizing:create congviec/sukien/<int:event_id>/tao/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0913 | organizing | `organizing:my_tasks congviec/viec-cua-toi/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0914 | pages | `pages:for_organizers danh-cho-ban-to-chuc/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0915 | pages | `pages:for_members danh-cho-thanh-vien/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0916 | pages | `pages:design_system dev/design-system/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0917 | pages | `pages:nhip_showcase dev/kmg-nhip/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0918 | pages | `pages:about gioi-thieu/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0919 | core | `health health/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0920 | events | `events:calendar lich/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0921 | events | `events:tt_delete loaive/<int:pk>/xoa/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0922 | notifications | `pwa_manifest manifest.webmanifest` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0923 | feedback | `feedback:send phanhoi/gui/<int:event_id>/` | Theo fixture của test | Có | Có | PASS | core.test_quality.FeedbackFlowTests.test_invalid_rating_rejected | URL POST 200 |
| F0924 | feedback | `feedback:list phanhoi/sukien/<int:event_id>/` | Theo fixture của test | Có | Có | PASS | core.test_quality.FeedbackFlowTests.test_lead_sees_feedback_list_and_ai_fallback | URL GET 200 |
| F0925 | feedback | `feedback:ai_summarize phanhoi/sukien/<int:event_id>/ai/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0926 | public_portal | `public_portal:home portal/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0927 | events | `events:list sukien/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0928 | events | `events:detail sukien/<int:pk>/` | Theo fixture của test | Có | Có | PASS | core.test_once.BookingDoubleClickTests.test_detail_page_renders_token | URL GET 200 |
| F0929 | events | `events:ics sukien/<int:pk>/lich.ics` | Theo fixture của test | Có | Có | PASS | events.test_features.IcsTests.test_download_headers_and_utc | URL GET 200 |
| F0930 | events | `events:tt_create sukien/<int:pk>/loaive/them/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0931 | events | `events:update sukien/<int:pk>/sua/` | Theo fixture của test | Có | Có | PASS | notifications.test_views.SmokeTests.test_pages | URL GET 200 |
| F0932 | events | `events:set_status sukien/<int:pk>/trangthai/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0933 | events | `events:media_ai sukien/<int:pk>/truyenthong/` | Theo fixture của test | Có | Có | PASS | aiassist.test_phase2_features.LeadAiRateLimitTests.test_events_media_ai_rate_limited | URL GET 200 |
| F0934 | events | `events:create sukien/tao/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0935 | notifications | `pwa_service_worker sw.js` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0936 | accounts | `accounts:register taikhoan/dangky/` | Khách | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0937 | accounts | `accounts:login taikhoan/dangnhap/` | Khách | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0938 | accounts | `accounts:logout taikhoan/dangxuat/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0939 | accounts | `accounts:password_reset_confirm taikhoan/datlai/<uidb64>/<token>/` | Theo fixture của test | Có | Có | PASS | accounts.test_password_reset.PasswordResetTests.test_t145_reuse_token | URL GET 200 |
| F0940 | django | `accounts:password_reset_complete taikhoan/datlai/xong/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0941 | accounts | `accounts:password_change taikhoan/doimatkhau/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0942 | accounts | `accounts:profile taikhoan/hoso/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0943 | accounts | `accounts:audit_log taikhoan/nhatky/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0944 | accounts | `accounts:user_list taikhoan/quanly/` | Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0945 | accounts | `accounts:user_lock taikhoan/quanly/<int:pk>/khoa/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0946 | accounts | `accounts:user_assign_leadership taikhoan/quanly/<int:pk>/lanh-dao/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0947 | accounts | `accounts:user_end_leadership taikhoan/quanly/<int:pk>/nhiem-ky/<int:appt_pk>/ket-thuc/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0948 | accounts | `accounts:user_role taikhoan/quanly/<int:pk>/role/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0949 | accounts | `accounts:password_reset taikhoan/quenmatkhau/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0950 | django | `accounts:password_reset_done taikhoan/quenmatkhau/dagui/` | Khách, Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0951 | accounts | `accounts:sessions taikhoan/thietbi/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0952 | accounts | `accounts:session_revoke taikhoan/thietbi/<int:pk>/thuhoi/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0953 | accounts | `accounts:session_revoke_others taikhoan/thietbi/thuhoi-khac/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0954 | accounts | `accounts:membership_status taikhoan/trang-thai/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0955 | accounts | `accounts:resend_verify_email taikhoan/xacminh-email-lai/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0956 | accounts | `accounts:verify_email taikhoan/xacminh-email/<str:token>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0957 | accounts | `accounts:verify_otp taikhoan/xacminh-otp/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0958 | accounts | `accounts:resend_otp taikhoan/xacminh-otp/gui-lai/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0959 | accounts | `accounts:verify_email taikhoan/xacminh/` | Theo fixture của test | Có | Có | PASS | accounts.test_affiliation.RegisterAffiliationTests.test_public_registers_without_mssv | URL GET 200 |
| F0960 | notifications | `notifications:list thongbao/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0961 | notifications | `notifications:open thongbao/<int:pk>/mo/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0962 | notifications | `notifications:update_preferences thongbao/cai-dat/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0963 | notifications | `notifications:read_all thongbao/doc-het/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0964 | events | `events:dashboard thongke/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0965 | pages | `pages:dashboard tong-quan/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0966 | aiassist | `aiassist:chat troly/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0967 | aiassist | `aiassist:chat_feedback_api troly/danh-gia/` | Theo fixture của test | Có | Có | PASS | aiassist.test_llmops.LLMOpsPipelineTests.test_interaction_log_and_feedback_loop_api | URL POST 200 |
| F0968 | aiassist | `aiassist:music_profile_api troly/ho-so-nhac/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0969 | aiassist | `aiassist:chat_api troly/hoi/` | Theo fixture của test | Có | Có | PASS | aiassist.test_business_queries.BusinessQueriesTests.test_finance_adjustment_and_json_sse_endpoints | URL POST 200 |
| F0970 | aiassist | `aiassist:studio troly/huan-luyen/` | Chủ nhiệm | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0971 | aiassist | `aiassist:studio_run_pipeline troly/huan-luyen/chay-pipeline/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0972 | aiassist | `aiassist:studio_eval troly/huan-luyen/kiem-dinh/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0973 | aiassist | `aiassist:research_datasets troly/huan-luyen/music-coach/datasets/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_dataset_creation_ui_rejects_missing_rights | URL GET 200 |
| F0974 | aiassist | `aiassist:research_dataset troly/huan-luyen/music-coach/datasets/<int:dataset_id>/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_batch_validation_and_duplicate_rejection | URL POST 200 |
| F0975 | aiassist | `aiassist:research_export troly/huan-luyen/music-coach/datasets/<int:dataset_id>/export/<str:format>/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_split_exports_and_withdrawal | URL GET 200 |
| F0976 | aiassist | `aiassist:research_annotation troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_annotation_validation_revision_and_independent_review | URL GET 200 |
| F0977 | aiassist | `aiassist:research_photo troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/file/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_scope_checks_private_photo_and_reviewer | URL GET 200 |
| F0978 | aiassist | `aiassist:research_suggest troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/suggest/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_v031.ResearchWriteTests.test_pending_proposal_requires_independent_review_and_manual_draft | URL POST 200 |
| F0979 | aiassist | `aiassist:research_debug troly/huan-luyen/music-coach/debug/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_csrf_required_for_debug_and_upload | URL GET 200 |
| F0980 | aiassist | `aiassist:research_debug_api troly/huan-luyen/music-coach/debug/analyze/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_csrf_required_for_debug_and_upload | URL POST 200 |
| F0981 | aiassist | `aiassist:research_demo troly/huan-luyen/music-coach/demo/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_demo.AcademicDemoTests.test_dashboard_and_audio_use_existing_ai_studio_access | URL GET 200 |
| F0982 | aiassist | `aiassist:research_demo_audio troly/huan-luyen/music-coach/demo/audio/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_demo.AcademicDemoTests.test_dashboard_and_audio_use_existing_ai_studio_access | URL GET 200 |
| F0983 | aiassist | `aiassist:research_demo_photo troly/huan-luyen/music-coach/demo/photo/<str:photo_id>/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_demo.AcademicDemoTests.test_example_is_opt_in_and_serves_only_checksum_verified_jpeg | URL GET 200 |
| F0984 | aiassist | `aiassist:research_synthetic troly/huan-luyen/music-coach/demo/synthetic/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_synthetic.SyntheticDashboardTests.test_only_matching_local_reports_and_verified_assets_are_visible | URL GET 200 |
| F0985 | aiassist | `aiassist:research_synthetic_asset troly/huan-luyen/music-coach/demo/synthetic/<slug:group>/<slug:sample_id>/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_synthetic.SyntheticDashboardTests.test_only_matching_local_reports_and_verified_assets_are_visible | URL GET 200 |
| F0986 | aiassist | `aiassist:research_experiments troly/huan-luyen/music-coach/experiments/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0987 | aiassist | `aiassist:research_run_export troly/huan-luyen/music-coach/experiments/<int:run_id>/<str:format>/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.research.test_studio.StudioResearchTests.test_cli_registry_record_requires_matching_checksum | URL GET 200 |
| F0988 | aiassist | `aiassist:studio_eval_export troly/huan-luyen/xuat-eval/` | Theo fixture của test | Có | Có | PASS | aiassist.test_llmops.LLMOpsPipelineTests.test_ai_studio_permissions_and_actions | URL GET 200 |
| F0989 | aiassist | `aiassist:studio_export troly/huan-luyen/xuat-jsonl/` | Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0990 | aiassist | `aiassist:music_coach troly/music-coach/` | Thành viên | Có | Có | PASS | Chrome, cờ bật, 16 kích thước | URL GET |
| F0991 | aiassist | `aiassist:music_coach_analyze troly/music-coach/phan-tich/` | Theo fixture của test | Có | Có | PASS | aiassist.music_coach.tests.CoachHttpTests.test_rate_limit_blocks_seventh_request_and_preserves_other_ips | URL POST 200 |
| F0992 | aiassist | `aiassist:chat_stream_api troly/stream/` | Theo fixture của test | Có | Có | PASS | aiassist.test_business_queries.BusinessQueriesTests.test_finance_adjustment_and_json_sse_endpoints | URL POST 200 |
| F0993 | recruitment | `recruitment:home tuyen-thanh-vien/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F0994 | recruitment | `recruitment:my_application tuyen-thanh-vien/don-cua-toi/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Ứng viên, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0995 | recruitment | `recruitment:withdraw tuyen-thanh-vien/don/<int:pk>/rut/` | Ứng viên | Có | Có | PASS | recruitment.tests.ApplyTests.test_withdraw | POST 302 và trạng thái DB |
| F0996 | recruitment | `recruitment:round_update tuyen-thanh-vien/dot/<int:pk>/sua/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F0997 | recruitment | `recruitment:round_create tuyen-thanh-vien/dot/tao/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0998 | recruitment | `recruitment:review_list tuyen-thanh-vien/duyet/` | Trưởng Ban, Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F0999 | recruitment | `recruitment:review_detail tuyen-thanh-vien/duyet/<int:pk>/` | Lãnh đạo | Có | Có | PASS | recruitment.tests.ReviewTests.test_review_via_view | POST 302 và trạng thái DB |
| F1000 | recruitment | `recruitment:apply tuyen-thanh-vien/nop-don/` | Theo fixture của test | Có | Có | PASS | recruitment.tests.ApplyTests.test_department_must_be_open_in_round | URL POST 200 |
| F1001 | registrations | `registrations:transfer ve/<int:pk>/chuyen/` | Theo fixture của test | Có | Có | PASS | registrations.test_transfer.TransferTests.test_view_flow | URL GET 200 |
| F1002 | registrations | `registrations:cancel ve/<int:pk>/huy/` | Chủ vé | Có | Có | PASS | registrations.test_v731_flows.TicketFlowTests.test_waitlist_leave_before_owner_cancels | POST 302 và trạng thái DB |
| F1003 | registrations | `registrations:print ve/<int:pk>/in/` | Theo fixture của test | Có | Có | PASS | notifications.test_views.SmokeTests.test_pages | URL GET 200 |
| F1004 | registrations | `registrations:checkin ve/checkin/<int:event_id>/` | Theo fixture của test | Có | Có | PASS | core.test_uat_e2e.SevenRoleAutomatedUATSuites.test_member_staff_lead_chair_advisor_and_admin_journeys | URL GET 200 |
| F1005 | registrations | `registrations:checkin_scan ve/checkin/<int:event_id>/quet/` | Theo fixture của test | Có | Có | PASS | core.test_uat_e2e.SevenRoleAutomatedUATSuites.test_member_staff_lead_chair_advisor_and_admin_journeys | URL POST 200 |
| F1006 | registrations | `registrations:checkin_progress ve/checkin/<int:event_id>/tiendo/` | Theo fixture của test | Có | Có | PASS | registrations.test_features.CheckinProgressTests.test_t5_4_1_progress_by_type_and_recent | URL GET 200 |
| F1007 | registrations | `registrations:waitlist_leave ve/cho/<int:pk>/roi/` | Người chờ | Có | Có | PASS | registrations.test_v731_flows.TicketFlowTests.test_waitlist_leave_before_owner_cancels | POST 302 và trạng thái DB |
| F1008 | registrations | `registrations:waitlist_join ve/cho/<int:ticket_type_id>/` | Người chờ | Có | Có | PASS | registrations.test_v731_flows.TicketFlowTests.test_waitlist_leave_before_owner_cancels | POST 302 và trạng thái DB |
| F1009 | registrations | `registrations:my_tickets ve/cua-toi/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1010 | registrations | `registrations:book ve/dangky/<int:event_id>/` | Thành viên | Có | Có | PASS | registrations.test_v731_flows.TicketFlowTests.test_payment_then_two_scans | POST 302 và trạng thái DB |
| F1011 | registrations | `registrations:participants ve/thamgia/<int:event_id>/` | Theo fixture của test | Có | Có | PASS | notifications.test_views.SmokeTests.test_pages | URL GET 200 |
| F1012 | registrations | `registrations:participants_csv ve/thamgia/<int:event_id>/csv/` | Theo fixture của test | Có | Có | PASS | core.test_security_phase1.Phase1SecurityHardeningTests.test_sec02_csv_formula_injection_neutralized_while_preserving_numbers | URL GET 200 |
| F1013 | registrations | `registrations:payment_list ve/thanhtoan/` | Chủ nhiệm | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1014 | registrations | `registrations:payment_confirm ve/thanhtoan/<int:pk>/xacnhan/` | Ban tổ chức | Có | Có | PASS | registrations.test_v731_flows.TicketFlowTests.test_payment_then_two_scans | POST 302 và trạng thái DB |
| F1015 | registrations | `registrations:payment_confirm_booking ve/thanhtoan/nhom/<str:ref>/xacnhan/` | Theo fixture của test | Có | Có | PASS | registrations.test_features.BookingRefTests.test_payment_confirmation_json_reports_only_saved_booking | URL POST 200 |
| F1016 | registrations | `registrations:sepay_webhook ve/thanhtoan/webhook/sepay/` | Theo fixture của test | Có | Có | PASS | core.test_phase7_mysql_readiness.Phase7BusinessIntegrityMySQLTests.test_sepay_webhook_replay_is_idempotent | URL POST 200 |
| F1017 | organization | `organization:workspace_home workspace/` | Trưởng Ban | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1018 | organization | `organization:department_detail workspace/ban/<slug:slug>/` | Theo fixture của test | Có | Có | PASS | operations.test_phase2_operations.RemindersPwaAndDashboardTests.test_workspace_pages_render | URL GET 200 |
| F1019 | organization | `organization:department_appoint_deputy workspace/ban/<slug:slug>/bo-nhiem-pho-ban/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1020 | programs | `programs:department_add_showcase workspace/ban/<slug:slug>/showcase/them/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1021 | organization | `organization:department_screen_application workspace/ban/<slug:slug>/so-duyet-don/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1022 | organization | `organization:department_grant_bundle workspace/ban/<slug:slug>/uy-quyen/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1023 | organization | `organization:department_verify_skill workspace/ban/<slug:slug>/xac-minh-skill/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1024 | operations | `operations:task_list workspace/cong-viec/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1025 | operations | `operations:task_detail workspace/cong-viec/<int:pk>/` | Theo fixture của test | Có | Có | PASS | operations.test_phase2_operations.RemindersPwaAndDashboardTests.test_workspace_pages_render | URL GET 200 |
| F1026 | operations | `operations:download_submission workspace/cong-viec/tep-nop/<int:submission_id>/` | Theo fixture của test | Có | Có | PASS | core.test_security_phase2.OperationsUploadAndDownloadSecurityTests.test_download_submission_sets_nosniff_and_private_no_store | URL GET 200 |
| F1027 | evaluations | `evaluations:hub workspace/danh-gia/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1028 | evaluations | `evaluations:detail workspace/danh-gia/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1029 | evaluations | `evaluations:draft_new workspace/danh-gia/soan-moi/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1030 | programs | `programs:training_practice_hub workspace/dao-tao/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1031 | programs | `programs:proposal_hub workspace/de-xuat/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1032 | programs | `programs:proposal_detail workspace/de-xuat/<int:pk>/` | Theo fixture của test | Có | Có | PASS | programs.test_phase3_programs.AdvisorPortalsAndApiTests.test_inv04_advisor_read_only_and_specialized_dept_portals | URL GET 200 |
| F1033 | organization | `organization:advisor_overview workspace/giam-sat/` | Cố vấn | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1034 | operations | `operations:discipline_center workspace/ky-luat/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1035 | social | `social:feed workspace/mang-xa-hoi/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1036 | social | `social:post_detail workspace/mang-xa-hoi/bai/<int:pk>/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4InternalSocialTests.test_pa05_repost_dual_visibility_and_attachment_protection | URL GET 200 |
| F1037 | social | `social:attachment_download workspace/mang-xa-hoi/tep/<int:pk>/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4InternalSocialTests.test_pa05_repost_dual_visibility_and_attachment_protection | URL GET 200 |
| F1038 | social | `social:music_hub workspace/nhac/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1039 | social | `social:playlist_detail workspace/nhac/playlist/<int:pk>/` | Theo fixture của test | Có | Có | PASS | social.test_phase4_social.Phase4PortalSmokeTests.test_web_views_and_flows_render_cleanly_for_member_hr_and_advisor | URL GET 200 |
| F1040 | evaluations | `evaluations:analytics workspace/phan-tich/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1041 | evaluations | `evaluations:analytics_csv workspace/phan-tich/bao-cao.csv` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1042 | organization | `organization:governance_center workspace/quan-tri/` | Chủ nhiệm | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1043 | operations | `operations:event_hub workspace/su-kien/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1044 | operations | `operations:event_detail workspace/su-kien/<int:pk>/` | Theo fixture của test | Có | Có | PASS | operations.test_phase2_operations.RemindersPwaAndDashboardTests.test_workspace_pages_render | URL GET 200 |
| F1045 | finance | `finance:hub workspace/tai-chinh/` | Chủ nhiệm | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1046 | finance | `finance:transaction_detail workspace/tai-chinh/phieu/<int:pk>/` | Theo fixture của test | Có | Có | PASS | finance.test_phase6_coverage.FinanceViewsAndApiCoverageTests.test_transaction_detail_review_adjust_receipt_and_csv_web | URL GET 200 |
| F1047 | finance | `finance:transaction_receipt workspace/tai-chinh/phieu/<int:pk>/chung-tu/` | Theo fixture của test | Có | Có | PASS | finance.test_phase6_coverage.FinanceViewsAndApiCoverageTests.test_transaction_detail_review_adjust_receipt_and_csv_web | URL GET 200 |
| F1048 | finance | `finance:ledger_csv workspace/tai-chinh/so-cai.csv` | Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1049 | programs | `programs:document_vault workspace/tai-lieu/` | Thành viên, Trưởng Ban, Chủ nhiệm, Cố vấn, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1050 | programs | `programs:document_detail workspace/tai-lieu/<int:pk>/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1051 | programs | `programs:document_download workspace/tai-lieu/<int:pk>/tai-xuong/` | Theo fixture của test | Có | Có | PASS | programs.test_phase3_programs.ConfidentialVaultAndAclTests.test_inv01_skill_does_not_grant_acl_and_sec01_private_vault | URL GET 200 |
| F1052 | organization | `organization:member_lifecycle workspace/thanh-vien/<int:user_id>/lich-su/` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | URL |
| F1053 | social | `social:messaging_inbox workspace/tin-nhan/` | Thành viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1054 | social | `social:conversation_detail workspace/tin-nhan/<int:pk>/` | Theo fixture của test | Có | Có | PASS | social.test_chat_sync.ChatSyncTests.test_read_only_after_ack | URL GET 200 |
| F1055 | social | `social:abuse_reports workspace/tin-nhan/bao-cao/` | Chủ nhiệm, Admin | Có | Có | PASS | GET 200 hai bản | URL smoke |
| F1056 | social | `social:chat_sync workspace/tin-nhan/dong-bo/` | Theo fixture của test | Có | Có | PASS | social.test_chat_sync.ChatSyncTests.test_read_only_after_ack | URL POST 200 |
| F1057 | social | `social:chat_attachment_download workspace/tin-nhan/tep/<int:pk>/` | Theo fixture của test | Có | Có | PASS | core.test_security_phase2.SocialAttachmentDispositionTests.test_svg_content_type_never_served_inline_in_chat_download | URL GET 200 |
| F1058 | organization | `organization:apply_membership workspace/ung-tuyen/` | Ứng viên | Có | Có | PASS | Chrome, 16 kích thước | URL GET |
| F1059 | accounts | `accounts/views.py AppLoginView` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1060 | accounts | `accounts/views.py AppLogoutView` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1061 | accounts | `accounts/views.py AppPasswordChangeView` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1062 | accounts | `accounts/views.py AppPasswordResetConfirmView` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1063 | accounts | `accounts/views.py AppPasswordResetView` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1064 | accounts | `accounts/views.py audit_log` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1065 | accounts | `accounts/views.py membership_status_portal` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1066 | accounts | `accounts/views.py profile` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1067 | accounts | `accounts/views.py register` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1068 | accounts | `accounts/views.py resend_otp_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1069 | accounts | `accounts/views.py resend_verification_email` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1070 | accounts | `accounts/views.py session_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1071 | accounts | `accounts/views.py session_revoke` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1072 | accounts | `accounts/views.py session_revoke_others` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1073 | accounts | `accounts/views.py user_assign_leadership` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1074 | accounts | `accounts/views.py user_end_leadership` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1075 | accounts | `accounts/views.py user_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1076 | accounts | `accounts/views.py user_set_role` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1077 | accounts | `accounts/views.py user_toggle_lock` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1078 | accounts | `accounts/views.py verify_email` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1079 | accounts | `accounts/views.py verify_email_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1080 | accounts | `accounts/views.py verify_otp_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1081 | aiassist | `aiassist/music_coach/views.py analyze` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1082 | aiassist | `aiassist/music_coach/views.py coach_page` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1083 | aiassist | `aiassist/music_coach/views.py enabled` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1084 | aiassist | `aiassist/views.py ai_studio` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1085 | aiassist | `aiassist/views.py ai_studio_eval` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1086 | aiassist | `aiassist/views.py ai_studio_eval_export` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1087 | aiassist | `aiassist/views.py ai_studio_export` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1088 | aiassist | `aiassist/views.py ai_studio_run_pipeline` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1089 | aiassist | `aiassist/views.py chat_api` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1090 | aiassist | `aiassist/views.py chat_feedback_api` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1091 | aiassist | `aiassist/views.py chat_page` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1092 | aiassist | `aiassist/views.py chat_stream_api` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1093 | aiassist | `aiassist/views.py music_profile_api` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1094 | aiassist | `aiassist/views.py music_research_enabled` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1095 | evaluations | `evaluations/api_views.py api_analytics_export_csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1096 | evaluations | `evaluations/api_views.py api_analytics_summary` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1097 | evaluations | `evaluations/api_views.py api_evaluation_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1098 | evaluations | `evaluations/api_views.py api_evaluation_finalize` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1099 | evaluations | `evaluations/api_views.py api_evaluation_response` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1100 | evaluations | `evaluations/api_views.py api_evaluations_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1101 | evaluations | `evaluations/api_views.py api_evaluations_my` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1102 | evaluations | `evaluations/api_views.py api_recognition_verify` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1103 | evaluations | `evaluations/api_views.py api_recognitions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1104 | evaluations | `evaluations/api_views.py evaluation_to_json` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1105 | evaluations | `evaluations/api_views.py recognition_to_json` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1106 | evaluations | `evaluations/views.py analytics_csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1107 | evaluations | `evaluations/views.py analytics_dashboard` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1108 | evaluations | `evaluations/views.py evaluation_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1109 | evaluations | `evaluations/views.py evaluation_draft_new` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1110 | evaluations | `evaluations/views.py evaluation_hub` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1111 | events | `events/views.py certificate` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1112 | events | `events/views.py certificate_verify` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1113 | events | `events/views.py dashboard` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1114 | events | `events/views.py event_calendar` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1115 | events | `events/views.py event_create` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1116 | events | `events/views.py event_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1117 | events | `events/views.py event_ics_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1118 | events | `events/views.py event_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1119 | events | `events/views.py event_media_ai` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1120 | events | `events/views.py event_set_status` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1121 | events | `events/views.py event_update` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1122 | events | `events/views.py ticket_type_create` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1123 | events | `events/views.py ticket_type_delete` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1124 | feedback | `feedback/views.py ai_summarize` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1125 | feedback | `feedback/views.py feedback_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1126 | feedback | `feedback/views.py send_feedback` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1127 | finance | `finance/api_views.py api_finance_contributions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1128 | finance | `finance/api_views.py api_finance_ledger_export` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1129 | finance | `finance/api_views.py api_finance_my_contributions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1130 | finance | `finance/api_views.py api_finance_summary` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1131 | finance | `finance/api_views.py api_finance_transaction_adjust` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1132 | finance | `finance/api_views.py api_finance_transaction_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1133 | finance | `finance/api_views.py api_finance_transaction_review` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1134 | finance | `finance/api_views.py api_finance_transactions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1135 | finance | `finance/api_views.py contribution_to_json` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1136 | finance | `finance/api_views.py tx_to_json` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1137 | finance | `finance/views.py finance_hub` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1138 | finance | `finance/views.py ledger_csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1139 | finance | `finance/views.py transaction_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1140 | finance | `finance/views.py transaction_receipt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1141 | notifications | `notifications/views.py notification_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1142 | notifications | `notifications/views.py notification_open` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1143 | notifications | `notifications/views.py notification_read_all` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1144 | notifications | `notifications/views.py notification_update_preferences` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1145 | notifications | `notifications/views.py pwa_manifest_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1146 | notifications | `notifications/views.py pwa_service_worker_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1147 | operations | `operations/api_views.py api_announcements` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1148 | operations | `operations/api_views.py api_appeal_adjudicate` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1149 | operations | `operations/api_views.py api_appeals` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1150 | operations | `operations/api_views.py api_club_event_review` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1151 | operations | `operations/api_views.py api_club_event_rsvp` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1152 | operations | `operations/api_views.py api_club_events` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1153 | operations | `operations/api_views.py api_discipline_case_resolve` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1154 | operations | `operations/api_views.py api_discipline_cases` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1155 | operations | `operations/api_views.py api_notification_preferences` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1156 | operations | `operations/api_views.py api_push_subscribe` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1157 | operations | `operations/api_views.py api_task_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1158 | operations | `operations/api_views.py api_task_progress` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1159 | operations | `operations/api_views.py api_task_review` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1160 | operations | `operations/api_views.py api_task_submit` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1161 | operations | `operations/api_views.py api_tasks` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1162 | operations | `operations/views.py discipline_center` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1163 | operations | `operations/views.py download_task_submission_file` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1164 | operations | `operations/views.py event_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1165 | operations | `operations/views.py event_hub` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1166 | operations | `operations/views.py task_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1167 | operations | `operations/views.py task_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1168 | organization | `organization/api_views.py api_admin_assign_leadership` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1169 | organization | `organization/api_views.py api_appointment_end` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1170 | organization | `organization/api_views.py api_appointments_create` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1171 | organization | `organization/api_views.py api_auth_me` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1172 | organization | `organization/api_views.py api_auth_otp_send` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1173 | organization | `organization/api_views.py api_auth_otp_verify` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1174 | organization | `organization/api_views.py api_auth_register` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1175 | organization | `organization/api_views.py api_auth_session_revoke` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1176 | organization | `organization/api_views.py api_auth_sessions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1177 | organization | `organization/api_views.py api_department_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1178 | organization | `organization/api_views.py api_department_members` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1179 | organization | `organization/api_views.py api_departments_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1180 | organization | `organization/api_views.py api_error` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1181 | organization | `organization/api_views.py api_member_lifecycle` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1182 | organization | `organization/api_views.py api_members_promote` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1183 | organization | `organization/api_views.py api_my_skills` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1184 | organization | `organization/api_views.py api_ok` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1185 | organization | `organization/api_views.py api_permission_grant_revoke` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1186 | organization | `organization/api_views.py api_permission_grants` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1187 | organization | `organization/api_views.py api_resource_access_check` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1188 | organization | `organization/api_views.py api_verify_user_skill` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1189 | organization | `organization/views.py advisor_overview` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1190 | organization | `organization/views.py apply_membership` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1191 | organization | `organization/views.py department_appoint_deputy_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1192 | organization | `organization/views.py department_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1193 | organization | `organization/views.py department_grant_bundle_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1194 | organization | `organization/views.py department_screen_application_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1195 | organization | `organization/views.py department_verify_skill_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1196 | organization | `organization/views.py governance_center` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1197 | organization | `organization/views.py member_lifecycle_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1198 | organization | `organization/views.py workspace_home` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1199 | organizing | `organizing/views.py AssignForm` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1200 | organizing | `organizing/views.py DepartmentForm` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1201 | organizing | `organizing/views.py ExpenseForm` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1202 | organizing | `organizing/views.py TaskForm` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1203 | organizing | `organizing/views.py ai_suggest` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1204 | organizing | `organizing/views.py budget` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1205 | organizing | `organizing/views.py budget_csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1206 | organizing | `organizing/views.py department_create` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1207 | organizing | `organizing/views.py department_delete` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1208 | organizing | `organizing/views.py department_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1209 | organizing | `organizing/views.py department_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1210 | organizing | `organizing/views.py department_update` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1211 | organizing | `organizing/views.py event_report` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1212 | organizing | `organizing/views.py event_report_generate` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1213 | organizing | `organizing/views.py event_report_markdown` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1214 | organizing | `organizing/views.py expense_create` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1215 | organizing | `organizing/views.py expense_delete` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1216 | organizing | `organizing/views.py expense_receipt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1217 | organizing | `organizing/views.py expense_update` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1218 | organizing | `organizing/views.py my_tasks` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1219 | organizing | `organizing/views.py private_vault_receipt` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1220 | organizing | `organizing/views.py task_assign` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1221 | organizing | `organizing/views.py task_board` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1222 | organizing | `organizing/views.py task_claim` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1223 | organizing | `organizing/views.py task_create` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1224 | organizing | `organizing/views.py task_delete` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1225 | organizing | `organizing/views.py task_set_status` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1226 | organizing | `organizing/views.py task_update` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1227 | organizing | `organizing/views.py vn_slugify` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1228 | pages | `pages/views.py about` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1229 | pages | `pages/views.py dashboard` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1230 | pages | `pages/views.py design_system_showcase` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1231 | pages | `pages/views.py for_members` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1232 | pages | `pages/views.py for_organizers` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1233 | pages | `pages/views.py home` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1234 | pages | `pages/views.py nhip_showcase` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1235 | programs | `programs/api_views.py api_document_acl` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1236 | programs | `programs/api_views.py api_document_break_glass` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1237 | programs | `programs/api_views.py api_document_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1238 | programs | `programs/api_views.py api_document_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1239 | programs | `programs/api_views.py api_documents` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1240 | programs | `programs/api_views.py api_practice_attendance` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1241 | programs | `programs/api_views.py api_practice_sessions` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1242 | programs | `programs/api_views.py api_proposal_convert` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1243 | programs | `programs/api_views.py api_proposal_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1244 | programs | `programs/api_views.py api_proposal_review` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1245 | programs | `programs/api_views.py api_proposals` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1246 | programs | `programs/api_views.py api_training_courses` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1247 | programs | `programs/api_views.py api_training_enroll` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1248 | programs | `programs/views.py department_add_showcase` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1249 | programs | `programs/views.py document_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1250 | programs | `programs/views.py document_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1251 | programs | `programs/views.py document_vault` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1252 | programs | `programs/views.py proposal_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1253 | programs | `programs/views.py proposal_hub` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1254 | programs | `programs/views.py training_practice_hub` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1255 | public_portal | `public_portal/views.py api_public_contact` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1256 | public_portal | `public_portal/views.py home` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1257 | recruitment | `recruitment/views.py apply` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1258 | recruitment | `recruitment/views.py my_application` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1259 | recruitment | `recruitment/views.py recruit_home` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1260 | recruitment | `recruitment/views.py review_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1261 | recruitment | `recruitment/views.py review_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1262 | recruitment | `recruitment/views.py round_form` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1263 | recruitment | `recruitment/views.py withdraw` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1264 | registrations | `registrations/views.py book` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1265 | registrations | `registrations/views.py cancel` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1266 | registrations | `registrations/views.py checkin` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1267 | registrations | `registrations/views.py checkin_progress` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1268 | registrations | `registrations/views.py checkin_scan` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1269 | registrations | `registrations/views.py my_tickets` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1270 | registrations | `registrations/views.py participant_csv` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1271 | registrations | `registrations/views.py participant_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1272 | registrations | `registrations/views.py payment_confirm` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1273 | registrations | `registrations/views.py payment_confirm_booking` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1274 | registrations | `registrations/views.py payment_list` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1275 | registrations | `registrations/views.py sepay_webhook` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1276 | registrations | `registrations/views.py ticket_print` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1277 | registrations | `registrations/views.py transfer` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1278 | registrations | `registrations/views.py waitlist_join` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1279 | registrations | `registrations/views.py waitlist_leave` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1280 | social | `social/api_views.py api_abuse_report_review` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1281 | social | `social/api_views.py api_abuse_reports` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1282 | social | `social/api_views.py api_chat_attachment_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1283 | social | `social/api_views.py api_conversation_leave` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1284 | social | `social/api_views.py api_conversation_messages` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1285 | social | `social/api_views.py api_conversations` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1286 | social | `social/api_views.py api_message_react` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1287 | social | `social/api_views.py api_message_recall` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1288 | social | `social/api_views.py api_message_report` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1289 | social | `social/api_views.py api_music_recipients_search` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1290 | social | `social/api_views.py api_music_share_save` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1291 | social | `social/api_views.py api_music_shares` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1292 | social | `social/api_views.py api_playlist_add_item` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1293 | social | `social/api_views.py api_playlist_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1294 | social | `social/api_views.py api_playlist_remove_item` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1295 | social | `social/api_views.py api_playlists` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1296 | social | `social/api_views.py api_social_attachment_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1297 | social | `social/api_views.py api_social_moderation_queue` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1298 | social | `social/api_views.py api_social_post_comments` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1299 | social | `social/api_views.py api_social_post_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1300 | social | `social/api_views.py api_social_post_moderate` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1301 | social | `social/api_views.py api_social_post_react` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1302 | social | `social/api_views.py api_social_post_report` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1303 | social | `social/api_views.py api_social_posts` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1304 | social | `social/views.py chat_attachment_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1305 | social | `social/views.py conversation_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1306 | social | `social/views.py message_abuse_reports_view` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1307 | social | `social/views.py messaging_inbox` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1308 | social | `social/views.py music_hub` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1309 | social | `social/views.py playlist_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1310 | social | `social/views.py social_attachment_download` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1311 | social | `social/views.py social_feed` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
| F1312 | social | `social/views.py social_post_detail` | Chưa thử | Có | Có | NOT TESTED | Kiểm kê | View |
