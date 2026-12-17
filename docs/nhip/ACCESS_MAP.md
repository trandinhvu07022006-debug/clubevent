# Đường truy cập trước và sau tích hợp

Thu thập liên kết từ DOM của hai bản chạy, theo cùng vai trò và dữ liệu QA. Cột HTTP là trạng thái GET trực tiếp ở bản Nhịp. Nút nghiệp vụ dùng POST và liên kết phụ thuộc từng bản ghi được thử riêng hoặc ghi trong báo cáo.

## Khách

| Chức năng | URL | Điểm vào trước | Điểm vào sau | HTTP |
|---|---|---|---|---|
| Trang chủ | `/` | Thanh chính | Thanh chính | 200 |
| Sự kiện | `/sukien/` | Thanh chính | Thanh chính | 200 |
| KMG AI | `/troly/` | Thanh chính | Thanh chính | 200 |
| Vé của tôi | `/ve/cua-toi/` | Thanh chính | Thanh chính | 302 |
| Đăng nhập | `/taikhoan/dangnhap/` | Thanh chính | Thanh chính | 200 |

## Thành viên CLB

| Chức năng | URL | Điểm vào trước | Điểm vào sau | HTTP |
|---|---|---|---|---|
| Trang chủ | `/tong-quan/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ | 200 |
| Sự kiện | `/sukien/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ, Thao tác nhanh | 200 |
| KMG AI | `/troly/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ, Thao tác nhanh | 200 |
| Thông báo | `/thongbao/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ | 200 |
| Cá nhân | `/taikhoan/hoso/` | Thanh chính, Tài khoản | Thanh chính, Tài khoản | 200 |
| Đổi mật khẩu | `/taikhoan/doimatkhau/` | Tài khoản | Tài khoản | 200 |
| Thiết bị và phiên đăng nhập | `/taikhoan/thietbi/` | Tài khoản | Tài khoản | 200 |
| Cộng đồng | `/workspace/mang-xa-hoi/` | Menu đầy đủ, Lối tắt cũ | Menu đầy đủ | 200 |
| Vé của tôi | `/ve/cua-toi/` | Menu đầy đủ, Lối tắt cũ | Menu đầy đủ, Liên kết dưới thẻ | 200 |
| Lịch sự kiện | `/lich/` | Menu đầy đủ, Lối tắt cũ | Menu đầy đủ, Liên kết dưới thẻ | 200 |
| Không gian làm việc | `/workspace/` | Menu đầy đủ, Lối tắt cũ | Menu đầy đủ, Thao tác nhanh | 200 |
| Các Ban | `/congviec/ban/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Sự kiện nội bộ | `/workspace/su-kien/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Công việc CLB | `/workspace/cong-viec/` | Menu đầy đủ | Menu đầy đủ, Thao tác nhanh | 200 |
| Kho tài liệu | `/workspace/tai-lieu/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Đề xuất | `/workspace/de-xuat/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Tuyển thành viên | `/tuyen-thanh-vien/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Giới thiệu CLB | `/gioi-thieu/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Lịch tập, đào tạo và kỹ năng | `/workspace/dao-tao/` | Menu đầy đủ | Menu đầy đủ, Thao tác nhanh | 200 |
| Góc âm nhạc | `/workspace/nhac/` | Menu đầy đủ, Lối tắt cũ | Menu đầy đủ, Liên kết dưới thẻ | 200 |
| Phòng luyện đàn | `/troly/music-coach/` | Menu đầy đủ | Menu đầy đủ, Thao tác nhanh | 200 |
| Tin nhắn | `/workspace/tin-nhan/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Tài chính | `/workspace/tai-chinh/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Đánh giá | `/workspace/danh-gia/` | Menu đầy đủ | Menu đầy đủ | 200 |

## Quản trị

| Chức năng | URL | Điểm vào trước | Điểm vào sau | HTTP |
|---|---|---|---|---|
| Trang chủ | `/tong-quan/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ | 200 |
| Sự kiện | `/sukien/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ | 200 |
| KMG AI | `/troly/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ | 200 |
| Thông báo | `/thongbao/` | Thanh chính, Menu đầy đủ | Thanh chính, Menu đầy đủ | 200 |
| Cá nhân | `/taikhoan/hoso/` | Thanh chính, Tài khoản | Thanh chính, Tài khoản | 200 |
| Đổi mật khẩu | `/taikhoan/doimatkhau/` | Tài khoản | Tài khoản | 200 |
| Hệ thống thiết kế | `/dev/design-system/` | Tài khoản | Tài khoản | 200 |
| Kiểm tra KMG Nhịp | `/dev/kmg-nhip/` | Chưa thấy tại điểm khảo sát | Tài khoản | 200 |
| Thiết bị và phiên đăng nhập | `/taikhoan/thietbi/` | Tài khoản | Tài khoản | 200 |
| Cộng đồng | `/workspace/mang-xa-hoi/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Vé của tôi | `/ve/cua-toi/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Lịch sự kiện | `/lich/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Tạo show | `/sukien/tao/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Quản lý và thống kê show | `/thongke/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Xác nhận thanh toán | `/ve/thanhtoan/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Không gian làm việc | `/workspace/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Các Ban | `/congviec/ban/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Sự kiện nội bộ | `/workspace/su-kien/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Công việc CLB | `/workspace/cong-viec/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Công việc BTC | `/congviec/viec-cua-toi/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Giao việc BTC | `/congviec/giao-viec/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Kho tài liệu | `/workspace/tai-lieu/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Đề xuất | `/workspace/de-xuat/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Tuyển thành viên | `/tuyen-thanh-vien/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Giới thiệu CLB | `/gioi-thieu/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Lịch tập, đào tạo và kỹ năng | `/workspace/dao-tao/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Góc âm nhạc | `/workspace/nhac/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Phòng luyện đàn | `/troly/music-coach/` | Menu đầy đủ | Menu đầy đủ | 200 |
| AI Studio | `/troly/huan-luyen/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Phòng nghiên cứu | `/troly/huan-luyen/music-coach/demo/` | Menu đầy đủ, Nghiên cứu Music Coach | Menu đầy đủ, Nghiên cứu Music Coach | 200 |
| Tin nhắn | `/workspace/tin-nhan/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Quản trị tổ chức | `/workspace/quan-tri/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Cổng giám sát | `/workspace/giam-sat/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Tài chính | `/workspace/tai-chinh/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Đánh giá | `/workspace/danh-gia/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Duyệt tuyển thành viên | `/tuyen-thanh-vien/duyet/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Tài khoản và phân quyền | `/taikhoan/quanly/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Nhật ký thao tác | `/taikhoan/nhatky/` | Menu đầy đủ | Menu đầy đủ | 200 |
| Hình ảnh | `/troly/huan-luyen/music-coach/debug/` | Nghiên cứu Music Coach | Nghiên cứu Music Coach | 200 |
| Âm thanh | `/troly/huan-luyen/music-coach/demo/audio/` | Nghiên cứu Music Coach | Nghiên cứu Music Coach | 200 |
| Dữ liệu và nhãn | `/troly/huan-luyen/music-coach/datasets/` | Nghiên cứu Music Coach | Nghiên cứu Music Coach | 200 |
| Thực nghiệm | `/troly/huan-luyen/music-coach/experiments/` | Nghiên cứu Music Coach | Nghiên cứu Music Coach | 200 |
| Kiểm thử tự động | `/troly/huan-luyen/music-coach/demo/synthetic/` | Nghiên cứu Music Coach | Nghiên cứu Music Coach | 200 |
