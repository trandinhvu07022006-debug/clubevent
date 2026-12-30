<!-- Tệp sinh tự động bởi deployment/v800/docgen.py. Sửa mã nguồn rồi chạy lại, không sửa tay. -->

# Danh mục đường dẫn

283 đường dẫn. Trang quản trị dữ liệu `/admin/` của Django không liệt kê. Cột Quyền là bộ kiểm tra đặt trước hàm xử lý; nhiều hàm còn kiểm tra thêm theo Ban, sự kiện hoặc bản ghi. Kết quả thử thật theo 21 vai trò nằm trong `PERMISSION_MATRIX.xlsx`.

## accounts

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/taikhoan/dangky/` | GET, POST | kiểm tra trong hàm hoặc công khai | register | F1.1 - Đăng ký tài khoản qua Email hoặc SĐT: |
| `/taikhoan/xacminh/sua-email/` | POST | đã đăng nhập | correct_pending_email | Sửa địa chỉ email của khách chưa xác minh, sau khi hỏi lại mật khẩu. |
| `/taikhoan/xacminh/` | GET, POST | kiểm tra trong hàm hoặc công khai | verify_email | Xác minh địa chỉ email qua mã OTP (khi token rỗng) hoặc liên kết token 1 lần. |
| `/taikhoan/xacminh-otp/` | GET, POST | đã đăng nhập | verify_otp_view | Trang nhập mã xác minh OTP 6 chữ số qua SMS hoặc Email (`/taikhoan/xacminh-otp/`). |
| `/taikhoan/xacminh-otp/gui-lai/` | POST | đã đăng nhập | resend_otp_view | Gửi mới / gửi lại mã OTP 6 chữ số qua Email hoặc SMS (có Rate-Limit chống spam). |
| `/taikhoan/xacminh-email/<str:token>/` | GET, POST | kiểm tra trong hàm hoặc công khai | verify_email | Xác minh địa chỉ email qua mã OTP (khi token rỗng) hoặc liên kết token 1 lần. |
| `/taikhoan/xacminh-email-lai/` | POST | đã đăng nhập | resend_verification_email | Gửi lại email xác minh (có giới hạn tần suất chống spam). |
| `/taikhoan/hoso/` | GET, POST | đã đăng nhập | profile | F1.3 - Cập nhật hồ sơ, xác minh OTP, cài đặt quyền riêng tư PII và xem lịch sử tham gia. |
| `/taikhoan/thietbi/` | GET, POST | đã đăng nhập | session_list | Trang quản lý các thiết bị đã đăng nhập. |
| `/taikhoan/thietbi/<int:pk>/thuhoi/` | POST | đã đăng nhập | session_revoke | Đăng xuất từ xa một phiên thiết bị của chính người dùng. |
| `/taikhoan/thietbi/thuhoi-khac/` | POST | đã đăng nhập | session_revoke_others | Đăng xuất toàn bộ thiết bị khác trừ thiết bị hiện tại. |
| `/taikhoan/trang-thai/` | GET, POST | đã đăng nhập | membership_status_portal | Cổng thông tin hạn chế (Restricted Portal) dành cho thành viên đang bị tạm khoá |
| `/taikhoan/quenmatkhau/` | GET, POST | kiểm tra trong hàm hoặc công khai | view |  |
| `/taikhoan/quanly/` | GET, POST | quản trị viên | user_list | F1.4 - Bảng Điều khiển Admin Server (`/taikhoan/quanly/`): |
| `/taikhoan/quanly/<int:pk>/role/` | GET, POST | quản trị viên | user_set_role | F1.4 - Trang Quản trị Tài khoản & Nâng cấp Chức vụ Lãnh đạo CLB dành riêng cho Admin Server: |
| `/taikhoan/quanly/<int:pk>/lanh-dao/` | POST | quản trị viên | user_assign_leadership | Admin Server nâng cấp trực tiếp tài khoản đã đăng ký lên Chủ nhiệm, Phó CN, Trưởng ban, Cố vấn. |
| `/taikhoan/quanly/<int:pk>/nhiem-ky/<int:appt_pk>/ket-thuc/` | POST | quản trị viên | user_end_leadership | Admin Server kết thúc nhiệm kỳ / thu hồi chức vụ lãnh đạo CLB. |
| `/taikhoan/quanly/<int:pk>/khoa/` | POST | quản trị viên | user_toggle_lock | F1.4 - Khoá hoặc mở khoá tài khoản, thu hồi phiên và ghi lịch sử. |
| `/taikhoan/nhatky/` | GET, POST | quản trị viên | audit_log | F0.2 - Xem nhật ký thao tác, 200 dòng gần nhất. |

## aiassist

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/troly/` | GET, POST | kiểm tra trong hàm hoặc công khai | chat_page | Trang chat đầy đủ, ai cũng vào được. |
| `/troly/hoi/` | POST | kiểm tra trong hàm hoặc công khai | chat_api | Nhận câu hỏi, trả câu trả lời dạng JSON. |
| `/troly/luyen-dan/` | GET, POST | kiểm tra trong hàm hoặc công khai | practice_room | Công cụ luyện tập chạy trong trình duyệt nên ai cũng dùng được; nhật ký cần đăng nhập. |
| `/troly/luyen-dan/<int:pk>/xoa/` | POST | đã đăng nhập | practice_log_delete |  |
| `/troly/music-coach/` | GET | đã đăng nhập | coach_page |  |
| `/troly/music-coach/truc-tiep/` | GET | đã đăng nhập | live_page |  |
| `/troly/music-coach/phan-tich/` | POST | kiểm tra trong hàm hoặc công khai | analyze | Nhận một khung hình, tìm bàn tay và so với thế bấm; ảnh chỉ xử lý trong bộ nhớ, không lưu lại. |
| `/troly/stream/` | POST | kiểm tra trong hàm hoặc công khai | chat_stream_api | Endpoint SSE chia nhỏ câu trả lời hoàn chỉnh để hiển thị dạng máy gõ. |
| `/troly/danh-gia/` | POST | kiểm tra trong hàm hoặc công khai | chat_feedback_api | Nhận đánh giá 👍/👎. Chỉ nhận token đã ký (không nhận id thô) và mỗi câu |
| `/troly/ho-so-nhac/` | GET, POST | kiểm tra trong hàm hoặc công khai | music_profile_api | Quản lý hồ sơ học nhạc cá nhân hóa (GET/POST/DELETE): |
| `/troly/huan-luyen/` | GET, POST | kiểm tra trong hàm hoặc công khai | ai_studio | Trung tâm Huấn luyện & Tối ưu AI (LLMOps Studio) theo PermissionEngine. |
| `/troly/huan-luyen/music-coach/demo/` | GET | kiểm tra trong hàm hoặc công khai | dashboard |  |
| `/troly/huan-luyen/music-coach/demo/audio/` | GET | kiểm tra trong hàm hoặc công khai | audio |  |
| `/troly/huan-luyen/music-coach/demo/synthetic/` | GET | kiểm tra trong hàm hoặc công khai | dashboard |  |
| `/troly/huan-luyen/music-coach/demo/synthetic/<slug:group>/<slug:sample_id>/` | GET | kiểm tra trong hàm hoặc công khai | asset |  |
| `/troly/huan-luyen/music-coach/demo/photo/<str:photo_id>/` | GET | kiểm tra trong hàm hoặc công khai | photo |  |
| `/troly/huan-luyen/music-coach/debug/` | GET | kiểm tra trong hàm hoặc công khai | debug |  |
| `/troly/huan-luyen/music-coach/debug/analyze/` | POST | kiểm tra trong hàm hoặc công khai | debug_api |  |
| `/troly/huan-luyen/music-coach/datasets/` | GET, POST | kiểm tra trong hàm hoặc công khai | datasets |  |
| `/troly/huan-luyen/music-coach/datasets/<int:dataset_id>/` | GET, POST | kiểm tra trong hàm hoặc công khai | dataset_detail |  |
| `/troly/huan-luyen/music-coach/datasets/<int:dataset_id>/export/<str:format>/` | GET | kiểm tra trong hàm hoặc công khai | dataset_export |  |
| `/troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/` | GET, POST | kiểm tra trong hàm hoặc công khai | annotation |  |
| `/troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/file/` | GET | kiểm tra trong hàm hoặc công khai | photo |  |
| `/troly/huan-luyen/music-coach/datasets/<int:dataset_id>/images/<int:sample_id>/suggest/` | POST | kiểm tra trong hàm hoặc công khai | suggest |  |
| `/troly/huan-luyen/music-coach/experiments/` | GET, POST | kiểm tra trong hàm hoặc công khai | experiments |  |
| `/troly/huan-luyen/music-coach/experiments/<int:run_id>/<str:format>/` | GET | kiểm tra trong hàm hoặc công khai | run_export |  |
| `/troly/huan-luyen/kiem-dinh/` | POST | kiểm tra trong hàm hoặc công khai | ai_studio_eval | Chạy bộ kiểm định tự động evaluate_ai ngay từ giao diện web. |
| `/troly/huan-luyen/chay-pipeline/` | POST | kiểm tra trong hàm hoặc công khai | ai_studio_run_pipeline | Chạy toàn bộ quy trình LLMOps (Seed -> Post-Mortem -> Evals -> Xuất JSONL). |
| `/troly/huan-luyen/xuat-eval/` | GET, POST | kiểm tra trong hàm hoặc công khai | ai_studio_eval_export | Xuất nhật ký đã đánh giá (👍/👎) đã che PII ra file Eval JSONL (mặc định chỉ PUBLIC). |
| `/troly/huan-luyen/xuat-jsonl/` | GET, POST | kiểm tra trong hàm hoặc công khai | ai_studio_export | Xuất file .jsonl huấn luyện Fine-Tuning (mặc định chỉ dữ liệu PUBLIC). |

