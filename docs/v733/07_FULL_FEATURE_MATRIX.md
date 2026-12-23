# Ma trận 730 URL/API

So sánh trực tiếp resolver settings_test với tên và pattern của [V7.3.2](../v732/15_FULL_REGRESSION_MATRIX.md), khớp cả 730 mục sau giải mã ký tự phân cách trong regex. 641 URL, 89 API. Không phát hiện route bị mất. F0419 chỉ khai báo khi DEBUG, QA phục vụ media qua middleware.

Trong 145 mục thiếu bằng chứng ban đầu, bổ sung 108 mục. Cộng 584 mục có bằng chứng cũ thành 692/729. Còn 37 NOT TESTED và 1 NOT APPLICABLE. Cột V7.3.2 xác định đủ 145 ID ban đầu. VERIFIED chỉ xác nhận hành vi nêu ở cột cuối. Kế thừa nghĩa là chưa tính là kiểm tra mới. Không suy rộng thành đủ mọi phương thức, trình duyệt và vai trò.

Hai kịch bản deployment/v733/route_qa.py và page_qa.py được chạy bằng Python với assertions, settings_v733_mysql_qa, profile qa và KMG_QA_PROOF trỏ ra ngoài Git. Kết quả 57 và 33 mục. Ba mục lặp baseline. Kiểm tra API theo phạm vi dùng khách và bảy vai trò từ tài khoản ngoài đến quản trị. Ca ghi thử trong giao dịch được rollback. Các dòng còn lại ghi file test riêng của suite MySQL. Các chức năng research chỉ mở trong cấu hình test. Chưa thử trên PROD.

**ID còn thiếu** F0001, F0006, F0008, F0016, F0022, F0026, F0027, F0030, F0031, F0042, F0048, F0062, F0067, F0068, F0071, F0074, F0075, F0086, F0089, F0460, F0896, F0897, F0901, F0903, F0907, F0908, F0925, F0946, F0947, F0971, F0986, F1019, F1020, F1021, F1022, F1023, F1029.

