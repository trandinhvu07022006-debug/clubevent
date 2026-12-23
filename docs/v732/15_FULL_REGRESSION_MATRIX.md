# Ma trận 730 URL/API

Resolver config.settings_test có 641 URL và 89 API, danh sách khớp V7.3.1. Resolver QA DEBUG=False có 729 pattern và dùng middleware riêng cho media. Endpoint chẩn đoán của launcher nằm ngoài danh mục Django gốc. Từng dòng giữ ID cũ, kể cả 280 route trước đây thiếu bằng chứng. Phép so dùng fixture tổng hợp, 8 vai trò và 1296 GET smoke, kèm các test chức năng trên SQLite/MySQL và browser. Số PASS là số route đã xác minh ít nhất hành vi mô tả ở cột bằng chứng. POST của màn hình chỉ ghi bằng chứng GET vẫn là chưa kiểm riêng. Chỉ nhận redirect có đối tượng/form đích hoặc thay đổi DB kiểm lại được. READ_ONLY chấm đúng hợp đồng cấm ghi.

Trong 730 mục, 584 PASS, 145 NOT TESTED, 1 NOT APPLICABLE. Có 227 mục từ nhóm 280 được xác minh dương. Tiêu chí có assertion nghiệp vụ riêng chặt hơn V7.3.1 nên một số PASS smoke cũ chuyển thành NOT TESTED. Chưa có căn cứ định lượng toàn bộ chức năng mất.

| Module | Tổng | PASS | FAIL | NOT TESTED | NOT APPLICABLE |
|---|---|---|---|---|---|
| accounts | 22 | 10 | 0 | 12 | 0 |
| aiassist | 27 | 13 | 0 | 14 | 0 |
| core | 1 | 1 | 0 | 0 | 0 |
| django | 471 | 454 | 0 | 16 | 1 |
| evaluations | 14 | 3 | 0 | 11 | 0 |
| events | 13 | 9 | 0 | 4 | 0 |
| feedback | 3 | 2 | 0 | 1 | 0 |
| finance | 12 | 6 | 0 | 6 | 0 |
| notifications | 6 | 3 | 0 | 3 | 0 |
| operations | 21 | 5 | 0 | 16 | 0 |
| organization | 29 | 12 | 0 | 17 | 0 |
| organizing | 24 | 17 | 0 | 7 | 0 |
| pages | 7 | 6 | 0 | 1 | 0 |
| programs | 20 | 9 | 0 | 11 | 0 |
| public_portal | 2 | 2 | 0 | 0 | 0 |
| recruitment | 8 | 7 | 0 | 1 | 0 |
| registrations | 16 | 11 | 0 | 5 | 0 |
| social | 34 | 14 | 0 | 20 | 0 |