## core

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/health/` | GET | kiểm tra trong hàm hoặc công khai | health | Kiểm tra sống của máy chủ: thử đọc cơ sở dữ liệu và ghi rồi đọc bộ nhớ đệm; hỏng thì trả 503. |

## evaluations

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/workspace/danh-gia/` | GET, POST | thành viên đang sinh hoạt | evaluation_hub | Trang đánh giá: kỳ hiện tại, phiếu theo Ban, vinh danh; mở hoặc khóa kỳ tùy quyền. |
| `/workspace/danh-gia/soan-moi/` | POST | thành viên đang sinh hoạt | evaluation_draft_new | Bắt đầu soạn phiếu đánh giá mới cho một thành viên trong Ban. |
| `/workspace/danh-gia/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | evaluation_detail | Trang một phiếu đánh giá: lưu nháp, chốt và để thành viên phản hồi. |
| `/workspace/phan-tich/` | GET, POST | thành viên đang sinh hoạt | analytics_dashboard | Trung tâm Phân tích Vận hành & Đánh giá (Cấp CLB / Cấp Ban). |
| `/workspace/phan-tich/bao-cao.csv` | GET, POST | thành viên đang sinh hoạt | analytics_csv |  |
| `/api/v1/evaluations/my/` | GET | đã đăng nhập (API) | api_evaluations_my | Thành viên (kể cả SUSPENDED) xem các phiếu đánh giá của chính mình đã chốt. |
| `/api/v1/evaluations/` | GET, POST | đã đăng nhập (API) | api_evaluations_list | API phiếu đánh giá: xem theo Ban và lập bản nháp. |
| `/api/v1/evaluations/<int:pk>/` | GET | đã đăng nhập (API) | api_evaluation_detail |  |
| `/api/v1/evaluations/<int:pk>/finalize/` | POST | đã đăng nhập (API) | api_evaluation_finalize |  |
| `/api/v1/evaluations/<int:pk>/response/` | POST | đã đăng nhập (API) | api_evaluation_response | API để thành viên phản hồi phiếu đánh giá của chính mình. |
| `/api/v1/recognitions/` | GET, POST | kiểm tra trong hàm hoặc công khai | api_recognitions | API vinh danh: xem danh sách và gửi đề cử. |
| `/api/v1/recognitions/<int:pk>/verify/` | POST | kiểm tra trong hàm hoặc công khai | api_recognition_verify |  |
| `/api/v1/analytics/summary/` | GET | đã đăng nhập (API) | api_analytics_summary | API số liệu tổng hợp theo Ban hoặc toàn CLB, tùy phạm vi người dùng được xem. |
| `/api/v1/analytics/export/` | GET | đã đăng nhập (API) | api_analytics_export_csv |  |

## events

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/sukien/` | GET, POST | kiểm tra trong hàm hoặc công khai | event_list | F2.5 - Danh sách sự kiện, có lọc trạng thái và tìm theo tên. |
| `/sukien/<int:pk>/` | GET, POST | kiểm tra trong hàm hoặc công khai | event_detail | F2.5 - Chi tiết sự kiện, hiển thị số chỗ còn lại từng loại vé. |
| `/sukien/tao/` | GET, POST | đã đăng nhập | event_create | F2.1 - Tạo sự kiện mới, trạng thái ban đầu là Đang chuẩn bị. Sự kiện của Ban kèm hồ sơ chờ duyệt. |
| `/sukien/<int:pk>/sua/` | GET, POST | phụ trách sự kiện | event_update | F2.3 - Sửa sự kiện. Không sửa được sự kiện đã huỷ hoặc đã diễn ra. |
| `/sukien/<int:pk>/truyenthong/` | GET, POST | phụ trách sự kiện | event_media_ai | Trợ lý AI tạo nội dung truyền thông cho sự kiện (mô tả, kịch bản, fanpage). |
| `/sukien/<int:pk>/trangthai/` | POST | phụ trách sự kiện | event_set_status | F2.4 - Chuyển trạng thái sự kiện, kiểm tra qua bảng ALLOWED_TRANSITIONS. |
| `/sukien/<int:pk>/gui-duyet/` | POST | phụ trách sự kiện | event_submit | Gửi sự kiện của Ban cho Ban Chủ nhiệm duyệt. |
| `/sukien/<int:pk>/loaive/them/` | GET, POST | phụ trách sự kiện | ticket_type_create | F2.2 - Thêm loại vé cho sự kiện. |
| `/sukien/<int:pk>/phancong/` | GET, POST | phụ trách sự kiện | event_staff | Phân công người phụ trách cho riêng sự kiện này. |
| `/phancong/<int:pk>/thuhoi/` | POST | đã đăng nhập | event_staff_remove |  |
| `/loaive/<int:pk>/sua/` | GET, POST | đã đăng nhập | ticket_type_update | Sửa loại vé. Tăng số lượng thì người đang chờ được cấp vé ngay. |
| `/loaive/<int:pk>/xoa/` | POST | đã đăng nhập | ticket_type_delete | Xoá loại vé. Không xoá được nếu đã có người đặt. Bắt buộc POST (chống CSRF qua link). |
| `/sukien/<int:pk>/lich.ics` | GET, POST | kiểm tra trong hàm hoặc công khai | event_ics_download | F7.4 - Tải file lịch .ics. Bản nháp chỉ BTC tải được; sự kiện nội bộ ẩn với khách. |
| `/lich/` | GET, POST | kiểm tra trong hàm hoặc công khai | event_calendar | Lịch theo tháng: sự kiện, lịch tập, đào tạo, casting, ca trực và hạn việc của người xem. |
| `/chungnhan/<int:pk>/` | GET, POST | đã đăng nhập | certificate | F8.2 - Giấy chứng nhận tham gia, trang HTML in được (A4 ngang). |
| `/chungnhan/xacthuc/<str:code>/<str:token>/` | GET, POST | kiểm tra trong hàm hoặc công khai | certificate_verify | F8.2 - Trang xác thực CÔNG KHAI. Mọi lý do không hợp lệ đều cùng một |
| `/thongke/` | GET, POST | Ban điều hành | dashboard | F6.3 + F6.4 - Trang thống kê tổng hợp cho Trưởng BTC. |

