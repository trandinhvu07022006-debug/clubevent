# Danh mục Chủ dự án cần cung cấp

Trạng thái hiện tại là **AWAITING_DATA**. Tài liệu này dùng để xác nhận phạm vi và đầu mối. Chỉ tiếp nhận dữ liệu thực tế sau khi Chủ dự án cung cấp dữ liệu và phê duyệt phạm vi sử dụng.

## Đầu mối và vật liệu đầu vào

| Mức | Cần cung cấp | Kiểm tra trước khi bàn giao |
|---|---|---|
| Bắt buộc để xác định phạm vi | Danh sách nhóm được phép tiếp nhận, tên đầu mối chịu trách nhiệm, người duyệt, người được truy cập và kênh bàn giao đã được xác nhận | Lập một mục cho mỗi tệp hoặc lô. Nhóm ngoài phạm vi vẫn ở AWAITING_DATA. |
| Bắt buộc với cơ cấu | Danh mục Ban canonical, mã, tên, slug. Danh mục nhóm/kỹ năng nếu dự kiến nhận nguồn kỹ năng. | Dùng mã được phê duyệt. Đối chiếu Ban qua organization.Department và danh mục hiện hữu. |
| Bắt buộc với hồ sơ tạo mới | Username, họ tên đã đối soát và ngày gia nhập. Xác nhận phạm vi tư cách thành viên và Ban nếu có. | Mỗi dòng một thành viên, username duy nhất, ngày định dạng văn bản YYYY-MM-DD. Khi thiếu dữ liệu bắt buộc, trả lại đầu mối. |
| Tùy chọn theo phạm vi | Tên hiển thị, email, điện thoại, MSSV, trường/đơn vị, mã thành viên đã cấp, ghi chú tối thiểu, kỹ năng tự khai và lịch sử đã đối chứng | Chỉ cung cấp trường đã được duyệt. Giữ số 0 đầu. Dùng danh mục khớp với cơ cấu và mã thành viên. |
| Phê duyệt đặc biệt | Hồ sơ bổ nhiệm, phương án cập nhật hồ sơ hiện hữu, tư cách CLB khác mặc định, mốc lịch sử nhạy cảm | Cần cơ sở đối chiếu, người có quyền duyệt và phạm vi cụ thể. Tài liệu chứng minh lưu riêng, workbook chỉ ghi trường importer nhận. |
| Hệ thống sinh | Mã thành viên khi tạo mới nếu bỏ trống, trạng thái xác minh tài khoản, dữ liệu audit và liên kết kỹ thuật do workflow tạo | Để ô có mặc định trống khi dùng mặc định. Log, phiên, OTP, token, khóa và backup thuộc quản trị hệ thống. |

Với mỗi tệp được Chủ dự án duyệt tiếp nhận, ghi ở danh mục bàn giao nội bộ gồm mã nguồn trong ma trận, đầu mối, phiên bản hoặc ngày chốt, phạm vi bản ghi, số dòng, khóa đối chiếu, độ nhạy, người duyệt, người được đọc và thời điểm hết hạn bản làm việc. Khi nhận tệp theo kênh đã duyệt, ghi thêm SHA-256 để xác định đúng phiên bản. Không đặt thông tin cá nhân hoặc đường dẫn kho riêng vào tên tệp hay danh mục GitHub.

Tình trạng đồng nhất tên tài khoản, email chuẩn, số điện thoại chuẩn, MSSV hoặc mã thành viên phải được đầu mối giải quyết trước khi xác nhận lô. Bản ghi mâu thuẫn giữ riêng để kiểm tra chứng từ. Ba nguồn canonical đã duyệt là `organization.Department`, `operations.ClubTask` và `organization.MembershipApplication`. Các bảng legacy chỉ phục vụ đối chiếu bằng khóa đã xác nhận.

## Thứ tự chuẩn bị các file nhập

1. **Cơ cấu.** Chốt mã Ban, slug, danh mục nhóm và kỹ năng. Xác định Ban, nhóm và kỹ năng đã có.
2. **Thành viên.** Đối chiếu định danh và quan hệ Ban với cơ cấu. Khi có hồ sơ hiện hữu, đi qua quyết định bật cập nhật riêng nếu cần.
3. **Kỹ năng.** Tham chiếu tài khoản và danh mục kỹ năng đã có. Bản nhập là tự khai, phần xác minh qua dịch vụ chuyên môn.
4. **Bổ nhiệm.** Áp dụng sau khi tài khoản và tư cách thành viên/Ban đã hợp lệ. Người đủ quyền phê duyệt theo loại chức vụ.
5. **Lịch sử.** Ghi sau khi các tài khoản và mã Ban đã được đối chiếu. Chỉ ghi mốc nguồn được duyệt và giữ thời điểm gốc.

Sau khi được cấp phạm vi triển khai, mỗi lô theo thứ tự dry-run, duyệt báo cáo, execute và đối soát theo tài liệu importer. Kết quả dry-run chỉ gắn với file, đích và trạng thái đã kiểm tra. Khi sửa file hoặc đổi trạng thái đích cần dry-run lại. TASK 03 giai đoạn này chỉ thực hiện quy trình với workbook tổng hợp trên MySQL cách ly. [Hướng dẫn điền](FIELD_GUIDE.md) · [Quy trình importer hiện có](../data_readiness/IMPORT_WORKFLOW.md)
