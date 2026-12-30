# Quy tắc nghiệp vụ

Cột cuối chỉ nơi quy tắc được thực thi. Con số cấu hình nằm ở `config/settings.py`.

## Tài khoản

| Mã | Quy tắc | Nơi thực thi |
|---|---|---|
| BR-01 | Đăng ký chỉ cần họ tên, email, mật khẩu | `accounts/forms.py` |
| BR-02 | OTP 6 số, hiệu lực 5 phút. Mã mới làm mã cũ mất hiệu lực | `accounts/services.py` |
| BR-03 | Gửi lại sau 60 giây. Từ lần thứ 6 trong một giờ, thời gian chờ tăng gấp đôi, tối đa 15 phút | `accounts/services.py` |
| BR-04 | Sai tối đa 5 lần mỗi mã, 8 lần trong 15 phút | `accounts/services.py` |
| BR-05 | Phải xác minh email mới đặt được vé | `registrations/services.py` |
| BR-06 | Chặn đăng nhập sau 10 lần sai mỗi tài khoản trong 15 phút hoặc 20 lần sai mỗi địa chỉ mạng trong 5 phút. Lượt đúng không tính | `accounts/throttle.py` |

## Thành viên và tổ chức

| Mã | Quy tắc | Nơi thực thi |
|---|---|---|
| BR-10 | Đơn vào CLB chỉ nhận sinh viên KMA | `recruitment/services.py` |
| BR-11 | Nhận ứng viên cần phiếu chấm casting hoặc lý do đặc cách | `recruitment/services.py` |
| BR-12 | Mỗi thành viên có một Ban chính và có thể kiêm nhiều Ban | `organization/models.py` |
| BR-13 | Nhiệm kỳ mặc định 12 tháng, nhắc trước 30, 14 và 7 ngày. Hết hạn thì thu hồi quyền | `organization/services.py` |
| BR-14 | Không ai tự bổ nhiệm, tự khôi phục, tự duyệt yêu cầu của mình | `organization/permissions.py` |
| BR-15 | Người cấp quyền không cấp được quyền mình không có | `grant_delegated_permissions` |
| BR-16 | Chuyển Ban qua ba bước: Ban cũ bàn giao, Ban mới tiếp nhận, Ban Chủ nhiệm duyệt. Lịch sử ở Ban cũ giữ nguyên | `organization/transfers.py` |
| BR-17 | Ban còn người hoặc còn việc thì không ngừng hoạt động được | `organization/departments.py` |
| BR-18 | Tạm khoá, bảo lưu, rời CLB: mất quyền nội bộ ngay, giữ tài khoản, vé và lịch sử | `suspend_club_member` |
| BR-19 | Cố vấn chỉ đọc, bị chặn mọi thao tác ghi | `ADVISOR_ALLOWED_READ_PERMISSIONS` |

## Sự kiện và vé

| Mã | Quy tắc | Nơi thực thi |
|---|---|---|
| BR-20 | Sự kiện do một Ban lập phải được Ban Chủ nhiệm duyệt trước khi mở đăng ký | `events/access.py` |
| BR-21 | Mở đăng ký cần có loại vé và còn hạn. Đánh dấu đã diễn ra chỉ sau giờ tổ chức | `Event.status_block_reason` |
| BR-22 | Tối đa 4 vé mỗi người mỗi sự kiện, đổi được theo sự kiện | `Event.max_tickets_per_user` |
| BR-23 | Vé có phí giữ chỗ 15 phút; người được gọi từ danh sách chờ có 120 phút | `Ticket.hold_until` |
| BR-24 | Bấm "Tôi đã chuyển khoản" giữ chỗ thêm 24 giờ, một lần mỗi lượt đặt | `claim_payment` |
| BR-25 | Số vé giữ và đã bán không vượt số lượng. Khoá dòng loại vé khi đặt | `book_tickets` |
| BR-26 | Người mua huỷ vé trước giờ diễn ít nhất 24 giờ | `cancel_ticket` |
| BR-27 | Chuyển vé trước giờ diễn 3 giờ, mỗi vé một lần, người nhận đồng ý trong 24 giờ. Mã cũ hết hiệu lực | `registrations/services.py` |
| BR-28 | Mỗi vé check-in một lần. Khi diễn ra trùng, lần hai được báo giờ đã vào | `check_in` |
| BR-29 | Đánh giá trong 7 ngày sau sự kiện, chỉ người đã check-in, mỗi người một lần | `can_submit_feedback` |

