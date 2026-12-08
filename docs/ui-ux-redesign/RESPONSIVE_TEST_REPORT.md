# Kiểm thử giao diện theo kích thước

Chrome chạy trên loopback với SQLite và dữ liệu seed smoke. Bộ kiểm tra giữ cùng 22 tổ hợp role–route trước và sau. Chế độ sáng/tối được lưu trước khi chuyển trang.

| Viewport (px) | Sáng | Tối | Lượt tràn ngang | Lượt lỗi JavaScript hoặc static assets |
|---:|---:|---:|---:|---:|
| 360 | 22 | 22 | 0 | 0 |
| 390 | 22 | 22 | 0 | 0 |
| 768 | 22 | 22 | 0 | 0 |
| 1024 | 22 | 22 | 0 | 0 |
| 1366 | 22 | 22 | 0 | 0 |
| 1920 | 22 | 22 | 0 | 0 |
| Tổng | 132 | 132 | 0 | 0 |

- 264/264 lượt trả HTTP 200 ở các trang được quyền truy cập. Ma trận có Khách, Ứng viên, Thành viên, Trưởng ban, Phó ban, Chủ nhiệm, Cố vấn và Admin.
- So với baseline 88 lượt, tràn ngang tiếp tục bằng 0. Trang sự kiện, vé, đào tạo, bảng tin, hộp thư, tài chính, quản trị và nghiên cứu đều nằm trong ma trận.
- Mobile có tối đa 5 mục chính và các thao tác phụ qua offcanvas. Thanh ứng dụng cuộn theo trang trên mobile. Kiểm tra 360 px xác nhận có thể mở/đóng menu, đổi theme từ tài khoản và giữ theme sau tải lại.
- Desktop Trang chủ tách lối tắt, hoạt động và lịch. Bảng dài giữ cuộn trong vùng bảng. Kiểm tra tab xác nhận lối tắt vẫn có nhãn khi thu gọn.

Kết quả thô `.local-pilot/ui-redesign/{before,after}/matrix.json`. [Ảnh trước và sau](BEFORE_AFTER.md)
