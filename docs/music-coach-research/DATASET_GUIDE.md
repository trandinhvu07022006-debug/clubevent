# Dataset Lab

1. Tạo bộ dữ liệu theo cặp mã và phiên bản. Ghi nguồn, giấy phép, quyền đánh giá hoặc huấn luyện và số ngày lưu dữ liệu. Dùng phiên bản mới khi đổi nguồn hoặc điều kiện nghiên cứu.
2. Chỉ định một tài khoản AI Studio độc lập làm người duyệt. Nhập mã hồ sơ đồng ý, mã người chơi giả danh và mã phiên đã chuẩn bị. Mỗi lượt tải tối đa 8 ảnh, mỗi ảnh 6 MiB, cả lượt 24 MiB. Một lượt dùng chung người chơi, phiên và điều kiện chụp.
3. Mở ảnh từ bảng hoặc dùng lọc hợp âm, lỗi, người chơi, phiên và điều kiện. Chi tiết ảnh hiện kích thước, MIME và SHA-256.
4. Lưu nhãn rồi gửi duyệt. Chỉ người được giao mới duyệt. Sau khi có ít nhất ba cụm người chơi/phiên, nhập seed để chia Train, Validation và Test.
5. Chủ bộ dữ liệu xuất metadata JSON, JSONL hoặc CSV. JSON và JSONL mang nhãn chi tiết, checksum và nguồn. Quy trình kiểm tra checksum đối với ảnh đã duyệt trước khi xuất. Muốn chạy CLI, dùng bộ JSON đầy đủ trên kho ảnh riêng.

Không nhập ZIP. Upload kiểm tra MIME thật, nội dung, dung lượng, checksum trùng và định danh hồi quy cũ. Ảnh đã quá hạn bị ẩn và loại khỏi export. Dùng **Retention và rút đồng ý** để xác nhận xoá tệp, nhãn và vô hiệu hóa các lượt đánh giá nội bộ phụ thuộc. Kiểm soát các bản xuất ra ngoài ứng dụng theo quy trình retention của nhóm. [Quy trình tạo nhãn](ANNOTATION_PROTOCOL.md)
