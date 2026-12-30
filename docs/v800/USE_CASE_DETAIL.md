# Đặc tả use case

Mã BR là quy tắc trong [BUSINESS_RULES.md](BUSINESS_RULES.md). Test case ghi theo tệp kiểm thử tự động; "Dùng thử" là nhóm trong bài chạy trình duyệt thật `deployment/v800/feature_audit.py`.

## UC01 Tài khoản và xác minh

- **Actor:** Khách vãng lai, Người có tài khoản, Quản trị kỹ thuật. Hệ thống ngoài: Máy chủ thư.
- **Mục tiêu:** Có tài khoản dùng được với email đã xác minh, tự quản lý mật khẩu và thiết bị.
- **Tiền điều kiện:** Email chưa thuộc tài khoản khác.
- **Hậu điều kiện:** Tài khoản vai trò Khách, email đã xác minh, phiên đăng nhập được ghi.

Luồng chính:
1. Người dùng nhập họ tên, email, mật khẩu.
2. Hệ thống tạo tài khoản chưa xác minh, gửi mã 6 số.
3. Người dùng nhập mã.
4. Hệ thống xác minh, đăng nhập và đưa về Tổng quan.

Luồng thay thế:
- Nhập nhầm email: sửa email sau khi xác nhận mật khẩu, mã mới gửi tới địa chỉ đúng.
- Quên mật khẩu: nhận liên kết dùng một lần, hiệu lực 2 giờ.
- Thiết bị lạ: thu hồi một phiên hoặc mọi phiên khác.

Ngoại lệ:
- Mã sai: báo số lần còn lại. Hết 5 lần thì cần mã mới.
- Thư không gửi được: báo lỗi, không báo đã gửi.
- Đăng nhập sai nhiều lần: khoá tạm theo tài khoản và theo địa chỉ mạng.

**Quy tắc:** BR-01 đến BR-06. **Dữ liệu:** `accounts_user`, `accounts_emailotp`, `accounts_otpverificationchallenge`, `accounts_usersession`, `accounts_auditlog`.
**Test case:** `accounts/test_otp.py`, `accounts/test_otp_release.py`, `accounts/test_login_throttle.py`, `accounts/test_password_reset.py`. Dùng thử: Tài khoản.

## UC02 Tuyển thành viên

- **Actor:** Ứng viên, Cán bộ Ban, Phó chủ nhiệm nhân sự.
- **Mục tiêu:** Chọn đúng người vào Ban và mở tư cách thành viên.
- **Tiền điều kiện:** Có đợt tuyển đang mở. Ứng viên là sinh viên KMA, chưa là thành viên.
- **Hậu điều kiện:** Đơn có kết luận. Người được nhận có tư cách thành viên, Ban chính và kênh chat Ban.

Luồng chính:
1. Ứng viên nộp đơn, chọn một hoặc hai Ban.
2. Người duyệt hẹn casting.
3. Từng thành viên hội đồng chấm theo tiêu chí của Ban.
4. Người duyệt nhận ứng viên.
5. Hệ thống mở tư cách, gán Ban, báo kết quả.

Luồng thay thế:
- Hồ sơ thiếu: yêu cầu bổ sung, ứng viên gửi lại.
- Nhận không qua casting: ghi lý do đặc cách.
- Vắng casting: ghi vắng, đổi lịch hoặc kết luận.
- Dự bị rồi nhận sau.

Ngoại lệ:
- Nộp hai đơn trong một đợt: từ chối.
- Hai người cùng duyệt một đơn: người sau nhận thông báo đơn đã xử lý.
- Trưởng ban khác mở đơn không thuộc Ban mình: từ chối.

**Quy tắc:** BR-10, BR-11. **Dữ liệu:** `recruitment_recruitmentround`, `recruitment_application`, `recruitment_castingscore`, `organization_clubmembership`.
**Test case:** `recruitment/tests.py`, `recruitment/test_v8_casting.py`. Dùng thử: Nhân sự.

## UC03 Tổ chức và phân quyền

- **Actor:** Quản trị kỹ thuật, Chủ nhiệm, Phó chủ nhiệm nhân sự, Trưởng ban, Thành viên CLB.
- **Mục tiêu:** Đúng người giữ đúng quyền trong đúng thời gian.
- **Tiền điều kiện:** Người thao tác có thẩm quyền ở phạm vi đó.
- **Hậu điều kiện:** Nhiệm kỳ, gói quyền hoặc Ban thay đổi, có dòng lịch sử.

