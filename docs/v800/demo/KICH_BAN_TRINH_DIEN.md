# Kịch bản trình diễn cho một người

Mọi thao tác dưới đây đã chạy qua trên bản V8 bằng trình duyệt thật (`deployment/v800/flow_audit.py`). Tên nút viết trong ngoặc kép.

## Chuẩn bị (làm trước 30 phút)

1. Mở `trinh-dien\RESET_KMG_DEMO.bat`, gõ `RESET DEMO`. Ngày giờ đêm nhạc được dựng theo hôm nay.
2. Mở `trinh-dien\CHECK_KMG_HEALTH.bat`. Cả mười mục phải ĐẠT, kể cả mục "QR nhận tiền".
3. Mở `D:\KMG\demo-v800\TAI_KHOAN_TRINH_DIEN.txt` trên máy, không chiếu lên màn hình. Mật khẩu nằm ở đây, không ghi trong tài liệu này.
4. Chuẩn bị một tệp PDF nhỏ làm chứng từ.
5. Tắt thông báo Windows, cắm sạc, đặt trình duyệt ở mức phóng 110%.

### Cửa sổ cần mở sẵn

Mỗi cửa sổ giữ một phiên đăng nhập riêng, nhờ vậy không phải đăng xuất khi đổi vai.

| Cửa sổ | Đăng nhập | Trang mở sẵn |
|---|---|---|
| A. Chrome thường | chưa đăng nhập | Trang chủ `http://localhost:18800` |
| B. Chrome ẩn danh | `btc.thanhtoan` Nhân sự đối soát | Sự kiện, Đối soát thanh toán |
| C. Edge thường | `tb.kythuat` Trưởng ban Kỹ thuật | Công việc |
| D. Edge ẩn danh | `thuquy` Thủ quỹ CLB | Tài chính |

Các vai đổi trong lúc trình bày, đăng nhập lại ở cửa sổ ghi trong ngoặc: `btc.checkin` (B), `tv08` (A), `phocn.nhansu` Phó Chủ nhiệm nhân sự (D).

Bản trên máy dùng tên thành viên thật. Tên của `tv08` xem ở dòng `tv08` trong tệp tài khoản, vì tài liệu này nằm trên GitHub nên không ghi ra.

Mã OTP gửi về Gmail thật. Mở sẵn hộp thư của địa chỉ sẽ dùng để đăng ký, trên điện thoại hoặc một cửa sổ khác, và chọn địa chỉ chưa có tài khoản trong bản trình diễn. Cửa sổ thứ năm là `HOP_THU_KMG_DEMO.bat`: bản lưu của mọi thư trên máy, dùng khi thư tới chậm hoặc mất mạng.

## Kịch bản 10 phút (chính)

| Phút | Cửa sổ | Thao tác | Nói |
|---|---|---|---|
| 0:00 | A | Trang chủ, rồi Giới thiệu | "CLB có ba Ban. Trước đây dùng bảng tính, nhóm chat và sổ quỹ rời nhau. KMG WEB gộp vào một chỗ." |
| 0:45 | A | "Đăng ký": họ tên, email, mật khẩu | "Chỉ hỏi ba thông tin." |
| 1:15 | A | Nhập mã sai một lần, mở Gmail lấy mã rồi nhập đúng | "Mã gửi về email thật, sống 5 phút, sai tối đa 5 lần. Cơ sở dữ liệu chỉ lưu dấu băm." Không thấy thư sau 30 giây thì xem mục Thư rác, rồi mở `HOP_THU_KMG_DEMO.bat` |
| 2:00 | A | Sự kiện, KMG ACOUSTIC NIGHT, "Xem vé và đăng ký", chọn 2 vé phổ thông | "Chỗ được giữ 15 phút. Hai người cùng bấm vé cuối thì chỉ một người được." |
| 2:45 | A | Kéo tới mã QR, "Tôi đã chuyển khoản" | "Mã QR đã điền sẵn tài khoản nhận, số tiền và nội dung của đúng đơn này. Đây là tài khoản thật nên em không chuyển tiền trong buổi trình diễn." |
| 3:15 | B | Tìm mã giao dịch, "Đã nhận tiền" | "Nhân sự đối soát theo sao kê. Lúc này mã vào cửa mới xuất hiện." |
| 3:45 | B | Đăng nhập `btc.checkin`, nhập mã vé hai lần | "Lần một hợp lệ, lần hai báo đã sử dụng." |
| 4:30 | C | "Giao việc" cho người giữ tài khoản `tv08`, hạn ngày mai | "Trưởng ban chỉ giao được trong Ban mình." |
| 5:15 | A | Đăng nhập `tv08`, nhận việc, "Nộp kết quả" | "Người làm không có nút nghiệm thu." |
| 5:45 | C | "Ghi biên bản nghiệm thu" | |
| 6:15 | D | Lập phiếu chi 120.000 đ kèm chứng từ | "Người lập không duyệt được phiếu của mình." |
| 6:45 | D | Đăng nhập `phocn.nhansu`, duyệt phiếu | "Hai người, một phiếu. Ghi sổ rồi thì không sửa, chỉ lập bút toán điều chỉnh." |
| 7:30 | C | KMG AI: hai câu về Ban | Xem bảng câu hỏi dưới |
| 8:00 | A | `tv08` hỏi "Quỹ CLB còn bao nhiêu?" | "Trợ lý từ chối vì tài khoản này không xem được quỹ. Trợ lý không có quyền riêng." |
| 8:30 | A | Phòng luyện đàn: đổi kiểu dây; rồi Music Coach trực tiếp hoặc phân tích ảnh | Xem phần Music Coach |
| 9:15 | A | Gõ thẳng `/workspace/quan-tri/` | "Ẩn nút chưa đủ. Máy chủ kiểm quyền ở từng đường dẫn." |
| 9:40 | | Kết | "Hệ thống đã qua hơn 1.200 bài kiểm thử tự động. Phần chưa kiểm được em ghi rõ trong báo cáo." |

