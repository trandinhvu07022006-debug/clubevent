# V8 · Kế hoạch thực hiện

Nguồn yêu cầu gồm chỉ thị V8.0 (52 quyết định, 40 cổng phát hành) và hai tài liệu phân tích lỗi của chủ dự án. Khi hai bên khác nhau, chỉ thị V8.0 quyết định phạm vi, hai tài liệu phân tích dùng làm danh sách lỗi.

## Hai nhánh

| Nhánh | Mục đích | Thư mục làm việc | Quy tắc |
|---|---|---|---|
| `release/kmg-v7369-presentation-safe` | Bản trình diễn an toàn | `kmg-v7369` | Không nhận tính năng mới. Luôn dùng lại được |
| `feature/kmg-v8-system-consolidation` | Hợp nhất hệ thống V8.0 | `kmg-v800` | Mọi thay đổi V8. Đã được duyệt gộp vào `main` ngày 30/12/2026 |

## Thứ tự và điều kiện chuyển bước

| Giai đoạn | Nội dung | Xong khi |
|---|---|---|
| 00 | Kiểm toán mã nguồn, chụp hiện trạng | Có danh sách tệp, danh sách lỗi và điểm quay lui |
| 01 | Bản trình diễn an toàn | Nhánh đã đẩy lên GitHub, bộ kiểm thử đạt |
| 02, 03 | Vai trò, phân quyền, cơ cấu Ban, nhiệm kỳ | Mỗi vai trò làm được đúng việc của mình, hết nhiệm kỳ là hết quyền |
| 04 | Giao diện, điều hướng, Tổng quan | Mọi trang mở được trên sáu cỡ màn hình |
| 05 | Tài khoản, OTP, vòng đời thành viên | Một chính sách OTP, một bước mở tư cách thành viên |
| 06 | Sự kiện, vé, thanh toán, chuyển vé, hoàn tiền | Không bán vượt chỗ, không mất dấu tiền |
| 07 | Công việc, lịch, phê duyệt | Các màn hình đếm cùng một con số |
| 08 | Chuyên cần, đánh giá, kỷ luật | Hệ thống gắn cờ, con người quyết định |
| 09 | Tài chính | Người lập không tự duyệt, một sổ chính |
| 10, 11 | KMG AI và Music Coach | Có kết quả đo thật, không gọi dịch vụ tính phí |
| 12, 13 | Quyền riêng tư, bảo mật | Đã rà cấu hình, bí mật, tệp riêng tư |
| 14, 15 | Vận hành trên Windows, dữ liệu trình diễn | Khởi động, đặt lại, sao lưu, khôi phục đều đã chạy thử |
| 16, 17 | Kiểm thử toàn diện, 40 cổng | Mỗi kết quả Đạt có bằng chứng |
| 18, 19, 20 | Tài liệu, kịch bản, gói nghiệm thu | Gói giải nén được trên Windows, không chứa bí mật |

## Nguyên tắc dữ liệu

1. Migration chỉ thêm bảng và cột. Bảng cũ được giữ, màn hình đọc chung hai nguồn trước, gộp bảng để đợt sau.
2. Mọi bài kiểm thử dùng dữ liệu mẫu, cơ sở dữ liệu và cổng riêng.
3. Bản dùng dữ liệu thật chỉ nâng cấp sau khi đã diễn tập trên một bản sao của chính dữ liệu đó và chủ dự án duyệt riêng.

Tiến độ: [V8_PROGRESS.md](V8_PROGRESS.md). Vướng mắc: [V8_BLOCKERS.md](V8_BLOCKERS.md). Kiểm thử: [V8_TEST_MATRIX.md](V8_TEST_MATRIX.md). Truy vết yêu cầu: [REQUIREMENTS_TRACEABILITY_MATRIX.csv](REQUIREMENTS_TRACEABILITY_MATRIX.csv).
