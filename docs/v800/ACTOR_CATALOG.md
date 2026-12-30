# Danh mục actor

Cơ sở dữ liệu, bộ định kỳ và module nội bộ không phải actor.

## Actor tổng quát

| Actor | Kế thừa | Mô tả |
|---|---|---|
| Khách vãng lai | | Chưa đăng nhập. Xem sự kiện công khai, hỏi KMG AI, gửi liên hệ |
| Người có tài khoản | Khách vãng lai | Đặt vé, nộp đơn, đánh giá sự kiện đã dự |
| Thành viên CLB | Người có tài khoản | Có tư cách thành viên đang hiệu lực |

## Actor nghiệp vụ

| Actor | Ai | Việc chính |
|---|---|---|
| Ứng viên | Người có tài khoản đã nộp đơn | Bổ sung hồ sơ, dự casting, rút đơn |
| Cán bộ Ban | Trưởng ban, Phó ban | Giao và nghiệm thu việc, duyệt đơn vào Ban, đánh giá trong Ban |
| Ban Chủ nhiệm | Chủ nhiệm, Phó chủ nhiệm | Duyệt sự kiện, nhân sự, quỹ theo mảng được giao |
| Nhân sự sự kiện | Người được phân công cho từng sự kiện | Quản lý, check-in hoặc đối soát đúng sự kiện đó |
| Người phụ trách tài chính | Người giữ gói lập, duyệt, đối soát hoặc xuất sổ | Lập phiếu, duyệt phiếu, đối soát |
| Cố vấn | Giảng viên hoặc cựu thành viên được mời | Chỉ đọc số liệu tổng hợp |
| Quản trị kỹ thuật | Người vận hành hệ thống | Tài khoản, bổ nhiệm Chủ nhiệm và Cố vấn |

## Hệ thống bên ngoài

| Hệ thống | Dùng để | Trạng thái ở bản V8 trình diễn |
|---|---|---|
| Máy chủ thư | Gửi OTP và thông báo | Thư lưu thành tệp; gửi thật khi có `mail.json` |
| Ngân hàng | Nhận tiền vé, trả hoàn tiền | Đối soát theo sao kê; mã QR trỏ tài khoản nhận đã được chủ dự án xác nhận |
| Cổng SePay | Báo tiền về tự động | Có mã nguồn và bài kiểm thử, chưa nối tài khoản thật |
| Dịch vụ AI ngoài | Trả lời câu tự do | Tắt |
| Cloudflare | Đường truy cập công khai | `kmg-v8` trỏ về V8, `kmg` trỏ về V7.3.6 |

## Vai trò tài khoản

Trường `User.role`: Khách, Thành viên, Thành viên BTC, Trưởng BTC, Quản trị viên. Vai trò Khách và Thành viên đi theo tư cách CLB. Vai trò BTC do Quản trị viên gán, có phạm vi toàn CLB.

## Chức vụ

Lưu ở `organization.Appointment`, có ngày bắt đầu và kết thúc. Hết nhiệm kỳ thì hết quyền.

| Chức vụ | Ai bổ nhiệm | Số người |
|---|---|---|
| Chủ nhiệm | Quản trị viên | 1 |
| Cố vấn | Quản trị viên | Nhiều |
| Phó chủ nhiệm | Chủ nhiệm hoặc Quản trị viên | Nhiều, mỗi người một mảng |
| Trưởng ban | Chủ nhiệm hoặc Quản trị viên | 1 mỗi Ban |
| Phó ban | Trưởng ban của Ban đó | Nhiều |
| Thành viên nòng cốt | Trưởng ban của Ban đó | Nhiều |

## Trách nhiệm được phân công

| Loại | Phạm vi | Ví dụ |
|---|---|---|
| Mảng của Phó chủ nhiệm | Toàn CLB | Vận hành, Nhân sự, Sự kiện |
| Gói của Phó ban | Một Ban | Công việc; Đào tạo; Sơ duyệt nhân sự; Tài liệu và đề xuất |
| Gói của thành viên nòng cốt | Một Ban | Chỉ Công việc và Đào tạo |
| Nhiệm vụ cấp CLB | Toàn CLB | Xem quỹ, Lập phiếu, Duyệt phiếu, Đối soát, Xuất sổ, Tài liệu mật, AI |
| Phân công sự kiện | Một sự kiện | Quản lý, Check-in, Đối soát |

Một người không giữ đồng thời gói Lập phiếu và gói Duyệt phiếu. Phó chủ nhiệm chưa được giao mảng chỉ giám sát.

Bảng [PERMISSION_MATRIX.xlsx](PERMISSION_MATRIX.xlsx) ghi kết quả thử thật với 21 vai trò trên từng trang và từng thao tác ghi.
