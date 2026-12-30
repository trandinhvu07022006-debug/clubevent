# Quy ước đặt tên và chú thích

Dành cho người đọc và người sửa mã nguồn.

## Ngôn ngữ dùng ở đâu

| Phần | Ngôn ngữ | Lý do |
|---|---|---|
| Biến cục bộ trong hàm, 16 module nghiệp vụ | Tiếng Việt không dấu, nối bằng gạch dưới | Cả nhóm đọc và giải thích được từng bước xử lý |
| Mô tả hàm, lớp và chú thích | Tiếng Việt có dấu | Ghi rõ luật nghiệp vụ và lý do |
| Tên hàm, lớp, tham số, thuộc tính | Tiếng Anh | Được gọi từ nhiều tệp, từ Django và từ bộ kiểm thử |
| Tên bảng, tên cột, URL, mã quyền, khóa JSON | Tiếng Anh | Đổi sẽ phải sửa cơ sở dữ liệu và mọi nơi đang gọi |
| `aiassist`, `deployment`, `config`, bộ kiểm thử | Biến tiếng Anh, chú thích tiếng Việt | Mã kỹ thuật, bám theo tên trong tài liệu của thư viện |

16 module nghiệp vụ: accounts, organization, events, registrations, finance, organizing, operations, programs,
recruitment, evaluations, feedback, notifications, social, pages, public_portal, core.

## Tiền tố hay gặp

| Tiền tố | Nghĩa | Ví dụ |
|---|---|---|
| `ds_` | Danh sách | `ds_ve`, `ds_thanh_vien` |
| `so_` | Số lượng hoặc con số | `so_tien`, `so_dien_thoai` |
| `ma_` | Mã định danh | `ma_ban`, `ma_loai` |
| `da_` | Đã xảy ra | `da_duyet`, `da_nop` |
| `la_`, `co_`, `duoc_` | Đúng hoặc sai | `la_quan_ly`, `co_hop_le`, `duoc_xem_toan_clb` |

## Từ hay dùng

| Biến | Từ tiếng Anh tương ứng | Nghĩa |
|---|---|---|
| `nguoi_dung` | user | người dùng |
| `nguoi_thuc_hien` | actor | người đang thao tác |
| `thanh_vien` | member | thành viên |
| `ban` | department | Ban chuyên môn |
| `su_kien` | event | sự kiện |
| `ve` | ticket | vé |
| `don` | application | đơn ứng tuyển, đơn gia nhập |
| `viec` | task | công việc |
| `bo_nhiem` | appointment | một lần bổ nhiệm chức vụ |
| `nhiem_ky` | term | nhiệm kỳ |
| `uy_quyen` | grant | quyền được ủy |
| `ky` | period | kỳ thu quỹ |
| `muc_phai_nop` | due | khoản phải nộp |
| `so_tien` | amount | số tiền |
| `trang_thai` | status | trạng thái |
| `han_chot` | deadline | hạn chót |
| `bay_gio` | now | thời điểm hiện tại |
| `du_lieu` | data | dữ liệu |
| `du_lieu_gui` | payload | dữ liệu gửi lên |
| `ds_dong_du_lieu` | rows | danh sách dòng dữ liệu |
| `boi_canh` | context | dữ liệu đưa vào trang |
| `ket_qua` | result | kết quả |
| `tin` | message | tin nhắn |
| `hoi_thoai` | conversation | hội thoại |
| `tai_lieu` | document | tài liệu |