## Kịch bản 5 phút (dự phòng)

Dùng khi bị rút thời gian. Tạo sẵn tài khoản `khach` đã đăng nhập ở cửa sổ A.

| Phút | Thao tác |
|---|---|
| 0:00 | Trang chủ, ba Ban |
| 0:30 | `khach` đặt 1 vé, thấy mã QR, "Tôi đã chuyển khoản" |
| 1:15 | `btc.thanhtoan` "Đã nhận tiền" |
| 1:45 | `btc.checkin` nhập mã hai lần |
| 2:30 | `thuquy` mở một phiếu chờ duyệt, chỉ ra không có nút duyệt |
| 3:15 | KMG AI: "Sắp tới có sự kiện gì?", rồi hỏi quỹ để thấy bị từ chối |
| 4:15 | Gõ thẳng đường dẫn quản trị, bị từ chối |
| 4:40 | Kết |

## Kịch bản 15 phút (mở rộng)

Chạy kịch bản 10 phút, chèn thêm:

| Sau bước | Thêm | Phút |
|---|---|---|
| Check-in | `khach` chuyển một vé cho `khach02`, người nhận đồng ý, mã cũ bị từ chối khi quét | 1:30 |
| Nghiệm thu | `tb.kythuat` mở đơn của ứng viên, chấm casting | 1:15 |
| Tài chính | Mở Ngân sách sự kiện, chỉ doanh thu vé và khoản chi không đếm hai lần | 0:45 |
| KMG AI | Hỏi nối tiếp "Còn Ban Chuyên môn?", mở liên kết nguồn trong câu trả lời | 0:45 |
| Phân quyền | `quantri` xem Nhật ký thao tác, tìm các thao tác vừa làm | 0:45 |

## Câu hỏi AI đã kiểm thử

| Tài khoản | Câu hỏi | Trả lời cần thấy |
|---|---|---|
| Chưa đăng nhập | Sắp tới có sự kiện gì? | KMG ACOUSTIC NIGHT và ngày giờ |
| Chưa đăng nhập | Mấy giờ bắt đầu? | 19:30, hiểu là hỏi tiếp câu trước |
| `tv08` | Tuần này tôi có việc gì? | Danh sách việc của chính người đang hỏi |
| `tb.kythuat` | Ban Kỹ thuật có bao nhiêu việc quá hạn? | Số việc, trùng trang Công việc |
| `tb.kythuat` | Còn Ban Chuyên môn? | Số của Ban Chuyên môn |
| `thuquy` | Quỹ CLB còn bao nhiêu? | Tổng thu, tổng chi, chênh lệch |
| `thuquy` | Còn tháng trước? | Số của tháng trước |
| `tv08` | Quỹ CLB còn bao nhiêu? | Từ chối, không có số nào |

