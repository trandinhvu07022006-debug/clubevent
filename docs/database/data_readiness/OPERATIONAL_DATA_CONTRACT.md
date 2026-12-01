# Hợp đồng dữ liệu vận hành

Dùng CSV UTF-8 hoặc UTF-8 BOM. XLSX có một sheet, ô định danh và ngày nhập dạng Text. Mẫu chỉ chứa dữ liệu tổng hợp. Để có mẫu trống, giữ hàng tiêu đề và xóa hàng ví dụ.

Ngày dùng ISO 8601. Ngày không giờ trong trường thời điểm dùng 09:00 theo timezone Django. Thời điểm có giờ và thiếu offset dùng timezone cấu hình của CLB. Có thể ghi offset tường minh như +07:00. Ngày sai bị từ chối. Ô trống tùy chọn giữ nguyên khi cập nhật hoặc dùng mặc định đã nêu khi tạo.

Với appointments, skills và history, mỗi dòng phải có ít nhất một định danh. Khi chỉ điền một giá trị, importer dùng cách tra cứu tên tài khoản hoặc email hiện hành, kể cả khi tệp có cả hai cột. Khi điền cả hai giá trị, `username` chỉ tra cứu tên tài khoản. Mỗi giá trị phải phân giải duy nhất đến cùng một tài khoản.

## structure

Natural key và tham chiếu: department_code, slug, skill_category_code, skill_code.

| Header | Trường | Kiểu / tối đa | Bắt buộc | Quy tắc | Độ nhạy | Ví dụ tổng hợp |
|---|---|---|---|---|---|---|
| department_code | Mã Ban | text, 32 | Bắt buộc với structure và chức vụ cấp Ban | Mã canonical | Nội bộ | SYN_TEMPLATE |
| department_name | Tên Ban | text, 120 | Bắt buộc | Tên hiển thị | Nội bộ | Ban mẫu 🎸 |
| slug | Slug đường dẫn của Ban | slug, 80 | Bắt buộc | Chữ ASCII, số, gạch ngang hoặc gạch dưới | Nội bộ | syn-template |
| short_description | Mô tả ngắn | text, 255 | Tùy chọn | Trống giữ mô tả hiện hữu | Nội bộ | Dữ liệu tổng hợp |
| is_demo | Gắn cờ demo | enum, 5 | Tùy chọn | TRUE/FALSE, YES/NO, 1/0. Mặc định FALSE khi tạo. | Nội bộ | TRUE |
| display_order | Thứ tự hiển thị | int, 5 | Tùy chọn | 0–32767, mặc định 10 khi tạo | Nội bộ | 10 |
| skill_category_code | Mã nhóm kỹ năng | text, 32 | Đi cùng tên nhóm | Natural key | Nội bộ | SYN_CATEGORY |
| skill_category_name | Tên nhóm kỹ năng | text, 80 | Đi cùng mã nhóm | Nhóm phải thuộc Ban đã khai | Nội bộ | Nhóm mẫu |
| skill_code | Mã kỹ năng | text, 40 | Bắt buộc với skills, đi cùng tên trong structure | Natural key | Nội bộ | SYN_SKILL |
| skill_name | Tên kỹ năng | text, 80 | Đi cùng mã kỹ năng | Kỹ năng phải thuộc nhóm đã khai | Nội bộ | Guitar tổng hợp |

## members

Natural key và tham chiếu: username, email chuẩn, SĐT chuẩn, MSSV, member_code.

| Header | Trường | Kiểu / tối đa | Bắt buộc | Quy tắc | Độ nhạy | Ví dụ tổng hợp |
|---|---|---|---|---|---|---|
| username | Tên tài khoản | text, 150 | Bắt buộc | Natural key, Django username validator | PII | syn_template_member |
| full_name | Họ tên | text, 120 | Bắt buộc | Cập nhật nếu bật update-existing | PII | Thành viên mẫu 🎸 |
| display_name | Tên hiển thị | text, 120 | Tùy chọn | Trống giữ giá trị hiện hữu | PII | trống |
| email | Email | email, 254 | Tùy chọn | Django validate_email và canonical_email | PII | syn_template_member@example.invalid |
| mssv | Mã số sinh viên | text, 20 | Tùy chọn | Giữ số 0 đầu, trống thành NULL khi tạo | PII | 000001 |
| phone | Số điện thoại | text, 32 | Tùy chọn | Kiểm tra định dạng, chuẩn hóa để đối chiếu trùng | PII | 0900000001 |
| affiliation | Đối tượng | enum, 6 | Tùy chọn | KMA/OTHER/PUBLIC, mặc định KMA | PII | KMA |
| school | Trường hoặc đơn vị | text, 120 | Tùy chọn | Trống giữ giá trị hiện hữu | PII | trống |
| role | Vai trò tạo mới | enum, 6 | Tùy chọn | Chỉ MEMBER. Quyền khác theo dịch vụ quản trị. | Hạn chế | MEMBER |
| department_code | Mã Ban | text, 32 | Bắt buộc với structure và chức vụ cấp Ban | Mã canonical | Nội bộ | SYN_TEMPLATE |
| member_code | Mã thành viên | text, 24 | Tùy chọn | Giữ số 0 đầu. Trống dùng trình sinh mã hiện có khi tạo. | PII | 000001 |
| membership_status | Tư cách CLB khi tạo | enum, 16 | Tùy chọn | PENDING/ACTIVE/SUSPENDED/ALUMNI/LEFT. Mặc định ACTIVE. | Hạn chế | ACTIVE |
| joined_at | Ngày gia nhập | date, 10 | Bắt buộc khi tạo | YYYY-MM-DD | PII | 2026-01-01 |
| note | Ghi chú nguồn | text, 255 | Tùy chọn | Trống lưu chuỗi rỗng khi tạo | Hạn chế | SYNTHETIC |

