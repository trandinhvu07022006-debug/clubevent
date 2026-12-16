# Hướng dẫn điền từng trường

Mỗi workbook có một sheet nhập liệu. Hàng 1 giữ header kỹ thuật để importer nhận diện. Chọn ô dữ liệu để xem gợi ý tiếng Việt. Các cột định danh và ngày đã định dạng Văn bản. Khi dán từ nguồn khác, dán giá trị và kiểm tra mã có số 0 ở đầu trước khi gửi.

Hàng tiêu đề xanh đậm đánh dấu trường bắt buộc, xanh xám dùng cho trường tùy chọn hoặc hệ thống có thể sinh, xanh lục dùng cho trường phụ thuộc điều kiện, nâu dùng cho trường có quy trình phê duyệt. Danh mục dưới đây ghi rõ trường nào phải để trống.

Với ô ngày, dùng YYYY-MM-DD hoặc thời điểm ISO 8601 theo yêu cầu từng trường. Giữ múi giờ nguồn khi có, ví dụ +07:00 cho giờ Việt Nam. Điền dữ liệu đã đối soát và bỏ trống nếu thiếu giá trị tùy chọn. Không điền công thức, link tải chứng từ riêng hoặc giá trị suy đoán.

## Cơ cấu và danh mục (structure)

| Header cố định | Nội dung | Yêu cầu | Độ nhạy | Cách điền |
|---|---|---|---|---|
| department_code | Mã Ban | Bắt buộc | Nội bộ | Mã canonical tối đa 32 ký tự. Thống nhất với danh sách Ban được duyệt. |
| department_name | Tên Ban | Bắt buộc | Nội bộ | Tên chính thức, tối đa 120 ký tự. |
| slug | Đường dẫn của Ban | Bắt buộc | Nội bộ | Tối đa 80 ký tự ASCII gồm chữ, số, dấu gạch nối hoặc gạch dưới. Giữ slug của Ban hiện hữu. |
| short_description | Mô tả ngắn | Tùy chọn | Nội bộ | Tối đa 255 ký tự. Ô trống giữ mô tả hiện hữu khi cập nhật. |
| is_demo | Cờ dữ liệu demo | Tùy chọn | Nội bộ | Để trống hoặc FALSE cho danh mục thật. Chỉ dùng TRUE trong bản minh họa tổng hợp. |
| display_order | Thứ tự hiển thị | Tùy chọn | Nội bộ | Số nguyên từ 0 đến 32767. Mặc định 10 khi tạo. |
| skill_category_code | Mã nhóm kỹ năng | Theo điều kiện | Nội bộ | Đi cùng tên nhóm, tối đa 32 ký tự. Nhóm phải thuộc Ban trên dòng. |
| skill_category_name | Tên nhóm kỹ năng | Theo điều kiện | Nội bộ | Đi cùng mã nhóm, tối đa 80 ký tự. |
| skill_code | Mã kỹ năng | Theo điều kiện | Nội bộ | Tối đa 40 ký tự. Khi khai kỹ năng, điền cả tên kỹ năng và cặp mã/tên nhóm. |
| skill_name | Tên kỹ năng | Theo điều kiện | Nội bộ | Đi cùng mã kỹ năng, tối đa 80 ký tự. |

## Hồ sơ thành viên (members)

| Header cố định | Nội dung | Yêu cầu | Độ nhạy | Cách điền |
|---|---|---|---|---|
| username | Tên tài khoản | Bắt buộc | PII | Tối đa 150 ký tự. Dùng tên tài khoản hiện hành và giữ duy nhất trong lô. |
| full_name | Họ tên | Bắt buộc | PII | Họ và tên được đối chiếu, tối đa 120 ký tự. |
| display_name | Tên hiển thị | Tùy chọn | PII | Tối đa 120 ký tự. Ô trống giữ giá trị cũ khi cập nhật. |
| email | Địa chỉ email | Tùy chọn | PII | Tối đa 254 ký tự. Dùng email đã được phép cung cấp và tránh trùng sau chuẩn hóa. |
| mssv | Mã số sinh viên | Tùy chọn | PII | Dạng văn bản, tối đa 20 ký tự. Giữ số 0 ở đầu. |
| phone | Số điện thoại | Tùy chọn | PII | Dạng văn bản. Giữ số 0 ở đầu. So trùng cả dạng nội địa và +84. |
| affiliation | Đối tượng | Tùy chọn | PII | KMA là sinh viên Học viện, OTHER là trường khác, PUBLIC là ngoài nhóm sinh viên. Mặc định KMA. |
| school | Trường hoặc đơn vị | Tùy chọn | PII | Tối đa 120 ký tự. Ô trống giữ giá trị cũ khi cập nhật. |
| role | Vai trò ban đầu | Quy trình có phê duyệt | Hạn chế | Để trống hoặc MEMBER. Tài khoản mới chờ xác minh. Các quyền khác đi qua dịch vụ quản trị. |
| department_code | Mã Ban | Tùy chọn | Nội bộ | Tùy chọn với hồ sơ mới ACTIVE. Dùng mã trong danh mục cơ cấu. Quan hệ hiện hữu xử lý theo nghiệp vụ. |
| member_code | Mã thành viên | Hệ thống có thể sinh | PII | Tối đa 24 ký tự. Để trống để hệ thống sinh khi tạo, hoặc dùng mã chính thức đã xác nhận. Giữ số 0 đầu. |
| membership_status | Tư cách CLB | Quy trình có phê duyệt | Hạn chế | Mặc định ACTIVE khi tạo. Xác nhận hồ sơ và Ban trước khi chọn trạng thái khác. Hồ sơ có Ban phải ACTIVE. |
| joined_at | Ngày gia nhập | Theo điều kiện | PII | Bắt buộc khi tạo mới. Nhập YYYY-MM-DD dưới dạng văn bản. |
| note | Ghi chú nguồn | Tùy chọn | Hạn chế | Tối đa 255 ký tự. Chỉ ghi thông tin cần thiết cho đối soát. Ghi cùng mốc lịch sử của hồ sơ mới. |