| ID | Module | Loại | Tên | Pattern | V7.3.1 | V7.3.2 | Vai trò | Bằng chứng hoặc khoảng trống |
|---|---|---|---|---|---|---|---|---|
| F0001 | organization | API | api_v1:admin_assign_leadership | api/v1/admin/leadership/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0002 | evaluations | API | api_v1:analytics_export_csv | api/v1/analytics/export/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. |
| F0003 | evaluations | API | api_v1:analytics_summary | api/v1/analytics/summary/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. |
| F0004 | operations | API | api_v1:announcements | api/v1/announcements/ | NOT TESTED | PASS | QA theo hành động | POST, ghi đúng một thông báo tổng hợp, email tắt. |
| F0005 | operations | API | api_v1:appeals | api/v1/appeals/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. Có trace, thiếu assertion gắn riêng route. |
| F0006 | operations | API | api_v1:appeal_adjudicate | api/v1/appeals/<int:pk>/adjudicate/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0007 | organization | API | api_v1:appointments_create | api/v1/appointments/ | PASS | PASS | Fixture Django | POST 201 · organization/test_permission_matrix.py:580 · assertion trên trạng thái CSDL |
| F0008 | organization | API | api_v1:appointment_end | api/v1/appointments/<int:pk>/end/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0009 | organization | API | api_v1:auth_me | api/v1/auth/me/ | PASS | PASS | Fixture Django | GET 200 · organization/test_phase6_api_coverage.py:90 · assertion trên body/form |
| F0010 | organization | API | api_v1:auth_otp_send | api/v1/auth/otp/send/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0011 | organization | API | api_v1:auth_otp_verify | api/v1/auth/otp/verify/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0012 | organization | API | api_v1:auth_register | api/v1/auth/register/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0013 | organization | API | api_v1:auth_sessions | api/v1/auth/sessions/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. Có trace, thiếu assertion gắn riêng route. |
| F0014 | organization | API | api_v1:auth_session_revoke | api/v1/auth/sessions/<int:pk>/revoke/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0015 | operations | API | api_v1:club_events | api/v1/club-events/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. |
| F0016 | operations | API | api_v1:club_event_review | api/v1/club-events/<int:pk>/review/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0017 | operations | API | api_v1:club_event_rsvp | api/v1/club-events/<int:pk>/rsvp/ | NOT TESTED | PASS | QA theo hành động | POST, phản hồi từ chối khớp hàng điểm danh sau refresh. |
| F0018 | organization | API | api_v1:departments_list | api/v1/departments/ | PASS | PASS | Fixture Django | GET 200 · organization/test_phase6_api_coverage.py:130 · assertion trên body/form |
| F0019 | organization | API | api_v1:department_detail | api/v1/departments/<slug:slug>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0020 | organization | API | api_v1:department_members | api/v1/departments/<slug:slug>/members/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0021 | operations | API | api_v1:discipline_cases | api/v1/discipline-cases/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. |
| F0022 | operations | API | api_v1:discipline_case_resolve | api/v1/discipline-cases/<int:pk>/resolve/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0023 | programs | API | api_v1:documents | api/v1/documents/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. Có trace, thiếu assertion gắn riêng route. |
| F0024 | programs | API | api_v1:document_detail | api/v1/documents/<int:pk>/ | NOT TESTED | PASS | QA theo hành động | GET theo đối tượng, ID và trường nghiệp vụ khớp ORM. |
| F0025 | programs | API | api_v1:document_acl | api/v1/documents/<int:pk>/acl/ | NOT TESTED | PASS | QA theo hành động | GET danh sách ACL trùng chính xác các ID quyền của tài liệu. |
| F0026 | programs | API | api_v1:document_break_glass | api/v1/documents/<int:pk>/break-glass/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0027 | programs | API | api_v1:document_download | api/v1/documents/<int:pk>/download/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0028 | evaluations | API | api_v1:evaluations_list | api/v1/evaluations/ | NOT TESTED | PASS | QA theo hành động | GET theo Ban khớp các ID phiếu đánh giá trong DB. |
| F0029 | evaluations | API | api_v1:evaluations_detail | api/v1/evaluations/<int:pk>/ | NOT TESTED | PASS | QA theo hành động | GET theo đối tượng, ID và trường nghiệp vụ khớp ORM. |
| F0030 | evaluations | API | api_v1:evaluations_finalize | api/v1/evaluations/<int:pk>/finalize/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0031 | evaluations | API | api_v1:evaluations_response | api/v1/evaluations/<int:pk>/response/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0032 | evaluations | API | api_v1:evaluations_my | api/v1/evaluations/my/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. |
| F0033 | finance | API | api_v1:finance_contributions | api/v1/finance/contributions/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0034 | finance | API | api_v1:finance_ledger_export | api/v1/finance/export/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0035 | finance | API | api_v1:finance_my_contributions | api/v1/finance/my-contributions/ | PASS | PASS | Fixture Django | GET 200 · finance/test_phase6_coverage.py:169 · assertion trên body/form |
| F0036 | finance | API | api_v1:finance_summary | api/v1/finance/summary/ | PASS | PASS | Fixture Django | GET 200 · finance/test_phase6_coverage.py:121 · assertion trên body/form |
| F0037 | finance | API | api_v1:finance_transactions | api/v1/finance/transactions/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0038 | finance | API | api_v1:finance_transaction_detail | api/v1/finance/transactions/<int:pk>/ | PASS | PASS | Fixture Django | GET 200 · finance/test_phase6_coverage.py:125 · assertion trên body/form |
| F0039 | finance | API | api_v1:finance_transaction_adjust | api/v1/finance/transactions/<int:pk>/adjust/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0040 | finance | API | api_v1:finance_transaction_review | api/v1/finance/transactions/<int:pk>/review/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0041 | organization | API | api_v1:member_lifecycle | api/v1/members/<int:user_id>/lifecycle/ | PASS | PASS | QA theo hành động | GET lịch sử đúng tài khoản và đủ số sự kiện. |
| F0042 | organization | API | api_v1:members_promote | api/v1/members/promote/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0043 | social | API | api_v1:message_react | api/v1/messages/<int:pk>/react/ | NOT TESTED | PASS | QA theo hành động | MySQL QA, POST/DELETE và đối chiếu hàng liên quan rồi rollback (flows.log). |
| F0044 | social | API | api_v1:message_recall | api/v1/messages/<int:pk>/recall/ | PASS | PASS | Fixture Django | POST 200 · social/test_phase4_social.py:710 · assertion trên trạng thái CSDL |
| F0045 | social | API | api_v1:message_report | api/v1/messages/<int:pk>/report/ | NOT TESTED | PASS | QA theo hành động | MySQL QA, POST/DELETE và đối chiếu hàng liên quan rồi rollback (flows.log). |
| F0046 | social | API | api_v1:message_abuse_reports | api/v1/messages/abuse-reports/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0047 | social | API | api_v1:message_abuse_report_review | api/v1/messages/abuse-reports/<int:pk>/review/ | NOT TESTED | PASS | QA theo hành động | MySQL QA, POST/DELETE và đối chiếu hàng liên quan rồi rollback (flows.log). |
| F0048 | social | API | api_v1:chat_attachment_download | api/v1/messages/attachments/<int:pk>/download/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0049 | social | API | api_v1:conversations | api/v1/messages/conversations/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0050 | social | API | api_v1:conversation_leave | api/v1/messages/conversations/<int:pk>/leave/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0051 | social | API | api_v1:conversation_messages | api/v1/messages/conversations/<int:pk>/messages/ | PASS | PASS | Fixture Django | POST 201 và assertion trong social.test_chat_sync.ChatSyncTests.test_retry_posts_once |
| F0052 | social | API | api_v1:music_playlist_remove_item | api/v1/music/items/<int:pk>/ | NOT TESTED | PASS | QA theo hành động | MySQL QA, POST/DELETE và đối chiếu hàng liên quan rồi rollback (flows.log). |
| F0053 | social | API | api_v1:music_playlists | api/v1/music/playlists/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. |
| F0054 | social | API | api_v1:music_playlist_detail | api/v1/music/playlists/<int:pk>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0055 | social | API | api_v1:music_playlist_add_item | api/v1/music/playlists/<int:pk>/items/ | NOT TESTED | PASS | QA theo hành động | MySQL QA, POST/DELETE và đối chiếu hàng liên quan rồi rollback (flows.log). |
| F0056 | social | API | api_v1:music_recipients_search | api/v1/music/recipients/search/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0057 | social | API | api_v1:music_shares | api/v1/music/shares/ | PASS | PASS | Fixture Django | POST 201 · social/test_phase4_social.py:1035 · assertion trên trạng thái CSDL |
| F0058 | social | API | api_v1:music_share_save | api/v1/music/shares/<int:pk>/save/ | PASS | PASS | Fixture Django | POST 200 · social/test_phase4_social.py:1051 · assertion trên trạng thái CSDL |
| F0059 | operations | API | api_v1:notification_preferences | api/v1/notifications/preferences/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. Có trace, thiếu assertion gắn riêng route. |
| F0060 | operations | API | api_v1:push_subscribe | api/v1/notifications/push-subscribe/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0061 | organization | API | api_v1:permission_grants | api/v1/permission-grants/ | PASS | PASS | Fixture Django | GET 200 · organization/test_rc1_api_coverage.py:138 · assertion trên body/form |
| F0062 | organization | API | api_v1:permission_grant_revoke | api/v1/permission-grants/<int:pk>/revoke/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0063 | programs | API | api_v1:practice_sessions | api/v1/practice-sessions/ | PASS | PASS | Fixture Django | GET 200 · core/test_internal_api_access.py:161 · assertion trên body/form |
| F0064 | programs | API | api_v1:practice_attendance | api/v1/practice-sessions/<int:pk>/attendance/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0065 | programs | API | api_v1:proposals | api/v1/proposals/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. Có trace, thiếu assertion gắn riêng route. |
| F0066 | programs | API | api_v1:proposal_detail | api/v1/proposals/<int:pk>/ | NOT TESTED | PASS | QA theo hành động | GET theo đối tượng, ID và trường nghiệp vụ khớp ORM. |
| F0067 | programs | API | api_v1:proposal_convert | api/v1/proposals/<int:pk>/convert/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0068 | programs | API | api_v1:proposal_review | api/v1/proposals/<int:pk>/review/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0069 | public_portal | API | api_v1:public_contact | api/v1/public/contact/ | PASS | PASS | Fixture Django | POST 201 và assertion trong public_portal.tests.PublicPortalAndEventIsolationTests.test_public_contact_api_and_honeypot_and_rate_limit |
| F0070 | evaluations | API | api_v1:recognitions | api/v1/recognitions/ | PASS | PASS | Fixture Django | GET 200 · core/test_internal_api_access.py:161 · assertion trên body/form |
| F0071 | evaluations | API | api_v1:recognition_verify | api/v1/recognitions/<int:pk>/verify/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0072 | organization | API | api_v1:resource_access_check | api/v1/resources/<str:resource_code>/access-check/ | PASS | PASS | Fixture Django | GET 200 · organization/test_permission_matrix.py:698 · assertion trên body/form |
| F0073 | organization | API | api_v1:my_skills | api/v1/skills/me/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0074 | organization | API | api_v1:verify_user_skill | api/v1/skills/user-skills/<int:pk>/verify/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0075 | social | API | api_v1:social_attachment_download | api/v1/social/attachments/<int:pk>/download/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0076 | social | API | api_v1:social_moderation_queue | api/v1/social/moderation/queue/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0077 | social | API | api_v1:social_posts | api/v1/social/posts/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401,403. Có trace, thiếu assertion gắn riêng route. |
| F0078 | social | API | api_v1:social_post_detail | api/v1/social/posts/<int:pk>/ | PASS | PASS | Fixture Django | DELETE 200 · social/test_phase4_social.py:479 · assertion trên trạng thái CSDL |
| F0079 | social | API | api_v1:social_post_comments | api/v1/social/posts/<int:pk>/comments/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0080 | social | API | api_v1:social_post_moderate | api/v1/social/posts/<int:pk>/moderate/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0081 | social | API | api_v1:social_post_react | api/v1/social/posts/<int:pk>/react/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0082 | social | API | api_v1:social_post_report | api/v1/social/posts/<int:pk>/report/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0083 | operations | API | api_v1:tasks | api/v1/tasks/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,401. |
| F0084 | operations | API | api_v1:task_detail | api/v1/tasks/<int:pk>/ | NOT TESTED | PASS | QA theo hành động | GET theo đối tượng, ID và trường nghiệp vụ khớp ORM. |
| F0085 | operations | API | api_v1:task_progress | api/v1/tasks/<int:pk>/progress/ | NOT TESTED | PASS | QA theo hành động | POST, tiến độ lưu đúng 39% và IN_PROGRESS. |
| F0086 | operations | API | api_v1:task_review | api/v1/tasks/<int:pk>/review/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0087 | operations | API | api_v1:task_submit | api/v1/tasks/<int:pk>/submit/ | NOT TESTED | PASS | QA theo hành động | POST, kiểm tra TaskSubmission gắn đúng task và ghi chú. |
| F0088 | programs | API | api_v1:training_courses | api/v1/training-courses/ | PASS | PASS | Fixture Django | GET 200 · core/test_internal_api_access.py:161 · assertion trên body/form |
| F0089 | programs | API | api_v1:training_enroll | api/v1/training-courses/<int:pk>/enroll/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0418 | pages | URL | pages:home |  | PASS | PASS | Fixture Django | GET 200 và assertion trong pages.tests.PublicPagesTests.test_guest_sees_landing_with_two_paths |
| F0419 | django | URL |  | ^media/(?P<path>.*)$ | NOT TESTED | NOT APPLICABLE | — | DEBUG=False dùng middleware phục vụ media QA, regex Django chỉ có ở settings_test. |
| F0420 | django | URL | admin:index | admin/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F0421 | django | URL | admin: | admin/(?P<url>.*)$ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0422 | django | URL | admin:app_list | admin/^(?P<app_label>auth&#124;accounts&#124;events&#124;finance&#124;organizing&#124;registrations&#124;feedback&#124;aiassist&#124;notifications&#124;pages&#124;recruitment&#124;organization&#124;operations&#124;programs&#124;evaluations&#124;public_portal&#124;music_coach_data)/$ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0423 | django | URL | admin:accounts_auditlog_changelist | admin/accounts/auditlog/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0424 | django | URL | admin: | admin/accounts/auditlog/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0425 | django | URL | admin:accounts_auditlog_change | admin/accounts/auditlog/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0426 | django | URL | admin:accounts_auditlog_delete | admin/accounts/auditlog/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0427 | django | URL | admin:accounts_auditlog_history | admin/accounts/auditlog/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0428 | django | URL | admin:accounts_auditlog_add | admin/accounts/auditlog/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0429 | django | URL | admin:accounts_user_changelist | admin/accounts/user/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0430 | django | URL | admin:auth_user_password_change | admin/accounts/user/<id>/password/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0431 | django | URL | admin: | admin/accounts/user/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0432 | django | URL | admin:accounts_user_change | admin/accounts/user/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0433 | django | URL | admin:accounts_user_delete | admin/accounts/user/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0434 | django | URL | admin:accounts_user_history | admin/accounts/user/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0435 | django | URL | admin:accounts_user_add | admin/accounts/user/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0436 | django | URL | admin:aiassist_aiinteractionlog_changelist | admin/aiassist/aiinteractionlog/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0437 | django | URL | admin: | admin/aiassist/aiinteractionlog/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0438 | django | URL | admin:aiassist_aiinteractionlog_change | admin/aiassist/aiinteractionlog/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0439 | django | URL | admin:aiassist_aiinteractionlog_delete | admin/aiassist/aiinteractionlog/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0440 | django | URL | admin:aiassist_aiinteractionlog_history | admin/aiassist/aiinteractionlog/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0441 | django | URL | admin:aiassist_aiinteractionlog_add | admin/aiassist/aiinteractionlog/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0442 | django | URL | admin:aiassist_aipromptprofile_changelist | admin/aiassist/aipromptprofile/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0443 | django | URL | admin: | admin/aiassist/aipromptprofile/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0444 | django | URL | admin:aiassist_aipromptprofile_change | admin/aiassist/aipromptprofile/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0445 | django | URL | admin:aiassist_aipromptprofile_delete | admin/aiassist/aipromptprofile/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0446 | django | URL | admin:aiassist_aipromptprofile_history | admin/aiassist/aipromptprofile/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0447 | django | URL | admin:aiassist_aipromptprofile_add | admin/aiassist/aipromptprofile/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0448 | django | URL | admin:aiassist_clubknowledge_changelist | admin/aiassist/clubknowledge/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0449 | django | URL | admin: | admin/aiassist/clubknowledge/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0450 | django | URL | admin:aiassist_clubknowledge_change | admin/aiassist/clubknowledge/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0451 | django | URL | admin:aiassist_clubknowledge_delete | admin/aiassist/clubknowledge/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0452 | django | URL | admin:aiassist_clubknowledge_history | admin/aiassist/clubknowledge/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0453 | django | URL | admin:aiassist_clubknowledge_add | admin/aiassist/clubknowledge/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0454 | django | URL | admin:auth_group_changelist | admin/auth/group/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0455 | django | URL | admin: | admin/auth/group/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0456 | django | URL | admin:auth_group_change | admin/auth/group/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0457 | django | URL | admin:auth_group_delete | admin/auth/group/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0458 | django | URL | admin:auth_group_history | admin/auth/group/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0459 | django | URL | admin:auth_group_add | admin/auth/group/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0460 | django | URL | admin:autocomplete | admin/autocomplete/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 403. |
| F0461 | django | URL | admin:evaluations_evaluationcycle_changelist | admin/evaluations/evaluationcycle/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0462 | django | URL | admin: | admin/evaluations/evaluationcycle/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0463 | django | URL | admin:evaluations_evaluationcycle_change | admin/evaluations/evaluationcycle/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0464 | django | URL | admin:evaluations_evaluationcycle_delete | admin/evaluations/evaluationcycle/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0465 | django | URL | admin:evaluations_evaluationcycle_history | admin/evaluations/evaluationcycle/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0466 | django | URL | admin:evaluations_evaluationcycle_add | admin/evaluations/evaluationcycle/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0467 | django | URL | admin:evaluations_evaluationresponse_changelist | admin/evaluations/evaluationresponse/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0468 | django | URL | admin: | admin/evaluations/evaluationresponse/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0469 | django | URL | admin:evaluations_evaluationresponse_change | admin/evaluations/evaluationresponse/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0470 | django | URL | admin:evaluations_evaluationresponse_delete | admin/evaluations/evaluationresponse/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0471 | django | URL | admin:evaluations_evaluationresponse_history | admin/evaluations/evaluationresponse/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0472 | django | URL | admin:evaluations_evaluationresponse_add | admin/evaluations/evaluationresponse/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0473 | django | URL | admin:evaluations_memberevaluation_changelist | admin/evaluations/memberevaluation/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0474 | django | URL | admin: | admin/evaluations/memberevaluation/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0475 | django | URL | admin:evaluations_memberevaluation_change | admin/evaluations/memberevaluation/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0476 | django | URL | admin:evaluations_memberevaluation_delete | admin/evaluations/memberevaluation/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0477 | django | URL | admin:evaluations_memberevaluation_history | admin/evaluations/memberevaluation/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0478 | django | URL | admin:evaluations_memberevaluation_add | admin/evaluations/memberevaluation/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0479 | django | URL | admin:evaluations_memberrecognition_changelist | admin/evaluations/memberrecognition/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0480 | django | URL | admin: | admin/evaluations/memberrecognition/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0481 | django | URL | admin:evaluations_memberrecognition_change | admin/evaluations/memberrecognition/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0482 | django | URL | admin:evaluations_memberrecognition_delete | admin/evaluations/memberrecognition/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0483 | django | URL | admin:evaluations_memberrecognition_history | admin/evaluations/memberrecognition/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0484 | django | URL | admin:evaluations_memberrecognition_add | admin/evaluations/memberrecognition/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0485 | django | URL | admin:events_event_changelist | admin/events/event/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0486 | django | URL | admin: | admin/events/event/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0487 | django | URL | admin:events_event_change | admin/events/event/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0488 | django | URL | admin:events_event_delete | admin/events/event/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0489 | django | URL | admin:events_event_history | admin/events/event/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0490 | django | URL | admin:events_event_add | admin/events/event/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0491 | django | URL | admin:events_tickettype_changelist | admin/events/tickettype/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0492 | django | URL | admin: | admin/events/tickettype/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0493 | django | URL | admin:events_tickettype_change | admin/events/tickettype/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0494 | django | URL | admin:events_tickettype_delete | admin/events/tickettype/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0495 | django | URL | admin:events_tickettype_history | admin/events/tickettype/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0496 | django | URL | admin:events_tickettype_add | admin/events/tickettype/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0497 | django | URL | admin:feedback_feedback_changelist | admin/feedback/feedback/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0498 | django | URL | admin: | admin/feedback/feedback/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0499 | django | URL | admin:feedback_feedback_change | admin/feedback/feedback/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0500 | django | URL | admin:feedback_feedback_delete | admin/feedback/feedback/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0501 | django | URL | admin:feedback_feedback_history | admin/feedback/feedback/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0502 | django | URL | admin:feedback_feedback_add | admin/feedback/feedback/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0503 | django | URL | admin:feedback_feedbacksummary_changelist | admin/feedback/feedbacksummary/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0504 | django | URL | admin: | admin/feedback/feedbacksummary/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0505 | django | URL | admin:feedback_feedbacksummary_change | admin/feedback/feedbacksummary/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0506 | django | URL | admin:feedback_feedbacksummary_delete | admin/feedback/feedbacksummary/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0507 | django | URL | admin:feedback_feedbacksummary_history | admin/feedback/feedbacksummary/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0508 | django | URL | admin:feedback_feedbacksummary_add | admin/feedback/feedbacksummary/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0509 | django | URL | admin:finance_financialtransaction_changelist | admin/finance/financialtransaction/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0510 | django | URL | admin: | admin/finance/financialtransaction/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0511 | django | URL | admin:finance_financialtransaction_change | admin/finance/financialtransaction/<path:object_id>/change/ | PASS | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0512 | django | URL | admin:finance_financialtransaction_delete | admin/finance/financialtransaction/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0513 | django | URL | admin:finance_financialtransaction_history | admin/finance/financialtransaction/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0514 | django | URL | admin:finance_financialtransaction_add | admin/finance/financialtransaction/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0515 | django | URL | admin:finance_fundcategory_changelist | admin/finance/fundcategory/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0516 | django | URL | admin: | admin/finance/fundcategory/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0517 | django | URL | admin:finance_fundcategory_change | admin/finance/fundcategory/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0518 | django | URL | admin:finance_fundcategory_delete | admin/finance/fundcategory/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0519 | django | URL | admin:finance_fundcategory_history | admin/finance/fundcategory/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0520 | django | URL | admin:finance_fundcategory_add | admin/finance/fundcategory/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0521 | django | URL | admin:finance_membercontribution_changelist | admin/finance/membercontribution/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0522 | django | URL | admin: | admin/finance/membercontribution/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0523 | django | URL | admin:finance_membercontribution_change | admin/finance/membercontribution/<path:object_id>/change/ | PASS | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0524 | django | URL | admin:finance_membercontribution_delete | admin/finance/membercontribution/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0525 | django | URL | admin:finance_membercontribution_history | admin/finance/membercontribution/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0526 | django | URL | admin:finance_membercontribution_add | admin/finance/membercontribution/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0527 | django | URL | admin:jsi18n | admin/jsi18n/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. |
| F0528 | django | URL |  | admin/login/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302. |
| F0529 | django | URL | admin:login | admin/login/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302. |
| F0530 | django | URL | admin:logout | admin/logout/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. |
| F0531 | django | URL | admin:music_coach_data_chord_changelist | admin/music_coach_data/chord/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0532 | django | URL | admin: | admin/music_coach_data/chord/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0533 | django | URL | admin:music_coach_data_chord_change | admin/music_coach_data/chord/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0534 | django | URL | admin:music_coach_data_chord_delete | admin/music_coach_data/chord/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0535 | django | URL | admin:music_coach_data_chord_history | admin/music_coach_data/chord/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0536 | django | URL | admin:music_coach_data_chord_add | admin/music_coach_data/chord/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0537 | django | URL | admin:music_coach_data_dataset_changelist | admin/music_coach_data/dataset/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0538 | django | URL | admin: | admin/music_coach_data/dataset/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0539 | django | URL | admin:music_coach_data_dataset_change | admin/music_coach_data/dataset/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0540 | django | URL | admin:music_coach_data_dataset_delete | admin/music_coach_data/dataset/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0541 | django | URL | admin:music_coach_data_dataset_history | admin/music_coach_data/dataset/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0542 | django | URL | admin:music_coach_data_dataset_add | admin/music_coach_data/dataset/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0543 | django | URL | admin:music_coach_data_errortype_changelist | admin/music_coach_data/errortype/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0544 | django | URL | admin: | admin/music_coach_data/errortype/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0545 | django | URL | admin:music_coach_data_errortype_change | admin/music_coach_data/errortype/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0546 | django | URL | admin:music_coach_data_errortype_delete | admin/music_coach_data/errortype/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0547 | django | URL | admin:music_coach_data_errortype_history | admin/music_coach_data/errortype/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0548 | django | URL | admin:music_coach_data_errortype_add | admin/music_coach_data/errortype/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0549 | django | URL | admin:music_coach_data_exercise_changelist | admin/music_coach_data/exercise/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0550 | django | URL | admin: | admin/music_coach_data/exercise/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0551 | django | URL | admin:music_coach_data_exercise_change | admin/music_coach_data/exercise/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0552 | django | URL | admin:music_coach_data_exercise_delete | admin/music_coach_data/exercise/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0553 | django | URL | admin:music_coach_data_exercise_history | admin/music_coach_data/exercise/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0554 | django | URL | admin:music_coach_data_exercise_add | admin/music_coach_data/exercise/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0555 | django | URL | admin:music_coach_data_fingerposition_changelist | admin/music_coach_data/fingerposition/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0556 | django | URL | admin: | admin/music_coach_data/fingerposition/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0557 | django | URL | admin:music_coach_data_fingerposition_change | admin/music_coach_data/fingerposition/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0558 | django | URL | admin:music_coach_data_fingerposition_delete | admin/music_coach_data/fingerposition/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0559 | django | URL | admin:music_coach_data_fingerposition_history | admin/music_coach_data/fingerposition/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0560 | django | URL | admin:music_coach_data_fingerposition_add | admin/music_coach_data/fingerposition/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0561 | django | URL | admin:music_coach_data_instrument_changelist | admin/music_coach_data/instrument/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0562 | django | URL | admin: | admin/music_coach_data/instrument/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0563 | django | URL | admin:music_coach_data_instrument_change | admin/music_coach_data/instrument/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0564 | django | URL | admin:music_coach_data_instrument_delete | admin/music_coach_data/instrument/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0565 | django | URL | admin:music_coach_data_instrument_history | admin/music_coach_data/instrument/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0566 | django | URL | admin:music_coach_data_instrument_add | admin/music_coach_data/instrument/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0567 | django | URL | admin:music_coach_data_metricdefinition_changelist | admin/music_coach_data/metricdefinition/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0568 | django | URL | admin: | admin/music_coach_data/metricdefinition/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0569 | django | URL | admin:music_coach_data_metricdefinition_change | admin/music_coach_data/metricdefinition/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0570 | django | URL | admin:music_coach_data_metricdefinition_delete | admin/music_coach_data/metricdefinition/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0571 | django | URL | admin:music_coach_data_metricdefinition_history | admin/music_coach_data/metricdefinition/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0572 | django | URL | admin:music_coach_data_metricdefinition_add | admin/music_coach_data/metricdefinition/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0573 | django | URL | admin:music_coach_data_modelversion_changelist | admin/music_coach_data/modelversion/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0574 | django | URL | admin: | admin/music_coach_data/modelversion/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0575 | django | URL | admin:music_coach_data_modelversion_change | admin/music_coach_data/modelversion/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0576 | django | URL | admin:music_coach_data_modelversion_delete | admin/music_coach_data/modelversion/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0577 | django | URL | admin:music_coach_data_modelversion_history | admin/music_coach_data/modelversion/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0578 | django | URL | admin:music_coach_data_modelversion_add | admin/music_coach_data/modelversion/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0579 | django | URL | admin:music_coach_data_voicing_changelist | admin/music_coach_data/voicing/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0580 | django | URL | admin: | admin/music_coach_data/voicing/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0581 | django | URL | admin:music_coach_data_voicing_change | admin/music_coach_data/voicing/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0582 | django | URL | admin:music_coach_data_voicing_delete | admin/music_coach_data/voicing/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0583 | django | URL | admin:music_coach_data_voicing_history | admin/music_coach_data/voicing/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0584 | django | URL | admin:music_coach_data_voicing_add | admin/music_coach_data/voicing/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0585 | django | URL | admin:notifications_notification_changelist | admin/notifications/notification/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0586 | django | URL | admin: | admin/notifications/notification/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0587 | django | URL | admin:notifications_notification_change | admin/notifications/notification/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0588 | django | URL | admin:notifications_notification_delete | admin/notifications/notification/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0589 | django | URL | admin:notifications_notification_history | admin/notifications/notification/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0590 | django | URL | admin:notifications_notification_add | admin/notifications/notification/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0591 | django | URL | admin:operations_appeal_changelist | admin/operations/appeal/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0592 | django | URL | admin: | admin/operations/appeal/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0593 | django | URL | admin:operations_appeal_change | admin/operations/appeal/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0594 | django | URL | admin:operations_appeal_delete | admin/operations/appeal/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0595 | django | URL | admin:operations_appeal_history | admin/operations/appeal/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0596 | django | URL | admin:operations_appeal_add | admin/operations/appeal/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0597 | django | URL | admin:operations_clubannouncement_changelist | admin/operations/clubannouncement/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0598 | django | URL | admin: | admin/operations/clubannouncement/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0599 | django | URL | admin:operations_clubannouncement_change | admin/operations/clubannouncement/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0600 | django | URL | admin:operations_clubannouncement_delete | admin/operations/clubannouncement/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0601 | django | URL | admin:operations_clubannouncement_history | admin/operations/clubannouncement/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0602 | django | URL | admin:operations_clubannouncement_add | admin/operations/clubannouncement/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0603 | django | URL | admin:operations_clubeventprofile_changelist | admin/operations/clubeventprofile/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0604 | django | URL | admin: | admin/operations/clubeventprofile/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0605 | django | URL | admin:operations_clubeventprofile_change | admin/operations/clubeventprofile/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0606 | django | URL | admin:operations_clubeventprofile_delete | admin/operations/clubeventprofile/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0607 | django | URL | admin:operations_clubeventprofile_history | admin/operations/clubeventprofile/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0608 | django | URL | admin:operations_clubeventprofile_add | admin/operations/clubeventprofile/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0609 | django | URL | admin:operations_clubtask_changelist | admin/operations/clubtask/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0610 | django | URL | admin: | admin/operations/clubtask/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0611 | django | URL | admin:operations_clubtask_change | admin/operations/clubtask/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0612 | django | URL | admin:operations_clubtask_delete | admin/operations/clubtask/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0613 | django | URL | admin:operations_clubtask_history | admin/operations/clubtask/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0614 | django | URL | admin:operations_clubtask_add | admin/operations/clubtask/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0615 | django | URL | admin:operations_clubtaskassignee_changelist | admin/operations/clubtaskassignee/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0616 | django | URL | admin: | admin/operations/clubtaskassignee/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0617 | django | URL | admin:operations_clubtaskassignee_change | admin/operations/clubtaskassignee/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0618 | django | URL | admin:operations_clubtaskassignee_delete | admin/operations/clubtaskassignee/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0619 | django | URL | admin:operations_clubtaskassignee_history | admin/operations/clubtaskassignee/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0620 | django | URL | admin:operations_clubtaskassignee_add | admin/operations/clubtaskassignee/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0621 | django | URL | admin:operations_disciplinecase_changelist | admin/operations/disciplinecase/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0622 | django | URL | admin: | admin/operations/disciplinecase/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0623 | django | URL | admin:operations_disciplinecase_change | admin/operations/disciplinecase/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0624 | django | URL | admin:operations_disciplinecase_delete | admin/operations/disciplinecase/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0625 | django | URL | admin:operations_disciplinecase_history | admin/operations/disciplinecase/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0626 | django | URL | admin:operations_disciplinecase_add | admin/operations/disciplinecase/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0627 | django | URL | admin:operations_eventattendance_changelist | admin/operations/eventattendance/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0628 | django | URL | admin: | admin/operations/eventattendance/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0629 | django | URL | admin:operations_eventattendance_change | admin/operations/eventattendance/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0630 | django | URL | admin:operations_eventattendance_delete | admin/operations/eventattendance/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0631 | django | URL | admin:operations_eventattendance_history | admin/operations/eventattendance/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0632 | django | URL | admin:operations_eventattendance_add | admin/operations/eventattendance/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0633 | django | URL | admin:operations_eventdepartmentrole_changelist | admin/operations/eventdepartmentrole/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0634 | django | URL | admin: | admin/operations/eventdepartmentrole/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0635 | django | URL | admin:operations_eventdepartmentrole_change | admin/operations/eventdepartmentrole/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0636 | django | URL | admin:operations_eventdepartmentrole_delete | admin/operations/eventdepartmentrole/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0637 | django | URL | admin:operations_eventdepartmentrole_history | admin/operations/eventdepartmentrole/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0638 | django | URL | admin:operations_eventdepartmentrole_add | admin/operations/eventdepartmentrole/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0639 | django | URL | admin:operations_taskextensionrequest_changelist | admin/operations/taskextensionrequest/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0640 | django | URL | admin: | admin/operations/taskextensionrequest/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0641 | django | URL | admin:operations_taskextensionrequest_change | admin/operations/taskextensionrequest/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0642 | django | URL | admin:operations_taskextensionrequest_delete | admin/operations/taskextensionrequest/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0643 | django | URL | admin:operations_taskextensionrequest_history | admin/operations/taskextensionrequest/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0644 | django | URL | admin:operations_taskextensionrequest_add | admin/operations/taskextensionrequest/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0645 | django | URL | admin:operations_taskreview_changelist | admin/operations/taskreview/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0646 | django | URL | admin: | admin/operations/taskreview/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0647 | django | URL | admin:operations_taskreview_change | admin/operations/taskreview/<path:object_id>/change/ | PASS | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0648 | django | URL | admin:operations_taskreview_delete | admin/operations/taskreview/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0649 | django | URL | admin:operations_taskreview_history | admin/operations/taskreview/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0650 | django | URL | admin:operations_taskreview_add | admin/operations/taskreview/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0651 | django | URL | admin:operations_tasksubmission_changelist | admin/operations/tasksubmission/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0652 | django | URL | admin: | admin/operations/tasksubmission/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0653 | django | URL | admin:operations_tasksubmission_change | admin/operations/tasksubmission/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0654 | django | URL | admin:operations_tasksubmission_delete | admin/operations/tasksubmission/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0655 | django | URL | admin:operations_tasksubmission_history | admin/operations/tasksubmission/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0656 | django | URL | admin:operations_tasksubmission_add | admin/operations/tasksubmission/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0657 | django | URL | admin:organization_appointment_changelist | admin/organization/appointment/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0658 | django | URL | admin: | admin/organization/appointment/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0659 | django | URL | admin:organization_appointment_change | admin/organization/appointment/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0660 | django | URL | admin:organization_appointment_delete | admin/organization/appointment/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0661 | django | URL | admin:organization_appointment_history | admin/organization/appointment/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0662 | django | URL | admin:organization_appointment_add | admin/organization/appointment/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0663 | django | URL | admin:organization_clubmembership_changelist | admin/organization/clubmembership/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0664 | django | URL | admin: | admin/organization/clubmembership/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0665 | django | URL | admin:organization_clubmembership_change | admin/organization/clubmembership/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0666 | django | URL | admin:organization_clubmembership_delete | admin/organization/clubmembership/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0667 | django | URL | admin:organization_clubmembership_history | admin/organization/clubmembership/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0668 | django | URL | admin:organization_clubmembership_add | admin/organization/clubmembership/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0669 | django | URL | admin:organization_department_changelist | admin/organization/department/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0670 | django | URL | admin: | admin/organization/department/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0671 | django | URL | admin:organization_department_change | admin/organization/department/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0672 | django | URL | admin:organization_department_delete | admin/organization/department/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0673 | django | URL | admin:organization_department_history | admin/organization/department/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0674 | django | URL | admin:organization_department_add | admin/organization/department/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0675 | django | URL | admin:organization_departmentmembership_changelist | admin/organization/departmentmembership/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0676 | django | URL | admin: | admin/organization/departmentmembership/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0677 | django | URL | admin:organization_departmentmembership_change | admin/organization/departmentmembership/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0678 | django | URL | admin:organization_departmentmembership_delete | admin/organization/departmentmembership/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0679 | django | URL | admin:organization_departmentmembership_history | admin/organization/departmentmembership/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0680 | django | URL | admin:organization_departmentmembership_add | admin/organization/departmentmembership/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0681 | django | URL | admin:organization_memberlifecycleevent_changelist | admin/organization/memberlifecycleevent/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0682 | django | URL | admin: | admin/organization/memberlifecycleevent/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0683 | django | URL | admin:organization_memberlifecycleevent_change | admin/organization/memberlifecycleevent/<path:object_id>/change/ | PASS | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0684 | django | URL | admin:organization_memberlifecycleevent_delete | admin/organization/memberlifecycleevent/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0685 | django | URL | admin:organization_memberlifecycleevent_history | admin/organization/memberlifecycleevent/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0686 | django | URL | admin:organization_memberlifecycleevent_add | admin/organization/memberlifecycleevent/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0687 | django | URL | admin:organization_membershipapplication_changelist | admin/organization/membershipapplication/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0688 | django | URL | admin: | admin/organization/membershipapplication/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0689 | django | URL | admin:organization_membershipapplication_change | admin/organization/membershipapplication/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0690 | django | URL | admin:organization_membershipapplication_delete | admin/organization/membershipapplication/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0691 | django | URL | admin:organization_membershipapplication_history | admin/organization/membershipapplication/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0692 | django | URL | admin:organization_membershipapplication_add | admin/organization/membershipapplication/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0693 | django | URL | admin:organization_permission_changelist | admin/organization/permission/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0694 | django | URL | admin: | admin/organization/permission/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0695 | django | URL | admin:organization_permission_change | admin/organization/permission/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0696 | django | URL | admin:organization_permission_delete | admin/organization/permission/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0697 | django | URL | admin:organization_permission_history | admin/organization/permission/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0698 | django | URL | admin:organization_permission_add | admin/organization/permission/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0699 | django | URL | admin:organization_permissiongrant_changelist | admin/organization/permissiongrant/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0700 | django | URL | admin: | admin/organization/permissiongrant/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0701 | django | URL | admin:organization_permissiongrant_change | admin/organization/permissiongrant/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0702 | django | URL | admin:organization_permissiongrant_delete | admin/organization/permissiongrant/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0703 | django | URL | admin:organization_permissiongrant_history | admin/organization/permissiongrant/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0704 | django | URL | admin:organization_permissiongrant_add | admin/organization/permissiongrant/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0705 | django | URL | admin:organization_policyversion_changelist | admin/organization/policyversion/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0706 | django | URL | admin: | admin/organization/policyversion/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0707 | django | URL | admin:organization_policyversion_change | admin/organization/policyversion/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0708 | django | URL | admin:organization_policyversion_delete | admin/organization/policyversion/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0709 | django | URL | admin:organization_policyversion_history | admin/organization/policyversion/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0710 | django | URL | admin:organization_policyversion_add | admin/organization/policyversion/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0711 | django | URL | admin:organization_position_changelist | admin/organization/position/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0712 | django | URL | admin: | admin/organization/position/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0713 | django | URL | admin:organization_position_change | admin/organization/position/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0714 | django | URL | admin:organization_position_delete | admin/organization/position/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0715 | django | URL | admin:organization_position_history | admin/organization/position/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0716 | django | URL | admin:organization_position_add | admin/organization/position/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0717 | django | URL | admin:organization_resourceaccessrule_changelist | admin/organization/resourceaccessrule/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0718 | django | URL | admin: | admin/organization/resourceaccessrule/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0719 | django | URL | admin:organization_resourceaccessrule_change | admin/organization/resourceaccessrule/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0720 | django | URL | admin:organization_resourceaccessrule_delete | admin/organization/resourceaccessrule/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0721 | django | URL | admin:organization_resourceaccessrule_history | admin/organization/resourceaccessrule/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0722 | django | URL | admin:organization_resourceaccessrule_add | admin/organization/resourceaccessrule/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0723 | django | URL | admin:organization_skill_changelist | admin/organization/skill/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0724 | django | URL | admin: | admin/organization/skill/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0725 | django | URL | admin:organization_skill_change | admin/organization/skill/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0726 | django | URL | admin:organization_skill_delete | admin/organization/skill/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0727 | django | URL | admin:organization_skill_history | admin/organization/skill/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0728 | django | URL | admin:organization_skill_add | admin/organization/skill/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0729 | django | URL | admin:organization_skillcategory_changelist | admin/organization/skillcategory/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0730 | django | URL | admin: | admin/organization/skillcategory/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0731 | django | URL | admin:organization_skillcategory_change | admin/organization/skillcategory/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0732 | django | URL | admin:organization_skillcategory_delete | admin/organization/skillcategory/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0733 | django | URL | admin:organization_skillcategory_history | admin/organization/skillcategory/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0734 | django | URL | admin:organization_skillcategory_add | admin/organization/skillcategory/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0735 | django | URL | admin:organization_userskill_changelist | admin/organization/userskill/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0736 | django | URL | admin: | admin/organization/userskill/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0737 | django | URL | admin:organization_userskill_change | admin/organization/userskill/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0738 | django | URL | admin:organization_userskill_delete | admin/organization/userskill/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0739 | django | URL | admin:organization_userskill_history | admin/organization/userskill/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0740 | django | URL | admin:organization_userskill_add | admin/organization/userskill/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0741 | django | URL | admin:organizing_department_changelist | admin/organizing/department/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0742 | django | URL | admin: | admin/organizing/department/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0743 | django | URL | admin:organizing_department_change | admin/organizing/department/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0744 | django | URL | admin:organizing_department_delete | admin/organizing/department/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0745 | django | URL | admin:organizing_department_history | admin/organizing/department/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0746 | django | URL | admin:organizing_department_add | admin/organizing/department/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0747 | django | URL | admin:organizing_eventpostmortem_changelist | admin/organizing/eventpostmortem/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0748 | django | URL | admin: | admin/organizing/eventpostmortem/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0749 | django | URL | admin:organizing_eventpostmortem_change | admin/organizing/eventpostmortem/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0750 | django | URL | admin:organizing_eventpostmortem_delete | admin/organizing/eventpostmortem/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0751 | django | URL | admin:organizing_eventpostmortem_history | admin/organizing/eventpostmortem/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0752 | django | URL | admin:organizing_eventpostmortem_add | admin/organizing/eventpostmortem/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0753 | django | URL | admin:organizing_expense_changelist | admin/organizing/expense/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0754 | django | URL | admin: | admin/organizing/expense/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0755 | django | URL | admin:organizing_expense_change | admin/organizing/expense/<path:object_id>/change/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0756 | django | URL | admin:organizing_expense_delete | admin/organizing/expense/<path:object_id>/delete/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0757 | django | URL | admin:organizing_expense_history | admin/organizing/expense/<path:object_id>/history/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0758 | django | URL | admin:organizing_expense_add | admin/organizing/expense/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0759 | django | URL | admin:organizing_task_changelist | admin/organizing/task/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0760 | django | URL | admin: | admin/organizing/task/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0761 | django | URL | admin:organizing_task_change | admin/organizing/task/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0762 | django | URL | admin:organizing_task_delete | admin/organizing/task/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0763 | django | URL | admin:organizing_task_history | admin/organizing/task/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0764 | django | URL | admin:organizing_task_add | admin/organizing/task/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0765 | django | URL | admin:pages_clubofficer_changelist | admin/pages/clubofficer/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0766 | django | URL | admin: | admin/pages/clubofficer/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0767 | django | URL | admin:pages_clubofficer_change | admin/pages/clubofficer/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0768 | django | URL | admin:pages_clubofficer_delete | admin/pages/clubofficer/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0769 | django | URL | admin:pages_clubofficer_history | admin/pages/clubofficer/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0770 | django | URL | admin:pages_clubofficer_add | admin/pages/clubofficer/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0771 | django | URL | admin:password_change | admin/password_change/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. |
| F0772 | django | URL | admin:password_change_done | admin/password_change/done/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. |
| F0773 | django | URL | admin:programs_confidentialdocument_changelist | admin/programs/confidentialdocument/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0774 | django | URL | admin: | admin/programs/confidentialdocument/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0775 | django | URL | admin:programs_confidentialdocument_change | admin/programs/confidentialdocument/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0776 | django | URL | admin:programs_confidentialdocument_delete | admin/programs/confidentialdocument/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0777 | django | URL | admin:programs_confidentialdocument_history | admin/programs/confidentialdocument/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0778 | django | URL | admin:programs_confidentialdocument_add | admin/programs/confidentialdocument/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0779 | django | URL | admin:programs_departmentproposal_changelist | admin/programs/departmentproposal/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0780 | django | URL | admin: | admin/programs/departmentproposal/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0781 | django | URL | admin:programs_departmentproposal_change | admin/programs/departmentproposal/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0782 | django | URL | admin:programs_departmentproposal_delete | admin/programs/departmentproposal/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | Form xác định quan hệ bảo vệ hoặc quyền liên quan, bản ghi còn nguyên. |
| F0783 | django | URL | admin:programs_departmentproposal_history | admin/programs/departmentproposal/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0784 | django | URL | admin:programs_departmentproposal_add | admin/programs/departmentproposal/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0785 | django | URL | admin:programs_departmentshowcaseitem_changelist | admin/programs/departmentshowcaseitem/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0786 | django | URL | admin: | admin/programs/departmentshowcaseitem/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0787 | django | URL | admin:programs_departmentshowcaseitem_change | admin/programs/departmentshowcaseitem/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0788 | django | URL | admin:programs_departmentshowcaseitem_delete | admin/programs/departmentshowcaseitem/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0789 | django | URL | admin:programs_departmentshowcaseitem_history | admin/programs/departmentshowcaseitem/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0790 | django | URL | admin:programs_departmentshowcaseitem_add | admin/programs/departmentshowcaseitem/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0791 | django | URL | admin:programs_documentaccesslog_changelist | admin/programs/documentaccesslog/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0792 | django | URL | admin: | admin/programs/documentaccesslog/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0793 | django | URL | admin:programs_documentaccesslog_change | admin/programs/documentaccesslog/<path:object_id>/change/ | PASS | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0794 | django | URL | admin:programs_documentaccesslog_delete | admin/programs/documentaccesslog/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0795 | django | URL | admin:programs_documentaccesslog_history | admin/programs/documentaccesslog/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0796 | django | URL | admin:programs_documentaccesslog_add | admin/programs/documentaccesslog/add/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0797 | django | URL | admin:programs_documentaclentry_changelist | admin/programs/documentaclentry/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0798 | django | URL | admin: | admin/programs/documentaclentry/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0799 | django | URL | admin:programs_documentaclentry_change | admin/programs/documentaclentry/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0800 | django | URL | admin:programs_documentaclentry_delete | admin/programs/documentaclentry/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0801 | django | URL | admin:programs_documentaclentry_history | admin/programs/documentaclentry/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0802 | django | URL | admin:programs_documentaclentry_add | admin/programs/documentaclentry/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0803 | django | URL | admin:programs_documentcategory_changelist | admin/programs/documentcategory/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0804 | django | URL | admin: | admin/programs/documentcategory/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0805 | django | URL | admin:programs_documentcategory_change | admin/programs/documentcategory/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0806 | django | URL | admin:programs_documentcategory_delete | admin/programs/documentcategory/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0807 | django | URL | admin:programs_documentcategory_history | admin/programs/documentcategory/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0808 | django | URL | admin:programs_documentcategory_add | admin/programs/documentcategory/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0809 | django | URL | admin:programs_documentversion_changelist | admin/programs/documentversion/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0810 | django | URL | admin: | admin/programs/documentversion/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0811 | django | URL | admin:programs_documentversion_change | admin/programs/documentversion/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0812 | django | URL | admin:programs_documentversion_delete | admin/programs/documentversion/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0813 | django | URL | admin:programs_documentversion_history | admin/programs/documentversion/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0814 | django | URL | admin:programs_documentversion_add | admin/programs/documentversion/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0815 | django | URL | admin:programs_practiceparticipant_changelist | admin/programs/practiceparticipant/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0816 | django | URL | admin: | admin/programs/practiceparticipant/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0817 | django | URL | admin:programs_practiceparticipant_change | admin/programs/practiceparticipant/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0818 | django | URL | admin:programs_practiceparticipant_delete | admin/programs/practiceparticipant/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0819 | django | URL | admin:programs_practiceparticipant_history | admin/programs/practiceparticipant/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0820 | django | URL | admin:programs_practiceparticipant_add | admin/programs/practiceparticipant/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0821 | django | URL | admin:programs_practicesession_changelist | admin/programs/practicesession/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0822 | django | URL | admin: | admin/programs/practicesession/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0823 | django | URL | admin:programs_practicesession_change | admin/programs/practicesession/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0824 | django | URL | admin:programs_practicesession_delete | admin/programs/practicesession/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0825 | django | URL | admin:programs_practicesession_history | admin/programs/practicesession/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0826 | django | URL | admin:programs_practicesession_add | admin/programs/practicesession/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0827 | django | URL | admin:programs_proposalcomment_changelist | admin/programs/proposalcomment/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0828 | django | URL | admin: | admin/programs/proposalcomment/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0829 | django | URL | admin:programs_proposalcomment_change | admin/programs/proposalcomment/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0830 | django | URL | admin:programs_proposalcomment_delete | admin/programs/proposalcomment/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0831 | django | URL | admin:programs_proposalcomment_history | admin/programs/proposalcomment/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0832 | django | URL | admin:programs_proposalcomment_add | admin/programs/proposalcomment/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0833 | django | URL | admin:programs_proposalreview_changelist | admin/programs/proposalreview/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0834 | django | URL | admin: | admin/programs/proposalreview/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0835 | django | URL | admin:programs_proposalreview_change | admin/programs/proposalreview/<path:object_id>/change/ | PASS | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0836 | django | URL | admin:programs_proposalreview_delete | admin/programs/proposalreview/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | READ_ONLY: ModelAdmin từ chối cả tài khoản QA admin, POST bị chặn, số dòng giữ nguyên. |
| F0837 | django | URL | admin:programs_proposalreview_history | admin/programs/proposalreview/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0838 | django | URL | admin:programs_proposalreview_add | admin/programs/proposalreview/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0839 | django | URL | admin:programs_trainingcourse_changelist | admin/programs/trainingcourse/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0840 | django | URL | admin: | admin/programs/trainingcourse/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0841 | django | URL | admin:programs_trainingcourse_change | admin/programs/trainingcourse/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0842 | django | URL | admin:programs_trainingcourse_delete | admin/programs/trainingcourse/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0843 | django | URL | admin:programs_trainingcourse_history | admin/programs/trainingcourse/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0844 | django | URL | admin:programs_trainingcourse_add | admin/programs/trainingcourse/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0845 | django | URL | admin:programs_trainingenrollment_changelist | admin/programs/trainingenrollment/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0846 | django | URL | admin: | admin/programs/trainingenrollment/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0847 | django | URL | admin:programs_trainingenrollment_change | admin/programs/trainingenrollment/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0848 | django | URL | admin:programs_trainingenrollment_delete | admin/programs/trainingenrollment/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0849 | django | URL | admin:programs_trainingenrollment_history | admin/programs/trainingenrollment/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0850 | django | URL | admin:programs_trainingenrollment_add | admin/programs/trainingenrollment/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0851 | django | URL | admin:public_portal_contactsubmission_changelist | admin/public_portal/contactsubmission/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0852 | django | URL | admin: | admin/public_portal/contactsubmission/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0853 | django | URL | admin:public_portal_contactsubmission_change | admin/public_portal/contactsubmission/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0854 | django | URL | admin:public_portal_contactsubmission_delete | admin/public_portal/contactsubmission/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0855 | django | URL | admin:public_portal_contactsubmission_history | admin/public_portal/contactsubmission/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0856 | django | URL | admin:public_portal_contactsubmission_add | admin/public_portal/contactsubmission/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0857 | django | URL | admin:view_on_site | admin/r/<path:content_type_id>/<path:object_id>/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0858 | django | URL | admin:recruitment_application_changelist | admin/recruitment/application/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0859 | django | URL | admin: | admin/recruitment/application/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0860 | django | URL | admin:recruitment_application_change | admin/recruitment/application/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0861 | django | URL | admin:recruitment_application_delete | admin/recruitment/application/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0862 | django | URL | admin:recruitment_application_history | admin/recruitment/application/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0863 | django | URL | admin:recruitment_application_add | admin/recruitment/application/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0864 | django | URL | admin:recruitment_recruitmentround_changelist | admin/recruitment/recruitmentround/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0865 | django | URL | admin: | admin/recruitment/recruitmentround/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0866 | django | URL | admin:recruitment_recruitmentround_change | admin/recruitment/recruitmentround/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0867 | django | URL | admin:recruitment_recruitmentround_delete | admin/recruitment/recruitmentround/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0868 | django | URL | admin:recruitment_recruitmentround_history | admin/recruitment/recruitmentround/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0869 | django | URL | admin:recruitment_recruitmentround_add | admin/recruitment/recruitmentround/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0870 | django | URL | admin:registrations_ticket_changelist | admin/registrations/ticket/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0871 | django | URL | admin: | admin/registrations/ticket/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0872 | django | URL | admin:registrations_ticket_change | admin/registrations/ticket/<path:object_id>/change/ | PASS | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0873 | django | URL | admin:registrations_ticket_delete | admin/registrations/ticket/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0874 | django | URL | admin:registrations_ticket_history | admin/registrations/ticket/<path:object_id>/history/ | PASS | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0875 | django | URL | admin:registrations_ticket_add | admin/registrations/ticket/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0876 | django | URL | admin:registrations_tickettransfer_changelist | admin/registrations/tickettransfer/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0877 | django | URL | admin: | admin/registrations/tickettransfer/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0878 | django | URL | admin:registrations_tickettransfer_change | admin/registrations/tickettransfer/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0879 | django | URL | admin:registrations_tickettransfer_delete | admin/registrations/tickettransfer/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0880 | django | URL | admin:registrations_tickettransfer_history | admin/registrations/tickettransfer/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0881 | django | URL | admin:registrations_tickettransfer_add | admin/registrations/tickettransfer/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0882 | django | URL | admin:registrations_waitlistentry_changelist | admin/registrations/waitlistentry/ | PASS | PASS | Admin QA | GET danh sách đúng model và tổng số dòng |
| F0883 | django | URL | admin: | admin/registrations/waitlistentry/<path:object_id>/ | NOT TESTED | PASS | Admin QA | Chuyển đến đúng URL change và hiển thị đối tượng hoặc thông báo chưa có đối tượng. |
| F0884 | django | URL | admin:registrations_waitlistentry_change | admin/registrations/waitlistentry/<path:object_id>/change/ | NOT TESTED | PASS | Admin QA | GET form gắn đúng khóa đối tượng |
| F0885 | django | URL | admin:registrations_waitlistentry_delete | admin/registrations/waitlistentry/<path:object_id>/delete/ | NOT TESTED | PASS | Admin QA | POST xác nhận xóa trên QA, kiểm khóa đối tượng mất và các khóa cùng bảng còn nguyên. Rollback. |
| F0886 | django | URL | admin:registrations_waitlistentry_history | admin/registrations/waitlistentry/<path:object_id>/history/ | NOT TESTED | PASS | Admin QA | GET lịch sử của đúng đối tượng |
| F0887 | django | URL | admin:registrations_waitlistentry_add | admin/registrations/waitlistentry/add/ | PASS | PASS | Admin QA | GET đúng form thêm mới và model |
| F0888 | events | URL | events:certificate | chungnhan/<int:pk>/ | PASS | PASS | Fixture Django | GET 200 · events/test_features.py:219 · assertion trên body/form |
| F0889 | events | URL | events:cert_verify | chungnhan/xacthuc/<str:code>/<str:token>/ | PASS | PASS | Fixture Django | GET 200 · events/test_features.py:234 · assertion trên body/form |
| F0890 | organizing | URL | organizing:claim | congviec/<int:pk>/nhan/ | NOT TESTED | PASS | Fixture Django | POST 302 · organizing/test_departments.py:119 · assertion trên trạng thái CSDL |
| F0891 | organizing | URL | organizing:update | congviec/<int:pk>/sua/ | PASS | PASS | Fixture MySQL QA | GET biểu mẫu TaskForm có CSRF và trường nhập thực tế trong HTML. |
| F0892 | organizing | URL | organizing:set_status | congviec/<int:pk>/trangthai/ | PASS | PASS | Fixture Django | POST 200 · organizing/tests.py:102 · assertion trên trạng thái CSDL |
| F0893 | organizing | URL | organizing:delete | congviec/<int:pk>/xoa/ | NOT TESTED | PASS | Fixture Django | POST 302 · organizing/test_assign.py:110 · assertion trên trạng thái CSDL |
| F0894 | organizing | URL | organizing:department_list | congviec/ban/ | PASS | PASS | Fixture Django | GET 200 · organizing/test_departments.py:79 · assertion trên body/form |
| F0895 | organizing | URL | organizing:department_detail | congviec/ban/<slug:slug>/ | PASS | PASS | Fixture Django | GET 200 · organizing/test_departments.py:67 · assertion trên body/form |
| F0896 | organizing | URL | organizing:department_update | congviec/ban/<slug:slug>/sua/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0897 | organizing | URL | organizing:department_delete | congviec/ban/<slug:slug>/xoa/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0898 | organizing | URL | organizing:department_create | congviec/ban/tao/ | PASS | PASS | Fixture Django | POST 302 · organizing/test_departments.py:95 · assertion trên trạng thái CSDL |
| F0899 | organizing | URL | organizing:assign | congviec/giao-viec/ | PASS | PASS | Fixture Django | POST 302 · organizing/test_assign.py:43 · assertion trên trạng thái CSDL |
| F0900 | organizing | URL | organizing:expense_receipt | congviec/khoanchi/<int:pk>/hoadon/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0901 | organizing | URL | organizing:expense_update | congviec/khoanchi/<int:pk>/sua/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0902 | organizing | URL | organizing:expense_delete | congviec/khoanchi/<int:pk>/xoa/ | NOT TESTED | PASS | Fixture Django | POST 302 · events/test_features.py:292 · assertion trên trạng thái CSDL |
| F0903 | organizing | URL | organizing:private_vault_receipt | congviec/private-vault/<path:rel_path> | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0904 | organizing | URL | organizing:board | congviec/sukien/<int:event_id>/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · events.Event |
| F0905 | organizing | URL | organizing:ai_suggest | congviec/sukien/<int:event_id>/ai/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · events.Event |
| F0906 | organizing | URL | organizing:report | congviec/sukien/<int:event_id>/baocao/ | PASS | PASS | Fixture Django | GET 200 · organizing/test_report.py:131 · assertion trên body/form |
| F0907 | organizing | URL | organizing:report_markdown | congviec/sukien/<int:event_id>/baocao/markdown/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0908 | organizing | URL | organizing:report_generate | congviec/sukien/<int:event_id>/baocao/tao/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0909 | organizing | URL | organizing:budget | congviec/sukien/<int:event_id>/ngansach/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · events.Event |
| F0910 | organizing | URL | organizing:budget_csv | congviec/sukien/<int:event_id>/ngansach/csv/ | PASS | PASS | Fixture Django | GET 200 · events/test_features.py:294 · assertion trên body/form |
| F0911 | organizing | URL | organizing:expense_create | congviec/sukien/<int:event_id>/ngansach/them/ | PASS | PASS | Fixture MySQL QA | GET biểu mẫu ExpenseForm có CSRF và trường nhập thực tế trong HTML. |
| F0912 | organizing | URL | organizing:create | congviec/sukien/<int:event_id>/tao/ | NOT TESTED | PASS | Fixture MySQL QA | GET biểu mẫu TaskForm có CSRF và trường nhập thực tế trong HTML. |
| F0913 | organizing | URL | organizing:my_tasks | congviec/viec-cua-toi/ | PASS | PASS | Fixture Django | GET 200 · organizing/test_assign.py:86 · assertion trên body/form |
| F0914 | pages | URL | pages:for_organizers | danh-cho-ban-to-chuc/ | PASS | PASS | Fixture Django | GET 200 · pages/tests.py:95 · assertion trên body/form |
| F0915 | pages | URL | pages:for_members | danh-cho-thanh-vien/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. Có trace, thiếu assertion gắn riêng route. |
| F0916 | pages | URL | pages:design_system | dev/design-system/ | PASS | PASS | Fixture Django | GET 200 · pages/test_design_system.py:65 · assertion trên body/form |
| F0917 | pages | URL | pages:nhip_showcase | dev/kmg-nhip/ | PASS | PASS | Fixture Django | GET 200 · pages/test_nhip.py:29 · assertion trên body/form |
| F0918 | pages | URL | pages:about | gioi-thieu/ | PASS | PASS | Fixture Django | GET 200 · pages/tests.py:102 · assertion trên body/form |
| F0919 | core | URL | health | health/ | PASS | PASS | Fixture Django | GET 200 · core/test_health.py:12 · assertion trên body/form |
| F0920 | events | URL | events:calendar | lich/ | PASS | PASS | Fixture Django | GET 200 · events/test_features.py:189 · assertion trên body/form |
| F0921 | events | URL | events:tt_delete | loaive/<int:pk>/xoa/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0922 | notifications | URL | pwa_manifest | manifest.webmanifest | PASS | PASS | Fixture Django | GET 200 · operations/test_phase2_operations.py:554 · assertion trên body/form |
| F0923 | feedback | URL | feedback:send | phanhoi/gui/<int:event_id>/ | PASS | PASS | Fixture Django | POST 302 · core/test_quality.py:182 · assertion trên trạng thái CSDL |
| F0924 | feedback | URL | feedback:list | phanhoi/sukien/<int:event_id>/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · events.Event |
| F0925 | feedback | URL | feedback:ai_summarize | phanhoi/sukien/<int:event_id>/ai/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0926 | public_portal | URL | public_portal:home | portal/ | PASS | PASS | Fixture Django | GET 200 · core/test_internal_api_access.py:146 · assertion trên body/form |
| F0927 | events | URL | events:list | sukien/ | PASS | PASS | Fixture MySQL QA | GET danh sách có giá trị của đối tượng ORM hiển thị trong HTML · events.Event |
| F0928 | events | URL | events:detail | sukien/<int:pk>/ | PASS | PASS | Fixture Django | GET 200 · core/test_once.py:69 · assertion trên body/form |
| F0929 | events | URL | events:ics | sukien/<int:pk>/lich.ics | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0930 | events | URL | events:tt_create | sukien/<int:pk>/loaive/them/ | NOT TESTED | PASS | Fixture MySQL QA | GET biểu mẫu TicketTypeForm có CSRF và trường nhập thực tế trong HTML. |
| F0931 | events | URL | events:update | sukien/<int:pk>/sua/ | PASS | PASS | Fixture MySQL QA | GET biểu mẫu EventForm có CSRF và trường nhập thực tế trong HTML. |
| F0932 | events | URL | events:set_status | sukien/<int:pk>/trangthai/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0933 | events | URL | events:media_ai | sukien/<int:pk>/truyenthong/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · events.Event |
| F0934 | events | URL | events:create | sukien/tao/ | PASS | PASS | Fixture MySQL QA | GET biểu mẫu EventForm có CSRF và trường nhập thực tế trong HTML. |
| F0935 | notifications | URL | pwa_service_worker | sw.js | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. Có trace, thiếu assertion gắn riêng route. |
| F0936 | accounts | URL | accounts:register | taikhoan/dangky/ | PASS | PASS | Fixture Django | POST 302 · accounts/test_affiliation.py:54 · assertion trên trạng thái CSDL |
| F0937 | accounts | URL | accounts:login | taikhoan/dangnhap/ | PASS | PASS | Fixture Django | GET 200 · pages/test_nhip.py:36 · assertion trên body/form |
| F0938 | accounts | URL | accounts:logout | taikhoan/dangxuat/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0939 | accounts | URL | accounts:password_reset_confirm | taikhoan/datlai/<uidb64>/<token>/ | PASS | PASS | Fixture Django | GET 200 · accounts/test_password_reset.py:71 · assertion trên body/form |
| F0940 | django | URL | accounts:password_reset_complete | taikhoan/datlai/xong/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. Có trace, thiếu assertion gắn riêng route. |
| F0941 | accounts | URL | accounts:password_change | taikhoan/doimatkhau/ | PASS | PASS | Fixture MySQL QA | GET biểu mẫu PasswordChangeForm có CSRF và trường nhập thực tế trong HTML. |
| F0942 | accounts | URL | accounts:profile | taikhoan/hoso/ | PASS | PASS | Fixture Django | GET 200 · events/test_features.py:252 · assertion trên body/form |
| F0943 | accounts | URL | accounts:audit_log | taikhoan/nhatky/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. |
| F0944 | accounts | URL | accounts:user_list | taikhoan/quanly/ | PASS | PASS | Fixture MySQL QA | GET danh sách có giá trị của đối tượng ORM hiển thị trong HTML · accounts.User |
| F0945 | accounts | URL | accounts:user_lock | taikhoan/quanly/<int:pk>/khoa/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0946 | accounts | URL | accounts:user_assign_leadership | taikhoan/quanly/<int:pk>/lanh-dao/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0947 | accounts | URL | accounts:user_end_leadership | taikhoan/quanly/<int:pk>/nhiem-ky/<int:appt_pk>/ket-thuc/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0948 | accounts | URL | accounts:user_role | taikhoan/quanly/<int:pk>/role/ | NOT TESTED | PASS | Fixture MySQL QA | GET biểu mẫu RoleForm có CSRF và trường nhập thực tế trong HTML. |
| F0949 | accounts | URL | accounts:password_reset | taikhoan/quenmatkhau/ | PASS | PASS | Fixture MySQL QA | GET biểu mẫu AppPasswordResetForm có CSRF và trường nhập thực tế trong HTML. |
| F0950 | django | URL | accounts:password_reset_done | taikhoan/quenmatkhau/dagui/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200. Có trace, thiếu assertion gắn riêng route. |
| F0951 | accounts | URL | accounts:sessions | taikhoan/thietbi/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302. |
| F0952 | accounts | URL | accounts:session_revoke | taikhoan/thietbi/<int:pk>/thuhoi/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0953 | accounts | URL | accounts:session_revoke_others | taikhoan/thietbi/thuhoi-khac/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. |
| F0954 | accounts | URL | accounts:membership_status | taikhoan/trang-thai/ | PASS | PASS | Fixture Django | GET 200 · finance/test_phase5_finance.py:269 · assertion trên body/form |
| F0955 | accounts | URL | accounts:resend_verify_email | taikhoan/xacminh-email-lai/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. |
| F0956 | accounts | URL | accounts:verify_email | taikhoan/xacminh-email/<str:token>/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0957 | accounts | URL | accounts:verify_otp | taikhoan/xacminh-otp/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302. |
| F0958 | accounts | URL | accounts:resend_otp | taikhoan/xacminh-otp/gui-lai/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0959 | accounts | URL | accounts:verify_email | taikhoan/xacminh/ | PASS | PASS | Fixture Django | GET 200 và assertion trong accounts.test_otp.VerifyViewTests.test_page_renders |
| F0960 | notifications | URL | notifications:list | thongbao/ | PASS | PASS | Fixture Django | GET 200 · notifications/test_views.py:24 · assertion trên body/form |
| F0961 | notifications | URL | notifications:open | thongbao/<int:pk>/mo/ | NOT TESTED | PASS | Fixture Django | POST 302 · notifications/test_views.py:45 · assertion trên trạng thái CSDL |
| F0962 | notifications | URL | notifications:update_preferences | thongbao/cai-dat/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0963 | notifications | URL | notifications:read_all | thongbao/doc-het/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0964 | events | URL | events:dashboard | thongke/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F0965 | pages | URL | pages:dashboard | tong-quan/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F0966 | aiassist | URL | aiassist:chat | troly/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F0967 | aiassist | URL | aiassist:chat_feedback_api | troly/danh-gia/ | PASS | PASS | Fixture Django | POST 200 · aiassist/test_llmops.py:106 · assertion trên trạng thái CSDL |
| F0968 | aiassist | URL | aiassist:music_profile_api | troly/ho-so-nhac/ | PASS | PASS | Fixture Django | DELETE 200 · aiassist/test_ai_consolidation.py:107 · assertion trên trạng thái CSDL |
| F0969 | aiassist | URL | aiassist:chat_api | troly/hoi/ | PASS | PASS | Fixture Django | POST 200 · aiassist/test_safety.py:108 · assertion trên trạng thái CSDL |
| F0970 | aiassist | URL | aiassist:studio | troly/huan-luyen/ | PASS | PASS | Fixture MySQL QA | GET danh sách có giá trị của đối tượng ORM hiển thị trong HTML · aiassist.ClubKnowledge |
| F0971 | aiassist | URL | aiassist:studio_run_pipeline | troly/huan-luyen/chay-pipeline/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F0972 | aiassist | URL | aiassist:studio_eval | troly/huan-luyen/kiem-dinh/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0973 | aiassist | URL | aiassist:research_datasets | troly/huan-luyen/music-coach/datasets/ | PASS | PASS | Fixture Django | POST 302 · aiassist/music_coach/research/test_studio.py:193 · assertion trên trạng thái CSDL |
| F0974 | aiassist | URL | aiassist:research_dataset | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/ | PASS | PASS | Fixture Django | POST 200 và assertion trong aiassist.music_coach.research.test_studio.StudioResearchTests.test_batch_validation_and_duplicate_rejection |
| F0975 | aiassist | URL | aiassist:research_export | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/export/<str:format>/ | PASS | PASS | Fixture Django | GET 200 · aiassist/music_coach/research/test_studio.py:258 · assertion trên body/form |
| F0976 | aiassist | URL | aiassist:research_annotation | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/ | PASS | PASS | Fixture Django | POST 302 · aiassist/music_coach/research/test_studio.py:243 · assertion trên trạng thái CSDL |
| F0977 | aiassist | URL | aiassist:research_photo | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/file/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0978 | aiassist | URL | aiassist:research_suggest | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/suggest/ | PASS | PASS | Fixture Django | POST 200 · aiassist/music_coach/research/test_v031.py:111 · assertion trên trạng thái CSDL |
| F0979 | aiassist | URL | aiassist:research_debug | troly/huan-luyen/music-coach/debug/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302,403,404. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0980 | aiassist | URL | aiassist:research_debug_api | troly/huan-luyen/music-coach/debug/analyze/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302,403,404. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0981 | aiassist | URL | aiassist:research_demo | troly/huan-luyen/music-coach/demo/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302,403,404. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0982 | aiassist | URL | aiassist:research_demo_audio | troly/huan-luyen/music-coach/demo/audio/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302,403,404. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0983 | aiassist | URL | aiassist:research_demo_photo | troly/huan-luyen/music-coach/demo/photo/<str:photo_id>/ | PASS | PASS | Fixture Django | GET 200 · aiassist/music_coach/research/test_demo.py:45 · assertion trên body/form |
| F0984 | aiassist | URL | aiassist:research_synthetic | troly/huan-luyen/music-coach/demo/synthetic/ | PASS | PASS | Fixture Django | GET 200 và assertion trong aiassist.music_coach.research.test_synthetic.SyntheticDashboardTests.test_research_checks_access_and_disables_in_production |
| F0985 | aiassist | URL | aiassist:research_synthetic_asset | troly/huan-luyen/music-coach/demo/synthetic/<slug:group>/<slug:sample_id>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0986 | aiassist | URL | aiassist:research_experiments | troly/huan-luyen/music-coach/experiments/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302,403,404. Research flag tắt trên HTTP QA mặc định. |
| F0987 | aiassist | URL | aiassist:research_run_export | troly/huan-luyen/music-coach/experiments/<int:run_id>/<str:format>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. Research flag tắt trên HTTP QA mặc định. |
| F0988 | aiassist | URL | aiassist:studio_eval_export | troly/huan-luyen/xuat-eval/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F0989 | aiassist | URL | aiassist:studio_export | troly/huan-luyen/xuat-jsonl/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F0990 | aiassist | URL | aiassist:music_coach | troly/music-coach/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F0991 | aiassist | URL | aiassist:music_coach_analyze | troly/music-coach/phan-tich/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 405. Có trace, thiếu assertion gắn riêng route. |
| F0992 | aiassist | URL | aiassist:chat_stream_api | troly/stream/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F0993 | recruitment | URL | recruitment:home | tuyen-thanh-vien/ | PASS | PASS | Fixture Django | GET 200 · accounts/test_affiliation.py:121 · assertion trên body/form |
| F0994 | recruitment | URL | recruitment:my_application | tuyen-thanh-vien/don-cua-toi/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302. Có trace, thiếu assertion gắn riêng route. |
| F0995 | recruitment | URL | recruitment:withdraw | tuyen-thanh-vien/don/<int:pk>/rut/ | PASS | PASS | Ứng viên | recruitment.tests.ApplyTests.test_withdraw · đối chiếu trạng thái DB sau POST |
| F0996 | recruitment | URL | recruitment:round_update | tuyen-thanh-vien/dot/<int:pk>/sua/ | NOT TESTED | PASS | Fixture MySQL QA | GET biểu mẫu RoundForm có CSRF và trường nhập thực tế trong HTML. |
| F0997 | recruitment | URL | recruitment:round_create | tuyen-thanh-vien/dot/tao/ | PASS | PASS | Fixture Django | POST 200 và assertion trong recruitment.tests.ReviewTests.test_only_lead_opens_rounds |
| F0998 | recruitment | URL | recruitment:review_list | tuyen-thanh-vien/duyet/ | PASS | PASS | Fixture MySQL QA | GET danh sách có giá trị của đối tượng ORM hiển thị trong HTML · recruitment.RecruitmentRound |
| F0999 | recruitment | URL | recruitment:review_detail | tuyen-thanh-vien/duyet/<int:pk>/ | PASS | PASS | Lãnh đạo | recruitment.tests.ReviewTests.test_review_via_view · đối chiếu trạng thái DB sau POST |
| F1000 | recruitment | URL | recruitment:apply | tuyen-thanh-vien/nop-don/ | PASS | PASS | Fixture Django | POST 200 và assertion trong recruitment.tests.ApplyTests.test_department_must_be_open_in_round |
| F1001 | registrations | URL | registrations:transfer | ve/<int:pk>/chuyen/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1002 | registrations | URL | registrations:cancel | ve/<int:pk>/huy/ | PASS | PASS | Chủ vé | registrations.test_v731_flows.TicketFlowTests.test_waitlist_leave_before_owner_cancels · đối chiếu trạng thái DB sau POST |
| F1003 | registrations | URL | registrations:print | ve/<int:pk>/in/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1004 | registrations | URL | registrations:checkin | ve/checkin/<int:event_id>/ | PASS | PASS | Fixture Django | GET 200 và assertion trong registrations.test_features.CheckinProgressTests.test_checkin_page_renders |
| F1005 | registrations | URL | registrations:checkin_scan | ve/checkin/<int:event_id>/quet/ | PASS | PASS | Fixture Django | POST 200 · core/test_uat_e2e.py:242 · assertion trên trạng thái CSDL |
| F1006 | registrations | URL | registrations:checkin_progress | ve/checkin/<int:event_id>/tiendo/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1007 | registrations | URL | registrations:waitlist_leave | ve/cho/<int:pk>/roi/ | PASS | PASS | Người chờ | registrations.test_v731_flows.TicketFlowTests.test_waitlist_leave_before_owner_cancels · đối chiếu trạng thái DB sau POST |
| F1008 | registrations | URL | registrations:waitlist_join | ve/cho/<int:ticket_type_id>/ | PASS | PASS | Người chờ | registrations.test_v731_flows.TicketFlowTests.test_waitlist_leave_before_owner_cancels · đối chiếu trạng thái DB sau POST |
| F1009 | registrations | URL | registrations:my_tickets | ve/cua-toi/ | PASS | PASS | Fixture Django | GET 200 · registrations/test_transfer.py:172 · assertion trên body/form |
| F1010 | registrations | URL | registrations:book | ve/dangky/<int:event_id>/ | PASS | PASS | Thành viên | registrations.test_v731_flows.TicketFlowTests.test_payment_then_two_scans · đối chiếu trạng thái DB sau POST |
| F1011 | registrations | URL | registrations:participants | ve/thamgia/<int:event_id>/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · events.Event |
| F1012 | registrations | URL | registrations:participants_csv | ve/thamgia/<int:event_id>/csv/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1013 | registrations | URL | registrations:payment_list | ve/thanhtoan/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1014 | registrations | URL | registrations:payment_confirm | ve/thanhtoan/<int:pk>/xacnhan/ | PASS | PASS | Ban tổ chức | registrations.test_v731_flows.TicketFlowTests.test_payment_then_two_scans · đối chiếu trạng thái DB sau POST |
| F1015 | registrations | URL | registrations:payment_confirm_booking | ve/thanhtoan/nhom/<str:ref>/xacnhan/ | PASS | PASS | Fixture Django | POST 200 và assertion trong registrations.test_features.BookingRefTests.test_payment_confirmation_json_reports_only_saved_booking |
| F1016 | registrations | URL | registrations:sepay_webhook | ve/thanhtoan/webhook/sepay/ | PASS | PASS | Fixture Django | POST 200 · core/test_phase7_mysql_readiness.py:338 · assertion trên trạng thái CSDL |
| F1017 | organization | URL | organization:workspace_home | workspace/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F1018 | organization | URL | organization:department_detail | workspace/ban/<slug:slug>/ | PASS | PASS | Fixture Django | GET 200 · operations/test_phase2_operations.py:626 · assertion trên body/form |
| F1019 | organization | URL | organization:department_appoint_deputy | workspace/ban/<slug:slug>/bo-nhiem-pho-ban/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F1020 | programs | URL | programs:department_add_showcase | workspace/ban/<slug:slug>/showcase/them/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1021 | organization | URL | organization:department_screen_application | workspace/ban/<slug:slug>/so-duyet-don/<int:pk>/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F1022 | organization | URL | organization:department_grant_bundle | workspace/ban/<slug:slug>/uy-quyen/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F1023 | organization | URL | organization:department_verify_skill | workspace/ban/<slug:slug>/xac-minh-skill/<int:pk>/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. |
| F1024 | operations | URL | operations:task_list | workspace/cong-viec/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1025 | operations | URL | operations:task_detail | workspace/cong-viec/<int:pk>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1026 | operations | URL | operations:download_submission | workspace/cong-viec/tep-nop/<int:submission_id>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1027 | evaluations | URL | evaluations:hub | workspace/danh-gia/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. |
| F1028 | evaluations | URL | evaluations:detail | workspace/danh-gia/<int:pk>/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1029 | evaluations | URL | evaluations:draft_new | workspace/danh-gia/soan-moi/ | NOT TESTED | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 302,403,404. Có trace, thiếu assertion gắn riêng route. |
| F1030 | programs | URL | programs:training_practice_hub | workspace/dao-tao/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F1031 | programs | URL | programs:proposal_hub | workspace/de-xuat/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1032 | programs | URL | programs:proposal_detail | workspace/de-xuat/<int:pk>/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · programs.DepartmentProposal |
| F1033 | organization | URL | organization:advisor_overview | workspace/giam-sat/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F1034 | operations | URL | operations:discipline_center | workspace/ky-luat/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1035 | social | URL | social:feed | workspace/mang-xa-hoi/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1036 | social | URL | social:post_detail | workspace/mang-xa-hoi/bai/<int:pk>/ | PASS | PASS | Fixture Django | GET 200 · social/test_phase4_social.py:382 · assertion trên body/form |
| F1037 | social | URL | social:attachment_download | workspace/mang-xa-hoi/tep/<int:pk>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1038 | social | URL | social:music_hub | workspace/nhac/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1039 | social | URL | social:playlist_detail | workspace/nhac/playlist/<int:pk>/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · social.MusicPlaylist |
| F1040 | evaluations | URL | evaluations:analytics | workspace/phan-tich/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1041 | evaluations | URL | evaluations:analytics_csv | workspace/phan-tich/bao-cao.csv | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1042 | organization | URL | organization:governance_center | workspace/quan-tri/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F1043 | operations | URL | operations:event_hub | workspace/su-kien/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1044 | operations | URL | operations:event_detail | workspace/su-kien/<int:pk>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1045 | finance | URL | finance:hub | workspace/tai-chinh/ | PASS | PASS | Fixture Django | POST 302 · finance/test_phase6_coverage.py:45 · assertion trên trạng thái CSDL |
| F1046 | finance | URL | finance:transaction_detail | workspace/tai-chinh/phieu/<int:pk>/ | PASS | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · finance.FinancialTransaction |
| F1047 | finance | URL | finance:transaction_receipt | workspace/tai-chinh/phieu/<int:pk>/chung-tu/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1048 | finance | URL | finance:ledger_csv | workspace/tai-chinh/so-cai.csv | PASS | PASS | Fixture Django | GET 200 · finance/test_phase6_coverage.py:102 · assertion trên body/form |
| F1049 | programs | URL | programs:document_vault | workspace/tai-lieu/ | PASS | PASS | Fixture Django | GET 200 · programs/test_phase3_programs.py:911 · assertion trên body/form |
| F1050 | programs | URL | programs:document_detail | workspace/tai-lieu/<int:pk>/ | NOT TESTED | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · programs.ConfidentialDocument |
| F1051 | programs | URL | programs:document_download | workspace/tai-lieu/<int:pk>/tai-xuong/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1052 | organization | URL | organization:member_lifecycle | workspace/thanh-vien/<int:user_id>/lich-su/ | NOT TESTED | PASS | Fixture MySQL QA | GET hiển thị đúng thuộc tính của đối tượng có khóa từ URL · accounts.User |
| F1053 | social | URL | social:messaging_inbox | workspace/tin-nhan/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
| F1054 | social | URL | social:conversation_detail | workspace/tin-nhan/<int:pk>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1055 | social | URL | social:abuse_reports | workspace/tin-nhan/bao-cao/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Smoke HTTP 200,302,403. Có trace, thiếu assertion gắn riêng route. |
| F1056 | social | URL | social:chat_sync | workspace/tin-nhan/dong-bo/ | PASS | PASS | Thành viên | Quyền, phân trang tới 1000 tin và nonce trong suite MySQL QA. |
| F1057 | social | URL | social:chat_attachment_download | workspace/tin-nhan/tep/<int:pk>/ | PASS | NOT TESTED | — | Thiếu ca xác minh nghiệp vụ cho phương thức/đối tượng. Có trace, thiếu assertion gắn riêng route. |
| F1058 | organization | URL | organization:apply_membership | workspace/ung-tuyen/ | PASS | PASS | Theo luồng Playwright | Luồng desktop/mobile và assertion chức năng trong browser. |