Luồng chính (bổ nhiệm):
1. Chủ nhiệm chọn người, chức vụ, Ban và ngày kết thúc.
2. Hệ thống kiểm tra thẩm quyền, trùng nhiệm kỳ đơn nhiệm.
3. Hệ thống mở nhiệm kỳ, quyền có hiệu lực ngay.
4. Chủ nhiệm giao mảng cho Phó chủ nhiệm hoặc nhiệm vụ riêng.

Luồng thay thế:
- Trưởng ban bổ nhiệm Phó ban hoặc thành viên nòng cốt, rồi giao từng gói quyền.
- Gia hạn nhiệm kỳ, có lý do.
- Miễn nhiệm hoặc hết hạn: thu hồi quyền và các gói đi kèm.
- Chuyển Ban: thành viên gửi, Ban cũ bàn giao, Ban mới tiếp nhận, Ban Chủ nhiệm duyệt.
- Thành lập, đổi tên, hợp nhất, ngừng hoạt động Ban.

Ngoại lệ:
- Trưởng ban bổ nhiệm người ngoài Ban mình hoặc cấp quyền mình không có: từ chối.
- Ngừng Ban còn người hoặc còn việc: từ chối, nêu số lượng.
- Hai người cùng xử lý một bước chuyển Ban: người sau được yêu cầu tải lại.

**Quy tắc:** BR-12 đến BR-19. **Dữ liệu:** `organization_appointment`, `organization_permissiongrant`, `organization_departmentmembership`, `organization_departmenttransferrequest`, `organization_memberlifecycleevent`.
**Test case:** `organization/test_v8_actor_matrix.py`, `organization/test_v8_governance.py`, `organization/test_v8_terms.py`, `organization/test_v8_departments.py`, `organization/test_v8_standing.py`. Dùng thử: Nhân sự, Hệ thống.

## UC04 Sự kiện

- **Actor:** Cán bộ Ban, Phó chủ nhiệm sự kiện, Nhân sự sự kiện, Khách vãng lai.
- **Mục tiêu:** Tổ chức sự kiện từ bản nháp tới báo cáo tổng kết.
- **Tiền điều kiện:** Người tạo có quyền tạo sự kiện trong Ban hoặc toàn CLB.
- **Hậu điều kiện:** Sự kiện công khai có vé, hoặc đã huỷ và vé đã trả tiền chuyển sang hoàn tiền.

Luồng chính:
1. Trưởng ban tạo sự kiện và loại vé ở bản nháp.
2. Trưởng ban gửi duyệt.
3. Phó chủ nhiệm sự kiện duyệt và ban hành.
4. Người phụ trách phân công nhân sự, mở đăng ký.
5. Hệ thống tự đóng đăng ký khi hết hạn, đánh dấu đã diễn ra sau giờ kết thúc.
6. Người phụ trách xem phản hồi, ngân sách, lập báo cáo.

Luồng thay thế:
- Người có quyền duyệt tự tạo: không cần duyệt lại.
- Sự kiện nội bộ: thành viên xác nhận tham gia thay cho mua vé.

Ngoại lệ:
- Mở đăng ký khi chưa có vé, hết hạn hoặc chưa được duyệt: từ chối, nêu lý do.
- Giảm số vé thấp hơn số đã giữ: từ chối.

**Quy tắc:** BR-20, BR-21. **Dữ liệu:** `events_event`, `events_tickettype`, `events_eventstaff`, `operations_clubeventprofile`, `organizing_expense`.
**Test case:** `events/test_v8_approval.py`, `events/test_v8_scope.py`, `events/tests.py`, `events/test_features.py`. Dùng thử: Sự kiện.

## UC05 Vé, thanh toán và check-in

- **Actor:** Người có tài khoản, Nhân sự sự kiện. Hệ thống ngoài: Ngân hàng.
- **Mục tiêu:** Người mua có vé hợp lệ, CLB nhận đủ tiền, mỗi vé vào cửa một lần.
- **Tiền điều kiện:** Email đã xác minh, sự kiện mở đăng ký.
- **Hậu điều kiện:** Vé đã xác nhận hoặc đã check-in; mọi khoản tiền có bản ghi.

Luồng chính:
1. Người mua chọn loại vé, số lượng.
2. Hệ thống khoá loại vé, kiểm tra số còn lại, giữ chỗ 15 phút, hiện mã QR chuyển khoản.
3. Người mua chuyển khoản, bấm "Tôi đã chuyển khoản".
4. Nhân sự đối soát nhập khoản tiền theo sao kê.
5. Hệ thống xác nhận vé, cấp mã QR.
6. Nhân sự check-in quét mã tại cửa.