## feedback

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/phanhoi/gui/<int:event_id>/` | GET, POST | đã đăng nhập | send_feedback | F6.1 - Người đã check-in gửi đánh giá. |
| `/phanhoi/sukien/<int:event_id>/` | GET, POST | phụ trách sự kiện | feedback_list | F6.2 + F6.3 - Xem phản hồi và thống kê của một sự kiện. |
| `/phanhoi/sukien/<int:event_id>/ai/` | POST | phụ trách sự kiện | ai_summarize | Tích hợp AI - tóm tắt phản hồi. |

## finance

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/workspace/tai-chinh/` | GET, POST | thành viên đang sinh hoạt | finance_hub | Trang chính của Tài chính: số dư, phiếu gần đây, kỳ thu quỹ, và nơi lập phiếu hoặc ghi nhận đóng quỹ. |
| `/workspace/tai-chinh/phieu/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | transaction_detail | Trang chi tiết phiếu quỹ: duyệt, từ chối hoặc lập bút toán điều chỉnh tùy quyền của người xem. |
| `/workspace/tai-chinh/phieu/<int:pk>/chung-tu/` | GET, POST | thành viên đang sinh hoạt | transaction_receipt | Trả tệp chứng từ sau khi kiểm tra quyền; đặt no-store để trình duyệt không lưu lại bản sao. |
| `/workspace/tai-chinh/ky-quy/` | GET, POST | thành viên đang sinh hoạt | periods | Trang danh sách kỳ thu quỹ; người có quyền thu được mở kỳ mới tại đây. |
| `/workspace/tai-chinh/ky-quy/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | period | Trang một kỳ thu quỹ: bảng ai đã nộp, còn thiếu, được miễn; kèm các thao tác thêm thành viên và đóng hoặc mở kỳ. |
| `/workspace/tai-chinh/ky-quy/<int:pk>/theo-doi.csv` | GET, POST | thành viên đang sinh hoạt | period_csv |  |
| `/workspace/tai-chinh/ky-quy/thanh-vien/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | due | Một thành viên trong một kỳ. Chính người đó xem được, người khác cần quyền xem quỹ. |
| `/workspace/tai-chinh/so-cai.csv` | GET, POST | thành viên đang sinh hoạt | ledger_csv |  |
| `/api/v1/finance/summary/` | GET | đã đăng nhập (API) | api_finance_summary | API tổng quan quỹ CLB; chỉ người được xem tài chính mới gọi được. |
| `/api/v1/finance/transactions/` | GET, POST | đã đăng nhập (API) | api_finance_transactions | API sổ quỹ: GET liệt kê tối đa 200 phiếu theo bộ lọc, POST lập phiếu mới ở trạng thái chờ duyệt. |
| `/api/v1/finance/transactions/<int:pk>/` | GET | đã đăng nhập (API) | api_finance_transaction_detail |  |
| `/api/v1/finance/transactions/<int:pk>/review/` | POST | đã đăng nhập (API) | api_finance_transaction_review | API duyệt hoặc từ chối phiếu quỹ; người lập phiếu không được tự duyệt phiếu của mình. |
| `/api/v1/finance/transactions/<int:pk>/adjust/` | POST | đã đăng nhập (API) | api_finance_transaction_adjust |  |
| `/api/v1/finance/contributions/` | POST | đã đăng nhập (API) | api_finance_contributions | API ghi nhận đóng quỹ của thành viên theo kỳ. |
| `/api/v1/finance/my-contributions/` | GET | đã đăng nhập (API) | api_finance_my_contributions | Chính chủ (kể cả thành viên đang SUSPENDED) xem lịch sử đóng góp quỹ của mình. |
| `/api/v1/finance/export/` | GET | đã đăng nhập (API) | api_finance_ledger_export |  |

## notifications

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/manifest.webmanifest` | GET | kiểm tra trong hàm hoặc công khai | pwa_manifest_view | `/manifest.webmanifest` — Khai báo ứng dụng PWA cho điện thoại Android / iOS 16.4+. |
| `/sw.js` | GET | kiểm tra trong hàm hoặc công khai | pwa_service_worker_view | `/sw.js` — Service Worker hỗ trợ cài đặt PWA và xử lý Web Push Notification. |
| `/thongbao/` | GET, POST | đã đăng nhập | notification_list | Danh sách thông báo của chính mình, phân trang 20, lọc chưa đọc & cài đặt kênh nhận. |
| `/thongbao/cai-dat/` | POST | đã đăng nhập | notification_update_preferences | Cập nhật cài đặt nhận Email thông báo quan trọng / nhắc việc / Push PWA. |
| `/thongbao/<int:pk>/mo/` | POST | đã đăng nhập | notification_open | Đánh dấu đã đọc rồi chuyển tới trang liên quan. |
| `/thongbao/doc-het/` | POST | đã đăng nhập | notification_read_all |  |