Chỉ hỏi các câu trong bảng khi chấm điểm. Nếu thầy cô đặt câu khác và trợ lý nói không chắc, đó là hành vi đúng: "Trợ lý nói không biết thay vì đoán."

## Music Coach

### Lên dây chỉnh được (30 giây)

Phòng luyện đàn, mục Lên dây: đổi kiểu dây từ Chuẩn sang Drop D, chỉ dây 6 đổi từ E2 thành D2, rồi bấm − hoặc + ở một dây để hạ hoặc nâng nửa cung. Nói: "Mỗi bài có thể cần kiểu dây khác nhau. Trình duyệt nhớ lựa chọn này." Có đàn thì bấm "Bật micro" và gảy; không có thì bấm "Nghe nốt mẫu".

### Music Coach trực tiếp (chỉ làm khi đã thử trước với đúng đàn, đúng chỗ ngồi)

1. Trong Phòng luyện đàn, bấm "Kiểm tra vị trí ngón bằng camera trực tiếp (thử nghiệm)". Chọn hợp âm, bấm "Bật camera".
2. Để camera hơi chếch về phía đầu đàn, thấy rõ lược đàn, ba ngăn đầu và các đầu ngón.
3. Bấm "Đánh dấu cần đàn", chạm bốn mốc: lược đàn ở dây 6 rồi dây 1, thanh kim loại cuối ngăn 3 ở dây 1 rồi dây 6. Sau đó trang tự bám theo cần đàn khi đàn xê dịch.
4. Bấm đúng hợp âm, rồi cố ý dời một ngón sang dây bên cạnh. Trang nói ngay ngón nào sai và phải đặt ở đâu.

Nói: "Đây là bản thử nghiệm, chưa đưa vào sử dụng thật. Hình camera được xử lý ngay trên máy này, không gửi về máy chủ." Trang báo "Chưa thấy tay bấm" thì chuyển sang cách dùng ảnh bên dưới, đó là hành vi đúng.

### Phân tích một ảnh (cách chắc nhất)

1. Mở máy đếm nhịp 5 giây, chỉ sơ đồ tám hợp âm.
2. Vào Music Coach, tab phân tích ảnh, chọn hợp âm C, tải một ảnh chụp cần đàn đã chuẩn bị.
3. Chọn bốn mốc trên cần đàn theo hướng dẫn trên trang.
4. Bật "Tự chỉ đầu ngón", chạm vào từng đầu ngón, bấm "Phân tích ảnh". Cách này cho kết quả ổn định khi trình diễn.
5. Xoá mốc, tắt "Tự chỉ đầu ngón", phân tích lại để thấy mô hình tự tìm bàn tay. Chỉ làm bước này nếu đã thử trước với đúng ảnh đó.

Nói: "Phần này đang thử nghiệm. Nó so vị trí ngón tay trong ảnh với thế bấm chuẩn. Nó không nghe được tiếng đàn. Em mới thử với hai ảnh và một đoạn video người đàn thật, chưa đủ để nêu phần trăm chính xác."

Không nói: "AI chấm điểm tay nghề", "nhận diện chính xác".

## Dữ liệu trên màn hình

- Ban Quản trị ở trang Giới thiệu là bốn người thật. Họ tên và Ban của thành viên trên bản chạy trên máy cũng là thật.
- Sự kiện, vé, công việc, thu chi, tin nhắn là dữ liệu mẫu. Có người hỏi thì nói rõ: "Tên là thật, hoạt động là dữ liệu mẫu để trình diễn."
- Vai CLB chưa cho biết ai giữ thì mang tên vai, ví dụ "Thủ quỹ CLB". Danh sách thật chưa có ai ở Ban Kỹ thuật, nên vài thành viên Ban Chuyên môn kiêm nhiệm Ban này trong dữ liệu mẫu.
- Sửa tên hoặc gán người cho vai: mở `D:\KMG\demo-v800\ten-nguoi-that.csv`, sửa rồi chạy lại `RESET_KMG_DEMO.bat`.
- Bản trên Internet chỉ có tên bốn người trong Ban Quản trị, các tài khoản khác mang tên vai.

## Đổi vai

- Trước mỗi lần đổi, nói tên và chức vụ: "Bây giờ em là Trưởng ban Kỹ thuật."
- Tên người đang đăng nhập hiện ở góc trang, chỉ vào đó.
- Quên mật khẩu thì xem tệp tài khoản, không thử nhiều lần: sai 10 lần trong 15 phút tài khoản bị khoá tạm.