Luồng thay thế:
- Vé miễn phí: xác nhận ngay.
- Hết vé: vào danh sách chờ, được gọi thì có 120 phút.
- Chuyển vé: người nhận đồng ý, mã mới thay mã cũ.
- Huỷ vé đã trả tiền: tạo yêu cầu hoàn tiền.
- Nhập mã bằng tay khi không quét được.

Ngoại lệ:
- Chuyển thiếu, thừa, trùng, muộn, sai nội dung: ghi đúng loại, chờ người xử lý.
- Quét lại vé đã dùng: báo giờ đã vào.
- Vé của sự kiện khác hoặc mã cũ sau chuyển nhượng: từ chối.

**Quy tắc:** BR-22 đến BR-33. **Dữ liệu:** `registrations_ticket`, `registrations_waitlistentry`, `registrations_tickettransfer`, `registrations_paymentrecord`, `registrations_refundrequest`.
**Test case:** `registrations/tests.py`, `registrations/test_v8_money.py`, `registrations/test_transfer.py`, `registrations/test_rc1_concurrency.py`, `registrations/test_v731_flows.py`. Dùng thử: Vé và tiền.

## UC06 Công việc

- **Actor:** Thành viên CLB, Trưởng ban, Phó ban hoặc thành viên nòng cốt được giao gói công việc, Người quản lý sự kiện.
- **Mục tiêu:** Việc có người làm, có hạn và có người khác nghiệm thu.
- **Tiền điều kiện:** Người giao có quyền trong Ban; người nhận đang sinh hoạt.
- **Hậu điều kiện:** Việc có kết quả Đạt hoặc Không đạt, ghi vào lịch sử.

Luồng chính:
1. Trưởng ban giao việc, chọn người, hạn nộp.
2. Thành viên tiếp nhận, cập nhật tiến độ.
3. Thành viên nộp kết quả.
4. Trưởng ban nghiệm thu.

Luồng thay thế:
- Việc giao chung cho Ban: thành viên tự nhận.
- Xin gia hạn, người khác duyệt.
- Yêu cầu chỉnh sửa rồi nộp lại.
- Người nhận chuyển Ban hoặc bảo lưu: việc được gắn cờ cần giao lại.

Ngoại lệ:
- Tự nghiệm thu việc mình làm: từ chối.
- Thành viên Ban khác mở việc: từ chối.

**Quy tắc:** BR-40 đến BR-42. **Dữ liệu:** `operations_clubtask`, `operations_tasksubmission`, `operations_taskreview`, `operations_taskextensionrequest`, `organizing_task`.
**Test case:** `operations/test_phase2_operations.py`, `operations/test_v8_worklist.py`, `organizing/tests.py`, `organizing/test_assign.py`. Dùng thử: Công việc.

## UC07 Tài chính

- **Actor:** Người lập phiếu, Người duyệt phiếu, Người đối soát, Chủ nhiệm, Cố vấn, Trưởng ban.
- **Mục tiêu:** Sổ quỹ đúng, không ai một mình lập và duyệt.
- **Tiền điều kiện:** Người thao tác giữ gói nhiệm vụ tương ứng.
- **Hậu điều kiện:** Phiếu đã ghi sổ không sửa được; số dư tính từ phiếu đã ghi sổ.

Luồng chính:
1. Người lập tạo phiếu thu hoặc chi, đính kèm chứng từ.
2. Người duyệt xem và duyệt.
3. Hệ thống ghi sổ, cập nhật số dư.

Luồng thay thế:
- Trưởng ban đề xuất chi cho Ban mình.
- Mở kỳ quỹ thành viên: hệ thống lập mức phải nộp cho từng người. Ghi nhận ai nộp thì sinh phiếu thu chờ duyệt; duyệt xong bảng theo dõi tự cập nhật đã nộp, còn thiếu.
- Miễn quỹ hoặc đổi mức cho một người kèm lý do. Chốt kỳ khi thu xong.
- Thành viên xem mức phải nộp và số đã nộp của mình.
- Lập bút toán điều chỉnh cho phiếu sai.
- Xuất sổ CSV khi có quyền xuất.

Ngoại lệ:
- Tự duyệt phiếu mình lập, tự miễn quỹ cho mình: từ chối.
- Chốt kỳ khi còn phiếu chờ duyệt: từ chối, báo còn bao nhiêu phiếu.
- Cố vấn lập hoặc duyệt phiếu: từ chối.
- Chứng từ sai định dạng hoặc giả đuôi tệp: từ chối.