## operations

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/workspace/cho-duyet/` | GET, POST | đã đăng nhập | approvals | Mọi việc đang chờ người này quyết định, dẫn tới phân hệ gốc để xử lý. |
| `/workspace/cong-viec/` | GET, POST | thành viên đang sinh hoạt | task_list | Bảng điều phối & theo dõi Công việc CLB Đa Ban: |
| `/workspace/cong-viec/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | task_detail | Chi tiết 10 bước thực hiện, nộp tệp Private Vault, xin gia hạn & nghiệm thu bất biến (`WF13–WF15`). |
| `/workspace/cong-viec/tep-nop/<int:submission_id>/` | GET, POST | thành viên đang sinh hoạt | download_task_submission_file | `SEC-01`: Tải tệp đính kèm bài nộp từ `PrivateVaultStorage` sau khi xác thực quyền Backend. |
| `/workspace/su-kien/` | GET, POST | thành viên đang sinh hoạt | event_hub | Không gian Sự kiện Nội bộ Ban, Sự kiện Toàn CLB (RSVP) & Đề xuất Show Công khai. |
| `/workspace/su-kien/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | event_detail | Chi tiết sự kiện nội bộ/kép, phê duyệt BCN, phản hồi RSVP & điểm danh tách rời quota vé. |
| `/workspace/ky-luat/` | GET, POST | thành viên đang sinh hoạt | discipline_center | Trung tâm Cảnh báo Chuyên cần Minh bạch (`> 3` lần vi phạm — Cấm tự khoá `R04`) & Khiếu nại Độc lập (`WF23–WF24`): |
| `/api/v1/tasks/` | GET, POST | đã đăng nhập (API) | api_tasks | `GET /api/v1/tasks/` — nhiệm vụ của tôi. `POST` — giao nhiệm vụ mới (`dept.task.assign`). |
| `/api/v1/tasks/<int:pk>/` | GET | đã đăng nhập (API) | api_task_detail | API chi tiết công việc; chỉ người liên quan hoặc người quản lý được xem. |
| `/api/v1/tasks/<int:pk>/progress/` | POST | đã đăng nhập (API) | api_task_progress |  |
| `/api/v1/tasks/<int:pk>/submit/` | POST | đã đăng nhập (API) | api_task_submit | Nộp kết quả qua API (JSON — tệp đính kèm dùng giao diện Web multipart). |
| `/api/v1/tasks/<int:pk>/review/` | POST | đã đăng nhập (API) | api_task_review |  |
| `/api/v1/club-events/` | GET | đã đăng nhập (API) | api_club_events | API danh sách sự kiện CLB dành cho thành viên. |
| `/api/v1/club-events/<int:pk>/rsvp/` | POST | đã đăng nhập (API) | api_club_event_rsvp |  |
| `/api/v1/club-events/<int:pk>/review/` | POST | đã đăng nhập (API) | api_club_event_review |  |
| `/api/v1/discipline-cases/` | GET | đã đăng nhập (API) | api_discipline_cases | API hồ sơ kỷ luật: người quản lý thấy toàn bộ, thành viên chỉ thấy hồ sơ của mình. |
| `/api/v1/discipline-cases/<int:pk>/resolve/` | POST | đã đăng nhập (API) | api_discipline_case_resolve |  |
| `/api/v1/appeals/` | GET, POST | đã đăng nhập (API) | api_appeals | `GET/POST /api/v1/appeals/` — mở cho cả thành viên đang SUSPENDED (whitelist trong LockedUserMiddleware). |
| `/api/v1/appeals/<int:pk>/adjudicate/` | POST | đã đăng nhập (API) | api_appeal_adjudicate |  |
| `/api/v1/announcements/` | POST | đã đăng nhập (API) | api_announcements | API gửi thông báo chung cho cả CLB hoặc một Ban. |
| `/api/v1/notifications/preferences/` | GET, POST | đã đăng nhập (API) | api_notification_preferences |  |
| `/api/v1/notifications/push-subscribe/` | POST | đã đăng nhập (API) | api_push_subscribe | Lưu Web Push Subscription chuẩn W3C (`{endpoint, keys:{p256dh, auth}}`). |

## organization

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/workspace/` | GET, POST | thành viên đang sinh hoạt | workspace_home | Trang Câu lạc bộ: thẻ thành viên, Ban, chức vụ, kỹ năng, chuyển Ban và lịch sử sinh hoạt. |
| `/workspace/ung-tuyen/` | GET, POST | đã đăng nhập | apply_membership | Trang dành cho tài khoản Guest nộp đơn xin gia nhập CLB KMG (`WF01`). |
| `/workspace/quan-tri/` | GET, POST | thành viên đang sinh hoạt | governance_center | Trung tâm Quản trị Tổ chức & Phân quyền cấp CLB (`/workspace/quan-tri/`). |
| `/workspace/chuyen-ban/` | GET, POST | thành viên đang sinh hoạt | transfer_requests | Yêu cầu chuyển Ban đang chờ người này xử lý ở đúng bước của mình. |
| `/workspace/chuyen-ban/gui/` | POST | thành viên đang sinh hoạt | transfer_request_create |  |
| `/workspace/chuyen-ban/<int:pk>/rut/` | POST | thành viên đang sinh hoạt | transfer_request_withdraw |  |
| `/workspace/giam-sat/` | GET, POST | thành viên đang sinh hoạt | advisor_overview | Cổng Giám sát Tổng quan Độc lập (Hard Read-Only — `INV-04`) dành cho Cố vấn & Ban Chủ nhiệm. |
| `/workspace/thanh-vien/<int:user_id>/lich-su/` | GET, POST | thành viên đang sinh hoạt | member_lifecycle_view | Xem dòng thời gian Lịch sử Vòng đời Bất biến của một thành viên (Chỉ thị 3.2). |
| `/workspace/ban/<slug:slug>/` | GET, POST | thành viên đang sinh hoạt | department_detail | Trang không gian của từng Ban (`/workspace/ban/<slug>/`). |
| `/workspace/ban/<slug:slug>/xac-minh-skill/<int:pk>/` | POST | thành viên đang sinh hoạt | department_verify_skill_view | Người điều hành Ban xác nhận hoặc từ chối một kỹ năng mà thành viên tự khai. |
| `/workspace/ban/<slug:slug>/so-duyet-don/<int:pk>/` | POST | thành viên đang sinh hoạt | department_screen_application_view | Ban sơ duyệt đơn gia nhập trước khi chuyển lên Ban Chủ nhiệm. |
| `/workspace/ban/<slug:slug>/bo-nhiem-pho-ban/` | POST | thành viên đang sinh hoạt | department_appoint_deputy_view | Bổ nhiệm Phó ban ngay tại trang của Ban. |
| `/workspace/ban/<slug:slug>/uy-quyen/` | POST | thành viên đang sinh hoạt | department_grant_bundle_view | Giao một gói quyền cho người đang giữ chức vụ trong Ban; quyền gắn với chức vụ đó. |
| `/api/v1/auth/me/` | GET | đã đăng nhập (API) | api_auth_me | `GET /api/v1/auth/me/` — Hồ sơ, trạng thái kép, OTP, danh sách Ban, chức vụ và route điều hướng. |
| `/api/v1/auth/register/` | POST | kiểm tra trong hàm hoặc công khai | api_auth_register | `POST /api/v1/auth/register/` — Đăng ký tài khoản qua Email hoặc SĐT: |
| `/api/v1/auth/otp/send/` | POST | đã đăng nhập (API) | api_auth_otp_send | `POST /api/v1/auth/otp/send/` — Yêu cầu phát hành / gửi lại mã OTP 6 chữ số qua Email hoặc SMS. |
| `/api/v1/auth/otp/verify/` | POST | đã đăng nhập (API) | api_auth_otp_verify | `POST /api/v1/auth/otp/verify/` — Xác minh mã OTP 6 chữ số qua SMS hoặc Email. |
| `/api/v1/auth/sessions/` | GET | đã đăng nhập (API) | api_auth_sessions | `GET /api/v1/auth/sessions/` — Danh sách phiên thiết bị của chính người dùng. |
| `/api/v1/auth/sessions/<int:pk>/revoke/` | POST | đã đăng nhập (API) | api_auth_session_revoke | `POST /api/v1/auth/sessions/<pk>/revoke/` — Thu hồi từ xa 1 thiết bị của chính mình. |
| `/api/v1/departments/` | GET | đã đăng nhập (API) | api_departments_list | `GET /api/v1/departments/` — Danh sách các Ban KMG kèm `access_mode` theo người gọi. |
| `/api/v1/departments/<slug:slug>/` | GET | đã đăng nhập (API) | api_department_detail | `GET /api/v1/departments/<slug>/` — Thông tin chi tiết Ban & quyền hạn trong ngữ cảnh Ban. |
| `/api/v1/departments/<slug:slug>/members/` | GET | đã đăng nhập (API) | api_department_members | `GET /api/v1/departments/<slug>/members/` — Nhân sự Ban có che PII theo cài đặt riêng tư. |
| `/api/v1/appointments/` | POST | đã đăng nhập (API) | api_appointments_create | `POST /api/v1/appointments/` — Bổ nhiệm chức vụ mới (kiểm tra singleton & phân quyền). |
| `/api/v1/appointments/<int:pk>/end/` | POST | đã đăng nhập (API) | api_appointment_end | `POST /api/v1/appointments/<pk>/end/` — Kết thúc nhiệm kỳ & thu hồi quyền tức thời. |
| `/api/v1/permission-grants/` | GET, POST | đã đăng nhập (API) | api_permission_grants | `GET / POST /api/v1/permission-grants/` — Danh sách hoặc tạo gói quyền ủy quyền. |
| `/api/v1/permission-grants/<int:pk>/revoke/` | POST | đã đăng nhập (API) | api_permission_grant_revoke | `POST /api/v1/permission-grants/<pk>/revoke/` — Thu hồi gói quyền ủy quyền ngay lập tức. |
| `/api/v1/skills/me/` | GET, POST | đã đăng nhập (API) | api_my_skills | `GET / POST /api/v1/skills/me/` — Xem hoặc khai báo kỹ năng cá nhân. |
| `/api/v1/skills/user-skills/<int:pk>/verify/` | POST | đã đăng nhập (API) | api_verify_user_skill | `POST /api/v1/skills/user-skills/<pk>/verify/` — Xác minh kỹ năng thành viên. |
| `/api/v1/members/promote/` | POST | đã đăng nhập (API) | api_members_promote | `POST /api/v1/members/promote/` — Chủ nhiệm hoặc Phó chủ nhiệm nâng role tài khoản Khách (`Guest`) |
| `/api/v1/members/<int:user_id>/lifecycle/` | GET | đã đăng nhập (API) | api_member_lifecycle | `GET /api/v1/members/<user_id>/lifecycle/` — Dòng thời gian lịch sử bất biến. |
| `/api/v1/admin/leadership/` | POST | đã đăng nhập (API) | api_admin_assign_leadership | `POST /api/v1/admin/leadership/` — ĐỘC QUYỀN Admin Server ("admin server là tôi"): |
| `/api/v1/resources/<str:resource_code>/access-check/` | GET | đã đăng nhập (API) | api_resource_access_check | `GET /api/v1/resources/<resource_code>/access-check/` — Kiểm tra quyền truy cập tài liệu ACL. |