| ID | Module | Loại | Tên | Pattern | V7.3.2 | V7.3.3 | Phạm vi bằng chứng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0001 | organization | API | api_v1:admin_assign_leadership | api/v1/admin/leadership/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0002 | evaluations | API | api_v1:analytics_export_csv | api/v1/analytics/export/ | NOT TESTED | VERIFIED | route_qa • CSV có hàng dữ liệu, đúng định dạng, cấm cache và từ chối vai trò không có quyền. |
| F0003 | evaluations | API | api_v1:analytics_summary | api/v1/analytics/summary/ | NOT TESTED | VERIFIED | route_qa • Đúng PK và tên Ban khi lọc theo Ban. |
| F0004 | operations | API | api_v1:announcements | api/v1/announcements/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0005 | operations | API | api_v1:appeals | api/v1/appeals/ | NOT TESTED | VERIFIED | route_qa • GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách. |
| F0006 | operations | API | api_v1:appeal_adjudicate | api/v1/appeals/<int:pk>/adjudicate/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0007 | organization | API | api_v1:appointments_create | api/v1/appointments/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0008 | organization | API | api_v1:appointment_end | api/v1/appointments/<int:pk>/end/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0009 | organization | API | api_v1:auth_me | api/v1/auth/me/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0010 | organization | API | api_v1:auth_otp_send | api/v1/auth/otp/send/ | NOT TESTED | VERIFIED | route_qa • Gửi lại vào locmem và vô hiệu challenge trước của đúng tài khoản. |
| F0011 | organization | API | api_v1:auth_otp_verify | api/v1/auth/otp/verify/ | NOT TESTED | VERIFIED | route_qa • Mã lấy từ hộp thư QA kích hoạt email, quyền nội bộ vẫn bị giới hạn. |
| F0012 | organization | API | api_v1:auth_register | api/v1/auth/register/ | NOT TESTED | VERIFIED | route_qa • POST tạo khách chờ xác minh, gửi tới hộp thư locmem tổng hợp. |
| F0013 | organization | API | api_v1:auth_sessions | api/v1/auth/sessions/ | NOT TESTED | VERIFIED | route_qa • GET so ID với ORM của chủ tài khoản. |
| F0014 | organization | API | api_v1:auth_session_revoke | api/v1/auth/sessions/<int:pk>/revoke/ | NOT TESTED | VERIFIED | route_qa • Chủ phiên thu hồi, DB đặt revoked_at, phiên tài khoản khác trả 404. |
| F0015 | operations | API | api_v1:club_events | api/v1/club-events/ | NOT TESTED | VERIFIED | route_qa • GET đúng toàn bộ PK hồ sơ sự kiện cho chủ nhiệm. |
| F0016 | operations | API | api_v1:club_event_review | api/v1/club-events/<int:pk>/review/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0017 | operations | API | api_v1:club_event_rsvp | api/v1/club-events/<int:pk>/rsvp/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0018 | organization | API | api_v1:departments_list | api/v1/departments/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0019 | organization | API | api_v1:department_detail | api/v1/departments/<slug:slug>/ | NOT TESTED | VERIFIED | route_qa • So slug, tên của từng Ban active với DB. |
| F0020 | organization | API | api_v1:department_members | api/v1/departments/<slug:slug>/members/ | NOT TESTED | VERIFIED | route_qa • Đối chiếu toàn bộ ID thành viên theo đúng Ban đang hoạt động. |
| F0021 | operations | API | api_v1:discipline_cases | api/v1/discipline-cases/ | NOT TESTED | VERIFIED | route_qa • So tập hồ sơ của chính thành viên và danh sách cho Chủ nhiệm. |
| F0022 | operations | API | api_v1:discipline_case_resolve | api/v1/discipline-cases/<int:pk>/resolve/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0023 | programs | API | api_v1:documents | api/v1/documents/ | NOT TESTED | VERIFIED | route_qa • Danh mục vault của 3 vai trò khớp tập tài liệu theo chính sách. |
| F0024 | programs | API | api_v1:document_detail | api/v1/documents/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0025 | programs | API | api_v1:document_acl | api/v1/documents/<int:pk>/acl/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0026 | programs | API | api_v1:document_break_glass | api/v1/documents/<int:pk>/break-glass/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0027 | programs | API | api_v1:document_download | api/v1/documents/<int:pk>/download/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0028 | evaluations | API | api_v1:evaluations_list | api/v1/evaluations/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0029 | evaluations | API | api_v1:evaluations_detail | api/v1/evaluations/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0030 | evaluations | API | api_v1:evaluations_finalize | api/v1/evaluations/<int:pk>/finalize/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0031 | evaluations | API | api_v1:evaluations_response | api/v1/evaluations/<int:pk>/response/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0032 | evaluations | API | api_v1:evaluations_my | api/v1/evaluations/my/ | NOT TESTED | VERIFIED | route_qa • GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách. |
| F0033 | finance | API | api_v1:finance_contributions | api/v1/finance/contributions/ | NOT TESTED | VERIFIED | route_qa • POST tạo khoản đóng góp đúng thành viên và số tiền. |
| F0034 | finance | API | api_v1:finance_ledger_export | api/v1/finance/export/ | NOT TESTED | VERIFIED | route_qa • CSV có hàng dữ liệu, đúng định dạng, cấm cache và từ chối vai trò không có quyền. |
| F0035 | finance | API | api_v1:finance_my_contributions | api/v1/finance/my-contributions/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0036 | finance | API | api_v1:finance_summary | api/v1/finance/summary/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0037 | finance | API | api_v1:finance_transactions | api/v1/finance/transactions/ | NOT TESTED | VERIFIED | route_qa • Danh sách ledger khớp PK, thành viên thường không có quyền. |
| F0038 | finance | API | api_v1:finance_transaction_detail | api/v1/finance/transactions/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0039 | finance | API | api_v1:finance_transaction_adjust | api/v1/finance/transactions/<int:pk>/adjust/ | NOT TESTED | VERIFIED | route_qa • Tạo bút toán liên kết phiếu gốc, số tiền phiếu cũ giữ nguyên. |
| F0040 | finance | API | api_v1:finance_transaction_review | api/v1/finance/transactions/<int:pk>/review/ | NOT TESTED | VERIFIED | route_qa • Người duyệt khác người lập, kiểm trạng thái CONFIRMED và người duyệt. |
| F0041 | organization | API | api_v1:member_lifecycle | api/v1/members/<int:user_id>/lifecycle/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0042 | organization | API | api_v1:members_promote | api/v1/members/promote/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0043 | social | API | api_v1:message_react | api/v1/messages/<int:pk>/react/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0044 | social | API | api_v1:message_recall | api/v1/messages/<int:pk>/recall/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0045 | social | API | api_v1:message_report | api/v1/messages/<int:pk>/report/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0046 | social | API | api_v1:message_abuse_reports | api/v1/messages/abuse-reports/ | NOT TESTED | VERIFIED | page_qa • So ID với ORM, từ chối thành viên. |
| F0047 | social | API | api_v1:message_abuse_report_review | api/v1/messages/abuse-reports/<int:pk>/review/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0048 | social | API | api_v1:chat_attachment_download | api/v1/messages/attachments/<int:pk>/download/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0049 | social | API | api_v1:conversations | api/v1/messages/conversations/ | NOT TESTED | VERIFIED | route_qa • Phòng có trước khi rời và biến mất sau khi rời. |
| F0050 | social | API | api_v1:conversation_leave | api/v1/messages/conversations/<int:pk>/leave/ | NOT TESTED | VERIFIED | route_qa • POST đặt left_at trên đúng thành viên, danh sách cập nhật. |
| F0051 | social | API | api_v1:conversation_messages | api/v1/messages/conversations/<int:pk>/messages/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0052 | social | API | api_v1:music_playlist_remove_item | api/v1/music/items/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0053 | social | API | api_v1:music_playlists | api/v1/music/playlists/ | NOT TESTED | VERIFIED | route_qa • POST tạo playlist riêng đúng owner, truy vấn danh sách xác nhận ID. |
| F0054 | social | API | api_v1:music_playlist_detail | api/v1/music/playlists/<int:pk>/ | NOT TESTED | VERIFIED | route_qa • PATCH tiêu đề, đọc lại DB, thành viên khác bị từ chối. |
| F0055 | social | API | api_v1:music_playlist_add_item | api/v1/music/playlists/<int:pk>/items/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0056 | social | API | api_v1:music_recipients_search | api/v1/music/recipients/search/ | NOT TESTED | VERIFIED | route_qa • Khớp người nhận bằng tên hiển thị và đúng 5 trường được phép. |
| F0057 | social | API | api_v1:music_shares | api/v1/music/shares/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0058 | social | API | api_v1:music_share_save | api/v1/music/shares/<int:pk>/save/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0059 | operations | API | api_v1:notification_preferences | api/v1/notifications/preferences/ | NOT TESTED | VERIFIED | route_qa • POST đảo tùy chọn RSVP của thành viên, đọc lại DB. |
| F0060 | operations | API | api_v1:push_subscribe | api/v1/notifications/push-subscribe/ | NOT TESTED | VERIFIED | route_qa • Hai POST tạo một subscription tổng hợp, chủ sở hữu và trạng thái đúng. |
| F0061 | organization | API | api_v1:permission_grants | api/v1/permission-grants/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0062 | organization | API | api_v1:permission_grant_revoke | api/v1/permission-grants/<int:pk>/revoke/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0063 | programs | API | api_v1:practice_sessions | api/v1/practice-sessions/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0064 | programs | API | api_v1:practice_attendance | api/v1/practice-sessions/<int:pk>/attendance/ | NOT TESTED | VERIFIED | route_qa • POST xác nhận đúng RSVP, kiểm trạng thái hàng tham dự. |
| F0065 | programs | API | api_v1:proposals | api/v1/proposals/ | NOT TESTED | VERIFIED | route_qa • So ID đề xuất theo quyền xem từng đối tượng của thành viên và chủ nhiệm. |
| F0066 | programs | API | api_v1:proposal_detail | api/v1/proposals/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0067 | programs | API | api_v1:proposal_convert | api/v1/proposals/<int:pk>/convert/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0068 | programs | API | api_v1:proposal_review | api/v1/proposals/<int:pk>/review/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0069 | public_portal | API | api_v1:public_contact | api/v1/public/contact/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0070 | evaluations | API | api_v1:recognitions | api/v1/recognitions/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0071 | evaluations | API | api_v1:recognition_verify | api/v1/recognitions/<int:pk>/verify/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0072 | organization | API | api_v1:resource_access_check | api/v1/resources/<str:resource_code>/access-check/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0073 | organization | API | api_v1:my_skills | api/v1/skills/me/ | NOT TESTED | VERIFIED | route_qa • GET so ID với ORM của chủ tài khoản. |
| F0074 | organization | API | api_v1:verify_user_skill | api/v1/skills/user-skills/<int:pk>/verify/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0075 | social | API | api_v1:social_attachment_download | api/v1/social/attachments/<int:pk>/download/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0076 | social | API | api_v1:social_moderation_queue | api/v1/social/moderation/queue/ | NOT TESTED | VERIFIED | route_qa • Hàng chờ của chủ nhiệm chứa đúng báo cáo vừa tạo. |
| F0077 | social | API | api_v1:social_posts | api/v1/social/posts/ | NOT TESTED | VERIFIED | route_qa • POST tạo bài CLB với đúng tác giả, GET trả đúng ID. |
| F0078 | social | API | api_v1:social_post_detail | api/v1/social/posts/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0079 | social | API | api_v1:social_post_comments | api/v1/social/posts/<int:pk>/comments/ | NOT TESTED | VERIFIED | route_qa • POST ghi bình luận đúng bài và tác giả. |
| F0080 | social | API | api_v1:social_post_moderate | api/v1/social/posts/<int:pk>/moderate/ | NOT TESTED | VERIFIED | route_qa • Ẩn bài, kiểm ledger theo PK và bài biến mất khỏi feed của người báo cáo. |
| F0081 | social | API | api_v1:social_post_react | api/v1/social/posts/<int:pk>/react/ | NOT TESTED | VERIFIED | route_qa • Thả rồi bỏ cảm xúc, số dòng từ 1 về 0. |
| F0082 | social | API | api_v1:social_post_report | api/v1/social/posts/<int:pk>/report/ | NOT TESTED | VERIFIED | route_qa • POST tạo báo cáo ở đúng bài, đúng người gửi. |
| F0083 | operations | API | api_v1:tasks | api/v1/tasks/ | NOT TESTED | VERIFIED | route_qa • GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách. |
| F0084 | operations | API | api_v1:task_detail | api/v1/tasks/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0085 | operations | API | api_v1:task_progress | api/v1/tasks/<int:pk>/progress/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0086 | operations | API | api_v1:task_review | api/v1/tasks/<int:pk>/review/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0087 | operations | API | api_v1:task_submit | api/v1/tasks/<int:pk>/submit/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0088 | programs | API | api_v1:training_courses | api/v1/training-courses/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0089 | programs | API | api_v1:training_enroll | api/v1/training-courses/<int:pk>/enroll/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0418 | pages | URL | pages:home |  | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0419 | django | URL |  | ^media/(?P<path>.*)$ | NOT APPLICABLE | NOT APPLICABLE | Chỉ DEBUG |
| F0420 | django | URL | admin:index | admin/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0421 | django | URL | admin: | admin/(?P<url>.*)$ | NOT TESTED | VERIFIED | page_qa • Catch-all trả 404 cho đường dẫn quản trị không hợp lệ. |
| F0422 | django | URL | admin:app_list | admin/^(?P<app_label>auth&#124;accounts&#124;events&#124;finance&#124;organizing&#124;registrations&#124;feedback&#124;aiassist&#124;notifications&#124;pages&#124;recruitment&#124;organization&#124;operations&#124;programs&#124;evaluations&#124;public_portal&#124;music_coach_data)/$ | NOT TESTED | VERIFIED | page_qa • Chỉ hiển thị model thuộc app được chọn. |
| F0423 | django | URL | admin:accounts_auditlog_changelist | admin/accounts/auditlog/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0424 | django | URL | admin: | admin/accounts/auditlog/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0425 | django | URL | admin:accounts_auditlog_change | admin/accounts/auditlog/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0426 | django | URL | admin:accounts_auditlog_delete | admin/accounts/auditlog/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0427 | django | URL | admin:accounts_auditlog_history | admin/accounts/auditlog/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0428 | django | URL | admin:accounts_auditlog_add | admin/accounts/auditlog/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0429 | django | URL | admin:accounts_user_changelist | admin/accounts/user/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0430 | django | URL | admin:auth_user_password_change | admin/accounts/user/<id>/password/ | NOT TESTED | VERIFIED | page_qa • Form đổi mật khẩu hai trường xác nhận, thành viên bị chuyển hướng. |
| F0431 | django | URL | admin: | admin/accounts/user/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0432 | django | URL | admin:accounts_user_change | admin/accounts/user/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0433 | django | URL | admin:accounts_user_delete | admin/accounts/user/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0434 | django | URL | admin:accounts_user_history | admin/accounts/user/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0435 | django | URL | admin:accounts_user_add | admin/accounts/user/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0436 | django | URL | admin:aiassist_aiinteractionlog_changelist | admin/aiassist/aiinteractionlog/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0437 | django | URL | admin: | admin/aiassist/aiinteractionlog/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0438 | django | URL | admin:aiassist_aiinteractionlog_change | admin/aiassist/aiinteractionlog/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0439 | django | URL | admin:aiassist_aiinteractionlog_delete | admin/aiassist/aiinteractionlog/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0440 | django | URL | admin:aiassist_aiinteractionlog_history | admin/aiassist/aiinteractionlog/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0441 | django | URL | admin:aiassist_aiinteractionlog_add | admin/aiassist/aiinteractionlog/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0442 | django | URL | admin:aiassist_aipromptprofile_changelist | admin/aiassist/aipromptprofile/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0443 | django | URL | admin: | admin/aiassist/aipromptprofile/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0444 | django | URL | admin:aiassist_aipromptprofile_change | admin/aiassist/aipromptprofile/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0445 | django | URL | admin:aiassist_aipromptprofile_delete | admin/aiassist/aipromptprofile/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0446 | django | URL | admin:aiassist_aipromptprofile_history | admin/aiassist/aipromptprofile/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0447 | django | URL | admin:aiassist_aipromptprofile_add | admin/aiassist/aipromptprofile/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0448 | django | URL | admin:aiassist_clubknowledge_changelist | admin/aiassist/clubknowledge/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0449 | django | URL | admin: | admin/aiassist/clubknowledge/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0450 | django | URL | admin:aiassist_clubknowledge_change | admin/aiassist/clubknowledge/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0451 | django | URL | admin:aiassist_clubknowledge_delete | admin/aiassist/clubknowledge/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0452 | django | URL | admin:aiassist_clubknowledge_history | admin/aiassist/clubknowledge/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0453 | django | URL | admin:aiassist_clubknowledge_add | admin/aiassist/clubknowledge/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0454 | django | URL | admin:auth_group_changelist | admin/auth/group/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0455 | django | URL | admin: | admin/auth/group/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0456 | django | URL | admin:auth_group_change | admin/auth/group/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0457 | django | URL | admin:auth_group_delete | admin/auth/group/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0458 | django | URL | admin:auth_group_history | admin/auth/group/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0459 | django | URL | admin:auth_group_add | admin/auth/group/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0460 | django | URL | admin:autocomplete | admin/autocomplete/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0461 | django | URL | admin:evaluations_evaluationcycle_changelist | admin/evaluations/evaluationcycle/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0462 | django | URL | admin: | admin/evaluations/evaluationcycle/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0463 | django | URL | admin:evaluations_evaluationcycle_change | admin/evaluations/evaluationcycle/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0464 | django | URL | admin:evaluations_evaluationcycle_delete | admin/evaluations/evaluationcycle/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0465 | django | URL | admin:evaluations_evaluationcycle_history | admin/evaluations/evaluationcycle/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0466 | django | URL | admin:evaluations_evaluationcycle_add | admin/evaluations/evaluationcycle/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0467 | django | URL | admin:evaluations_evaluationresponse_changelist | admin/evaluations/evaluationresponse/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0468 | django | URL | admin: | admin/evaluations/evaluationresponse/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0469 | django | URL | admin:evaluations_evaluationresponse_change | admin/evaluations/evaluationresponse/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0470 | django | URL | admin:evaluations_evaluationresponse_delete | admin/evaluations/evaluationresponse/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0471 | django | URL | admin:evaluations_evaluationresponse_history | admin/evaluations/evaluationresponse/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0472 | django | URL | admin:evaluations_evaluationresponse_add | admin/evaluations/evaluationresponse/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0473 | django | URL | admin:evaluations_memberevaluation_changelist | admin/evaluations/memberevaluation/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0474 | django | URL | admin: | admin/evaluations/memberevaluation/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0475 | django | URL | admin:evaluations_memberevaluation_change | admin/evaluations/memberevaluation/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0476 | django | URL | admin:evaluations_memberevaluation_delete | admin/evaluations/memberevaluation/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0477 | django | URL | admin:evaluations_memberevaluation_history | admin/evaluations/memberevaluation/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0478 | django | URL | admin:evaluations_memberevaluation_add | admin/evaluations/memberevaluation/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0479 | django | URL | admin:evaluations_memberrecognition_changelist | admin/evaluations/memberrecognition/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0480 | django | URL | admin: | admin/evaluations/memberrecognition/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0481 | django | URL | admin:evaluations_memberrecognition_change | admin/evaluations/memberrecognition/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0482 | django | URL | admin:evaluations_memberrecognition_delete | admin/evaluations/memberrecognition/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0483 | django | URL | admin:evaluations_memberrecognition_history | admin/evaluations/memberrecognition/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0484 | django | URL | admin:evaluations_memberrecognition_add | admin/evaluations/memberrecognition/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0485 | django | URL | admin:events_event_changelist | admin/events/event/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0486 | django | URL | admin: | admin/events/event/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0487 | django | URL | admin:events_event_change | admin/events/event/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0488 | django | URL | admin:events_event_delete | admin/events/event/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0489 | django | URL | admin:events_event_history | admin/events/event/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0490 | django | URL | admin:events_event_add | admin/events/event/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0491 | django | URL | admin:events_tickettype_changelist | admin/events/tickettype/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0492 | django | URL | admin: | admin/events/tickettype/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0493 | django | URL | admin:events_tickettype_change | admin/events/tickettype/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0494 | django | URL | admin:events_tickettype_delete | admin/events/tickettype/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0495 | django | URL | admin:events_tickettype_history | admin/events/tickettype/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0496 | django | URL | admin:events_tickettype_add | admin/events/tickettype/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0497 | django | URL | admin:feedback_feedback_changelist | admin/feedback/feedback/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0498 | django | URL | admin: | admin/feedback/feedback/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0499 | django | URL | admin:feedback_feedback_change | admin/feedback/feedback/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0500 | django | URL | admin:feedback_feedback_delete | admin/feedback/feedback/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0501 | django | URL | admin:feedback_feedback_history | admin/feedback/feedback/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0502 | django | URL | admin:feedback_feedback_add | admin/feedback/feedback/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0503 | django | URL | admin:feedback_feedbacksummary_changelist | admin/feedback/feedbacksummary/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0504 | django | URL | admin: | admin/feedback/feedbacksummary/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0505 | django | URL | admin:feedback_feedbacksummary_change | admin/feedback/feedbacksummary/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0506 | django | URL | admin:feedback_feedbacksummary_delete | admin/feedback/feedbacksummary/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0507 | django | URL | admin:feedback_feedbacksummary_history | admin/feedback/feedbacksummary/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0508 | django | URL | admin:feedback_feedbacksummary_add | admin/feedback/feedbacksummary/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0509 | django | URL | admin:finance_financialtransaction_changelist | admin/finance/financialtransaction/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0510 | django | URL | admin: | admin/finance/financialtransaction/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0511 | django | URL | admin:finance_financialtransaction_change | admin/finance/financialtransaction/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0512 | django | URL | admin:finance_financialtransaction_delete | admin/finance/financialtransaction/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0513 | django | URL | admin:finance_financialtransaction_history | admin/finance/financialtransaction/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0514 | django | URL | admin:finance_financialtransaction_add | admin/finance/financialtransaction/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0515 | django | URL | admin:finance_fundcategory_changelist | admin/finance/fundcategory/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0516 | django | URL | admin: | admin/finance/fundcategory/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0517 | django | URL | admin:finance_fundcategory_change | admin/finance/fundcategory/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0518 | django | URL | admin:finance_fundcategory_delete | admin/finance/fundcategory/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0519 | django | URL | admin:finance_fundcategory_history | admin/finance/fundcategory/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0520 | django | URL | admin:finance_fundcategory_add | admin/finance/fundcategory/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0521 | django | URL | admin:finance_membercontribution_changelist | admin/finance/membercontribution/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0522 | django | URL | admin: | admin/finance/membercontribution/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0523 | django | URL | admin:finance_membercontribution_change | admin/finance/membercontribution/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0524 | django | URL | admin:finance_membercontribution_delete | admin/finance/membercontribution/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0525 | django | URL | admin:finance_membercontribution_history | admin/finance/membercontribution/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0526 | django | URL | admin:finance_membercontribution_add | admin/finance/membercontribution/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0527 | django | URL | admin:jsi18n | admin/jsi18n/ | NOT TESTED | VERIFIED | page_qa • JS dịch số ít và số nhiều. |
| F0528 | django | URL |  | admin/login/ | NOT TESTED | VERIFIED | page_qa • Wrapper throttle_login trả form quản trị, CSRF, username và password. |
| F0529 | django | URL | admin:login | admin/login/ | NOT TESTED | VERIFIED | page_qa • URLConf admin cách ly trả form đăng nhập. Cấu hình thật có F0528 đứng trước. |
| F0530 | django | URL | admin:logout | admin/logout/ | NOT TESTED | VERIFIED | page_qa • POST xóa phiên đăng nhập quản trị. |
| F0531 | django | URL | admin:music_coach_data_chord_changelist | admin/music_coach_data/chord/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0532 | django | URL | admin: | admin/music_coach_data/chord/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0533 | django | URL | admin:music_coach_data_chord_change | admin/music_coach_data/chord/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0534 | django | URL | admin:music_coach_data_chord_delete | admin/music_coach_data/chord/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0535 | django | URL | admin:music_coach_data_chord_history | admin/music_coach_data/chord/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0536 | django | URL | admin:music_coach_data_chord_add | admin/music_coach_data/chord/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0537 | django | URL | admin:music_coach_data_dataset_changelist | admin/music_coach_data/dataset/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0538 | django | URL | admin: | admin/music_coach_data/dataset/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0539 | django | URL | admin:music_coach_data_dataset_change | admin/music_coach_data/dataset/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0540 | django | URL | admin:music_coach_data_dataset_delete | admin/music_coach_data/dataset/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0541 | django | URL | admin:music_coach_data_dataset_history | admin/music_coach_data/dataset/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0542 | django | URL | admin:music_coach_data_dataset_add | admin/music_coach_data/dataset/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0543 | django | URL | admin:music_coach_data_errortype_changelist | admin/music_coach_data/errortype/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0544 | django | URL | admin: | admin/music_coach_data/errortype/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0545 | django | URL | admin:music_coach_data_errortype_change | admin/music_coach_data/errortype/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0546 | django | URL | admin:music_coach_data_errortype_delete | admin/music_coach_data/errortype/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0547 | django | URL | admin:music_coach_data_errortype_history | admin/music_coach_data/errortype/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0548 | django | URL | admin:music_coach_data_errortype_add | admin/music_coach_data/errortype/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0549 | django | URL | admin:music_coach_data_exercise_changelist | admin/music_coach_data/exercise/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0550 | django | URL | admin: | admin/music_coach_data/exercise/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0551 | django | URL | admin:music_coach_data_exercise_change | admin/music_coach_data/exercise/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0552 | django | URL | admin:music_coach_data_exercise_delete | admin/music_coach_data/exercise/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0553 | django | URL | admin:music_coach_data_exercise_history | admin/music_coach_data/exercise/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0554 | django | URL | admin:music_coach_data_exercise_add | admin/music_coach_data/exercise/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0555 | django | URL | admin:music_coach_data_fingerposition_changelist | admin/music_coach_data/fingerposition/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0556 | django | URL | admin: | admin/music_coach_data/fingerposition/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0557 | django | URL | admin:music_coach_data_fingerposition_change | admin/music_coach_data/fingerposition/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0558 | django | URL | admin:music_coach_data_fingerposition_delete | admin/music_coach_data/fingerposition/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0559 | django | URL | admin:music_coach_data_fingerposition_history | admin/music_coach_data/fingerposition/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0560 | django | URL | admin:music_coach_data_fingerposition_add | admin/music_coach_data/fingerposition/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0561 | django | URL | admin:music_coach_data_instrument_changelist | admin/music_coach_data/instrument/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0562 | django | URL | admin: | admin/music_coach_data/instrument/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0563 | django | URL | admin:music_coach_data_instrument_change | admin/music_coach_data/instrument/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0564 | django | URL | admin:music_coach_data_instrument_delete | admin/music_coach_data/instrument/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0565 | django | URL | admin:music_coach_data_instrument_history | admin/music_coach_data/instrument/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0566 | django | URL | admin:music_coach_data_instrument_add | admin/music_coach_data/instrument/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0567 | django | URL | admin:music_coach_data_metricdefinition_changelist | admin/music_coach_data/metricdefinition/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0568 | django | URL | admin: | admin/music_coach_data/metricdefinition/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0569 | django | URL | admin:music_coach_data_metricdefinition_change | admin/music_coach_data/metricdefinition/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0570 | django | URL | admin:music_coach_data_metricdefinition_delete | admin/music_coach_data/metricdefinition/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0571 | django | URL | admin:music_coach_data_metricdefinition_history | admin/music_coach_data/metricdefinition/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0572 | django | URL | admin:music_coach_data_metricdefinition_add | admin/music_coach_data/metricdefinition/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0573 | django | URL | admin:music_coach_data_modelversion_changelist | admin/music_coach_data/modelversion/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0574 | django | URL | admin: | admin/music_coach_data/modelversion/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0575 | django | URL | admin:music_coach_data_modelversion_change | admin/music_coach_data/modelversion/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0576 | django | URL | admin:music_coach_data_modelversion_delete | admin/music_coach_data/modelversion/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0577 | django | URL | admin:music_coach_data_modelversion_history | admin/music_coach_data/modelversion/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0578 | django | URL | admin:music_coach_data_modelversion_add | admin/music_coach_data/modelversion/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0579 | django | URL | admin:music_coach_data_voicing_changelist | admin/music_coach_data/voicing/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0580 | django | URL | admin: | admin/music_coach_data/voicing/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0581 | django | URL | admin:music_coach_data_voicing_change | admin/music_coach_data/voicing/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0582 | django | URL | admin:music_coach_data_voicing_delete | admin/music_coach_data/voicing/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0583 | django | URL | admin:music_coach_data_voicing_history | admin/music_coach_data/voicing/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0584 | django | URL | admin:music_coach_data_voicing_add | admin/music_coach_data/voicing/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0585 | django | URL | admin:notifications_notification_changelist | admin/notifications/notification/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0586 | django | URL | admin: | admin/notifications/notification/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0587 | django | URL | admin:notifications_notification_change | admin/notifications/notification/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0588 | django | URL | admin:notifications_notification_delete | admin/notifications/notification/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0589 | django | URL | admin:notifications_notification_history | admin/notifications/notification/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0590 | django | URL | admin:notifications_notification_add | admin/notifications/notification/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0591 | django | URL | admin:operations_appeal_changelist | admin/operations/appeal/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0592 | django | URL | admin: | admin/operations/appeal/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0593 | django | URL | admin:operations_appeal_change | admin/operations/appeal/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0594 | django | URL | admin:operations_appeal_delete | admin/operations/appeal/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0595 | django | URL | admin:operations_appeal_history | admin/operations/appeal/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0596 | django | URL | admin:operations_appeal_add | admin/operations/appeal/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0597 | django | URL | admin:operations_clubannouncement_changelist | admin/operations/clubannouncement/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0598 | django | URL | admin: | admin/operations/clubannouncement/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0599 | django | URL | admin:operations_clubannouncement_change | admin/operations/clubannouncement/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0600 | django | URL | admin:operations_clubannouncement_delete | admin/operations/clubannouncement/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0601 | django | URL | admin:operations_clubannouncement_history | admin/operations/clubannouncement/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0602 | django | URL | admin:operations_clubannouncement_add | admin/operations/clubannouncement/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0603 | django | URL | admin:operations_clubeventprofile_changelist | admin/operations/clubeventprofile/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0604 | django | URL | admin: | admin/operations/clubeventprofile/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0605 | django | URL | admin:operations_clubeventprofile_change | admin/operations/clubeventprofile/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0606 | django | URL | admin:operations_clubeventprofile_delete | admin/operations/clubeventprofile/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0607 | django | URL | admin:operations_clubeventprofile_history | admin/operations/clubeventprofile/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0608 | django | URL | admin:operations_clubeventprofile_add | admin/operations/clubeventprofile/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0609 | django | URL | admin:operations_clubtask_changelist | admin/operations/clubtask/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0610 | django | URL | admin: | admin/operations/clubtask/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0611 | django | URL | admin:operations_clubtask_change | admin/operations/clubtask/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0612 | django | URL | admin:operations_clubtask_delete | admin/operations/clubtask/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0613 | django | URL | admin:operations_clubtask_history | admin/operations/clubtask/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0614 | django | URL | admin:operations_clubtask_add | admin/operations/clubtask/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0615 | django | URL | admin:operations_clubtaskassignee_changelist | admin/operations/clubtaskassignee/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0616 | django | URL | admin: | admin/operations/clubtaskassignee/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0617 | django | URL | admin:operations_clubtaskassignee_change | admin/operations/clubtaskassignee/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0618 | django | URL | admin:operations_clubtaskassignee_delete | admin/operations/clubtaskassignee/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0619 | django | URL | admin:operations_clubtaskassignee_history | admin/operations/clubtaskassignee/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0620 | django | URL | admin:operations_clubtaskassignee_add | admin/operations/clubtaskassignee/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0621 | django | URL | admin:operations_disciplinecase_changelist | admin/operations/disciplinecase/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0622 | django | URL | admin: | admin/operations/disciplinecase/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0623 | django | URL | admin:operations_disciplinecase_change | admin/operations/disciplinecase/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0624 | django | URL | admin:operations_disciplinecase_delete | admin/operations/disciplinecase/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0625 | django | URL | admin:operations_disciplinecase_history | admin/operations/disciplinecase/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0626 | django | URL | admin:operations_disciplinecase_add | admin/operations/disciplinecase/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0627 | django | URL | admin:operations_eventattendance_changelist | admin/operations/eventattendance/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0628 | django | URL | admin: | admin/operations/eventattendance/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0629 | django | URL | admin:operations_eventattendance_change | admin/operations/eventattendance/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0630 | django | URL | admin:operations_eventattendance_delete | admin/operations/eventattendance/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0631 | django | URL | admin:operations_eventattendance_history | admin/operations/eventattendance/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0632 | django | URL | admin:operations_eventattendance_add | admin/operations/eventattendance/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0633 | django | URL | admin:operations_eventdepartmentrole_changelist | admin/operations/eventdepartmentrole/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0634 | django | URL | admin: | admin/operations/eventdepartmentrole/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0635 | django | URL | admin:operations_eventdepartmentrole_change | admin/operations/eventdepartmentrole/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0636 | django | URL | admin:operations_eventdepartmentrole_delete | admin/operations/eventdepartmentrole/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0637 | django | URL | admin:operations_eventdepartmentrole_history | admin/operations/eventdepartmentrole/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0638 | django | URL | admin:operations_eventdepartmentrole_add | admin/operations/eventdepartmentrole/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0639 | django | URL | admin:operations_taskextensionrequest_changelist | admin/operations/taskextensionrequest/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0640 | django | URL | admin: | admin/operations/taskextensionrequest/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0641 | django | URL | admin:operations_taskextensionrequest_change | admin/operations/taskextensionrequest/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0642 | django | URL | admin:operations_taskextensionrequest_delete | admin/operations/taskextensionrequest/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0643 | django | URL | admin:operations_taskextensionrequest_history | admin/operations/taskextensionrequest/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0644 | django | URL | admin:operations_taskextensionrequest_add | admin/operations/taskextensionrequest/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0645 | django | URL | admin:operations_taskreview_changelist | admin/operations/taskreview/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0646 | django | URL | admin: | admin/operations/taskreview/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0647 | django | URL | admin:operations_taskreview_change | admin/operations/taskreview/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0648 | django | URL | admin:operations_taskreview_delete | admin/operations/taskreview/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0649 | django | URL | admin:operations_taskreview_history | admin/operations/taskreview/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0650 | django | URL | admin:operations_taskreview_add | admin/operations/taskreview/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0651 | django | URL | admin:operations_tasksubmission_changelist | admin/operations/tasksubmission/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0652 | django | URL | admin: | admin/operations/tasksubmission/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0653 | django | URL | admin:operations_tasksubmission_change | admin/operations/tasksubmission/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0654 | django | URL | admin:operations_tasksubmission_delete | admin/operations/tasksubmission/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0655 | django | URL | admin:operations_tasksubmission_history | admin/operations/tasksubmission/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0656 | django | URL | admin:operations_tasksubmission_add | admin/operations/tasksubmission/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0657 | django | URL | admin:organization_appointment_changelist | admin/organization/appointment/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0658 | django | URL | admin: | admin/organization/appointment/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0659 | django | URL | admin:organization_appointment_change | admin/organization/appointment/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0660 | django | URL | admin:organization_appointment_delete | admin/organization/appointment/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0661 | django | URL | admin:organization_appointment_history | admin/organization/appointment/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0662 | django | URL | admin:organization_appointment_add | admin/organization/appointment/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0663 | django | URL | admin:organization_clubmembership_changelist | admin/organization/clubmembership/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0664 | django | URL | admin: | admin/organization/clubmembership/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0665 | django | URL | admin:organization_clubmembership_change | admin/organization/clubmembership/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0666 | django | URL | admin:organization_clubmembership_delete | admin/organization/clubmembership/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0667 | django | URL | admin:organization_clubmembership_history | admin/organization/clubmembership/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0668 | django | URL | admin:organization_clubmembership_add | admin/organization/clubmembership/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0669 | django | URL | admin:organization_department_changelist | admin/organization/department/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0670 | django | URL | admin: | admin/organization/department/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0671 | django | URL | admin:organization_department_change | admin/organization/department/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0672 | django | URL | admin:organization_department_delete | admin/organization/department/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0673 | django | URL | admin:organization_department_history | admin/organization/department/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0674 | django | URL | admin:organization_department_add | admin/organization/department/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0675 | django | URL | admin:organization_departmentmembership_changelist | admin/organization/departmentmembership/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0676 | django | URL | admin: | admin/organization/departmentmembership/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0677 | django | URL | admin:organization_departmentmembership_change | admin/organization/departmentmembership/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0678 | django | URL | admin:organization_departmentmembership_delete | admin/organization/departmentmembership/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0679 | django | URL | admin:organization_departmentmembership_history | admin/organization/departmentmembership/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0680 | django | URL | admin:organization_departmentmembership_add | admin/organization/departmentmembership/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0681 | django | URL | admin:organization_memberlifecycleevent_changelist | admin/organization/memberlifecycleevent/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0682 | django | URL | admin: | admin/organization/memberlifecycleevent/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0683 | django | URL | admin:organization_memberlifecycleevent_change | admin/organization/memberlifecycleevent/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0684 | django | URL | admin:organization_memberlifecycleevent_delete | admin/organization/memberlifecycleevent/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0685 | django | URL | admin:organization_memberlifecycleevent_history | admin/organization/memberlifecycleevent/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0686 | django | URL | admin:organization_memberlifecycleevent_add | admin/organization/memberlifecycleevent/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0687 | django | URL | admin:organization_membershipapplication_changelist | admin/organization/membershipapplication/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0688 | django | URL | admin: | admin/organization/membershipapplication/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0689 | django | URL | admin:organization_membershipapplication_change | admin/organization/membershipapplication/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0690 | django | URL | admin:organization_membershipapplication_delete | admin/organization/membershipapplication/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0691 | django | URL | admin:organization_membershipapplication_history | admin/organization/membershipapplication/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0692 | django | URL | admin:organization_membershipapplication_add | admin/organization/membershipapplication/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0693 | django | URL | admin:organization_permission_changelist | admin/organization/permission/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0694 | django | URL | admin: | admin/organization/permission/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0695 | django | URL | admin:organization_permission_change | admin/organization/permission/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0696 | django | URL | admin:organization_permission_delete | admin/organization/permission/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0697 | django | URL | admin:organization_permission_history | admin/organization/permission/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0698 | django | URL | admin:organization_permission_add | admin/organization/permission/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0699 | django | URL | admin:organization_permissiongrant_changelist | admin/organization/permissiongrant/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0700 | django | URL | admin: | admin/organization/permissiongrant/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0701 | django | URL | admin:organization_permissiongrant_change | admin/organization/permissiongrant/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0702 | django | URL | admin:organization_permissiongrant_delete | admin/organization/permissiongrant/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0703 | django | URL | admin:organization_permissiongrant_history | admin/organization/permissiongrant/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0704 | django | URL | admin:organization_permissiongrant_add | admin/organization/permissiongrant/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0705 | django | URL | admin:organization_policyversion_changelist | admin/organization/policyversion/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0706 | django | URL | admin: | admin/organization/policyversion/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0707 | django | URL | admin:organization_policyversion_change | admin/organization/policyversion/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0708 | django | URL | admin:organization_policyversion_delete | admin/organization/policyversion/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0709 | django | URL | admin:organization_policyversion_history | admin/organization/policyversion/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0710 | django | URL | admin:organization_policyversion_add | admin/organization/policyversion/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0711 | django | URL | admin:organization_position_changelist | admin/organization/position/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0712 | django | URL | admin: | admin/organization/position/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0713 | django | URL | admin:organization_position_change | admin/organization/position/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0714 | django | URL | admin:organization_position_delete | admin/organization/position/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0715 | django | URL | admin:organization_position_history | admin/organization/position/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0716 | django | URL | admin:organization_position_add | admin/organization/position/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0717 | django | URL | admin:organization_resourceaccessrule_changelist | admin/organization/resourceaccessrule/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0718 | django | URL | admin: | admin/organization/resourceaccessrule/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0719 | django | URL | admin:organization_resourceaccessrule_change | admin/organization/resourceaccessrule/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0720 | django | URL | admin:organization_resourceaccessrule_delete | admin/organization/resourceaccessrule/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0721 | django | URL | admin:organization_resourceaccessrule_history | admin/organization/resourceaccessrule/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0722 | django | URL | admin:organization_resourceaccessrule_add | admin/organization/resourceaccessrule/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0723 | django | URL | admin:organization_skill_changelist | admin/organization/skill/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0724 | django | URL | admin: | admin/organization/skill/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0725 | django | URL | admin:organization_skill_change | admin/organization/skill/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0726 | django | URL | admin:organization_skill_delete | admin/organization/skill/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0727 | django | URL | admin:organization_skill_history | admin/organization/skill/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0728 | django | URL | admin:organization_skill_add | admin/organization/skill/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0729 | django | URL | admin:organization_skillcategory_changelist | admin/organization/skillcategory/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0730 | django | URL | admin: | admin/organization/skillcategory/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0731 | django | URL | admin:organization_skillcategory_change | admin/organization/skillcategory/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0732 | django | URL | admin:organization_skillcategory_delete | admin/organization/skillcategory/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0733 | django | URL | admin:organization_skillcategory_history | admin/organization/skillcategory/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0734 | django | URL | admin:organization_skillcategory_add | admin/organization/skillcategory/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0735 | django | URL | admin:organization_userskill_changelist | admin/organization/userskill/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0736 | django | URL | admin: | admin/organization/userskill/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0737 | django | URL | admin:organization_userskill_change | admin/organization/userskill/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0738 | django | URL | admin:organization_userskill_delete | admin/organization/userskill/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0739 | django | URL | admin:organization_userskill_history | admin/organization/userskill/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0740 | django | URL | admin:organization_userskill_add | admin/organization/userskill/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0741 | django | URL | admin:organizing_department_changelist | admin/organizing/department/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0742 | django | URL | admin: | admin/organizing/department/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0743 | django | URL | admin:organizing_department_change | admin/organizing/department/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0744 | django | URL | admin:organizing_department_delete | admin/organizing/department/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0745 | django | URL | admin:organizing_department_history | admin/organizing/department/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0746 | django | URL | admin:organizing_department_add | admin/organizing/department/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0747 | django | URL | admin:organizing_eventpostmortem_changelist | admin/organizing/eventpostmortem/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0748 | django | URL | admin: | admin/organizing/eventpostmortem/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0749 | django | URL | admin:organizing_eventpostmortem_change | admin/organizing/eventpostmortem/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0750 | django | URL | admin:organizing_eventpostmortem_delete | admin/organizing/eventpostmortem/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0751 | django | URL | admin:organizing_eventpostmortem_history | admin/organizing/eventpostmortem/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0752 | django | URL | admin:organizing_eventpostmortem_add | admin/organizing/eventpostmortem/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0753 | django | URL | admin:organizing_expense_changelist | admin/organizing/expense/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0754 | django | URL | admin: | admin/organizing/expense/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0755 | django | URL | admin:organizing_expense_change | admin/organizing/expense/<path:object_id>/change/ | NOT TESTED | VERIFIED | page_qa • Quản trị chỉ đọc, POST bị từ chối và khoản chi giữ nguyên. |
| F0756 | django | URL | admin:organizing_expense_delete | admin/organizing/expense/<path:object_id>/delete/ | NOT TESTED | VERIFIED | page_qa • Quản trị chỉ đọc, POST bị từ chối và khoản chi giữ nguyên. |
| F0757 | django | URL | admin:organizing_expense_history | admin/organizing/expense/<path:object_id>/history/ | NOT TESTED | VERIFIED | page_qa • Lịch sử đúng khoản chi. |
| F0758 | django | URL | admin:organizing_expense_add | admin/organizing/expense/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0759 | django | URL | admin:organizing_task_changelist | admin/organizing/task/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0760 | django | URL | admin: | admin/organizing/task/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0761 | django | URL | admin:organizing_task_change | admin/organizing/task/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0762 | django | URL | admin:organizing_task_delete | admin/organizing/task/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0763 | django | URL | admin:organizing_task_history | admin/organizing/task/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0764 | django | URL | admin:organizing_task_add | admin/organizing/task/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0765 | django | URL | admin:pages_clubofficer_changelist | admin/pages/clubofficer/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0766 | django | URL | admin: | admin/pages/clubofficer/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0767 | django | URL | admin:pages_clubofficer_change | admin/pages/clubofficer/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0768 | django | URL | admin:pages_clubofficer_delete | admin/pages/clubofficer/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0769 | django | URL | admin:pages_clubofficer_history | admin/pages/clubofficer/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0770 | django | URL | admin:pages_clubofficer_add | admin/pages/clubofficer/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0771 | django | URL | admin:password_change | admin/password_change/ | NOT TESTED | VERIFIED | page_qa • Form đổi mật khẩu hai trường xác nhận, thành viên bị chuyển hướng. |
| F0772 | django | URL | admin:password_change_done | admin/password_change/done/ | NOT TESTED | VERIFIED | page_qa • Trang xác nhận quản trị từ chối khách, đúng template khi đã đăng nhập. |
| F0773 | django | URL | admin:programs_confidentialdocument_changelist | admin/programs/confidentialdocument/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0774 | django | URL | admin: | admin/programs/confidentialdocument/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0775 | django | URL | admin:programs_confidentialdocument_change | admin/programs/confidentialdocument/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0776 | django | URL | admin:programs_confidentialdocument_delete | admin/programs/confidentialdocument/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0777 | django | URL | admin:programs_confidentialdocument_history | admin/programs/confidentialdocument/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0778 | django | URL | admin:programs_confidentialdocument_add | admin/programs/confidentialdocument/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0779 | django | URL | admin:programs_departmentproposal_changelist | admin/programs/departmentproposal/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0780 | django | URL | admin: | admin/programs/departmentproposal/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0781 | django | URL | admin:programs_departmentproposal_change | admin/programs/departmentproposal/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0782 | django | URL | admin:programs_departmentproposal_delete | admin/programs/departmentproposal/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0783 | django | URL | admin:programs_departmentproposal_history | admin/programs/departmentproposal/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0784 | django | URL | admin:programs_departmentproposal_add | admin/programs/departmentproposal/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0785 | django | URL | admin:programs_departmentshowcaseitem_changelist | admin/programs/departmentshowcaseitem/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0786 | django | URL | admin: | admin/programs/departmentshowcaseitem/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0787 | django | URL | admin:programs_departmentshowcaseitem_change | admin/programs/departmentshowcaseitem/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0788 | django | URL | admin:programs_departmentshowcaseitem_delete | admin/programs/departmentshowcaseitem/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0789 | django | URL | admin:programs_departmentshowcaseitem_history | admin/programs/departmentshowcaseitem/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0790 | django | URL | admin:programs_departmentshowcaseitem_add | admin/programs/departmentshowcaseitem/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0791 | django | URL | admin:programs_documentaccesslog_changelist | admin/programs/documentaccesslog/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0792 | django | URL | admin: | admin/programs/documentaccesslog/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0793 | django | URL | admin:programs_documentaccesslog_change | admin/programs/documentaccesslog/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0794 | django | URL | admin:programs_documentaccesslog_delete | admin/programs/documentaccesslog/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0795 | django | URL | admin:programs_documentaccesslog_history | admin/programs/documentaccesslog/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0796 | django | URL | admin:programs_documentaccesslog_add | admin/programs/documentaccesslog/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0797 | django | URL | admin:programs_documentaclentry_changelist | admin/programs/documentaclentry/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0798 | django | URL | admin: | admin/programs/documentaclentry/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0799 | django | URL | admin:programs_documentaclentry_change | admin/programs/documentaclentry/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0800 | django | URL | admin:programs_documentaclentry_delete | admin/programs/documentaclentry/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0801 | django | URL | admin:programs_documentaclentry_history | admin/programs/documentaclentry/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0802 | django | URL | admin:programs_documentaclentry_add | admin/programs/documentaclentry/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0803 | django | URL | admin:programs_documentcategory_changelist | admin/programs/documentcategory/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0804 | django | URL | admin: | admin/programs/documentcategory/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0805 | django | URL | admin:programs_documentcategory_change | admin/programs/documentcategory/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0806 | django | URL | admin:programs_documentcategory_delete | admin/programs/documentcategory/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0807 | django | URL | admin:programs_documentcategory_history | admin/programs/documentcategory/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0808 | django | URL | admin:programs_documentcategory_add | admin/programs/documentcategory/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0809 | django | URL | admin:programs_documentversion_changelist | admin/programs/documentversion/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0810 | django | URL | admin: | admin/programs/documentversion/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0811 | django | URL | admin:programs_documentversion_change | admin/programs/documentversion/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0812 | django | URL | admin:programs_documentversion_delete | admin/programs/documentversion/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0813 | django | URL | admin:programs_documentversion_history | admin/programs/documentversion/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0814 | django | URL | admin:programs_documentversion_add | admin/programs/documentversion/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0815 | django | URL | admin:programs_practiceparticipant_changelist | admin/programs/practiceparticipant/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0816 | django | URL | admin: | admin/programs/practiceparticipant/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0817 | django | URL | admin:programs_practiceparticipant_change | admin/programs/practiceparticipant/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0818 | django | URL | admin:programs_practiceparticipant_delete | admin/programs/practiceparticipant/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0819 | django | URL | admin:programs_practiceparticipant_history | admin/programs/practiceparticipant/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0820 | django | URL | admin:programs_practiceparticipant_add | admin/programs/practiceparticipant/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0821 | django | URL | admin:programs_practicesession_changelist | admin/programs/practicesession/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0822 | django | URL | admin: | admin/programs/practicesession/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0823 | django | URL | admin:programs_practicesession_change | admin/programs/practicesession/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0824 | django | URL | admin:programs_practicesession_delete | admin/programs/practicesession/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0825 | django | URL | admin:programs_practicesession_history | admin/programs/practicesession/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0826 | django | URL | admin:programs_practicesession_add | admin/programs/practicesession/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0827 | django | URL | admin:programs_proposalcomment_changelist | admin/programs/proposalcomment/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0828 | django | URL | admin: | admin/programs/proposalcomment/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0829 | django | URL | admin:programs_proposalcomment_change | admin/programs/proposalcomment/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0830 | django | URL | admin:programs_proposalcomment_delete | admin/programs/proposalcomment/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0831 | django | URL | admin:programs_proposalcomment_history | admin/programs/proposalcomment/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0832 | django | URL | admin:programs_proposalcomment_add | admin/programs/proposalcomment/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0833 | django | URL | admin:programs_proposalreview_changelist | admin/programs/proposalreview/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0834 | django | URL | admin: | admin/programs/proposalreview/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0835 | django | URL | admin:programs_proposalreview_change | admin/programs/proposalreview/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0836 | django | URL | admin:programs_proposalreview_delete | admin/programs/proposalreview/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0837 | django | URL | admin:programs_proposalreview_history | admin/programs/proposalreview/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0838 | django | URL | admin:programs_proposalreview_add | admin/programs/proposalreview/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0839 | django | URL | admin:programs_trainingcourse_changelist | admin/programs/trainingcourse/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0840 | django | URL | admin: | admin/programs/trainingcourse/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0841 | django | URL | admin:programs_trainingcourse_change | admin/programs/trainingcourse/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0842 | django | URL | admin:programs_trainingcourse_delete | admin/programs/trainingcourse/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0843 | django | URL | admin:programs_trainingcourse_history | admin/programs/trainingcourse/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0844 | django | URL | admin:programs_trainingcourse_add | admin/programs/trainingcourse/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0845 | django | URL | admin:programs_trainingenrollment_changelist | admin/programs/trainingenrollment/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0846 | django | URL | admin: | admin/programs/trainingenrollment/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0847 | django | URL | admin:programs_trainingenrollment_change | admin/programs/trainingenrollment/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0848 | django | URL | admin:programs_trainingenrollment_delete | admin/programs/trainingenrollment/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0849 | django | URL | admin:programs_trainingenrollment_history | admin/programs/trainingenrollment/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0850 | django | URL | admin:programs_trainingenrollment_add | admin/programs/trainingenrollment/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0851 | django | URL | admin:public_portal_contactsubmission_changelist | admin/public_portal/contactsubmission/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0852 | django | URL | admin: | admin/public_portal/contactsubmission/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0853 | django | URL | admin:public_portal_contactsubmission_change | admin/public_portal/contactsubmission/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0854 | django | URL | admin:public_portal_contactsubmission_delete | admin/public_portal/contactsubmission/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0855 | django | URL | admin:public_portal_contactsubmission_history | admin/public_portal/contactsubmission/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0856 | django | URL | admin:public_portal_contactsubmission_add | admin/public_portal/contactsubmission/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0857 | django | URL | admin:view_on_site | admin/r/<path:content_type_id>/<path:object_id>/ | NOT TESTED | VERIFIED | page_qa • Đích chuyển hướng khớp get_absolute_url của show. |
| F0858 | django | URL | admin:recruitment_application_changelist | admin/recruitment/application/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0859 | django | URL | admin: | admin/recruitment/application/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0860 | django | URL | admin:recruitment_application_change | admin/recruitment/application/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0861 | django | URL | admin:recruitment_application_delete | admin/recruitment/application/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0862 | django | URL | admin:recruitment_application_history | admin/recruitment/application/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0863 | django | URL | admin:recruitment_application_add | admin/recruitment/application/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0864 | django | URL | admin:recruitment_recruitmentround_changelist | admin/recruitment/recruitmentround/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0865 | django | URL | admin: | admin/recruitment/recruitmentround/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0866 | django | URL | admin:recruitment_recruitmentround_change | admin/recruitment/recruitmentround/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0867 | django | URL | admin:recruitment_recruitmentround_delete | admin/recruitment/recruitmentround/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0868 | django | URL | admin:recruitment_recruitmentround_history | admin/recruitment/recruitmentround/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0869 | django | URL | admin:recruitment_recruitmentround_add | admin/recruitment/recruitmentround/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0870 | django | URL | admin:registrations_ticket_changelist | admin/registrations/ticket/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0871 | django | URL | admin: | admin/registrations/ticket/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0872 | django | URL | admin:registrations_ticket_change | admin/registrations/ticket/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0873 | django | URL | admin:registrations_ticket_delete | admin/registrations/ticket/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0874 | django | URL | admin:registrations_ticket_history | admin/registrations/ticket/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0875 | django | URL | admin:registrations_ticket_add | admin/registrations/ticket/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0876 | django | URL | admin:registrations_tickettransfer_changelist | admin/registrations/tickettransfer/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0877 | django | URL | admin: | admin/registrations/tickettransfer/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0878 | django | URL | admin:registrations_tickettransfer_change | admin/registrations/tickettransfer/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0879 | django | URL | admin:registrations_tickettransfer_delete | admin/registrations/tickettransfer/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0880 | django | URL | admin:registrations_tickettransfer_history | admin/registrations/tickettransfer/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0881 | django | URL | admin:registrations_tickettransfer_add | admin/registrations/tickettransfer/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0882 | django | URL | admin:registrations_waitlistentry_changelist | admin/registrations/waitlistentry/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0883 | django | URL | admin: | admin/registrations/waitlistentry/<path:object_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0884 | django | URL | admin:registrations_waitlistentry_change | admin/registrations/waitlistentry/<path:object_id>/change/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0885 | django | URL | admin:registrations_waitlistentry_delete | admin/registrations/waitlistentry/<path:object_id>/delete/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0886 | django | URL | admin:registrations_waitlistentry_history | admin/registrations/waitlistentry/<path:object_id>/history/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0887 | django | URL | admin:registrations_waitlistentry_add | admin/registrations/waitlistentry/add/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0888 | events | URL | events:certificate | chungnhan/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0889 | events | URL | events:cert_verify | chungnhan/xacthuc/<str:code>/<str:token>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0890 | organizing | URL | organizing:claim | congviec/<int:pk>/nhan/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0891 | organizing | URL | organizing:update | congviec/<int:pk>/sua/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0892 | organizing | URL | organizing:set_status | congviec/<int:pk>/trangthai/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0893 | organizing | URL | organizing:delete | congviec/<int:pk>/xoa/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0894 | organizing | URL | organizing:department_list | congviec/ban/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0895 | organizing | URL | organizing:department_detail | congviec/ban/<slug:slug>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0896 | organizing | URL | organizing:department_update | congviec/ban/<slug:slug>/sua/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0897 | organizing | URL | organizing:department_delete | congviec/ban/<slug:slug>/xoa/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0898 | organizing | URL | organizing:department_create | congviec/ban/tao/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0899 | organizing | URL | organizing:assign | congviec/giao-viec/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0900 | organizing | URL | organizing:expense_receipt | congviec/khoanchi/<int:pk>/hoadon/ | NOT TESTED | VERIFIED | core/test_security_phase1.py L104 • đối chiếu PNG, khách chuyển hướng, thành viên 403 |
| F0901 | organizing | URL | organizing:expense_update | congviec/khoanchi/<int:pk>/sua/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0902 | organizing | URL | organizing:expense_delete | congviec/khoanchi/<int:pk>/xoa/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0903 | organizing | URL | organizing:private_vault_receipt | congviec/private-vault/<path:rel_path> | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0904 | organizing | URL | organizing:board | congviec/sukien/<int:event_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0905 | organizing | URL | organizing:ai_suggest | congviec/sukien/<int:event_id>/ai/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0906 | organizing | URL | organizing:report | congviec/sukien/<int:event_id>/baocao/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0907 | organizing | URL | organizing:report_markdown | congviec/sukien/<int:event_id>/baocao/markdown/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0908 | organizing | URL | organizing:report_generate | congviec/sukien/<int:event_id>/baocao/tao/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0909 | organizing | URL | organizing:budget | congviec/sukien/<int:event_id>/ngansach/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0910 | organizing | URL | organizing:budget_csv | congviec/sukien/<int:event_id>/ngansach/csv/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0911 | organizing | URL | organizing:expense_create | congviec/sukien/<int:event_id>/ngansach/them/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0912 | organizing | URL | organizing:create | congviec/sukien/<int:event_id>/tao/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0913 | organizing | URL | organizing:my_tasks | congviec/viec-cua-toi/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0914 | pages | URL | pages:for_organizers | danh-cho-ban-to-chuc/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0915 | pages | URL | pages:for_members | danh-cho-thanh-vien/ | NOT TESTED | VERIFIED | page_qa • Danh sách khách giới hạn 3 show, loại nội bộ. |
| F0916 | pages | URL | pages:design_system | dev/design-system/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0917 | pages | URL | pages:nhip_showcase | dev/kmg-nhip/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0918 | pages | URL | pages:about | gioi-thieu/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0919 | core | URL | health | health/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0920 | events | URL | events:calendar | lich/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0921 | events | URL | events:tt_delete | loaive/<int:pk>/xoa/ | NOT TESTED | VERIFIED | route_qa • POST xóa hạng vé chưa bán, giữ nguyên sự kiện. |
| F0922 | notifications | URL | pwa_manifest | manifest.webmanifest | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0923 | feedback | URL | feedback:send | phanhoi/gui/<int:event_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0924 | feedback | URL | feedback:list | phanhoi/sukien/<int:event_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0925 | feedback | URL | feedback:ai_summarize | phanhoi/sukien/<int:event_id>/ai/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0926 | public_portal | URL | public_portal:home | portal/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0927 | events | URL | events:list | sukien/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0928 | events | URL | events:detail | sukien/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0929 | events | URL | events:ics | sukien/<int:pk>/lich.ics | NOT TESTED | VERIFIED | route_qa • Lịch iCalendar có VEVENT và đúng tên show công khai. |
| F0930 | events | URL | events:tt_create | sukien/<int:pk>/loaive/them/ | PASS | VERIFIED | route_qa • HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa. |
| F0931 | events | URL | events:update | sukien/<int:pk>/sua/ | PASS | VERIFIED | route_qa • HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa. |
| F0932 | events | URL | events:set_status | sukien/<int:pk>/trangthai/ | NOT TESTED | VERIFIED | route_qa • POST mở bán cho show nháp và đọc lại trạng thái từ MySQL. |
| F0933 | events | URL | events:media_ai | sukien/<int:pk>/truyenthong/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0934 | events | URL | events:create | sukien/tao/ | PASS | VERIFIED | route_qa • HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa. |
| F0935 | notifications | URL | pwa_service_worker | sw.js | NOT TESTED | VERIFIED | page_qa • Script JS có đăng ký listener và fetch. |
| F0936 | accounts | URL | accounts:register | taikhoan/dangky/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0937 | accounts | URL | accounts:login | taikhoan/dangnhap/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0938 | accounts | URL | accounts:logout | taikhoan/dangxuat/ | NOT TESTED | VERIFIED | route_qa • POST đăng xuất xóa định danh khỏi phiên. |
| F0939 | accounts | URL | accounts:password_reset_confirm | taikhoan/datlai/<uidb64>/<token>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0940 | django | URL | accounts:password_reset_complete | taikhoan/datlai/xong/ | NOT TESTED | VERIFIED | page_qa • GET đúng thông báo và liên kết đăng nhập, không gửi thư. |
| F0941 | accounts | URL | accounts:password_change | taikhoan/doimatkhau/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0942 | accounts | URL | accounts:profile | taikhoan/hoso/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0943 | accounts | URL | accounts:audit_log | taikhoan/nhatky/ | NOT TESTED | VERIFIED | page_qa • Có bản ghi audit cho quản trị, từ chối thành viên. |
| F0944 | accounts | URL | accounts:user_list | taikhoan/quanly/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0945 | accounts | URL | accounts:user_lock | taikhoan/quanly/<int:pk>/khoa/ | NOT TESTED | VERIFIED | page_qa • Admin khóa tài khoản tổng hợp, kiểm tra cờ trong DB. |
| F0946 | accounts | URL | accounts:user_assign_leadership | taikhoan/quanly/<int:pk>/lanh-dao/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0947 | accounts | URL | accounts:user_end_leadership | taikhoan/quanly/<int:pk>/nhiem-ky/<int:appt_pk>/ket-thuc/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0948 | accounts | URL | accounts:user_role | taikhoan/quanly/<int:pk>/role/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0949 | accounts | URL | accounts:password_reset | taikhoan/quenmatkhau/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0950 | django | URL | accounts:password_reset_done | taikhoan/quenmatkhau/dagui/ | NOT TESTED | VERIFIED | page_qa • GET đúng thông báo và liên kết đăng nhập, không gửi thư. |
| F0951 | accounts | URL | accounts:sessions | taikhoan/thietbi/ | NOT TESTED | VERIFIED | route_qa • GET xác nhận đúng phiên thiết bị của chủ sở hữu và ẩn phiên người khác. |
| F0952 | accounts | URL | accounts:session_revoke | taikhoan/thietbi/<int:pk>/thuhoi/ | NOT TESTED | VERIFIED | route_qa • POST thu hồi phiên trên web, kiểm đúng timestamp trong DB. |
| F0953 | accounts | URL | accounts:session_revoke_others | taikhoan/thietbi/thuhoi-khac/ | NOT TESTED | VERIFIED | route_qa • Thu hồi hết phiên khác của một tài khoản và giữ nguyên phiên ngoài tài khoản. |
| F0954 | accounts | URL | accounts:membership_status | taikhoan/trang-thai/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0955 | accounts | URL | accounts:resend_verify_email | taikhoan/xacminh-email-lai/ | NOT TESTED | VERIFIED | page_qa • Liên kết mới chỉ gửi đến locmem của tài khoản thử. |
| F0956 | accounts | URL | accounts:verify_email | taikhoan/xacminh-email/<str:token>/ | NOT TESTED | VERIFIED | page_qa • Mở liên kết từ hộp thư thử, trạng thái xác minh đã ghi đúng người. |
| F0957 | accounts | URL | accounts:verify_otp | taikhoan/xacminh-otp/ | NOT TESTED | VERIFIED | page_qa • Đánh dấu OTP đã dùng, email đã xác minh, không nâng quyền. |
| F0958 | accounts | URL | accounts:resend_otp | taikhoan/xacminh-otp/gui-lai/ | NOT TESTED | VERIFIED | page_qa • Phát hành challenge và thư locmem cho đúng tài khoản thử. |
| F0959 | accounts | URL | accounts:verify_email | taikhoan/xacminh/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0960 | notifications | URL | notifications:list | thongbao/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0961 | notifications | URL | notifications:open | thongbao/<int:pk>/mo/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0962 | notifications | URL | notifications:update_preferences | thongbao/cai-dat/ | NOT TESTED | VERIFIED | route_qa • Web POST cập nhật đủ các kênh đã chọn và bỏ chọn. |
| F0963 | notifications | URL | notifications:read_all | thongbao/doc-het/ | NOT TESTED | VERIFIED | route_qa • POST đánh dấu đúng thông báo, thông báo của thành viên khác vẫn chưa đọc. |
| F0964 | events | URL | events:dashboard | thongke/ | NOT TESTED | VERIFIED | route_qa • Trang thống kê trả tổng bán và doanh thu khớp từng show trong bảng hiển thị. |
| F0965 | pages | URL | pages:dashboard | tong-quan/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0966 | aiassist | URL | aiassist:chat | troly/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0967 | aiassist | URL | aiassist:chat_feedback_api | troly/danh-gia/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0968 | aiassist | URL | aiassist:music_profile_api | troly/ho-so-nhac/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0969 | aiassist | URL | aiassist:chat_api | troly/hoi/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0970 | aiassist | URL | aiassist:studio | troly/huan-luyen/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0971 | aiassist | URL | aiassist:studio_run_pipeline | troly/huan-luyen/chay-pipeline/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0972 | aiassist | URL | aiassist:studio_eval | troly/huan-luyen/kiem-dinh/ | NOT TESTED | VERIFIED | page_qa • Chủ nhiệm POST chạy evaluator ngắn và nhận kết quả đạt. |
| F0973 | aiassist | URL | aiassist:research_datasets | troly/huan-luyen/music-coach/datasets/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0974 | aiassist | URL | aiassist:research_dataset | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0975 | aiassist | URL | aiassist:research_export | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/export/<str:format>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0976 | aiassist | URL | aiassist:research_annotation | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0977 | aiassist | URL | aiassist:research_photo | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/file/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_studio.py L208 • ảnh, từ chối người khác |
| F0978 | aiassist | URL | aiassist:research_suggest | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/suggest/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0979 | aiassist | URL | aiassist:research_debug | troly/huan-luyen/music-coach/debug/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_studio.py L120 • HTML nhân viên, 403/404 |
| F0980 | aiassist | URL | aiassist:research_debug_api | troly/huan-luyen/music-coach/debug/analyze/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_studio.py L148 • baseline, engine và CSRF |
| F0981 | aiassist | URL | aiassist:research_demo | troly/huan-luyen/music-coach/demo/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_demo.py L21 • nội dung demo, quyền, tắt PROD |
| F0982 | aiassist | URL | aiassist:research_demo_audio | troly/huan-luyen/music-coach/demo/audio/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_demo.py L21 • âm thanh demo, phạm vi quyền |
| F0983 | aiassist | URL | aiassist:research_demo_photo | troly/huan-luyen/music-coach/demo/photo/<str:photo_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0984 | aiassist | URL | aiassist:research_synthetic | troly/huan-luyen/music-coach/demo/synthetic/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0985 | aiassist | URL | aiassist:research_synthetic_asset | troly/huan-luyen/music-coach/demo/synthetic/<slug:group>/<slug:sample_id>/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_synthetic.py L110 • khớp byte, sửa tệp bị từ chối |
| F0986 | aiassist | URL | aiassist:research_experiments | troly/huan-luyen/music-coach/experiments/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F0987 | aiassist | URL | aiassist:research_run_export | troly/huan-luyen/music-coach/experiments/<int:run_id>/<str:format>/ | NOT TESTED | VERIFIED | aiassist/music_coach/research/test_studio.py L302 • chủ sở hữu và 404 ngoài quyền |
| F0988 | aiassist | URL | aiassist:studio_eval_export | troly/huan-luyen/xuat-eval/ | NOT TESTED | VERIFIED | page_qa • Ghi hai log cùng câu khác phân loại, JSONL mặc định chỉ xuất một dòng công khai. |
| F0989 | aiassist | URL | aiassist:studio_export | troly/huan-luyen/xuat-jsonl/ | NOT TESTED | VERIFIED | aiassist/test_llmops.py L227 • cấu trúc JSONL và số hàng |
| F0990 | aiassist | URL | aiassist:music_coach | troly/music-coach/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0991 | aiassist | URL | aiassist:music_coach_analyze | troly/music-coach/phan-tich/ | NOT TESTED | VERIFIED | aiassist/music_coach/tests.py L124 • mock, xác thực, CSRF và giới hạn lượt |
| F0992 | aiassist | URL | aiassist:chat_stream_api | troly/stream/ | NOT TESTED | VERIFIED | aiassist/test_providers.py L204 • stream giả lập và kết quả cuối |
| F0993 | recruitment | URL | recruitment:home | tuyen-thanh-vien/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0994 | recruitment | URL | recruitment:my_application | tuyen-thanh-vien/don-cua-toi/ | NOT TESTED | VERIFIED | route_qa • So danh sách đơn trong giao diện với các đơn của chính chủ. |
| F0995 | recruitment | URL | recruitment:withdraw | tuyen-thanh-vien/don/<int:pk>/rut/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0996 | recruitment | URL | recruitment:round_update | tuyen-thanh-vien/dot/<int:pk>/sua/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0997 | recruitment | URL | recruitment:round_create | tuyen-thanh-vien/dot/tao/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0998 | recruitment | URL | recruitment:review_list | tuyen-thanh-vien/duyet/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0999 | recruitment | URL | recruitment:review_detail | tuyen-thanh-vien/duyet/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1000 | recruitment | URL | recruitment:apply | tuyen-thanh-vien/nop-don/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1001 | registrations | URL | registrations:transfer | ve/<int:pk>/chuyen/ | NOT TESTED | VERIFIED | registrations/test_v731_flows.py • đổi quyền sở hữu, chủ cũ mất quyền in |
| F1002 | registrations | URL | registrations:cancel | ve/<int:pk>/huy/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1003 | registrations | URL | registrations:print | ve/<int:pk>/in/ | NOT TESTED | VERIFIED | registrations/test_v731_flows.py • QR và quyền in sau chuyển |
| F1004 | registrations | URL | registrations:checkin | ve/checkin/<int:event_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1005 | registrations | URL | registrations:checkin_scan | ve/checkin/<int:event_id>/quet/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1006 | registrations | URL | registrations:checkin_progress | ve/checkin/<int:event_id>/tiendo/ | NOT TESTED | VERIFIED | registrations/test_v731_flows.py • số liệu tiến độ |
| F1007 | registrations | URL | registrations:waitlist_leave | ve/cho/<int:pk>/roi/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1008 | registrations | URL | registrations:waitlist_join | ve/cho/<int:ticket_type_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1009 | registrations | URL | registrations:my_tickets | ve/cua-toi/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1010 | registrations | URL | registrations:book | ve/dangky/<int:event_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1011 | registrations | URL | registrations:participants | ve/thamgia/<int:event_id>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1012 | registrations | URL | registrations:participants_csv | ve/thamgia/<int:event_id>/csv/ | NOT TESTED | VERIFIED | registrations/test_v731_flows.py • dữ liệu CSV người tham gia |
| F1013 | registrations | URL | registrations:payment_list | ve/thanhtoan/ | NOT TESTED | VERIFIED | registrations/test_v731_flows.py • đối chiếu tiền chờ theo quyền |
| F1014 | registrations | URL | registrations:payment_confirm | ve/thanhtoan/<int:pk>/xacnhan/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1015 | registrations | URL | registrations:payment_confirm_booking | ve/thanhtoan/nhom/<str:ref>/xacnhan/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1016 | registrations | URL | registrations:sepay_webhook | ve/thanhtoan/webhook/sepay/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1017 | organization | URL | organization:workspace_home | workspace/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1018 | organization | URL | organization:department_detail | workspace/ban/<slug:slug>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1019 | organization | URL | organization:department_appoint_deputy | workspace/ban/<slug:slug>/bo-nhiem-pho-ban/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F1020 | programs | URL | programs:department_add_showcase | workspace/ban/<slug:slug>/showcase/them/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F1021 | organization | URL | organization:department_screen_application | workspace/ban/<slug:slug>/so-duyet-don/<int:pk>/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F1022 | organization | URL | organization:department_grant_bundle | workspace/ban/<slug:slug>/uy-quyen/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F1023 | organization | URL | organization:department_verify_skill | workspace/ban/<slug:slug>/xac-minh-skill/<int:pk>/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F1024 | operations | URL | operations:task_list | workspace/cong-viec/ | NOT TESTED | VERIFIED | route_qa • So ID công việc được phân của hai thành viên. |
| F1025 | operations | URL | operations:task_detail | workspace/cong-viec/<int:pk>/ | NOT TESTED | VERIFIED | route_qa • Mở nhiệm vụ thuộc người nhận, so PK DB và tiêu đề HTML. |
| F1026 | operations | URL | operations:download_submission | workspace/cong-viec/tep-nop/<int:submission_id>/ | NOT TESTED | VERIFIED | operations/test_phase2_operations.py L301 • so byte và 403 |
| F1027 | evaluations | URL | evaluations:hub | workspace/danh-gia/ | NOT TESTED | VERIFIED | page_qa • So quyền Chủ nhiệm và thành viên trên cờ can_finalize_club |
| F1028 | evaluations | URL | evaluations:detail | workspace/danh-gia/<int:pk>/ | NOT TESTED | VERIFIED | page_qa • Đúng ID phiếu đánh giá được chọn. |
| F1029 | evaluations | URL | evaluations:draft_new | workspace/danh-gia/soan-moi/ | NOT TESTED | NOT TESTED | Thiếu assertion riêng |
| F1030 | programs | URL | programs:training_practice_hub | workspace/dao-tao/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1031 | programs | URL | programs:proposal_hub | workspace/de-xuat/ | NOT TESTED | VERIFIED | page_qa • Phân biệt vai trò cố vấn và thành viên. |
| F1032 | programs | URL | programs:proposal_detail | workspace/de-xuat/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1033 | organization | URL | organization:advisor_overview | workspace/giam-sat/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1034 | operations | URL | operations:discipline_center | workspace/ky-luat/ | NOT TESTED | VERIFIED | route_qa • So toàn bộ ID hồ sơ của chính thành viên trên web. |
| F1035 | social | URL | social:feed | workspace/mang-xa-hoi/ | NOT TESTED | VERIFIED | route_qa • Bài cá nhân mới chỉ thấy ở feed cá nhân của tác giả. |
| F1036 | social | URL | social:post_detail | workspace/mang-xa-hoi/bai/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1037 | social | URL | social:attachment_download | workspace/mang-xa-hoi/tep/<int:pk>/ | NOT TESTED | VERIFIED | social/test_phase4_social.py L373–391 • nosniff, private, từ chối ngoài quyền |
| F1038 | social | URL | social:music_hub | workspace/nhac/ | NOT TESTED | VERIFIED | route_qa • Playlist riêng mới tạo xuất hiện đúng cho chủ, không xuất hiện trong mục của người khác. |
| F1039 | social | URL | social:playlist_detail | workspace/nhac/playlist/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1040 | evaluations | URL | evaluations:analytics | workspace/phan-tich/ | NOT TESTED | VERIFIED | page_qa • So quyền Chủ nhiệm và thành viên trên cờ can_club |
| F1041 | evaluations | URL | evaluations:analytics_csv | workspace/phan-tich/bao-cao.csv | NOT TESTED | VERIFIED | route_qa • Chủ nhiệm xuất đúng báo cáo CSV, thành viên thường bị từ chối. |
| F1042 | organization | URL | organization:governance_center | workspace/quan-tri/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1043 | operations | URL | operations:event_hub | workspace/su-kien/ | NOT TESTED | VERIFIED | page_qa • So quyền Chủ nhiệm và thành viên trên cờ can_approve_club_event |
| F1044 | operations | URL | operations:event_detail | workspace/su-kien/<int:pk>/ | NOT TESTED | VERIFIED | page_qa • Đối chiếu ID hai sự kiện nội bộ với DB. |
| F1045 | finance | URL | finance:hub | workspace/tai-chinh/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1046 | finance | URL | finance:transaction_detail | workspace/tai-chinh/phieu/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1047 | finance | URL | finance:transaction_receipt | workspace/tai-chinh/phieu/<int:pk>/chung-tu/ | NOT TESTED | VERIFIED | finance/test_rc1_regressions.py L304 • PDF khớp byte, private no-store |
| F1048 | finance | URL | finance:ledger_csv | workspace/tai-chinh/so-cai.csv | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1049 | programs | URL | programs:document_vault | workspace/tai-lieu/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1050 | programs | URL | programs:document_detail | workspace/tai-lieu/<int:pk>/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1051 | programs | URL | programs:document_download | workspace/tai-lieu/<int:pk>/tai-xuong/ | NOT TESTED | VERIFIED | programs/test_phase3_programs.py L495 • byte, nosniff, từ chối ngoài phạm vi |
| F1052 | organization | URL | organization:member_lifecycle | workspace/thanh-vien/<int:user_id>/lich-su/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1053 | social | URL | social:messaging_inbox | workspace/tin-nhan/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1054 | social | URL | social:conversation_detail | workspace/tin-nhan/<int:pk>/ | NOT TESTED | VERIFIED | route_qa • Chủ phòng mở được, người vừa rời phòng bị từ chối. |
| F1055 | social | URL | social:abuse_reports | workspace/tin-nhan/bao-cao/ | NOT TESTED | VERIFIED | page_qa • Đúng tập ID khi có quyền, từ chối thành viên. |
| F1056 | social | URL | social:chat_sync | workspace/tin-nhan/dong-bo/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1057 | social | URL | social:chat_attachment_download | workspace/tin-nhan/tep/<int:pk>/ | NOT TESTED | VERIFIED | core/test_security_phase2.py L80 • byte, attachment, nosniff |
| F1058 | organization | URL | organization:apply_membership | workspace/ung-tuyen/ | PASS | Kế thừa | Xem cùng ID ở V7.3.2 |