**Quy tắc:** BR-33 đến BR-39. **Dữ liệu:** `finance_financialtransaction`, `finance_fundcategory`, `finance_membercontribution`, `finance_fundperiod`, `finance_funddue`. Đối chiếu với bảng tính của CLB: [docs/sql](../sql/README.md).
**Test case:** `finance/test_v8_dues.py`, `finance/test_phase5_finance.py`, `finance/test_ledger_safety.py`, `finance/test_rc1_regressions.py`. Dùng thử: Tài chính.

## UC08 Tài liệu và đào tạo

- **Actor:** Thành viên CLB, Cán bộ Ban, Chủ nhiệm.
- **Mục tiêu:** Tài liệu tới đúng người, buổi học và buổi tập có danh sách tham gia.
- **Tiền điều kiện:** Là thành viên đang sinh hoạt.
- **Hậu điều kiện:** Lượt xem và tải tài liệu mật được ghi lại.

Luồng chính:
1. Trưởng ban tải tài liệu lên, chọn mức mật.
2. Hệ thống kiểm tra tệp, lưu vào kho riêng.
3. Thành viên có quyền xem hoặc tải.

Luồng thay thế:
- Cấp quyền đích danh có thời hạn cho tài liệu mật.
- Chủ nhiệm mở khẩn cấp, ghi lý do.
- Gửi đề xuất, thẩm định hai cấp, chuyển thành sự kiện hoặc khoá học.
- Ghi danh khoá đào tạo; đầy thì vào danh sách chờ.
- Đặt buổi tập và phản hồi tham gia.

Ngoại lệ:
- Không có quyền: không thấy cả tên tài liệu mật.
- Tệp HTML, SVG, tệp chạy hoặc quá 20 MB: từ chối.

**Quy tắc:** BR-53. **Dữ liệu:** `programs_confidentialdocument`, `programs_documentversion`, `programs_documentaclentry`, `programs_documentaccesslog`, `programs_trainingcourse`, `programs_practicesession`, `programs_departmentproposal`.
**Test case:** `programs/test_phase3_programs.py`, `core/test_security_phase2.py`. Dùng thử: Tài liệu và đào tạo.

## UC09 Cộng đồng và nhắn tin

- **Actor:** Thành viên CLB, Người kiểm duyệt.
- **Mục tiêu:** Trao đổi trong CLB mà vẫn giữ riêng tư.
- **Tiền điều kiện:** Là thành viên đang sinh hoạt.
- **Hậu điều kiện:** Bài và tin chỉ tới đúng người trong phạm vi.

Luồng chính:
1. Thành viên đăng bài, chọn phạm vi.
2. Người trong phạm vi xem, bình luận, thả cảm xúc.
3. Thành viên nhắn riêng, theo Ban, sự kiện hoặc nhóm.

Luồng thay thế:
- Thu hồi tin trong 15 phút.
- Tạo playlist, tặng bài hát.
- Báo cáo bài hoặc tin; người kiểm duyệt xử lý.

Ngoại lệ:
- Quản trị viên mở hội thoại không tham gia: từ chối.
- Người đã rời nhóm gửi tin: từ chối.
- Chia sẻ bài mà người xem không có quyền xem bài gốc: nội dung gốc bị che.

**Quy tắc:** BR-50 đến BR-52. **Dữ liệu:** `social_socialpost`, `social_conversation`, `social_chatmessage`, `social_messageabusereport`, `social_musicplaylist`.
**Test case:** `social/test_phase4_social.py`, `social/test_chat_sync.py`, `social/test_chat_v731.py`. Dùng thử: Cộng đồng.

## UC10 Đánh giá và vinh danh

- **Actor:** Cán bộ Ban, Phó chủ nhiệm nhân sự, Thành viên CLB, Người dự sự kiện.
- **Mục tiêu:** Ghi nhận đóng góp công bằng, người được đánh giá có tiếng nói.
- **Tiền điều kiện:** Kỳ đánh giá đang mở; người lập phiếu có quyền trong Ban.
- **Hậu điều kiện:** Phiếu đã chốt không sửa được; vinh danh có người xác nhận.

Luồng chính:
1. Cán bộ Ban lập phiếu, hệ thống điền sẵn số liệu hoạt động.
2. Trưởng ban chốt phiếu.
3. Thành viên xem và gửi phản hồi.