## organizing

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/congviec/sukien/<int:event_id>/` | GET, POST | phụ trách sự kiện | task_board | F3.5 - Bảng công việc của một sự kiện, kèm % tiến độ. |
| `/congviec/sukien/<int:event_id>/tao/` | GET, POST | phụ trách sự kiện | task_create | F3.1 - Trưởng BTC tạo công việc và giao người. |
| `/congviec/sukien/<int:event_id>/ai/` | GET, POST | phụ trách sự kiện | ai_suggest | Tích hợp AI - gợi ý công việc. |
| `/congviec/<int:pk>/sua/` | GET, POST | đã đăng nhập | task_update | F3.2 - Sửa công việc hoặc giao lại cho người khác. |
| `/congviec/<int:pk>/xoa/` | POST | đã đăng nhập | task_delete | F3.2 - Xoá công việc. Task đã Xong thì không xoá được. Bắt buộc POST. |
| `/congviec/<int:pk>/trangthai/` | POST | thành viên CLB | task_set_status | F3.4 - Cập nhật tiến độ. Chỉ người phụ trách hoặc Trưởng BTC được đổi. |
| `/congviec/<int:pk>/nhan/` | POST | thành viên CLB | task_claim | Thành viên Ban tự nhận một việc đang chờ của Ban. |
| `/congviec/viec-cua-toi/` | GET, POST | thành viên CLB | my_tasks | F3.3 - Công việc từ cả hai nguồn, chia theo tab, sắp theo mức gấp và hạn. |
| `/congviec/giao-viec/` | GET, POST | BTC | task_assign | Giao việc: cho một sự kiện hoặc việc chung của CLB; cho một người hoặc |
| `/congviec/ban/` | GET, POST | thành viên CLB | department_list | Tất cả các Ban kèm tiến độ; Ban của tôi được đưa lên đầu. |
| `/congviec/ban/tao/` | GET, POST | Chủ nhiệm hoặc quản trị viên | department_create | Tạo Ban mới; bấm gửi hai lần chỉ tạo một Ban. |
| `/congviec/ban/<slug:slug>/` | GET, POST | thành viên CLB | department_detail | Trang của một Ban: thành viên, việc đang treo chờ nhận, tiến độ. |
| `/congviec/ban/<slug:slug>/sua/` | GET, POST | Chủ nhiệm hoặc quản trị viên | department_update | Sửa thông tin Ban và cho thấy các việc còn mở phải xử lý trước khi ngừng hoặc hợp nhất Ban. |
| `/congviec/ban/<slug:slug>/hop-nhat/` | POST | Chủ nhiệm hoặc quản trị viên | department_merge |  |
| `/congviec/ban/<slug:slug>/xoa/` | POST | Chủ nhiệm hoặc quản trị viên | department_delete | Ngừng hoạt động Ban. Đường dẫn cũ giữ tên `xoa`, nhưng không còn thao tác nào xoá dữ liệu của Ban. |
| `/congviec/ban/<slug:slug>/mo-lai/` | POST | Chủ nhiệm hoặc quản trị viên | department_reopen |  |
| `/congviec/sukien/<int:event_id>/ngansach/` | GET, POST | phụ trách sự kiện | budget | Tổng quan thu - chi - lãi/lỗ và danh sách khoản chi của sự kiện. |
| `/congviec/sukien/<int:event_id>/ngansach/them/` | GET, POST | phụ trách sự kiện | expense_create | Ghi khoản chi của sự kiện; chỉ người được giao quản lý sự kiện đó mới vào được. |
| `/congviec/sukien/<int:event_id>/ngansach/csv/` | GET, POST | phụ trách sự kiện | budget_csv | Xuất bảng chi tiêu ra CSV để nộp quyết toán (SEC-02: chống CSV Injection). |
| `/congviec/khoanchi/<int:pk>/sua/` | GET, POST | đã đăng nhập | expense_update |  |
| `/congviec/khoanchi/<int:pk>/xoa/` | POST | đã đăng nhập | expense_delete |  |
| `/congviec/khoanchi/<int:pk>/hoadon/` | GET, POST | đã đăng nhập | expense_receipt | SEC-01 - Chỉ Trưởng BTC / người có quyền tài chính mới xem được hoá đơn. |
| `/congviec/private-vault/<path:rel_path>` | GET, POST | đã đăng nhập | private_vault_receipt | SEC-01 - Chặn truy cập trực tiếp đường dẫn từ widget form nếu không đủ quyền. |
| `/congviec/sukien/<int:event_id>/baocao/` | GET, POST | phụ trách sự kiện | event_report | F3.6 - Trang Dashboard Báo cáo Tổng kết Sự kiện (Post-Mortem Executive Report). |
| `/congviec/sukien/<int:event_id>/baocao/tao/` | POST | phụ trách sự kiện | event_report_generate | F3.6 - Kích hoạt AI tổng hợp báo cáo tổng kết sự kiện từ 4 nguồn dữ liệu. |
| `/congviec/sukien/<int:event_id>/baocao/markdown/` | GET, POST | phụ trách sự kiện | event_report_markdown | F3.6 - Tải về văn bản Báo cáo Tổng kết Sự kiện dạng Markdown (.md). |

## pages

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/` | GET, POST | kiểm tra trong hàm hoặc công khai | home | Trang chủ. Người đã đăng nhập đi thẳng vào Tổng quan (như Notion/Slack). |
| `/danh-cho-thanh-vien/` | GET, POST | kiểm tra trong hàm hoặc công khai | for_members | Lối đi CÁ NHÂN: hành trình của một người tham gia sự kiện (Khách hay Thành viên). |
| `/danh-cho-ban-to-chuc/` | GET, POST | kiểm tra trong hàm hoặc công khai | for_organizers | Lối đi TỔ CHỨC: Ban chủ nhiệm / BTC / các Ban vận hành sự kiện ra sao. |
| `/gioi-thieu/` | GET, POST | kiểm tra trong hàm hoặc công khai | about |  |
| `/tong-quan/` | GET, POST | đã đăng nhập | dashboard | Một Tổng quan với hai phần, chuyển bằng ?space=: |
| `/tim-kiem/` | GET, POST | đã đăng nhập | search_view | Tìm sự kiện, công việc, thành viên, tài liệu và chức năng trong phạm vi được xem. |
| `/dev/design-system/` | GET, POST | kiểm tra trong hàm hoặc công khai | design_system_showcase | Trang nội bộ đối chiếu Design System & KMG Soft Icons 1.0 (cổng phê duyệt). |
| `/dev/kmg-nhip/` | GET, POST | kiểm tra trong hàm hoặc công khai | nhip_showcase | Trang trưng bày bộ biểu tượng NHỊP để kiểm tra giao diện. |