## Tiền

| Mã | Quy tắc | Nơi thực thi |
|---|---|---|
| BR-30 | Đối soát phân loại khớp, thiếu, thừa, trùng, muộn, sai nội dung. Giờ ngân hàng ghi nhận quyết định muộn hay không | `PaymentRecord` |
| BR-31 | Một mã giao dịch ngân hàng chỉ ghi một lần | khoá duy nhất |
| BR-32 | Hoàn tiền qua ba người: kiểm tra, duyệt, chuyển. Người duyệt khác hai người còn lại. Không ai xử lý tiền của mình | `advance_refund` |
| BR-33 | Hệ thống không tự chuyển tiền | |
| BR-34 | Người lập phiếu quỹ không duyệt phiếu đó | `review_financial_transaction` |
| BR-35 | Phiếu đã ghi sổ không sửa, không xoá; sai thì lập bút toán điều chỉnh | `finance/models.py` |
| BR-36 | Xem quỹ và xuất sổ là hai quyền khác nhau | `can_export_ledger` |
| BR-37 | Mỗi thành viên có một mức phải nộp trong mỗi kỳ quỹ. Số đã nộp cộng từ phiếu thu đã duyệt và bút toán điều chỉnh, không gõ tay | `finance/dues.py` |
| BR-38 | Người thu quỹ không được miễn quỹ hay đổi mức. Người có quyền duyệt làm việc đó kèm lý do, trừ cho chính mình. Đã nộp hoặc có phiếu chờ duyệt thì không miễn được | `set_exemption`, `set_amount` |
| BR-39 | Còn phiếu chờ duyệt thì chưa chốt được kỳ quỹ. Kỳ đã chốt không ghi thêm, trừ khi mở lại | `set_open` |

## Công việc, chuyên cần, đánh giá

| Mã | Quy tắc | Nơi thực thi |
|---|---|---|
| BR-40 | Người làm việc không tự nghiệm thu, không tự duyệt gia hạn | `finalize_task_review` |
| BR-41 | Thành viên tự nhận được việc giao chung cho Ban mình | `Task.can_be_claimed_by` |
| BR-42 | Quá hạn tính từ hạn nộp, không phải một trạng thái | `operations/worklist.py` |
| BR-43 | Vắng không phép hoặc việc không đạt quá 3 lần trong kỳ thì hệ thống lập hồ sơ cần xem xét. Chỉ con người quyết định kỷ luật | `evaluate_member_discipline_thresholds` |
| BR-44 | Người đang bảo lưu hoặc đình chỉ không bị tính vắng | `freeze_event_rsvp` |
| BR-45 | Người ra quyết định ban đầu không xử khiếu nại về quyết định đó | `adjudicate_appeal` |
| BR-46 | Phiếu đánh giá đã chốt không sửa; người được đánh giá gửi phản hồi trong hạn | `evaluations/services.py` |
| BR-47 | Người đề cử vinh danh không tự xác nhận | `verify_recognition` |

## Riêng tư

| Mã | Quy tắc | Nơi thực thi |
|---|---|---|
| BR-50 | Tin nhắn, playlist riêng: quản trị viên cũng không đọc được | `can_access_conversation`, `can_view_playlist` |
| BR-51 | Tố cáo tin nhắn chỉ gửi đúng tin bị tố cáo, có chữ ký chống sửa | `report_message_abuse` |
| BR-52 | Thu hồi tin nhắn trong 15 phút | `recall_chat_message` |
| BR-53 | Tài liệu năm mức; tài liệu mật không hiện cả tên với người không có quyền. Mở khẩn cấp phải ghi lý do và để lại dấu vết | `programs/services.py` |
| BR-54 | Music Coach không lưu ảnh. Tự chỉ đầu ngón hoặc xem trực tiếp thì ảnh không được gửi đi. Không chắc thì nói chưa thấy, không đoán | `aiassist/music_coach/`, `static/js/coach_core.js` |
| BR-55 | KMG AI chỉ trả lời trong phạm vi quyền của người hỏi | `aiassist/insights.py` |
