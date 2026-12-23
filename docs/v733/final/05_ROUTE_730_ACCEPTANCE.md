# 730 URL và API • phạm vi bằng chứng

Đếm lại resolver settings_test theo cặp pattern và tên, giữ cả số lần trùng. 641 URL + 89 API, khớp 730/730 với [danh sách ban đầu](../07_FULL_FEATURE_MATRIX.md). Có 729 hợp đồng có bằng chứng và 1 ngoại lệ F0419 chỉ đăng ký khi DEBUG. Không mất route. Pass ở bảng chỉ áp dụng cho hành vi nêu trong từng dòng. Không đồng nghĩa mọi màn hình, phương thức hay tổ hợp quyền đều đã đạt.

581 dòng kế thừa [V7.3.2](../../v732/15_FULL_REGRESSION_MATRIX.md) theo ID. Trong 111 dòng đã bổ sung trước đây, route_qa và page_qa chạy lại trên QA tổng hợp 57 + 33 hợp đồng, còn lại đối chiếu với suite. Các ca thuộc phạm vi có khách và bảy vai trò từ người ngoài, thành viên, trưởng ban, phó chủ nhiệm, chủ nhiệm, cố vấn đến admin. Chưa thử mọi vai trò trên từng tuyến.

37 mục thiếu được bổ sung trong 26 test Django. Mỗi liên kết trỏ tới hàm tạo fixture, gọi bằng người dùng cụ thể và kiểm phản hồi hoặc dữ liệu liên quan. HTTP trong bảng là kỳ vọng đã khớp. API ghi còn kiểm ok của JSON. Với tải tệp có kiểm byte và quyền. Các ca dùng TestCase rollback sau mỗi test, script QA cũng rollback. Research và AI dùng cấu hình thử. Không ghi dữ liệu thật.

| Module | Tổng | Pass | Fail | Chưa thử | Bị mất | Loại trừ | Trong đó kế thừa |
| --- | --- | --- | --- | --- | --- | --- | --- |
| accounts | 22 | 22 | 0 | 0 | 0 | 0 | 10 |
| aiassist | 27 | 27 | 0 | 0 | 0 | 0 | 13 |
| core | 1 | 1 | 0 | 0 | 0 | 0 | 1 |
| django | 471 | 470 | 0 | 0 | 0 | 1 | 454 |
| evaluations | 14 | 14 | 0 | 0 | 0 | 0 | 3 |
| events | 13 | 13 | 0 | 0 | 0 | 0 | 6 |
| feedback | 3 | 3 | 0 | 0 | 0 | 0 | 2 |
| finance | 12 | 12 | 0 | 0 | 0 | 0 | 6 |
| notifications | 6 | 6 | 0 | 0 | 0 | 0 | 3 |
| operations | 21 | 21 | 0 | 0 | 0 | 0 | 5 |
| organization | 29 | 29 | 0 | 0 | 0 | 0 | 12 |
| organizing | 24 | 24 | 0 | 0 | 0 | 0 | 17 |
| pages | 7 | 7 | 0 | 0 | 0 | 0 | 6 |
| programs | 20 | 20 | 0 | 0 | 0 | 0 | 9 |
| public_portal | 2 | 2 | 0 | 0 | 0 | 0 | 2 |
| recruitment | 8 | 8 | 0 | 0 | 0 | 0 | 7 |
| registrations | 16 | 16 | 0 | 0 | 0 | 0 | 11 |
| social | 34 | 34 | 0 | 0 | 0 | 0 | 14 |