## programs

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/workspace/tai-lieu/` | GET, POST | thành viên đang sinh hoạt | document_vault | Trang kho tài liệu: lọc, xem danh sách được phép và tạo tài liệu mới. |
| `/workspace/tai-lieu/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | document_detail | Trang chi tiết tài liệu: xem, tải phiên bản mới, cấp hoặc thu hồi quyền, mở khẩn cấp; đều ghi nhật ký. |
| `/workspace/tai-lieu/<int:pk>/tai-xuong/` | GET, POST | thành viên đang sinh hoạt | document_download | Tải tệp từ `PrivateVaultStorage` có kiểm tra quyền & ghi sổ cái `DocumentAccessLog`. |
| `/workspace/de-xuat/` | GET, POST | thành viên đang sinh hoạt | proposal_hub | Trang đề xuất: danh sách theo quyền xem và biểu mẫu tạo đề xuất. |
| `/workspace/de-xuat/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | proposal_detail | Trang một đề xuất: gửi duyệt, góp ý, quyết định và nhờ AI nhận xét (có giới hạn số lần). |
| `/workspace/dao-tao/` | GET, POST | thành viên đang sinh hoạt | training_practice_hub | Trang đào tạo và lịch tập: mở khóa, ghi danh, đặt buổi tập, xác nhận tham gia và điểm danh. |
| `/workspace/ban/<slug:slug>/showcase/them/` | POST | thành viên đang sinh hoạt | department_add_showcase | Thêm một mục vào phần giới thiệu chuyên môn của Ban. |
| `/api/v1/documents/` | GET, POST | đã đăng nhập (API) | api_documents | API kho tài liệu: GET liệt kê tài liệu được phép xem, POST tạo tài liệu mới. |
| `/api/v1/documents/<int:pk>/` | GET | đã đăng nhập (API) | api_document_detail | API chi tiết tài liệu; mọi lần xem hoặc bị từ chối đều được ghi nhật ký. |
| `/api/v1/documents/<int:pk>/download/` | GET | đã đăng nhập (API) | api_document_download | API tải tệp tài liệu; kiểm tra quyền ngay lúc tải, ghi nhật ký và cấm trình duyệt lưu bản sao. |
| `/api/v1/documents/<int:pk>/acl/` | GET, POST | đã đăng nhập (API) | api_document_acl | API xem, cấp và thu hồi quyền truy cập của một tài liệu; cần quyền quản lý tài liệu đó. |
| `/api/v1/documents/<int:pk>/break-glass/` | POST | đã đăng nhập (API) | api_document_break_glass | API mở khẩn cấp một tài liệu mật: phải nêu lý do, có thời hạn và để lại nhật ký. |
| `/api/v1/proposals/` | GET, POST | đã đăng nhập (API) | api_proposals | API đề xuất: GET chỉ trả về đề xuất người dùng được xem, POST tạo đề xuất mới. |
| `/api/v1/proposals/<int:pk>/` | GET | đã đăng nhập (API) | api_proposal_detail |  |
| `/api/v1/proposals/<int:pk>/review/` | POST | đã đăng nhập (API) | api_proposal_review | API gửi duyệt hoặc quyết định một đề xuất. |
| `/api/v1/proposals/<int:pk>/convert/` | POST | đã đăng nhập (API) | api_proposal_convert |  |
| `/api/v1/training-courses/` | GET, POST | kiểm tra trong hàm hoặc công khai | api_training_courses | API khóa đào tạo: liệt kê và mở khóa mới. |
| `/api/v1/training-courses/<int:pk>/enroll/` | POST | kiểm tra trong hàm hoặc công khai | api_training_enroll |  |
| `/api/v1/practice-sessions/` | GET, POST | kiểm tra trong hàm hoặc công khai | api_practice_sessions | API lịch tập: liệt kê và đặt buổi tập mới. |
| `/api/v1/practice-sessions/<int:pk>/attendance/` | POST | kiểm tra trong hàm hoặc công khai | api_practice_attendance |  |

## public_portal

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/portal/` | GET, POST | kiểm tra trong hàm hoặc công khai | old_home | `/portal/` từng là trang chủ thứ hai. Đường dẫn cũ đưa về trang chủ duy nhất. |
| `/lien-he/` | GET, POST | kiểm tra trong hàm hoặc công khai | contact |  |
| `/lien-he/hop-thu/` | GET, POST | đã đăng nhập | inbox | Tin liên hệ cho người phụ trách truyền thông: tin chưa trả lời lên trước. |
| `/api/v1/public/contact/` | POST | kiểm tra trong hàm hoặc công khai | api_public_contact | `POST /api/v1/public/contact/` — Gửi liên hệ công khai qua JSON API. |