## appointments

Natural key và tham chiếu: user + position + department + term_label.

| Header | Trường | Kiểu / tối đa | Bắt buộc | Quy tắc | Độ nhạy | Ví dụ tổng hợp |
|---|---|---|---|---|---|---|
| username_or_email | Tham chiếu định danh | text, 254 | Theo quy tắc cặp định danh | Hợp nhất ứng viên username/email, yêu cầu đúng một tài khoản | PII | syn_template_member@example.invalid |
| username | Tên tài khoản | text, 150 | Theo quy tắc cặp định danh | Natural key, Django username validator | PII | syn_template_member |
| position_code | Mã chức vụ | enum, 32 | Bắt buộc | PositionCode hiện hành, quyền qua PermissionEngine | Hạn chế | DEPUTY_HEAD |
| department_code | Mã Ban | text, 32 | Bắt buộc với structure và chức vụ cấp Ban | Mã canonical | Nội bộ | SYN_TEMPLATE |
| term_label | Nhiệm kỳ | text, 40 | Bắt buộc | Thành phần natural key của bổ nhiệm | Hạn chế | SYNTHETIC-2026 |
| title_note | Ghi chú chức danh | text, 120 | Tùy chọn | Một phần nội dung đối soát | Hạn chế | Bổ nhiệm mẫu |
| ends_at | Ngày dự kiến kết thúc | datetime, 40 | Tùy chọn | ISO 8601, phải sau thời điểm duyệt | Hạn chế | trống |

## skills

Natural key và tham chiếu: user + skill_code.

| Header | Trường | Kiểu / tối đa | Bắt buộc | Quy tắc | Độ nhạy | Ví dụ tổng hợp |
|---|---|---|---|---|---|---|
| username_or_email | Tham chiếu định danh | text, 254 | Theo quy tắc cặp định danh | Hợp nhất ứng viên username/email, yêu cầu đúng một tài khoản | PII | syn_template_member@example.invalid |
| username | Tên tài khoản | text, 150 | Theo quy tắc cặp định danh | Natural key, Django username validator | PII | syn_template_member |
| skill_code | Mã kỹ năng | text, 40 | Bắt buộc với skills, đi cùng tên trong structure | Natural key | Nội bộ | SYN_SKILL |
| proficiency | Mức thành thạo | enum, 16 | Tùy chọn | BEGINNER/INTERMEDIATE/ADVANCED/MASTER, mặc định INTERMEDIATE | Nội bộ | ADVANCED |
| experience_note | Kinh nghiệm | text, 255 | Tùy chọn | Trống giữ nguyên khi cập nhật | PII | Hồ sơ mẫu 🎸 |
| evidence_note | Bí danh cũ của ghi chú | text, 255 | Tùy chọn | Dùng khi experience_note trống | PII | trống |
| verified_by | Xác minh kỹ năng | text, 150 | Để trống | Xác minh theo quy trình nghiệp vụ | Hạn chế | trống |

## history

Natural key và tham chiếu: user + event_type + department + title + occurred_at.

| Header | Trường | Kiểu / tối đa | Bắt buộc | Quy tắc | Độ nhạy | Ví dụ tổng hợp |
|---|---|---|---|---|---|---|
| username_or_email | Tham chiếu định danh | text, 254 | Theo quy tắc cặp định danh | Hợp nhất ứng viên username/email, yêu cầu đúng một tài khoản | PII | syn_template_member@example.invalid |
| username | Tên tài khoản | text, 150 | Theo quy tắc cặp định danh | Natural key, Django username validator | PII | syn_template_member |
| event_type | Loại mốc lịch sử | enum, 24 | Bắt buộc | LifecycleEventType trừ APPROVED_CLUB, APPOINTED và ROLE_ENDED | Hạn chế | JOINED_DEPT |
| title | Tiêu đề mốc | text, 200 | Bắt buộc | Thành phần natural key lịch sử | Hạn chế | Mốc mẫu |
| department_code | Mã Ban | text, 32 | Bắt buộc với structure và chức vụ cấp Ban | Mã canonical | Nội bộ | SYN_TEMPLATE |
| note | Ghi chú nguồn | text, 255 | Tùy chọn | Trống lưu chuỗi rỗng khi tạo | Hạn chế | SYNTHETIC |
| occurred_at | Thời điểm nghiệp vụ của mốc | datetime, 40 | Bắt buộc | ISO 8601. Lưu UTC trong metadata, tách khỏi thời điểm ghi sổ. | Hạn chế | 2026-01-01T09:00:00+07:00 |