| ID | Module | Loại | Tên | Pattern | Kết quả | Nguồn | Bằng chứng |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0001 | organization | API | api_v1:admin_assign_leadership | api/v1/admin/leadership/ | VERIFIED | Bổ sung | POST 201 • admin bổ nhiệm, bản ghi đúng Ban và active • [test_F0001_F0008_api_appointment](../../../organization/test_v733_acceptance.py#L178) |
| F0002 | evaluations | API | api_v1:analytics_export_csv | api/v1/analytics/export/ | VERIFIED | Đối chiếu | CSV có hàng dữ liệu, đúng định dạng, cấm cache và từ chối vai trò không có quyền. |
| F0003 | evaluations | API | api_v1:analytics_summary | api/v1/analytics/summary/ | VERIFIED | Đối chiếu | Đúng PK và tên Ban khi lọc theo Ban. |
| F0004 | operations | API | api_v1:announcements | api/v1/announcements/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0005 | operations | API | api_v1:appeals | api/v1/appeals/ | VERIFIED | Đối chiếu | GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách. |
| F0006 | operations | API | api_v1:appeal_adjudicate | api/v1/appeals/<int:pk>/adjudicate/ | VERIFIED | Bổ sung | POST 200 • phó chủ nhiệm giải quyết khiếu nại • [test_F0006_appeal](../../../organization/test_v733_acceptance.py#L75) |
| F0007 | organization | API | api_v1:appointments_create | api/v1/appointments/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0008 | organization | API | api_v1:appointment_end | api/v1/appointments/<int:pk>/end/ | VERIFIED | Bổ sung | POST 200 • admin kết thúc chức vụ và ghi thời điểm • [test_F0001_F0008_api_appointment](../../../organization/test_v733_acceptance.py#L178) |
| F0009 | organization | API | api_v1:auth_me | api/v1/auth/me/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0010 | organization | API | api_v1:auth_otp_send | api/v1/auth/otp/send/ | VERIFIED | Đối chiếu | Gửi lại vào locmem và vô hiệu challenge trước của đúng tài khoản. |
| F0011 | organization | API | api_v1:auth_otp_verify | api/v1/auth/otp/verify/ | VERIFIED | Đối chiếu | Mã lấy từ hộp thư QA kích hoạt email, quyền nội bộ vẫn bị giới hạn. |
| F0012 | organization | API | api_v1:auth_register | api/v1/auth/register/ | VERIFIED | Đối chiếu | POST tạo khách chờ xác minh, gửi tới hộp thư locmem tổng hợp. |
| F0013 | organization | API | api_v1:auth_sessions | api/v1/auth/sessions/ | VERIFIED | Đối chiếu | GET so ID với ORM của chủ tài khoản. |
| F0014 | organization | API | api_v1:auth_session_revoke | api/v1/auth/sessions/<int:pk>/revoke/ | VERIFIED | Đối chiếu | Chủ phiên thu hồi, DB đặt revoked_at, phiên tài khoản khác trả 404. |
| F0015 | operations | API | api_v1:club_events | api/v1/club-events/ | VERIFIED | Đối chiếu | GET đúng toàn bộ PK hồ sơ sự kiện cho chủ nhiệm. |
| F0016 | operations | API | api_v1:club_event_review | api/v1/club-events/<int:pk>/review/ | VERIFIED | Bổ sung | POST 200 • chủ nhiệm duyệt show • [test_F0016_review](../../../organization/test_v733_acceptance.py#L54) |
| F0017 | operations | API | api_v1:club_event_rsvp | api/v1/club-events/<int:pk>/rsvp/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0018 | organization | API | api_v1:departments_list | api/v1/departments/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0019 | organization | API | api_v1:department_detail | api/v1/departments/<slug:slug>/ | VERIFIED | Đối chiếu | So slug, tên của từng Ban active với DB. |
| F0020 | organization | API | api_v1:department_members | api/v1/departments/<slug:slug>/members/ | VERIFIED | Đối chiếu | Đối chiếu toàn bộ ID thành viên theo đúng Ban đang hoạt động. |
| F0021 | operations | API | api_v1:discipline_cases | api/v1/discipline-cases/ | VERIFIED | Đối chiếu | So tập hồ sơ của chính thành viên và danh sách cho Chủ nhiệm. |
| F0022 | operations | API | api_v1:discipline_case_resolve | api/v1/discipline-cases/<int:pk>/resolve/ | VERIFIED | Bổ sung | POST 200 • chủ nhiệm giải quyết kỷ luật • [test_F0022_discipline](../../../organization/test_v733_acceptance.py#L63) |
| F0023 | programs | API | api_v1:documents | api/v1/documents/ | VERIFIED | Đối chiếu | Danh mục vault của 3 vai trò khớp tập tài liệu theo chính sách. |
| F0024 | programs | API | api_v1:document_detail | api/v1/documents/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0025 | programs | API | api_v1:document_acl | api/v1/documents/<int:pk>/acl/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0026 | programs | API | api_v1:document_break_glass | api/v1/documents/<int:pk>/break-glass/ | VERIFIED | Bổ sung | POST 201 • chủ nhiệm truy cập đặc biệt, có audit • [test_F0026_F0027_vault](../../../organization/test_v733_acceptance.py#L148) |
| F0027 | programs | API | api_v1:document_download | api/v1/documents/<int:pk>/download/ | VERIFIED | Bổ sung | GET 200/403 • trưởng ban tải đúng byte, khác Ban bị từ chối • [test_F0026_F0027_vault](../../../organization/test_v733_acceptance.py#L148) |
| F0028 | evaluations | API | api_v1:evaluations_list | api/v1/evaluations/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0029 | evaluations | API | api_v1:evaluations_detail | api/v1/evaluations/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0030 | evaluations | API | api_v1:evaluations_finalize | api/v1/evaluations/<int:pk>/finalize/ | VERIFIED | Bổ sung | POST 200 • trưởng ban chốt đánh giá CONFIRMED • [test_F0030_F0031_finalize_and_reply](../../../organization/test_v733_acceptance.py#L97) |
| F0031 | evaluations | API | api_v1:evaluations_response | api/v1/evaluations/<int:pk>/response/ | VERIFIED | Bổ sung | POST 201 • thành viên phản hồi đúng tác giả • [test_F0030_F0031_finalize_and_reply](../../../organization/test_v733_acceptance.py#L97) |
| F0032 | evaluations | API | api_v1:evaluations_my | api/v1/evaluations/my/ | VERIFIED | Đối chiếu | GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách. |
| F0033 | finance | API | api_v1:finance_contributions | api/v1/finance/contributions/ | VERIFIED | Đối chiếu | POST tạo khoản đóng góp đúng thành viên và số tiền. |
| F0034 | finance | API | api_v1:finance_ledger_export | api/v1/finance/export/ | VERIFIED | Đối chiếu | CSV có hàng dữ liệu, đúng định dạng, cấm cache và từ chối vai trò không có quyền. |
| F0035 | finance | API | api_v1:finance_my_contributions | api/v1/finance/my-contributions/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0036 | finance | API | api_v1:finance_summary | api/v1/finance/summary/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0037 | finance | API | api_v1:finance_transactions | api/v1/finance/transactions/ | VERIFIED | Đối chiếu | Danh sách ledger khớp PK, thành viên thường không có quyền. |
| F0038 | finance | API | api_v1:finance_transaction_detail | api/v1/finance/transactions/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0039 | finance | API | api_v1:finance_transaction_adjust | api/v1/finance/transactions/<int:pk>/adjust/ | VERIFIED | Đối chiếu | Tạo bút toán liên kết phiếu gốc, số tiền phiếu cũ giữ nguyên. |
| F0040 | finance | API | api_v1:finance_transaction_review | api/v1/finance/transactions/<int:pk>/review/ | VERIFIED | Đối chiếu | Người duyệt khác người lập, kiểm trạng thái CONFIRMED và người duyệt. |
| F0041 | organization | API | api_v1:member_lifecycle | api/v1/members/<int:user_id>/lifecycle/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0042 | organization | API | api_v1:members_promote | api/v1/members/promote/ | VERIFIED | Bổ sung | POST 201 • chủ nhiệm thăng cấp thành viên • [test_F1021_F0042_guest](../../../organization/test_v733_acceptance.py#L228) |
| F0043 | social | API | api_v1:message_react | api/v1/messages/<int:pk>/react/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0044 | social | API | api_v1:message_recall | api/v1/messages/<int:pk>/recall/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0045 | social | API | api_v1:message_report | api/v1/messages/<int:pk>/report/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0046 | social | API | api_v1:message_abuse_reports | api/v1/messages/abuse-reports/ | VERIFIED | Đối chiếu | So ID với ORM, từ chối thành viên. |
| F0047 | social | API | api_v1:message_abuse_report_review | api/v1/messages/abuse-reports/<int:pk>/review/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0048 | social | API | api_v1:chat_attachment_download | api/v1/messages/attachments/<int:pk>/download/ | VERIFIED | Bổ sung | GET 200/403 • người trong phòng đọc đúng tệp, admin ngoài phòng bị từ chối • [test_F0048_chat_download](../../../organization/test_v733_acceptance.py#L168) |
| F0049 | social | API | api_v1:conversations | api/v1/messages/conversations/ | VERIFIED | Đối chiếu | Phòng có trước khi rời và biến mất sau khi rời. |
| F0050 | social | API | api_v1:conversation_leave | api/v1/messages/conversations/<int:pk>/leave/ | VERIFIED | Đối chiếu | POST đặt left_at trên đúng thành viên, danh sách cập nhật. |
| F0051 | social | API | api_v1:conversation_messages | api/v1/messages/conversations/<int:pk>/messages/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0052 | social | API | api_v1:music_playlist_remove_item | api/v1/music/items/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0053 | social | API | api_v1:music_playlists | api/v1/music/playlists/ | VERIFIED | Đối chiếu | POST tạo playlist riêng đúng owner, truy vấn danh sách xác nhận ID. |
| F0054 | social | API | api_v1:music_playlist_detail | api/v1/music/playlists/<int:pk>/ | VERIFIED | Đối chiếu | PATCH tiêu đề, đọc lại DB, thành viên khác bị từ chối. |
| F0055 | social | API | api_v1:music_playlist_add_item | api/v1/music/playlists/<int:pk>/items/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0056 | social | API | api_v1:music_recipients_search | api/v1/music/recipients/search/ | VERIFIED | Đối chiếu | Khớp người nhận bằng tên hiển thị và đúng 5 trường được phép. |
| F0057 | social | API | api_v1:music_shares | api/v1/music/shares/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0058 | social | API | api_v1:music_share_save | api/v1/music/shares/<int:pk>/save/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0059 | operations | API | api_v1:notification_preferences | api/v1/notifications/preferences/ | VERIFIED | Đối chiếu | POST đảo tùy chọn RSVP của thành viên, đọc lại DB. |
| F0060 | operations | API | api_v1:push_subscribe | api/v1/notifications/push-subscribe/ | VERIFIED | Đối chiếu | Hai POST tạo một subscription tổng hợp, chủ sở hữu và trạng thái đúng. |
| F0061 | organization | API | api_v1:permission_grants | api/v1/permission-grants/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0062 | organization | API | api_v1:permission_grant_revoke | api/v1/permission-grants/<int:pk>/revoke/ | VERIFIED | Bổ sung | POST 200 • trưởng ban thu hồi grant • [test_F1022_F0062_delegate](../../../organization/test_v733_acceptance.py#L205) |
| F0063 | programs | API | api_v1:practice_sessions | api/v1/practice-sessions/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0064 | programs | API | api_v1:practice_attendance | api/v1/practice-sessions/<int:pk>/attendance/ | VERIFIED | Đối chiếu | POST xác nhận đúng RSVP, kiểm trạng thái hàng tham dự. |
| F0065 | programs | API | api_v1:proposals | api/v1/proposals/ | VERIFIED | Đối chiếu | So ID đề xuất theo quyền xem từng đối tượng của thành viên và chủ nhiệm. |
| F0066 | programs | API | api_v1:proposal_detail | api/v1/proposals/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0067 | programs | API | api_v1:proposal_convert | api/v1/proposals/<int:pk>/convert/ | VERIFIED | Bổ sung | POST 201 • trưởng ban chuyển đề xuất thành khóa học • [test_F0068_F0067_convert](../../../organization/test_v733_acceptance.py#L118) |
| F0068 | programs | API | api_v1:proposal_review | api/v1/proposals/<int:pk>/review/ | VERIFIED | Bổ sung | POST 200 • trưởng ban đổi trạng thái duyệt đề xuất • [test_F0068_F0067_convert](../../../organization/test_v733_acceptance.py#L118) |
| F0069 | public_portal | API | api_v1:public_contact | api/v1/public/contact/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0070 | evaluations | API | api_v1:recognitions | api/v1/recognitions/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0071 | evaluations | API | api_v1:recognition_verify | api/v1/recognitions/<int:pk>/verify/ | VERIFIED | Bổ sung | POST 200 • chủ nhiệm xác nhận vinh danh công khai • [test_F0071_recognition](../../../organization/test_v733_acceptance.py#L107) |
| F0072 | organization | API | api_v1:resource_access_check | api/v1/resources/<str:resource_code>/access-check/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0073 | organization | API | api_v1:my_skills | api/v1/skills/me/ | VERIFIED | Đối chiếu | GET so ID với ORM của chủ tài khoản. |
| F0074 | organization | API | api_v1:verify_user_skill | api/v1/skills/user-skills/<int:pk>/verify/ | VERIFIED | Bổ sung | POST 200 • trưởng ban xác nhận kỹ năng • [test_F0074_F1023_skill](../../../organization/test_v733_acceptance.py#L215) |
| F0075 | social | API | api_v1:social_attachment_download | api/v1/social/attachments/<int:pk>/download/ | VERIFIED | Bổ sung | GET 200/403 • thành viên đọc đúng byte, khác Ban bị từ chối • [test_F0075_download](../../../organization/test_v733_acceptance.py#L162) |
| F0076 | social | API | api_v1:social_moderation_queue | api/v1/social/moderation/queue/ | VERIFIED | Đối chiếu | Hàng chờ của chủ nhiệm chứa đúng báo cáo vừa tạo. |
| F0077 | social | API | api_v1:social_posts | api/v1/social/posts/ | VERIFIED | Đối chiếu | POST tạo bài CLB với đúng tác giả, GET trả đúng ID. |
| F0078 | social | API | api_v1:social_post_detail | api/v1/social/posts/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0079 | social | API | api_v1:social_post_comments | api/v1/social/posts/<int:pk>/comments/ | VERIFIED | Đối chiếu | POST ghi bình luận đúng bài và tác giả. |
| F0080 | social | API | api_v1:social_post_moderate | api/v1/social/posts/<int:pk>/moderate/ | VERIFIED | Đối chiếu | Ẩn bài, kiểm ledger theo PK và bài biến mất khỏi feed của người báo cáo. |
| F0081 | social | API | api_v1:social_post_react | api/v1/social/posts/<int:pk>/react/ | VERIFIED | Đối chiếu | Thả rồi bỏ cảm xúc, số dòng từ 1 về 0. |
| F0082 | social | API | api_v1:social_post_report | api/v1/social/posts/<int:pk>/report/ | VERIFIED | Đối chiếu | POST tạo báo cáo ở đúng bài, đúng người gửi. |
| F0083 | operations | API | api_v1:tasks | api/v1/tasks/ | VERIFIED | Đối chiếu | GET so toàn bộ ID đúng chủ sở hữu/phạm vi, 7 tài khoản và khách. |
| F0084 | operations | API | api_v1:task_detail | api/v1/tasks/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0085 | operations | API | api_v1:task_progress | api/v1/tasks/<int:pk>/progress/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0086 | operations | API | api_v1:task_review | api/v1/tasks/<int:pk>/review/ | VERIFIED | Bổ sung | POST 201 • trưởng ban duyệt bài nộp • [test_F0086_review](../../../organization/test_v733_acceptance.py#L45) |
| F0087 | operations | API | api_v1:task_submit | api/v1/tasks/<int:pk>/submit/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0088 | programs | API | api_v1:training_courses | api/v1/training-courses/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0089 | programs | API | api_v1:training_enroll | api/v1/training-courses/<int:pk>/enroll/ | VERIFIED | Bổ sung | POST 201 • thành viên đăng ký khóa học • [test_F0089_enroll](../../../organization/test_v733_acceptance.py#L131) |
| F0418 | pages | URL | pages:home |  | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0419 | django | URL | — | ^media/(?P<path>.*)$ | NOT APPLICABLE | Đối chiếu | Chỉ DEBUG, loại khỏi mẫu nghiệp vụ |
| F0420 | django | URL | admin:index | admin/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0421 | django | URL | admin: | admin/(?P<url>.*)$ | VERIFIED | Đối chiếu | Catch-all trả 404 cho đường dẫn quản trị không hợp lệ. |
| F0422 | django | URL | admin:app_list | admin/^(?P<app_label>auth&#124;accounts&#124;events&#124;finance&#124;organizing&#124;registrations&#124;feedback&#124;aiassist&#124;notifications&#124;pages&#124;recruitment&#124;organization&#124;operations&#124;programs&#124;evaluations&#124;public_portal&#124;music_coach_data)/$ | VERIFIED | Đối chiếu | Chỉ hiển thị model thuộc app được chọn. |
| F0423 | django | URL | admin:accounts_auditlog_changelist | admin/accounts/auditlog/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0424 | django | URL | admin: | admin/accounts/auditlog/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0425 | django | URL | admin:accounts_auditlog_change | admin/accounts/auditlog/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0426 | django | URL | admin:accounts_auditlog_delete | admin/accounts/auditlog/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0427 | django | URL | admin:accounts_auditlog_history | admin/accounts/auditlog/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0428 | django | URL | admin:accounts_auditlog_add | admin/accounts/auditlog/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0429 | django | URL | admin:accounts_user_changelist | admin/accounts/user/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0430 | django | URL | admin:auth_user_password_change | admin/accounts/user/<id>/password/ | VERIFIED | Đối chiếu | Form đổi mật khẩu hai trường xác nhận, thành viên bị chuyển hướng. |
| F0431 | django | URL | admin: | admin/accounts/user/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0432 | django | URL | admin:accounts_user_change | admin/accounts/user/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0433 | django | URL | admin:accounts_user_delete | admin/accounts/user/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0434 | django | URL | admin:accounts_user_history | admin/accounts/user/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0435 | django | URL | admin:accounts_user_add | admin/accounts/user/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0436 | django | URL | admin:aiassist_aiinteractionlog_changelist | admin/aiassist/aiinteractionlog/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0437 | django | URL | admin: | admin/aiassist/aiinteractionlog/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0438 | django | URL | admin:aiassist_aiinteractionlog_change | admin/aiassist/aiinteractionlog/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0439 | django | URL | admin:aiassist_aiinteractionlog_delete | admin/aiassist/aiinteractionlog/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0440 | django | URL | admin:aiassist_aiinteractionlog_history | admin/aiassist/aiinteractionlog/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0441 | django | URL | admin:aiassist_aiinteractionlog_add | admin/aiassist/aiinteractionlog/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0442 | django | URL | admin:aiassist_aipromptprofile_changelist | admin/aiassist/aipromptprofile/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0443 | django | URL | admin: | admin/aiassist/aipromptprofile/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0444 | django | URL | admin:aiassist_aipromptprofile_change | admin/aiassist/aipromptprofile/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0445 | django | URL | admin:aiassist_aipromptprofile_delete | admin/aiassist/aipromptprofile/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0446 | django | URL | admin:aiassist_aipromptprofile_history | admin/aiassist/aipromptprofile/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0447 | django | URL | admin:aiassist_aipromptprofile_add | admin/aiassist/aipromptprofile/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0448 | django | URL | admin:aiassist_clubknowledge_changelist | admin/aiassist/clubknowledge/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0449 | django | URL | admin: | admin/aiassist/clubknowledge/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0450 | django | URL | admin:aiassist_clubknowledge_change | admin/aiassist/clubknowledge/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0451 | django | URL | admin:aiassist_clubknowledge_delete | admin/aiassist/clubknowledge/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0452 | django | URL | admin:aiassist_clubknowledge_history | admin/aiassist/clubknowledge/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0453 | django | URL | admin:aiassist_clubknowledge_add | admin/aiassist/clubknowledge/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0454 | django | URL | admin:auth_group_changelist | admin/auth/group/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0455 | django | URL | admin: | admin/auth/group/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0456 | django | URL | admin:auth_group_change | admin/auth/group/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0457 | django | URL | admin:auth_group_delete | admin/auth/group/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0458 | django | URL | admin:auth_group_history | admin/auth/group/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0459 | django | URL | admin:auth_group_add | admin/auth/group/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0460 | django | URL | admin:autocomplete | admin/autocomplete/ | VERIFIED | Bổ sung | GET 200 • admin autocomplete đúng đối tượng • [test_F0460_autocomplete](../../../organization/test_v733_acceptance.py#L301) |
| F0461 | django | URL | admin:evaluations_evaluationcycle_changelist | admin/evaluations/evaluationcycle/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0462 | django | URL | admin: | admin/evaluations/evaluationcycle/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0463 | django | URL | admin:evaluations_evaluationcycle_change | admin/evaluations/evaluationcycle/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0464 | django | URL | admin:evaluations_evaluationcycle_delete | admin/evaluations/evaluationcycle/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0465 | django | URL | admin:evaluations_evaluationcycle_history | admin/evaluations/evaluationcycle/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0466 | django | URL | admin:evaluations_evaluationcycle_add | admin/evaluations/evaluationcycle/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0467 | django | URL | admin:evaluations_evaluationresponse_changelist | admin/evaluations/evaluationresponse/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0468 | django | URL | admin: | admin/evaluations/evaluationresponse/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0469 | django | URL | admin:evaluations_evaluationresponse_change | admin/evaluations/evaluationresponse/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0470 | django | URL | admin:evaluations_evaluationresponse_delete | admin/evaluations/evaluationresponse/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0471 | django | URL | admin:evaluations_evaluationresponse_history | admin/evaluations/evaluationresponse/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0472 | django | URL | admin:evaluations_evaluationresponse_add | admin/evaluations/evaluationresponse/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0473 | django | URL | admin:evaluations_memberevaluation_changelist | admin/evaluations/memberevaluation/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0474 | django | URL | admin: | admin/evaluations/memberevaluation/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0475 | django | URL | admin:evaluations_memberevaluation_change | admin/evaluations/memberevaluation/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0476 | django | URL | admin:evaluations_memberevaluation_delete | admin/evaluations/memberevaluation/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0477 | django | URL | admin:evaluations_memberevaluation_history | admin/evaluations/memberevaluation/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0478 | django | URL | admin:evaluations_memberevaluation_add | admin/evaluations/memberevaluation/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0479 | django | URL | admin:evaluations_memberrecognition_changelist | admin/evaluations/memberrecognition/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0480 | django | URL | admin: | admin/evaluations/memberrecognition/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0481 | django | URL | admin:evaluations_memberrecognition_change | admin/evaluations/memberrecognition/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0482 | django | URL | admin:evaluations_memberrecognition_delete | admin/evaluations/memberrecognition/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0483 | django | URL | admin:evaluations_memberrecognition_history | admin/evaluations/memberrecognition/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0484 | django | URL | admin:evaluations_memberrecognition_add | admin/evaluations/memberrecognition/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0485 | django | URL | admin:events_event_changelist | admin/events/event/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0486 | django | URL | admin: | admin/events/event/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0487 | django | URL | admin:events_event_change | admin/events/event/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0488 | django | URL | admin:events_event_delete | admin/events/event/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0489 | django | URL | admin:events_event_history | admin/events/event/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0490 | django | URL | admin:events_event_add | admin/events/event/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0491 | django | URL | admin:events_tickettype_changelist | admin/events/tickettype/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0492 | django | URL | admin: | admin/events/tickettype/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0493 | django | URL | admin:events_tickettype_change | admin/events/tickettype/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0494 | django | URL | admin:events_tickettype_delete | admin/events/tickettype/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0495 | django | URL | admin:events_tickettype_history | admin/events/tickettype/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0496 | django | URL | admin:events_tickettype_add | admin/events/tickettype/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0497 | django | URL | admin:feedback_feedback_changelist | admin/feedback/feedback/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0498 | django | URL | admin: | admin/feedback/feedback/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0499 | django | URL | admin:feedback_feedback_change | admin/feedback/feedback/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0500 | django | URL | admin:feedback_feedback_delete | admin/feedback/feedback/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0501 | django | URL | admin:feedback_feedback_history | admin/feedback/feedback/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0502 | django | URL | admin:feedback_feedback_add | admin/feedback/feedback/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0503 | django | URL | admin:feedback_feedbacksummary_changelist | admin/feedback/feedbacksummary/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0504 | django | URL | admin: | admin/feedback/feedbacksummary/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0505 | django | URL | admin:feedback_feedbacksummary_change | admin/feedback/feedbacksummary/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0506 | django | URL | admin:feedback_feedbacksummary_delete | admin/feedback/feedbacksummary/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0507 | django | URL | admin:feedback_feedbacksummary_history | admin/feedback/feedbacksummary/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0508 | django | URL | admin:feedback_feedbacksummary_add | admin/feedback/feedbacksummary/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0509 | django | URL | admin:finance_financialtransaction_changelist | admin/finance/financialtransaction/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0510 | django | URL | admin: | admin/finance/financialtransaction/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0511 | django | URL | admin:finance_financialtransaction_change | admin/finance/financialtransaction/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0512 | django | URL | admin:finance_financialtransaction_delete | admin/finance/financialtransaction/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0513 | django | URL | admin:finance_financialtransaction_history | admin/finance/financialtransaction/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0514 | django | URL | admin:finance_financialtransaction_add | admin/finance/financialtransaction/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0515 | django | URL | admin:finance_fundcategory_changelist | admin/finance/fundcategory/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0516 | django | URL | admin: | admin/finance/fundcategory/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0517 | django | URL | admin:finance_fundcategory_change | admin/finance/fundcategory/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0518 | django | URL | admin:finance_fundcategory_delete | admin/finance/fundcategory/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0519 | django | URL | admin:finance_fundcategory_history | admin/finance/fundcategory/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0520 | django | URL | admin:finance_fundcategory_add | admin/finance/fundcategory/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0521 | django | URL | admin:finance_membercontribution_changelist | admin/finance/membercontribution/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0522 | django | URL | admin: | admin/finance/membercontribution/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0523 | django | URL | admin:finance_membercontribution_change | admin/finance/membercontribution/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0524 | django | URL | admin:finance_membercontribution_delete | admin/finance/membercontribution/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0525 | django | URL | admin:finance_membercontribution_history | admin/finance/membercontribution/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0526 | django | URL | admin:finance_membercontribution_add | admin/finance/membercontribution/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0527 | django | URL | admin:jsi18n | admin/jsi18n/ | VERIFIED | Đối chiếu | JS dịch số ít và số nhiều. |
| F0528 | django | URL | — | admin/login/ | VERIFIED | Đối chiếu | Wrapper throttle_login trả form quản trị, CSRF, username và password. |
| F0529 | django | URL | admin:login | admin/login/ | VERIFIED | Đối chiếu | URLConf admin cách ly trả form đăng nhập. Cấu hình thật có F0528 đứng trước. |
| F0530 | django | URL | admin:logout | admin/logout/ | VERIFIED | Đối chiếu | POST xóa phiên đăng nhập quản trị. |
| F0531 | django | URL | admin:music_coach_data_chord_changelist | admin/music_coach_data/chord/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0532 | django | URL | admin: | admin/music_coach_data/chord/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0533 | django | URL | admin:music_coach_data_chord_change | admin/music_coach_data/chord/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0534 | django | URL | admin:music_coach_data_chord_delete | admin/music_coach_data/chord/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0535 | django | URL | admin:music_coach_data_chord_history | admin/music_coach_data/chord/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0536 | django | URL | admin:music_coach_data_chord_add | admin/music_coach_data/chord/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0537 | django | URL | admin:music_coach_data_dataset_changelist | admin/music_coach_data/dataset/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0538 | django | URL | admin: | admin/music_coach_data/dataset/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0539 | django | URL | admin:music_coach_data_dataset_change | admin/music_coach_data/dataset/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0540 | django | URL | admin:music_coach_data_dataset_delete | admin/music_coach_data/dataset/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0541 | django | URL | admin:music_coach_data_dataset_history | admin/music_coach_data/dataset/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0542 | django | URL | admin:music_coach_data_dataset_add | admin/music_coach_data/dataset/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0543 | django | URL | admin:music_coach_data_errortype_changelist | admin/music_coach_data/errortype/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0544 | django | URL | admin: | admin/music_coach_data/errortype/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0545 | django | URL | admin:music_coach_data_errortype_change | admin/music_coach_data/errortype/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0546 | django | URL | admin:music_coach_data_errortype_delete | admin/music_coach_data/errortype/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0547 | django | URL | admin:music_coach_data_errortype_history | admin/music_coach_data/errortype/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0548 | django | URL | admin:music_coach_data_errortype_add | admin/music_coach_data/errortype/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0549 | django | URL | admin:music_coach_data_exercise_changelist | admin/music_coach_data/exercise/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0550 | django | URL | admin: | admin/music_coach_data/exercise/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0551 | django | URL | admin:music_coach_data_exercise_change | admin/music_coach_data/exercise/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0552 | django | URL | admin:music_coach_data_exercise_delete | admin/music_coach_data/exercise/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0553 | django | URL | admin:music_coach_data_exercise_history | admin/music_coach_data/exercise/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0554 | django | URL | admin:music_coach_data_exercise_add | admin/music_coach_data/exercise/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0555 | django | URL | admin:music_coach_data_fingerposition_changelist | admin/music_coach_data/fingerposition/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0556 | django | URL | admin: | admin/music_coach_data/fingerposition/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0557 | django | URL | admin:music_coach_data_fingerposition_change | admin/music_coach_data/fingerposition/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0558 | django | URL | admin:music_coach_data_fingerposition_delete | admin/music_coach_data/fingerposition/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0559 | django | URL | admin:music_coach_data_fingerposition_history | admin/music_coach_data/fingerposition/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0560 | django | URL | admin:music_coach_data_fingerposition_add | admin/music_coach_data/fingerposition/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0561 | django | URL | admin:music_coach_data_instrument_changelist | admin/music_coach_data/instrument/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0562 | django | URL | admin: | admin/music_coach_data/instrument/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0563 | django | URL | admin:music_coach_data_instrument_change | admin/music_coach_data/instrument/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0564 | django | URL | admin:music_coach_data_instrument_delete | admin/music_coach_data/instrument/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0565 | django | URL | admin:music_coach_data_instrument_history | admin/music_coach_data/instrument/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0566 | django | URL | admin:music_coach_data_instrument_add | admin/music_coach_data/instrument/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0567 | django | URL | admin:music_coach_data_metricdefinition_changelist | admin/music_coach_data/metricdefinition/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0568 | django | URL | admin: | admin/music_coach_data/metricdefinition/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0569 | django | URL | admin:music_coach_data_metricdefinition_change | admin/music_coach_data/metricdefinition/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0570 | django | URL | admin:music_coach_data_metricdefinition_delete | admin/music_coach_data/metricdefinition/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0571 | django | URL | admin:music_coach_data_metricdefinition_history | admin/music_coach_data/metricdefinition/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0572 | django | URL | admin:music_coach_data_metricdefinition_add | admin/music_coach_data/metricdefinition/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0573 | django | URL | admin:music_coach_data_modelversion_changelist | admin/music_coach_data/modelversion/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0574 | django | URL | admin: | admin/music_coach_data/modelversion/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0575 | django | URL | admin:music_coach_data_modelversion_change | admin/music_coach_data/modelversion/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0576 | django | URL | admin:music_coach_data_modelversion_delete | admin/music_coach_data/modelversion/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0577 | django | URL | admin:music_coach_data_modelversion_history | admin/music_coach_data/modelversion/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0578 | django | URL | admin:music_coach_data_modelversion_add | admin/music_coach_data/modelversion/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0579 | django | URL | admin:music_coach_data_voicing_changelist | admin/music_coach_data/voicing/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0580 | django | URL | admin: | admin/music_coach_data/voicing/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0581 | django | URL | admin:music_coach_data_voicing_change | admin/music_coach_data/voicing/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0582 | django | URL | admin:music_coach_data_voicing_delete | admin/music_coach_data/voicing/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0583 | django | URL | admin:music_coach_data_voicing_history | admin/music_coach_data/voicing/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0584 | django | URL | admin:music_coach_data_voicing_add | admin/music_coach_data/voicing/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0585 | django | URL | admin:notifications_notification_changelist | admin/notifications/notification/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0586 | django | URL | admin: | admin/notifications/notification/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0587 | django | URL | admin:notifications_notification_change | admin/notifications/notification/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0588 | django | URL | admin:notifications_notification_delete | admin/notifications/notification/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0589 | django | URL | admin:notifications_notification_history | admin/notifications/notification/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0590 | django | URL | admin:notifications_notification_add | admin/notifications/notification/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0591 | django | URL | admin:operations_appeal_changelist | admin/operations/appeal/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0592 | django | URL | admin: | admin/operations/appeal/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0593 | django | URL | admin:operations_appeal_change | admin/operations/appeal/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0594 | django | URL | admin:operations_appeal_delete | admin/operations/appeal/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0595 | django | URL | admin:operations_appeal_history | admin/operations/appeal/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0596 | django | URL | admin:operations_appeal_add | admin/operations/appeal/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0597 | django | URL | admin:operations_clubannouncement_changelist | admin/operations/clubannouncement/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0598 | django | URL | admin: | admin/operations/clubannouncement/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0599 | django | URL | admin:operations_clubannouncement_change | admin/operations/clubannouncement/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0600 | django | URL | admin:operations_clubannouncement_delete | admin/operations/clubannouncement/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0601 | django | URL | admin:operations_clubannouncement_history | admin/operations/clubannouncement/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0602 | django | URL | admin:operations_clubannouncement_add | admin/operations/clubannouncement/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0603 | django | URL | admin:operations_clubeventprofile_changelist | admin/operations/clubeventprofile/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0604 | django | URL | admin: | admin/operations/clubeventprofile/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0605 | django | URL | admin:operations_clubeventprofile_change | admin/operations/clubeventprofile/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0606 | django | URL | admin:operations_clubeventprofile_delete | admin/operations/clubeventprofile/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0607 | django | URL | admin:operations_clubeventprofile_history | admin/operations/clubeventprofile/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0608 | django | URL | admin:operations_clubeventprofile_add | admin/operations/clubeventprofile/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0609 | django | URL | admin:operations_clubtask_changelist | admin/operations/clubtask/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0610 | django | URL | admin: | admin/operations/clubtask/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0611 | django | URL | admin:operations_clubtask_change | admin/operations/clubtask/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0612 | django | URL | admin:operations_clubtask_delete | admin/operations/clubtask/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0613 | django | URL | admin:operations_clubtask_history | admin/operations/clubtask/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0614 | django | URL | admin:operations_clubtask_add | admin/operations/clubtask/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0615 | django | URL | admin:operations_clubtaskassignee_changelist | admin/operations/clubtaskassignee/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0616 | django | URL | admin: | admin/operations/clubtaskassignee/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0617 | django | URL | admin:operations_clubtaskassignee_change | admin/operations/clubtaskassignee/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0618 | django | URL | admin:operations_clubtaskassignee_delete | admin/operations/clubtaskassignee/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0619 | django | URL | admin:operations_clubtaskassignee_history | admin/operations/clubtaskassignee/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0620 | django | URL | admin:operations_clubtaskassignee_add | admin/operations/clubtaskassignee/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0621 | django | URL | admin:operations_disciplinecase_changelist | admin/operations/disciplinecase/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0622 | django | URL | admin: | admin/operations/disciplinecase/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0623 | django | URL | admin:operations_disciplinecase_change | admin/operations/disciplinecase/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0624 | django | URL | admin:operations_disciplinecase_delete | admin/operations/disciplinecase/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0625 | django | URL | admin:operations_disciplinecase_history | admin/operations/disciplinecase/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0626 | django | URL | admin:operations_disciplinecase_add | admin/operations/disciplinecase/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0627 | django | URL | admin:operations_eventattendance_changelist | admin/operations/eventattendance/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0628 | django | URL | admin: | admin/operations/eventattendance/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0629 | django | URL | admin:operations_eventattendance_change | admin/operations/eventattendance/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0630 | django | URL | admin:operations_eventattendance_delete | admin/operations/eventattendance/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0631 | django | URL | admin:operations_eventattendance_history | admin/operations/eventattendance/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0632 | django | URL | admin:operations_eventattendance_add | admin/operations/eventattendance/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0633 | django | URL | admin:operations_eventdepartmentrole_changelist | admin/operations/eventdepartmentrole/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0634 | django | URL | admin: | admin/operations/eventdepartmentrole/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0635 | django | URL | admin:operations_eventdepartmentrole_change | admin/operations/eventdepartmentrole/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0636 | django | URL | admin:operations_eventdepartmentrole_delete | admin/operations/eventdepartmentrole/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0637 | django | URL | admin:operations_eventdepartmentrole_history | admin/operations/eventdepartmentrole/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0638 | django | URL | admin:operations_eventdepartmentrole_add | admin/operations/eventdepartmentrole/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0639 | django | URL | admin:operations_taskextensionrequest_changelist | admin/operations/taskextensionrequest/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0640 | django | URL | admin: | admin/operations/taskextensionrequest/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0641 | django | URL | admin:operations_taskextensionrequest_change | admin/operations/taskextensionrequest/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0642 | django | URL | admin:operations_taskextensionrequest_delete | admin/operations/taskextensionrequest/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0643 | django | URL | admin:operations_taskextensionrequest_history | admin/operations/taskextensionrequest/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0644 | django | URL | admin:operations_taskextensionrequest_add | admin/operations/taskextensionrequest/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0645 | django | URL | admin:operations_taskreview_changelist | admin/operations/taskreview/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0646 | django | URL | admin: | admin/operations/taskreview/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0647 | django | URL | admin:operations_taskreview_change | admin/operations/taskreview/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0648 | django | URL | admin:operations_taskreview_delete | admin/operations/taskreview/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0649 | django | URL | admin:operations_taskreview_history | admin/operations/taskreview/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0650 | django | URL | admin:operations_taskreview_add | admin/operations/taskreview/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0651 | django | URL | admin:operations_tasksubmission_changelist | admin/operations/tasksubmission/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0652 | django | URL | admin: | admin/operations/tasksubmission/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0653 | django | URL | admin:operations_tasksubmission_change | admin/operations/tasksubmission/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0654 | django | URL | admin:operations_tasksubmission_delete | admin/operations/tasksubmission/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0655 | django | URL | admin:operations_tasksubmission_history | admin/operations/tasksubmission/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0656 | django | URL | admin:operations_tasksubmission_add | admin/operations/tasksubmission/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0657 | django | URL | admin:organization_appointment_changelist | admin/organization/appointment/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0658 | django | URL | admin: | admin/organization/appointment/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0659 | django | URL | admin:organization_appointment_change | admin/organization/appointment/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0660 | django | URL | admin:organization_appointment_delete | admin/organization/appointment/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0661 | django | URL | admin:organization_appointment_history | admin/organization/appointment/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0662 | django | URL | admin:organization_appointment_add | admin/organization/appointment/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0663 | django | URL | admin:organization_clubmembership_changelist | admin/organization/clubmembership/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0664 | django | URL | admin: | admin/organization/clubmembership/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0665 | django | URL | admin:organization_clubmembership_change | admin/organization/clubmembership/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0666 | django | URL | admin:organization_clubmembership_delete | admin/organization/clubmembership/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0667 | django | URL | admin:organization_clubmembership_history | admin/organization/clubmembership/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0668 | django | URL | admin:organization_clubmembership_add | admin/organization/clubmembership/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0669 | django | URL | admin:organization_department_changelist | admin/organization/department/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0670 | django | URL | admin: | admin/organization/department/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0671 | django | URL | admin:organization_department_change | admin/organization/department/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0672 | django | URL | admin:organization_department_delete | admin/organization/department/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0673 | django | URL | admin:organization_department_history | admin/organization/department/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0674 | django | URL | admin:organization_department_add | admin/organization/department/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0675 | django | URL | admin:organization_departmentmembership_changelist | admin/organization/departmentmembership/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0676 | django | URL | admin: | admin/organization/departmentmembership/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0677 | django | URL | admin:organization_departmentmembership_change | admin/organization/departmentmembership/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0678 | django | URL | admin:organization_departmentmembership_delete | admin/organization/departmentmembership/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0679 | django | URL | admin:organization_departmentmembership_history | admin/organization/departmentmembership/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0680 | django | URL | admin:organization_departmentmembership_add | admin/organization/departmentmembership/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0681 | django | URL | admin:organization_memberlifecycleevent_changelist | admin/organization/memberlifecycleevent/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0682 | django | URL | admin: | admin/organization/memberlifecycleevent/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0683 | django | URL | admin:organization_memberlifecycleevent_change | admin/organization/memberlifecycleevent/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0684 | django | URL | admin:organization_memberlifecycleevent_delete | admin/organization/memberlifecycleevent/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0685 | django | URL | admin:organization_memberlifecycleevent_history | admin/organization/memberlifecycleevent/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0686 | django | URL | admin:organization_memberlifecycleevent_add | admin/organization/memberlifecycleevent/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0687 | django | URL | admin:organization_membershipapplication_changelist | admin/organization/membershipapplication/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0688 | django | URL | admin: | admin/organization/membershipapplication/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0689 | django | URL | admin:organization_membershipapplication_change | admin/organization/membershipapplication/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0690 | django | URL | admin:organization_membershipapplication_delete | admin/organization/membershipapplication/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0691 | django | URL | admin:organization_membershipapplication_history | admin/organization/membershipapplication/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0692 | django | URL | admin:organization_membershipapplication_add | admin/organization/membershipapplication/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0693 | django | URL | admin:organization_permission_changelist | admin/organization/permission/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0694 | django | URL | admin: | admin/organization/permission/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0695 | django | URL | admin:organization_permission_change | admin/organization/permission/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0696 | django | URL | admin:organization_permission_delete | admin/organization/permission/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0697 | django | URL | admin:organization_permission_history | admin/organization/permission/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0698 | django | URL | admin:organization_permission_add | admin/organization/permission/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0699 | django | URL | admin:organization_permissiongrant_changelist | admin/organization/permissiongrant/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0700 | django | URL | admin: | admin/organization/permissiongrant/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0701 | django | URL | admin:organization_permissiongrant_change | admin/organization/permissiongrant/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0702 | django | URL | admin:organization_permissiongrant_delete | admin/organization/permissiongrant/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0703 | django | URL | admin:organization_permissiongrant_history | admin/organization/permissiongrant/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0704 | django | URL | admin:organization_permissiongrant_add | admin/organization/permissiongrant/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0705 | django | URL | admin:organization_policyversion_changelist | admin/organization/policyversion/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0706 | django | URL | admin: | admin/organization/policyversion/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0707 | django | URL | admin:organization_policyversion_change | admin/organization/policyversion/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0708 | django | URL | admin:organization_policyversion_delete | admin/organization/policyversion/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0709 | django | URL | admin:organization_policyversion_history | admin/organization/policyversion/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0710 | django | URL | admin:organization_policyversion_add | admin/organization/policyversion/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0711 | django | URL | admin:organization_position_changelist | admin/organization/position/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0712 | django | URL | admin: | admin/organization/position/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0713 | django | URL | admin:organization_position_change | admin/organization/position/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0714 | django | URL | admin:organization_position_delete | admin/organization/position/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0715 | django | URL | admin:organization_position_history | admin/organization/position/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0716 | django | URL | admin:organization_position_add | admin/organization/position/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0717 | django | URL | admin:organization_resourceaccessrule_changelist | admin/organization/resourceaccessrule/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0718 | django | URL | admin: | admin/organization/resourceaccessrule/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0719 | django | URL | admin:organization_resourceaccessrule_change | admin/organization/resourceaccessrule/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0720 | django | URL | admin:organization_resourceaccessrule_delete | admin/organization/resourceaccessrule/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0721 | django | URL | admin:organization_resourceaccessrule_history | admin/organization/resourceaccessrule/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0722 | django | URL | admin:organization_resourceaccessrule_add | admin/organization/resourceaccessrule/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0723 | django | URL | admin:organization_skill_changelist | admin/organization/skill/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0724 | django | URL | admin: | admin/organization/skill/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0725 | django | URL | admin:organization_skill_change | admin/organization/skill/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0726 | django | URL | admin:organization_skill_delete | admin/organization/skill/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0727 | django | URL | admin:organization_skill_history | admin/organization/skill/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0728 | django | URL | admin:organization_skill_add | admin/organization/skill/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0729 | django | URL | admin:organization_skillcategory_changelist | admin/organization/skillcategory/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0730 | django | URL | admin: | admin/organization/skillcategory/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0731 | django | URL | admin:organization_skillcategory_change | admin/organization/skillcategory/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0732 | django | URL | admin:organization_skillcategory_delete | admin/organization/skillcategory/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0733 | django | URL | admin:organization_skillcategory_history | admin/organization/skillcategory/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0734 | django | URL | admin:organization_skillcategory_add | admin/organization/skillcategory/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0735 | django | URL | admin:organization_userskill_changelist | admin/organization/userskill/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0736 | django | URL | admin: | admin/organization/userskill/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0737 | django | URL | admin:organization_userskill_change | admin/organization/userskill/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0738 | django | URL | admin:organization_userskill_delete | admin/organization/userskill/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0739 | django | URL | admin:organization_userskill_history | admin/organization/userskill/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0740 | django | URL | admin:organization_userskill_add | admin/organization/userskill/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0741 | django | URL | admin:organizing_department_changelist | admin/organizing/department/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0742 | django | URL | admin: | admin/organizing/department/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0743 | django | URL | admin:organizing_department_change | admin/organizing/department/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0744 | django | URL | admin:organizing_department_delete | admin/organizing/department/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0745 | django | URL | admin:organizing_department_history | admin/organizing/department/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0746 | django | URL | admin:organizing_department_add | admin/organizing/department/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0747 | django | URL | admin:organizing_eventpostmortem_changelist | admin/organizing/eventpostmortem/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0748 | django | URL | admin: | admin/organizing/eventpostmortem/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0749 | django | URL | admin:organizing_eventpostmortem_change | admin/organizing/eventpostmortem/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0750 | django | URL | admin:organizing_eventpostmortem_delete | admin/organizing/eventpostmortem/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0751 | django | URL | admin:organizing_eventpostmortem_history | admin/organizing/eventpostmortem/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0752 | django | URL | admin:organizing_eventpostmortem_add | admin/organizing/eventpostmortem/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0753 | django | URL | admin:organizing_expense_changelist | admin/organizing/expense/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0754 | django | URL | admin: | admin/organizing/expense/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0755 | django | URL | admin:organizing_expense_change | admin/organizing/expense/<path:object_id>/change/ | VERIFIED | Đối chiếu | Quản trị chỉ đọc, POST bị từ chối và khoản chi giữ nguyên. |
| F0756 | django | URL | admin:organizing_expense_delete | admin/organizing/expense/<path:object_id>/delete/ | VERIFIED | Đối chiếu | Quản trị chỉ đọc, POST bị từ chối và khoản chi giữ nguyên. |
| F0757 | django | URL | admin:organizing_expense_history | admin/organizing/expense/<path:object_id>/history/ | VERIFIED | Đối chiếu | Lịch sử đúng khoản chi. |
| F0758 | django | URL | admin:organizing_expense_add | admin/organizing/expense/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0759 | django | URL | admin:organizing_task_changelist | admin/organizing/task/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0760 | django | URL | admin: | admin/organizing/task/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0761 | django | URL | admin:organizing_task_change | admin/organizing/task/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0762 | django | URL | admin:organizing_task_delete | admin/organizing/task/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0763 | django | URL | admin:organizing_task_history | admin/organizing/task/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0764 | django | URL | admin:organizing_task_add | admin/organizing/task/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0765 | django | URL | admin:pages_clubofficer_changelist | admin/pages/clubofficer/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0766 | django | URL | admin: | admin/pages/clubofficer/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0767 | django | URL | admin:pages_clubofficer_change | admin/pages/clubofficer/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0768 | django | URL | admin:pages_clubofficer_delete | admin/pages/clubofficer/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0769 | django | URL | admin:pages_clubofficer_history | admin/pages/clubofficer/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0770 | django | URL | admin:pages_clubofficer_add | admin/pages/clubofficer/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0771 | django | URL | admin:password_change | admin/password_change/ | VERIFIED | Đối chiếu | Form đổi mật khẩu hai trường xác nhận, thành viên bị chuyển hướng. |
| F0772 | django | URL | admin:password_change_done | admin/password_change/done/ | VERIFIED | Đối chiếu | Trang xác nhận quản trị từ chối khách, đúng template khi đã đăng nhập. |
| F0773 | django | URL | admin:programs_confidentialdocument_changelist | admin/programs/confidentialdocument/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0774 | django | URL | admin: | admin/programs/confidentialdocument/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0775 | django | URL | admin:programs_confidentialdocument_change | admin/programs/confidentialdocument/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0776 | django | URL | admin:programs_confidentialdocument_delete | admin/programs/confidentialdocument/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0777 | django | URL | admin:programs_confidentialdocument_history | admin/programs/confidentialdocument/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0778 | django | URL | admin:programs_confidentialdocument_add | admin/programs/confidentialdocument/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0779 | django | URL | admin:programs_departmentproposal_changelist | admin/programs/departmentproposal/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0780 | django | URL | admin: | admin/programs/departmentproposal/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0781 | django | URL | admin:programs_departmentproposal_change | admin/programs/departmentproposal/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0782 | django | URL | admin:programs_departmentproposal_delete | admin/programs/departmentproposal/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0783 | django | URL | admin:programs_departmentproposal_history | admin/programs/departmentproposal/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0784 | django | URL | admin:programs_departmentproposal_add | admin/programs/departmentproposal/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0785 | django | URL | admin:programs_departmentshowcaseitem_changelist | admin/programs/departmentshowcaseitem/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0786 | django | URL | admin: | admin/programs/departmentshowcaseitem/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0787 | django | URL | admin:programs_departmentshowcaseitem_change | admin/programs/departmentshowcaseitem/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0788 | django | URL | admin:programs_departmentshowcaseitem_delete | admin/programs/departmentshowcaseitem/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0789 | django | URL | admin:programs_departmentshowcaseitem_history | admin/programs/departmentshowcaseitem/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0790 | django | URL | admin:programs_departmentshowcaseitem_add | admin/programs/departmentshowcaseitem/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0791 | django | URL | admin:programs_documentaccesslog_changelist | admin/programs/documentaccesslog/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0792 | django | URL | admin: | admin/programs/documentaccesslog/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0793 | django | URL | admin:programs_documentaccesslog_change | admin/programs/documentaccesslog/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0794 | django | URL | admin:programs_documentaccesslog_delete | admin/programs/documentaccesslog/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0795 | django | URL | admin:programs_documentaccesslog_history | admin/programs/documentaccesslog/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0796 | django | URL | admin:programs_documentaccesslog_add | admin/programs/documentaccesslog/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0797 | django | URL | admin:programs_documentaclentry_changelist | admin/programs/documentaclentry/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0798 | django | URL | admin: | admin/programs/documentaclentry/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0799 | django | URL | admin:programs_documentaclentry_change | admin/programs/documentaclentry/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0800 | django | URL | admin:programs_documentaclentry_delete | admin/programs/documentaclentry/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0801 | django | URL | admin:programs_documentaclentry_history | admin/programs/documentaclentry/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0802 | django | URL | admin:programs_documentaclentry_add | admin/programs/documentaclentry/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0803 | django | URL | admin:programs_documentcategory_changelist | admin/programs/documentcategory/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0804 | django | URL | admin: | admin/programs/documentcategory/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0805 | django | URL | admin:programs_documentcategory_change | admin/programs/documentcategory/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0806 | django | URL | admin:programs_documentcategory_delete | admin/programs/documentcategory/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0807 | django | URL | admin:programs_documentcategory_history | admin/programs/documentcategory/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0808 | django | URL | admin:programs_documentcategory_add | admin/programs/documentcategory/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0809 | django | URL | admin:programs_documentversion_changelist | admin/programs/documentversion/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0810 | django | URL | admin: | admin/programs/documentversion/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0811 | django | URL | admin:programs_documentversion_change | admin/programs/documentversion/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0812 | django | URL | admin:programs_documentversion_delete | admin/programs/documentversion/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0813 | django | URL | admin:programs_documentversion_history | admin/programs/documentversion/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0814 | django | URL | admin:programs_documentversion_add | admin/programs/documentversion/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0815 | django | URL | admin:programs_practiceparticipant_changelist | admin/programs/practiceparticipant/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0816 | django | URL | admin: | admin/programs/practiceparticipant/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0817 | django | URL | admin:programs_practiceparticipant_change | admin/programs/practiceparticipant/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0818 | django | URL | admin:programs_practiceparticipant_delete | admin/programs/practiceparticipant/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0819 | django | URL | admin:programs_practiceparticipant_history | admin/programs/practiceparticipant/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0820 | django | URL | admin:programs_practiceparticipant_add | admin/programs/practiceparticipant/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0821 | django | URL | admin:programs_practicesession_changelist | admin/programs/practicesession/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0822 | django | URL | admin: | admin/programs/practicesession/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0823 | django | URL | admin:programs_practicesession_change | admin/programs/practicesession/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0824 | django | URL | admin:programs_practicesession_delete | admin/programs/practicesession/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0825 | django | URL | admin:programs_practicesession_history | admin/programs/practicesession/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0826 | django | URL | admin:programs_practicesession_add | admin/programs/practicesession/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0827 | django | URL | admin:programs_proposalcomment_changelist | admin/programs/proposalcomment/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0828 | django | URL | admin: | admin/programs/proposalcomment/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0829 | django | URL | admin:programs_proposalcomment_change | admin/programs/proposalcomment/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0830 | django | URL | admin:programs_proposalcomment_delete | admin/programs/proposalcomment/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0831 | django | URL | admin:programs_proposalcomment_history | admin/programs/proposalcomment/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0832 | django | URL | admin:programs_proposalcomment_add | admin/programs/proposalcomment/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0833 | django | URL | admin:programs_proposalreview_changelist | admin/programs/proposalreview/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0834 | django | URL | admin: | admin/programs/proposalreview/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0835 | django | URL | admin:programs_proposalreview_change | admin/programs/proposalreview/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0836 | django | URL | admin:programs_proposalreview_delete | admin/programs/proposalreview/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0837 | django | URL | admin:programs_proposalreview_history | admin/programs/proposalreview/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0838 | django | URL | admin:programs_proposalreview_add | admin/programs/proposalreview/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0839 | django | URL | admin:programs_trainingcourse_changelist | admin/programs/trainingcourse/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0840 | django | URL | admin: | admin/programs/trainingcourse/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0841 | django | URL | admin:programs_trainingcourse_change | admin/programs/trainingcourse/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0842 | django | URL | admin:programs_trainingcourse_delete | admin/programs/trainingcourse/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0843 | django | URL | admin:programs_trainingcourse_history | admin/programs/trainingcourse/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0844 | django | URL | admin:programs_trainingcourse_add | admin/programs/trainingcourse/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0845 | django | URL | admin:programs_trainingenrollment_changelist | admin/programs/trainingenrollment/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0846 | django | URL | admin: | admin/programs/trainingenrollment/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0847 | django | URL | admin:programs_trainingenrollment_change | admin/programs/trainingenrollment/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0848 | django | URL | admin:programs_trainingenrollment_delete | admin/programs/trainingenrollment/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0849 | django | URL | admin:programs_trainingenrollment_history | admin/programs/trainingenrollment/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0850 | django | URL | admin:programs_trainingenrollment_add | admin/programs/trainingenrollment/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0851 | django | URL | admin:public_portal_contactsubmission_changelist | admin/public_portal/contactsubmission/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0852 | django | URL | admin: | admin/public_portal/contactsubmission/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0853 | django | URL | admin:public_portal_contactsubmission_change | admin/public_portal/contactsubmission/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0854 | django | URL | admin:public_portal_contactsubmission_delete | admin/public_portal/contactsubmission/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0855 | django | URL | admin:public_portal_contactsubmission_history | admin/public_portal/contactsubmission/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0856 | django | URL | admin:public_portal_contactsubmission_add | admin/public_portal/contactsubmission/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0857 | django | URL | admin:view_on_site | admin/r/<path:content_type_id>/<path:object_id>/ | VERIFIED | Đối chiếu | Đích chuyển hướng khớp get_absolute_url của show. |
| F0858 | django | URL | admin:recruitment_application_changelist | admin/recruitment/application/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0859 | django | URL | admin: | admin/recruitment/application/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0860 | django | URL | admin:recruitment_application_change | admin/recruitment/application/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0861 | django | URL | admin:recruitment_application_delete | admin/recruitment/application/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0862 | django | URL | admin:recruitment_application_history | admin/recruitment/application/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0863 | django | URL | admin:recruitment_application_add | admin/recruitment/application/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0864 | django | URL | admin:recruitment_recruitmentround_changelist | admin/recruitment/recruitmentround/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0865 | django | URL | admin: | admin/recruitment/recruitmentround/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0866 | django | URL | admin:recruitment_recruitmentround_change | admin/recruitment/recruitmentround/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0867 | django | URL | admin:recruitment_recruitmentround_delete | admin/recruitment/recruitmentround/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0868 | django | URL | admin:recruitment_recruitmentround_history | admin/recruitment/recruitmentround/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0869 | django | URL | admin:recruitment_recruitmentround_add | admin/recruitment/recruitmentround/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0870 | django | URL | admin:registrations_ticket_changelist | admin/registrations/ticket/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0871 | django | URL | admin: | admin/registrations/ticket/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0872 | django | URL | admin:registrations_ticket_change | admin/registrations/ticket/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0873 | django | URL | admin:registrations_ticket_delete | admin/registrations/ticket/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0874 | django | URL | admin:registrations_ticket_history | admin/registrations/ticket/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0875 | django | URL | admin:registrations_ticket_add | admin/registrations/ticket/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0876 | django | URL | admin:registrations_tickettransfer_changelist | admin/registrations/tickettransfer/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0877 | django | URL | admin: | admin/registrations/tickettransfer/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0878 | django | URL | admin:registrations_tickettransfer_change | admin/registrations/tickettransfer/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0879 | django | URL | admin:registrations_tickettransfer_delete | admin/registrations/tickettransfer/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0880 | django | URL | admin:registrations_tickettransfer_history | admin/registrations/tickettransfer/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0881 | django | URL | admin:registrations_tickettransfer_add | admin/registrations/tickettransfer/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0882 | django | URL | admin:registrations_waitlistentry_changelist | admin/registrations/waitlistentry/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0883 | django | URL | admin: | admin/registrations/waitlistentry/<path:object_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0884 | django | URL | admin:registrations_waitlistentry_change | admin/registrations/waitlistentry/<path:object_id>/change/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0885 | django | URL | admin:registrations_waitlistentry_delete | admin/registrations/waitlistentry/<path:object_id>/delete/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0886 | django | URL | admin:registrations_waitlistentry_history | admin/registrations/waitlistentry/<path:object_id>/history/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0887 | django | URL | admin:registrations_waitlistentry_add | admin/registrations/waitlistentry/add/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0888 | events | URL | events:certificate | chungnhan/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0889 | events | URL | events:cert_verify | chungnhan/xacthuc/<str:code>/<str:token>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0890 | organizing | URL | organizing:claim | congviec/<int:pk>/nhan/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0891 | organizing | URL | organizing:update | congviec/<int:pk>/sua/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0892 | organizing | URL | organizing:set_status | congviec/<int:pk>/trangthai/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0893 | organizing | URL | organizing:delete | congviec/<int:pk>/xoa/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0894 | organizing | URL | organizing:department_list | congviec/ban/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0895 | organizing | URL | organizing:department_detail | congviec/ban/<slug:slug>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0896 | organizing | URL | organizing:department_update | congviec/ban/<slug:slug>/sua/ | VERIFIED | Bổ sung | POST 302 • người quản lý đổi tên Ban • [test_F0896_F0897_department](../../../organization/test_v733_acceptance.py#L245) |
| F0897 | organizing | URL | organizing:department_delete | congviec/ban/<slug:slug>/xoa/ | VERIFIED | Bổ sung | POST 302 • người quản lý xóa Ban thử • [test_F0896_F0897_department](../../../organization/test_v733_acceptance.py#L245) |
| F0898 | organizing | URL | organizing:department_create | congviec/ban/tao/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0899 | organizing | URL | organizing:assign | congviec/giao-viec/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0900 | organizing | URL | organizing:expense_receipt | congviec/khoanchi/<int:pk>/hoadon/ | VERIFIED | Đối chiếu | core/test_security_phase1.py L104 • đối chiếu PNG, khách chuyển hướng, thành viên 403 |
| F0901 | organizing | URL | organizing:expense_update | congviec/khoanchi/<int:pk>/sua/ | VERIFIED | Bổ sung | POST 302 • người quản lý sửa khoản chi • [test_F0901_F0903_receipt](../../../organization/test_v733_acceptance.py#L259) |
| F0902 | organizing | URL | organizing:expense_delete | congviec/khoanchi/<int:pk>/xoa/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0903 | organizing | URL | organizing:private_vault_receipt | congviec/private-vault/<path:rel_path> | VERIFIED | Bổ sung | GET 200/403 • quản lý tải chứng từ, ngoài phạm vi bị từ chối • [test_F0901_F0903_receipt](../../../organization/test_v733_acceptance.py#L259) |
| F0904 | organizing | URL | organizing:board | congviec/sukien/<int:event_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0905 | organizing | URL | organizing:ai_suggest | congviec/sukien/<int:event_id>/ai/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0906 | organizing | URL | organizing:report | congviec/sukien/<int:event_id>/baocao/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0907 | organizing | URL | organizing:report_markdown | congviec/sukien/<int:event_id>/baocao/markdown/ | VERIFIED | Bổ sung | GET 200 • kiểm nội dung báo cáo Markdown • [test_F0908_F0907_report](../../../organization/test_v733_acceptance.py#L276) |
| F0908 | organizing | URL | organizing:report_generate | congviec/sukien/<int:event_id>/baocao/tao/ | VERIFIED | Bổ sung | POST 302 • tạo báo cáo đúng show • [test_F0908_F0907_report](../../../organization/test_v733_acceptance.py#L276) |
| F0909 | organizing | URL | organizing:budget | congviec/sukien/<int:event_id>/ngansach/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0910 | organizing | URL | organizing:budget_csv | congviec/sukien/<int:event_id>/ngansach/csv/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0911 | organizing | URL | organizing:expense_create | congviec/sukien/<int:event_id>/ngansach/them/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0912 | organizing | URL | organizing:create | congviec/sukien/<int:event_id>/tao/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0913 | organizing | URL | organizing:my_tasks | congviec/viec-cua-toi/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0914 | pages | URL | pages:for_organizers | danh-cho-ban-to-chuc/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0915 | pages | URL | pages:for_members | danh-cho-thanh-vien/ | VERIFIED | Đối chiếu | Danh sách khách giới hạn 3 show, loại nội bộ. |
| F0916 | pages | URL | pages:design_system | dev/design-system/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0917 | pages | URL | pages:nhip_showcase | dev/kmg-nhip/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0918 | pages | URL | pages:about | gioi-thieu/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0919 | core | URL | health | health/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0920 | events | URL | events:calendar | lich/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0921 | events | URL | events:tt_delete | loaive/<int:pk>/xoa/ | VERIFIED | Đối chiếu | POST xóa hạng vé chưa bán, giữ nguyên sự kiện. |
| F0922 | notifications | URL | pwa_manifest | manifest.webmanifest | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0923 | feedback | URL | feedback:send | phanhoi/gui/<int:event_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0924 | feedback | URL | feedback:list | phanhoi/sukien/<int:event_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0925 | feedback | URL | feedback:ai_summarize | phanhoi/sukien/<int:event_id>/ai/ | VERIFIED | Bổ sung | POST 302 • người quản lý tổng hợp phản hồi mock • [test_F0925_feedback](../../../organization/test_v733_acceptance.py#L286) |
| F0926 | public_portal | URL | public_portal:home | portal/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0927 | events | URL | events:list | sukien/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0928 | events | URL | events:detail | sukien/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0929 | events | URL | events:ics | sukien/<int:pk>/lich.ics | VERIFIED | Đối chiếu | Lịch iCalendar có VEVENT và đúng tên show công khai. |
| F0930 | events | URL | events:tt_create | sukien/<int:pk>/loaive/them/ | VERIFIED | Đối chiếu | HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa. |
| F0931 | events | URL | events:update | sukien/<int:pk>/sua/ | VERIFIED | Đối chiếu | HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa. |
| F0932 | events | URL | events:set_status | sukien/<int:pk>/trangthai/ | VERIFIED | Đối chiếu | POST mở bán cho show nháp và đọc lại trạng thái từ MySQL. |
| F0933 | events | URL | events:media_ai | sukien/<int:pk>/truyenthong/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0934 | events | URL | events:create | sukien/tao/ | VERIFIED | Đối chiếu | HTTP fixture tổng hợp, poster đọc lại được, kiểm địa điểm, giá và quota kể cả trường hợp vượt sức chứa. |
| F0935 | notifications | URL | pwa_service_worker | sw.js | VERIFIED | Đối chiếu | Script JS có đăng ký listener và fetch. |
| F0936 | accounts | URL | accounts:register | taikhoan/dangky/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0937 | accounts | URL | accounts:login | taikhoan/dangnhap/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0938 | accounts | URL | accounts:logout | taikhoan/dangxuat/ | VERIFIED | Đối chiếu | POST đăng xuất xóa định danh khỏi phiên. |
| F0939 | accounts | URL | accounts:password_reset_confirm | taikhoan/datlai/<uidb64>/<token>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0940 | django | URL | accounts:password_reset_complete | taikhoan/datlai/xong/ | VERIFIED | Đối chiếu | GET đúng thông báo và liên kết đăng nhập, không gửi thư. |
| F0941 | accounts | URL | accounts:password_change | taikhoan/doimatkhau/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0942 | accounts | URL | accounts:profile | taikhoan/hoso/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0943 | accounts | URL | accounts:audit_log | taikhoan/nhatky/ | VERIFIED | Đối chiếu | Có bản ghi audit cho quản trị, từ chối thành viên. |
| F0944 | accounts | URL | accounts:user_list | taikhoan/quanly/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0945 | accounts | URL | accounts:user_lock | taikhoan/quanly/<int:pk>/khoa/ | VERIFIED | Đối chiếu | Admin khóa tài khoản tổng hợp, kiểm tra cờ trong DB. |
| F0946 | accounts | URL | accounts:user_assign_leadership | taikhoan/quanly/<int:pk>/lanh-dao/ | VERIFIED | Bổ sung | POST 302 • admin bổ nhiệm qua form • [test_F0946_F0947_management](../../../organization/test_v733_acceptance.py#L189) |
| F0947 | accounts | URL | accounts:user_end_leadership | taikhoan/quanly/<int:pk>/nhiem-ky/<int:appt_pk>/ket-thuc/ | VERIFIED | Bổ sung | POST 302 • admin kết thúc nhiệm kỳ qua form • [test_F0946_F0947_management](../../../organization/test_v733_acceptance.py#L189) |
| F0948 | accounts | URL | accounts:user_role | taikhoan/quanly/<int:pk>/role/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0949 | accounts | URL | accounts:password_reset | taikhoan/quenmatkhau/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0950 | django | URL | accounts:password_reset_done | taikhoan/quenmatkhau/dagui/ | VERIFIED | Đối chiếu | GET đúng thông báo và liên kết đăng nhập, không gửi thư. |
| F0951 | accounts | URL | accounts:sessions | taikhoan/thietbi/ | VERIFIED | Đối chiếu | GET xác nhận đúng phiên thiết bị của chủ sở hữu và ẩn phiên người khác. |
| F0952 | accounts | URL | accounts:session_revoke | taikhoan/thietbi/<int:pk>/thuhoi/ | VERIFIED | Đối chiếu | POST thu hồi phiên trên web, kiểm đúng timestamp trong DB. |
| F0953 | accounts | URL | accounts:session_revoke_others | taikhoan/thietbi/thuhoi-khac/ | VERIFIED | Đối chiếu | Thu hồi hết phiên khác của một tài khoản và giữ nguyên phiên ngoài tài khoản. |
| F0954 | accounts | URL | accounts:membership_status | taikhoan/trang-thai/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0955 | accounts | URL | accounts:resend_verify_email | taikhoan/xacminh-email-lai/ | VERIFIED | Đối chiếu | Liên kết mới chỉ gửi đến locmem của tài khoản thử. |
| F0956 | accounts | URL | accounts:verify_email | taikhoan/xacminh-email/<str:token>/ | VERIFIED | Đối chiếu | Mở liên kết từ hộp thư thử, trạng thái xác minh đã ghi đúng người. |
| F0957 | accounts | URL | accounts:verify_otp | taikhoan/xacminh-otp/ | VERIFIED | Đối chiếu | Đánh dấu OTP đã dùng, email đã xác minh, không nâng quyền. |
| F0958 | accounts | URL | accounts:resend_otp | taikhoan/xacminh-otp/gui-lai/ | VERIFIED | Đối chiếu | Phát hành challenge và thư locmem cho đúng tài khoản thử. |
| F0959 | accounts | URL | accounts:verify_email | taikhoan/xacminh/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0960 | notifications | URL | notifications:list | thongbao/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0961 | notifications | URL | notifications:open | thongbao/<int:pk>/mo/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0962 | notifications | URL | notifications:update_preferences | thongbao/cai-dat/ | VERIFIED | Đối chiếu | Web POST cập nhật đủ các kênh đã chọn và bỏ chọn. |
| F0963 | notifications | URL | notifications:read_all | thongbao/doc-het/ | VERIFIED | Đối chiếu | POST đánh dấu đúng thông báo, thông báo của thành viên khác vẫn chưa đọc. |
| F0964 | events | URL | events:dashboard | thongke/ | VERIFIED | Đối chiếu | Trang thống kê trả tổng bán và doanh thu khớp từng show trong bảng hiển thị. |
| F0965 | pages | URL | pages:dashboard | tong-quan/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0966 | aiassist | URL | aiassist:chat | troly/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0967 | aiassist | URL | aiassist:chat_feedback_api | troly/danh-gia/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0968 | aiassist | URL | aiassist:music_profile_api | troly/ho-so-nhac/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0969 | aiassist | URL | aiassist:chat_api | troly/hoi/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0970 | aiassist | URL | aiassist:studio | troly/huan-luyen/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0971 | aiassist | URL | aiassist:studio_run_pipeline | troly/huan-luyen/chay-pipeline/ | VERIFIED | Bổ sung | POST 302 • gọi pipeline trong môi trường Studio thử • [test_F0971_pipeline](../../../organization/test_v733_acceptance.py#L323) |
| F0972 | aiassist | URL | aiassist:studio_eval | troly/huan-luyen/kiem-dinh/ | VERIFIED | Đối chiếu | Chủ nhiệm POST chạy evaluator ngắn và nhận kết quả đạt. |
| F0973 | aiassist | URL | aiassist:research_datasets | troly/huan-luyen/music-coach/datasets/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0974 | aiassist | URL | aiassist:research_dataset | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0975 | aiassist | URL | aiassist:research_export | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/export/<str:format>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0976 | aiassist | URL | aiassist:research_annotation | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0977 | aiassist | URL | aiassist:research_photo | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/file/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_studio.py L208 • ảnh, từ chối người khác |
| F0978 | aiassist | URL | aiassist:research_suggest | troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/suggest/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0979 | aiassist | URL | aiassist:research_debug | troly/huan-luyen/music-coach/debug/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_studio.py L120 • HTML nhân viên, 403/404 |
| F0980 | aiassist | URL | aiassist:research_debug_api | troly/huan-luyen/music-coach/debug/analyze/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_studio.py L148 • baseline, engine và CSRF |
| F0981 | aiassist | URL | aiassist:research_demo | troly/huan-luyen/music-coach/demo/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_demo.py L21 • nội dung demo, quyền, tắt PROD |
| F0982 | aiassist | URL | aiassist:research_demo_audio | troly/huan-luyen/music-coach/demo/audio/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_demo.py L21 • âm thanh demo, phạm vi quyền |
| F0983 | aiassist | URL | aiassist:research_demo_photo | troly/huan-luyen/music-coach/demo/photo/<str:photo_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0984 | aiassist | URL | aiassist:research_synthetic | troly/huan-luyen/music-coach/demo/synthetic/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0985 | aiassist | URL | aiassist:research_synthetic_asset | troly/huan-luyen/music-coach/demo/synthetic/<slug:group>/<slug:sample_id>/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_synthetic.py L110 • khớp byte, sửa tệp bị từ chối |
| F0986 | aiassist | URL | aiassist:research_experiments | troly/huan-luyen/music-coach/experiments/ | VERIFIED | Bổ sung | GET 200/403 • kiểm tra trang Research và từ chối ngoài quyền • [test_F0986_lab](../../../organization/test_v733_acceptance.py#L312) |
| F0987 | aiassist | URL | aiassist:research_run_export | troly/huan-luyen/music-coach/experiments/<int:run_id>/<str:format>/ | VERIFIED | Đối chiếu | aiassist/music_coach/research/test_studio.py L302 • chủ sở hữu và 404 ngoài quyền |
| F0988 | aiassist | URL | aiassist:studio_eval_export | troly/huan-luyen/xuat-eval/ | VERIFIED | Đối chiếu | Ghi hai log cùng câu khác phân loại, JSONL mặc định chỉ xuất một dòng công khai. |
| F0989 | aiassist | URL | aiassist:studio_export | troly/huan-luyen/xuat-jsonl/ | VERIFIED | Đối chiếu | aiassist/test_llmops.py L227 • cấu trúc JSONL và số hàng |
| F0990 | aiassist | URL | aiassist:music_coach | troly/music-coach/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0991 | aiassist | URL | aiassist:music_coach_analyze | troly/music-coach/phan-tich/ | VERIFIED | Đối chiếu | aiassist/music_coach/tests.py L124 • mock, xác thực, CSRF và giới hạn lượt |
| F0992 | aiassist | URL | aiassist:chat_stream_api | troly/stream/ | VERIFIED | Đối chiếu | aiassist/test_providers.py L204 • stream giả lập và kết quả cuối |
| F0993 | recruitment | URL | recruitment:home | tuyen-thanh-vien/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0994 | recruitment | URL | recruitment:my_application | tuyen-thanh-vien/don-cua-toi/ | VERIFIED | Đối chiếu | So danh sách đơn trong giao diện với các đơn của chính chủ. |
| F0995 | recruitment | URL | recruitment:withdraw | tuyen-thanh-vien/don/<int:pk>/rut/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0996 | recruitment | URL | recruitment:round_update | tuyen-thanh-vien/dot/<int:pk>/sua/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0997 | recruitment | URL | recruitment:round_create | tuyen-thanh-vien/dot/tao/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0998 | recruitment | URL | recruitment:review_list | tuyen-thanh-vien/duyet/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F0999 | recruitment | URL | recruitment:review_detail | tuyen-thanh-vien/duyet/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1000 | recruitment | URL | recruitment:apply | tuyen-thanh-vien/nop-don/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1001 | registrations | URL | registrations:transfer | ve/<int:pk>/chuyen/ | VERIFIED | Đối chiếu | registrations/test_v731_flows.py • đổi quyền sở hữu, chủ cũ mất quyền in |
| F1002 | registrations | URL | registrations:cancel | ve/<int:pk>/huy/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1003 | registrations | URL | registrations:print | ve/<int:pk>/in/ | VERIFIED | Đối chiếu | registrations/test_v731_flows.py • QR và quyền in sau chuyển |
| F1004 | registrations | URL | registrations:checkin | ve/checkin/<int:event_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1005 | registrations | URL | registrations:checkin_scan | ve/checkin/<int:event_id>/quet/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1006 | registrations | URL | registrations:checkin_progress | ve/checkin/<int:event_id>/tiendo/ | VERIFIED | Đối chiếu | registrations/test_v731_flows.py • số liệu tiến độ |
| F1007 | registrations | URL | registrations:waitlist_leave | ve/cho/<int:pk>/roi/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1008 | registrations | URL | registrations:waitlist_join | ve/cho/<int:ticket_type_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1009 | registrations | URL | registrations:my_tickets | ve/cua-toi/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1010 | registrations | URL | registrations:book | ve/dangky/<int:event_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1011 | registrations | URL | registrations:participants | ve/thamgia/<int:event_id>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1012 | registrations | URL | registrations:participants_csv | ve/thamgia/<int:event_id>/csv/ | VERIFIED | Đối chiếu | registrations/test_v731_flows.py • dữ liệu CSV người tham gia |
| F1013 | registrations | URL | registrations:payment_list | ve/thanhtoan/ | VERIFIED | Đối chiếu | registrations/test_v731_flows.py • đối chiếu tiền chờ theo quyền |
| F1014 | registrations | URL | registrations:payment_confirm | ve/thanhtoan/<int:pk>/xacnhan/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1015 | registrations | URL | registrations:payment_confirm_booking | ve/thanhtoan/nhom/<str:ref>/xacnhan/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1016 | registrations | URL | registrations:sepay_webhook | ve/thanhtoan/webhook/sepay/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1017 | organization | URL | organization:workspace_home | workspace/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1018 | organization | URL | organization:department_detail | workspace/ban/<slug:slug>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1019 | organization | URL | organization:department_appoint_deputy | workspace/ban/<slug:slug>/bo-nhiem-pho-ban/ | VERIFIED | Bổ sung | POST 302 • trưởng ban bổ nhiệm phó ban • [test_F1019_deputy](../../../organization/test_v733_acceptance.py#L199) |
| F1020 | programs | URL | programs:department_add_showcase | workspace/ban/<slug:slug>/showcase/them/ | VERIFIED | Bổ sung | POST 302 • trưởng ban thêm mục giới thiệu • [test_F1020_showcase](../../../organization/test_v733_acceptance.py#L142) |
| F1021 | organization | URL | organization:department_screen_application | workspace/ban/<slug:slug>/so-duyet-don/<int:pk>/ | VERIFIED | Bổ sung | POST 302 • trưởng ban sàng lọc đơn • [test_F1021_F0042_guest](../../../organization/test_v733_acceptance.py#L228) |
| F1022 | organization | URL | organization:department_grant_bundle | workspace/ban/<slug:slug>/uy-quyen/ | VERIFIED | Bổ sung | POST 302 • trưởng ban cấp gói quyền • [test_F1022_F0062_delegate](../../../organization/test_v733_acceptance.py#L205) |
| F1023 | organization | URL | organization:department_verify_skill | workspace/ban/<slug:slug>/xac-minh-skill/<int:pk>/ | VERIFIED | Bổ sung | POST 302 • trưởng ban xác nhận kỹ năng qua form • [test_F0074_F1023_skill](../../../organization/test_v733_acceptance.py#L215) |
| F1024 | operations | URL | operations:task_list | workspace/cong-viec/ | VERIFIED | Đối chiếu | So ID công việc được phân của hai thành viên. |
| F1025 | operations | URL | operations:task_detail | workspace/cong-viec/<int:pk>/ | VERIFIED | Đối chiếu | Mở nhiệm vụ thuộc người nhận, so PK DB và tiêu đề HTML. |
| F1026 | operations | URL | operations:download_submission | workspace/cong-viec/tep-nop/<int:submission_id>/ | VERIFIED | Đối chiếu | operations/test_phase2_operations.py L301 • so byte và 403 |
| F1027 | evaluations | URL | evaluations:hub | workspace/danh-gia/ | VERIFIED | Đối chiếu | So quyền Chủ nhiệm và thành viên trên cờ can_finalize_club |
| F1028 | evaluations | URL | evaluations:detail | workspace/danh-gia/<int:pk>/ | VERIFIED | Đối chiếu | Đúng ID phiếu đánh giá được chọn. |
| F1029 | evaluations | URL | evaluations:draft_new | workspace/danh-gia/soan-moi/ | VERIFIED | Bổ sung | POST 302 • trưởng ban tạo nháp và chuyển trang chi tiết • [test_F1029_draft](../../../organization/test_v733_acceptance.py#L90) |
| F1030 | programs | URL | programs:training_practice_hub | workspace/dao-tao/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1031 | programs | URL | programs:proposal_hub | workspace/de-xuat/ | VERIFIED | Đối chiếu | Phân biệt vai trò cố vấn và thành viên. |
| F1032 | programs | URL | programs:proposal_detail | workspace/de-xuat/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1033 | organization | URL | organization:advisor_overview | workspace/giam-sat/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1034 | operations | URL | operations:discipline_center | workspace/ky-luat/ | VERIFIED | Đối chiếu | So toàn bộ ID hồ sơ của chính thành viên trên web. |
| F1035 | social | URL | social:feed | workspace/mang-xa-hoi/ | VERIFIED | Đối chiếu | Bài cá nhân mới chỉ thấy ở feed cá nhân của tác giả. |
| F1036 | social | URL | social:post_detail | workspace/mang-xa-hoi/bai/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1037 | social | URL | social:attachment_download | workspace/mang-xa-hoi/tep/<int:pk>/ | VERIFIED | Đối chiếu | social/test_phase4_social.py L373–391 • nosniff, private, từ chối ngoài quyền |
| F1038 | social | URL | social:music_hub | workspace/nhac/ | VERIFIED | Đối chiếu | Playlist riêng mới tạo xuất hiện đúng cho chủ, không xuất hiện trong mục của người khác. |
| F1039 | social | URL | social:playlist_detail | workspace/nhac/playlist/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1040 | evaluations | URL | evaluations:analytics | workspace/phan-tich/ | VERIFIED | Đối chiếu | So quyền Chủ nhiệm và thành viên trên cờ can_club |
| F1041 | evaluations | URL | evaluations:analytics_csv | workspace/phan-tich/bao-cao.csv | VERIFIED | Đối chiếu | Chủ nhiệm xuất đúng báo cáo CSV, thành viên thường bị từ chối. |
| F1042 | organization | URL | organization:governance_center | workspace/quan-tri/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1043 | operations | URL | operations:event_hub | workspace/su-kien/ | VERIFIED | Đối chiếu | So quyền Chủ nhiệm và thành viên trên cờ can_approve_club_event |
| F1044 | operations | URL | operations:event_detail | workspace/su-kien/<int:pk>/ | VERIFIED | Đối chiếu | Đối chiếu ID hai sự kiện nội bộ với DB. |
| F1045 | finance | URL | finance:hub | workspace/tai-chinh/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1046 | finance | URL | finance:transaction_detail | workspace/tai-chinh/phieu/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1047 | finance | URL | finance:transaction_receipt | workspace/tai-chinh/phieu/<int:pk>/chung-tu/ | VERIFIED | Đối chiếu | finance/test_rc1_regressions.py L304 • PDF khớp byte, private no-store |
| F1048 | finance | URL | finance:ledger_csv | workspace/tai-chinh/so-cai.csv | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1049 | programs | URL | programs:document_vault | workspace/tai-lieu/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1050 | programs | URL | programs:document_detail | workspace/tai-lieu/<int:pk>/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1051 | programs | URL | programs:document_download | workspace/tai-lieu/<int:pk>/tai-xuong/ | VERIFIED | Đối chiếu | programs/test_phase3_programs.py L495 • byte, nosniff, từ chối ngoài phạm vi |
| F1052 | organization | URL | organization:member_lifecycle | workspace/thanh-vien/<int:user_id>/lich-su/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1053 | social | URL | social:messaging_inbox | workspace/tin-nhan/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1054 | social | URL | social:conversation_detail | workspace/tin-nhan/<int:pk>/ | VERIFIED | Đối chiếu | Chủ phòng mở được, người vừa rời phòng bị từ chối. |
| F1055 | social | URL | social:abuse_reports | workspace/tin-nhan/bao-cao/ | VERIFIED | Đối chiếu | Đúng tập ID khi có quyền, từ chối thành viên. |
| F1056 | social | URL | social:chat_sync | workspace/tin-nhan/dong-bo/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |
| F1057 | social | URL | social:chat_attachment_download | workspace/tin-nhan/tep/<int:pk>/ | VERIFIED | Đối chiếu | core/test_security_phase2.py L80 • byte, attachment, nosniff |
| F1058 | organization | URL | organization:apply_membership | workspace/ung-tuyen/ | VERIFIED | Kế thừa | Xem cùng ID ở V7.3.2 |

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