## recruitment

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/tuyen-thanh-vien/` | GET, POST | kiểm tra trong hàm hoặc công khai | recruit_home | Trang công khai: đợt tuyển đang mở, các Ban, quy trình, nút nộp đơn. |
| `/tuyen-thanh-vien/nop-don/` | GET, POST | đã đăng nhập | apply | Trang nộp đơn ứng tuyển; gửi trùng chỉ tính một lần. |
| `/tuyen-thanh-vien/don-cua-toi/` | GET, POST | đã đăng nhập | my_application |  |
| `/tuyen-thanh-vien/don/<int:pk>/bo-sung/` | POST | đã đăng nhập | supplement |  |
| `/tuyen-thanh-vien/don/<int:pk>/rut/` | POST | đã đăng nhập | withdraw |  |
| `/tuyen-thanh-vien/duyet/` | GET, POST | BTC | review_list | Danh sách đơn cho người xét, lọc theo đợt tuyển và trạng thái, kèm số lượng từng loại. |
| `/tuyen-thanh-vien/duyet/<int:pk>/` | GET, POST | đã đăng nhập | review_detail | Người duyệt thấy toàn bộ đơn; giám khảo của Ban chỉ thấy phần cần để chấm. |
| `/tuyen-thanh-vien/dot/tao/` | GET, POST | kiểm tra trong hàm hoặc công khai | round_form | Trang tạo hoặc sửa đợt tuyển. |
| `/tuyen-thanh-vien/dot/<int:pk>/sua/` | GET, POST | kiểm tra trong hàm hoặc công khai | round_form | Trang tạo hoặc sửa đợt tuyển. |

## registrations

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/ve/dangky/<int:event_id>/` | GET, POST | đã đăng nhập | book | F4.1 - Đăng ký tham gia / đặt vé. |
| `/ve/cua-toi/` | GET, POST | đã đăng nhập | my_tickets | F4.2 - Vé của tôi, kèm mã QR. |
| `/ve/<int:pk>/in/` | GET, POST | đã đăng nhập | ticket_print | Bản in / lưu PDF của một vé (khổ nhỏ, có QR to). |
| `/ve/<int:pk>/chuyen/` | GET, POST | đã đăng nhập | transfer | F4.10 - Chuyển nhượng vé cho tài khoản khác (mã vé đổi mới). |
| `/ve/chuyen/<int:pk>/traloi/` | POST | đã đăng nhập | transfer_answer | Người nhận đồng ý / từ chối, hoặc người gửi rút lại lời mời. |
| `/ve/cho/<int:ticket_type_id>/` | POST | đã đăng nhập | waitlist_join | F4.8 - Vào danh sách chờ của loại vé đã hết chỗ. |
| `/ve/cho/<int:pk>/roi/` | POST | đã đăng nhập | waitlist_leave | F4.8 - Rời danh sách chờ. |
| `/ve/<int:pk>/huy/` | POST | đã đăng nhập | cancel | F4.3 - Huỷ vé, trả lại chỗ cho người khác. |
| `/ve/thanhtoan/` | GET, POST | đã đăng nhập | payment_list | F4.4 + F4.7 - Vé chờ xác nhận thanh toán, gom theo mã giao dịch. |
| `/ve/thanhtoan/ghinhan/` | POST | đã đăng nhập | payment_record_create | Nhập một khoản tiền từ sao kê khi không có webhook. Dùng chung quy tắc khớp tiền. |
| `/ve/thanhtoan/khoan/<int:pk>/xuly/` | POST | đã đăng nhập | payment_issue | Xử lý khoản tiền thiếu, thừa, trùng, muộn hoặc sai nội dung. |
| `/ve/thanhtoan/<str:ref>/da-chuyen/` | POST | đã đăng nhập | payment_claim | Người mua báo đã chuyển khoản để giữ chỗ trong lúc BTC đối soát. |
| `/ve/hoantien/` | GET, POST | đã đăng nhập | refund_list | Yêu cầu hoàn tiền vé: kiểm tra, duyệt, ghi nhận đã chuyển. |
| `/ve/hoantien/<int:pk>/` | POST | đã đăng nhập | refund_advance |  |
| `/ve/thanhtoan/webhook/sepay/` | POST | kiểm tra trong hàm hoặc công khai | sepay_webhook | SePay gọi vào đây mỗi khi tài khoản ngân hàng có giao dịch. |
| `/ve/thanhtoan/<int:pk>/xacnhan/` | POST | đã đăng nhập | payment_confirm | F4.4 - Xác nhận một vé đã thanh toán. |
| `/ve/thanhtoan/nhom/<str:ref>/xacnhan/` | POST | đã đăng nhập | payment_confirm_booking | F4.7 - Xác nhận cả nhóm vé cùng mã giao dịch. |
| `/ve/checkin/<int:event_id>/` | GET, POST | phụ trách sự kiện | checkin | Trang soát vé vào cửa (F5.1 và F5.2). |
| `/ve/checkin/<int:event_id>/quet/` | POST | phụ trách sự kiện | checkin_scan | F5.3 - API quét QR bằng camera. |
| `/ve/checkin/<int:event_id>/tiendo/` | GET, POST | phụ trách sự kiện | checkin_progress | F5.4 - API lấy tiến độ điểm danh (cập nhật liên tục). |
| `/ve/thamgia/<int:event_id>/` | GET, POST | phụ trách sự kiện | participant_list | F4.6 - Danh sách người tham gia, lọc theo trạng thái. |
| `/ve/thamgia/<int:event_id>/csv/` | GET, POST | phụ trách sự kiện | participant_csv | F4.6 - Xuất danh sách người tham gia ra CSV (Excel mở được). |