Luồng thay thế:
- Đề cử vinh danh, người khác xác nhận.
- Người đã check-in gửi đánh giá sự kiện trong 7 ngày.

Ngoại lệ:
- Tự lập hoặc tự chốt phiếu của mình: từ chối.
- Xem phân bố đánh giá khi không làm đánh giá: ẩn.

**Quy tắc:** BR-29, BR-46, BR-47. **Dữ liệu:** `evaluations_evaluationcycle`, `evaluations_memberevaluation`, `evaluations_memberrecognition`, `feedback_feedback`.
**Test case:** `evaluations/test_phase5_evaluations.py`, `feedback/tests.py`. Dùng thử: Nhân sự, Sự kiện.

## UC11 Chuyên cần và kỷ luật

- **Actor:** Thành viên CLB, Cán bộ Ban, Phó chủ nhiệm nhân sự, Chủ nhiệm.
- **Mục tiêu:** Theo dõi tham gia minh bạch; con người quyết định, có quyền giải trình.
- **Tiền điều kiện:** Có sự kiện nội bộ yêu cầu phản hồi, hoặc hồ sơ do cán bộ lập.
- **Hậu điều kiện:** Hồ sơ có kết luận, lý do và lịch sử.

Luồng chính:
1. Thành viên xác nhận tham gia hoặc xin vắng.
2. Cán bộ duyệt lý do vắng, điểm danh.
3. Vượt ngưỡng: hệ thống lập hồ sơ ở trạng thái cần xem xét.
4. Người có thẩm quyền xem số liệu và kết luận.

Luồng thay thế:
- Thành viên gửi giải trình, kể cả khi đang bị đình chỉ.
- Khiếu nại được chấp nhận: khôi phục tư cách.

Ngoại lệ:
- Người ra quyết định tự xử khiếu nại về quyết định đó: từ chối.
- Người đang bảo lưu: miễn, không tính vắng.

**Quy tắc:** BR-43 đến BR-45. **Dữ liệu:** `operations_eventattendance`, `operations_disciplinecase`, `operations_appeal`, `organization_policyversion`.
**Test case:** `operations/test_phase2_operations.py`, `organization/test_v8_standing.py`. Dùng thử: Nhân sự.

## UC12 KMG AI và Music Coach

- **Actor:** Khách vãng lai, Thành viên CLB, Người quản lý AI.
- **Mục tiêu:** Trả lời nhanh trong phạm vi quyền; gợi ý luyện guitar.
- **Tiền điều kiện:** Không cần đăng nhập với câu hỏi chung. Phân tích thế bấm và nhật ký tập cần đăng nhập.
- **Hậu điều kiện:** Không dữ liệu nghiệp vụ nào bị trợ lý thay đổi. Ảnh không được lưu.

Luồng chính (hỏi đáp):
1. Người dùng hỏi bằng tiếng Việt, có dấu hoặc không.
2. Hệ thống lọc an toàn, tách thời gian, Ban, sự kiện.
3. Hệ thống gọi đúng dịch vụ với quyền của người hỏi.
4. Người dùng nhận câu trả lời kèm liên kết.

Luồng thay thế:
- Hỏi nối tiếp câu trước.
- Hỏi quy định: trả lời từ kho tri thức kèm nguồn.
- Music Coach: chọn hợp âm, ảnh, đặt góc cần đàn, nhận gợi ý.
- Không có mô hình bàn tay hoặc máy nhận sai: người dùng tự chỉ đầu ngón.
- Music Coach trực tiếp (thử nghiệm, tắt mặc định): bật camera, đánh dấu bốn điểm trên cần đàn, trang báo ngay ngón sai dây hoặc sai ngăn.
- Lên dây: chọn kiểu dây, chỉnh từng dây nửa cung, đổi nốt La chuẩn.

Ngoại lệ:
- Hỏi thông tin người khác hoặc giả vai: từ chối.
- Không đủ căn cứ: nói không chắc.
- Ảnh hỏng hoặc quá lớn: từ chối, nói cách chụp lại.

**Quy tắc:** BR-54, BR-55. **Dữ liệu:** `aiassist_clubknowledge`, `aiassist_aiinteractionlog`, `aiassist_musicpracticelog`.
**Test case:** `aiassist/test_v8_questions.py`, `aiassist/test_v8_dialogues.py`, `aiassist/test_v8_insights.py`, `aiassist/test_v8_practice_room.py`, `aiassist/music_coach/tests.py`, `aiassist/music_coach/test_live.py`. Dùng thử: Trợ lý.
