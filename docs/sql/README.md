# SQL của CLB KMG

| Tệp | Nội dung |
|---|---|
| [KMG_V8_SCHEMA.sql](KMG_V8_SCHEMA.sql) | Toàn bộ 135 bảng cho MySQL 8.4, chỉ cấu trúc, không có dữ liệu |
| [BANG_THEO_DOI_QUY.sql](BANG_THEO_DOI_QUY.sql) | Bốn câu truy vấn cho ra đúng hai trang của bảng tính quỹ |

Sơ đồ quan hệ phần tài chính: [erd-06-tai-chinh.svg](../v800/uml/svg/erd-06-tai-chinh.svg). Ý nghĩa từng cột: [DATA_DICTIONARY.md](../v800/DATA_DICTIONARY.md).

## Bảng tính quỹ nằm ở đâu trong cơ sở dữ liệu

Trang "Theo dõi Thu Quỹ", mỗi thành viên một dòng trong một kỳ quỹ:

| Trong bảng tính | Trong cơ sở dữ liệu |
|---|---|
| Năm học, mức quỹ quy định | `finance_fundperiod`: `name`, `standard_amount` |
| Họ và tên | `accounts_user.full_name` |
| Ban | `finance_funddue.department_id`; Ban Chủ nhiệm đánh dấu ở `is_executive` |
| Mức quỹ | `finance_funddue.amount`, đổi riêng được cho từng người |
| Đã nộp, ngày nộp | Không lưu. Cộng từ các phiếu thu đã duyệt trong `finance_financialtransaction` |
| Còn thiếu, trạng thái | Không lưu. Tính từ mức quỹ và số đã nộp |
| Miễn quỹ, ghi chú | `finance_funddue`: `is_exempt`, `exempt_reason`, `note` |

Trang "Tổng quan & Sổ Thu Chi", mỗi khoản một dòng trong `finance_financialtransaction`:

| Trong bảng tính | Trong cơ sở dữ liệu |
|---|---|
| Ngày, phân loại, nội dung, số tiền | `transaction_date`, `tx_type`, `title`, `amount` |
| Hạng mục | `category_id`, danh mục ở `finance_fundcategory` |
| Người phụ trách | `handled_by_id` |
| Ảnh chuyển khoản | `receipt`, tệp nằm trong kho riêng tư |
| Tổng thu, tổng chi, số dư | Không lưu. Cộng từ sổ |

## Quy tắc do cơ sở dữ liệu tự chặn

- Mỗi người chỉ có một dòng trong một kỳ. Mức quỹ phải lớn hơn 0.
- Miễn quỹ phải có lý do và người duyệt. Không ai tự miễn cho mình.
- Phiếu đã duyệt phải có người duyệt khác với người lập.

Số đã nộp không có ô để gõ tay. Muốn tăng thì lập phiếu thu rồi người khác duyệt; phiếu sai thì sửa bằng bút toán điều chỉnh, phiếu cũ vẫn còn trong sổ.

## Xuất lại lược đồ sau khi đổi mô hình dữ liệu

Chạy `mysqldump --no-data --skip-comments --no-tablespaces --set-gtid-purged=OFF` trên một cơ sở dữ liệu vừa `migrate`, bỏ phần `AUTO_INCREMENT=...`, rồi thay nội dung giữa hai dòng `SET FOREIGN_KEY_CHECKS`. `core/test_operational_data_readiness.py` báo lỗi nếu tệp thiếu bảng hoặc cột.