## social

| Đường dẫn | Phương thức | Quyền | Hàm | Mô tả |
|---|---|---|---|---|
| `/workspace/mang-xa-hoi/` | GET, POST | thành viên đang sinh hoạt | social_feed | Trang bảng tin nội bộ, kèm hàng chờ kiểm duyệt cho người có quyền. |
| `/workspace/mang-xa-hoi/bai/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | social_post_detail | Trang một bài đăng cùng bình luận. |
| `/workspace/mang-xa-hoi/tep/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | social_attachment_download | Tải / xem tệp đính kèm MXH từ PrivateVaultStorage — kiểm tra `can_view_post` (`SEC-01`, `PA-05`). |
| `/workspace/tin-nhan/dong-bo/` | POST | đã đăng nhập (API) | sync | Một lần hỏi duy nhất cập nhật cả danh sách hội thoại lẫn tối đa ba cửa sổ chat đang mở. |
| `/workspace/tin-nhan/` | GET, POST | thành viên đang sinh hoạt | messaging_inbox | Trang hộp thư khi chưa chọn hội thoại nào. |
| `/workspace/tin-nhan/bao-cao/` | GET, POST | thành viên đang sinh hoạt | message_abuse_reports_view | Trang xử lý các tố cáo tin nhắn. |
| `/workspace/tin-nhan/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | conversation_detail | Trang một hội thoại; chỉ thành viên đang ở trong hội thoại mới mở được. |
| `/workspace/tin-nhan/tep/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | chat_attachment_download | Tải tệp trong tin nhắn; kiểm tra quyền ở mỗi lần tải và không cho lưu bản sao. |
| `/workspace/nhac/` | GET, POST | thành viên đang sinh hoạt | music_hub | Trang nhạc: danh sách của mình, của CLB và quà nhạc. |
| `/workspace/nhac/playlist/<int:pk>/` | GET, POST | thành viên đang sinh hoạt | playlist_detail | Trang một danh sách nhạc: nghe nhúng, thêm và bỏ bài. |
| `/api/v1/social/posts/` | GET, POST | đã đăng nhập (API) | api_social_posts | API bảng tin: GET lấy bài người dùng được xem, POST đăng bài mới. |
| `/api/v1/social/posts/<int:pk>/` | GET, DELETE | đã đăng nhập (API) | api_social_post_detail |  |
| `/api/v1/social/posts/<int:pk>/react/` | POST | đã đăng nhập (API) | api_social_post_react |  |
| `/api/v1/social/posts/<int:pk>/comments/` | POST | đã đăng nhập (API) | api_social_post_comments | API thêm bình luận hoặc trả lời một bình luận. |
| `/api/v1/social/posts/<int:pk>/report/` | POST | đã đăng nhập (API) | api_social_post_report |  |
| `/api/v1/social/posts/<int:pk>/moderate/` | POST | đã đăng nhập (API) | api_social_post_moderate | API kiểm duyệt bài đăng. |
| `/api/v1/social/moderation/queue/` | GET | đã đăng nhập (API) | api_social_moderation_queue | API hàng chờ các bài bị báo cáo trong phạm vi người này được kiểm duyệt. |
| `/api/v1/social/attachments/<int:pk>/download/` | GET | đã đăng nhập (API) | api_social_attachment_download | API tải tệp đính kèm của bài đăng; quyền xem bài được kiểm tra lại ở mỗi lần tải. |
| `/api/v1/messages/conversations/` | GET, POST | đã đăng nhập (API) | api_conversations | API hội thoại: GET liệt kê, POST mở phòng chung, phòng Ban, nhóm riêng hoặc nhắn trực tiếp. |
| `/api/v1/messages/conversations/<int:pk>/messages/` | GET, POST | đã đăng nhập (API) | api_conversation_messages | API tin nhắn: GET lấy tin đã giải mã, POST gửi tin. |
| `/api/v1/messages/conversations/<int:pk>/leave/` | POST | đã đăng nhập (API) | api_conversation_leave |  |
| `/api/v1/messages/<int:pk>/recall/` | POST | đã đăng nhập (API) | api_message_recall |  |
| `/api/v1/messages/<int:pk>/react/` | POST | đã đăng nhập (API) | api_message_react |  |
| `/api/v1/messages/<int:pk>/report/` | POST | đã đăng nhập (API) | api_message_report |  |
| `/api/v1/messages/abuse-reports/` | GET | đã đăng nhập (API) | api_abuse_reports | API danh sách tố cáo tin nhắn cho người có quyền xử lý. |
| `/api/v1/messages/abuse-reports/<int:pk>/review/` | POST | đã đăng nhập (API) | api_abuse_report_review |  |
| `/api/v1/messages/attachments/<int:pk>/download/` | GET | đã đăng nhập (API) | api_chat_attachment_download | API tải tệp trong tin nhắn; chỉ người đang ở trong hội thoại tải được. |
| `/api/v1/music/playlists/` | GET, POST | đã đăng nhập (API) | api_playlists | API danh sách nhạc: của mình và của CLB, kèm tạo mới. |
| `/api/v1/music/playlists/<int:pk>/` | GET, PATCH | đã đăng nhập (API) | api_playlist_detail | API xem hoặc sửa một danh sách nhạc. |
| `/api/v1/music/playlists/<int:pk>/items/` | POST | đã đăng nhập (API) | api_playlist_add_item | API thêm bài vào danh sách nhạc từ đường dẫn YouTube, Spotify hoặc SoundCloud. |
| `/api/v1/music/items/<int:pk>/` | DELETE | đã đăng nhập (API) | api_playlist_remove_item |  |
| `/api/v1/music/recipients/search/` | GET | đã đăng nhập (API) | api_music_recipients_search | Tìm thành viên nhận tặng nhạc (`BE-05` + `SEC-04` + `SEC-06`): ẩn Email/SĐT/MSSV, tối đa <= 10. |
| `/api/v1/music/shares/` | GET, POST | đã đăng nhập (API) | api_music_shares | API tặng nhạc: xem quà đã nhận, đã gửi và gửi quà mới. |
| `/api/v1/music/shares/<int:pk>/save/` | POST | đã đăng nhập (API) | api_music_share_save |  |