## Bổ nhiệm (appointments)

| Header cố định | Nội dung | Yêu cầu | Độ nhạy | Cách điền |
|---|---|---|---|---|
| username_or_email | Tài khoản hoặc email | Theo điều kiện | PII | Điền ít nhất một định danh. Khi điền cả hai cột, chúng phải cùng chỉ đến đúng một tài khoản. |
| username | Tên tài khoản | Theo điều kiện | PII | Ưu tiên tên tài khoản canonical. Khi điền cả hai, cột này phải là tên tài khoản. |
| position_code | Mã chức vụ | Quy trình có phê duyệt | Hạn chế | Bắt buộc. Lấy mã chức vụ theo quyết định và quy trình phân quyền. |
| department_code | Mã Ban | Theo điều kiện | Nội bộ | Bắt buộc với chức vụ cấp Ban và thành viên đang hoạt động tại Ban. Để trống với chức vụ cấp CLB. |
| term_label | Nhiệm kỳ | Bắt buộc | Hạn chế | Tối đa 40 ký tự. Dùng đúng nhãn nhiệm kỳ trong quyết định. |
| title_note | Ghi chú chức danh | Tùy chọn | Hạn chế | Tối đa 120 ký tự. Chỉ dùng nội dung được phép đối soát. |
| ends_at | Thời điểm hết nhiệm kỳ | Tùy chọn | Hạn chế | Tùy chọn. Văn bản ISO 8601 có múi giờ +07:00. Nếu có, phải sau thời điểm duyệt. |

## Kỹ năng (skills)

| Header cố định | Nội dung | Yêu cầu | Độ nhạy | Cách điền |
|---|---|---|---|---|
| username_or_email | Tài khoản hoặc email | Theo điều kiện | PII | Điền ít nhất một định danh. Khi điền cả hai cột, chúng phải cùng chỉ đến đúng một tài khoản. |
| username | Tên tài khoản | Theo điều kiện | PII | Ưu tiên tên tài khoản canonical. Khi điền cả hai, cột này phải là tên tài khoản. |
| skill_code | Mã kỹ năng | Bắt buộc | Nội bộ | Dùng mã trong danh mục đã xác nhận, tối đa 40 ký tự. |
| proficiency | Mức thành thạo | Tùy chọn | Nội bộ | Tự khai. Mặc định INTERMEDIATE. Xác minh qua quy trình chuyên môn. |
| experience_note | Ghi chú kinh nghiệm | Tùy chọn | PII | Tối đa 255 ký tự. Chỉ ghi thông tin chuyên môn cần thiết. |
| evidence_note | Ghi chú bằng chứng cũ | Tùy chọn | PII | Bí danh cũ. Chỉ dùng khi experience_note trống. Tối đa 255 ký tự. |
| verified_by | Người xác minh | Quy trình có phê duyệt | Hạn chế | Để trống. Việc xác minh đi qua quy trình nghiệp vụ có người được phân quyền. |

## Lịch sử thành viên (history)

| Header cố định | Nội dung | Yêu cầu | Độ nhạy | Cách điền |
|---|---|---|---|---|
| username_or_email | Tài khoản hoặc email | Theo điều kiện | PII | Điền ít nhất một định danh. Khi điền cả hai cột, chúng phải cùng chỉ đến đúng một tài khoản. |
| username | Tên tài khoản | Theo điều kiện | PII | Ưu tiên tên tài khoản canonical. Khi điền cả hai, cột này phải là tên tài khoản. |
| event_type | Loại mốc lịch sử | Quy trình có phê duyệt | Hạn chế | Bắt buộc. Chọn từ danh mục dựa trên hồ sơ đã xác minh. Ghi mốc lịch sử không làm đổi quyền hiện tại. |
| title | Tiêu đề mốc | Bắt buộc | Hạn chế | Tối đa 200 ký tự. Dùng nội dung được phép đối chiếu, tránh bổ sung PII trong tiêu đề. |
| department_code | Mã Ban | Tùy chọn | Nội bộ | Điền khi hồ sơ nguồn xác định rõ Ban. Dùng mã canonical trong danh mục cơ cấu. |
| note | Ghi chú mốc | Tùy chọn | Hạn chế | Tối đa 255 ký tự. Mô tả tối thiểu, giữ chứng từ chi tiết trong kho hạn chế. |
| occurred_at | Thời điểm sự kiện | Bắt buộc | Hạn chế | Văn bản ISO 8601, nên dùng YYYY-MM-DDTHH:MM:SS+07:00. Hệ thống lưu UTC để đối soát. |
