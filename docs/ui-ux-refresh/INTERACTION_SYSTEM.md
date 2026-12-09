# Hệ thống phản hồi tương tác

- Nút và liên kết thao tác co nhẹ đến 0,985 trong 100 ms. Tab đổi nền và đường chỉ trong 200 ms. Offcanvas/dropdown đặt 180 ms, modal 220 ms và kết quả server 280 ms. Trạng thái ổn định luôn đọc được qua chữ, icon hoặc thuộc tính truy cập.
- Rail desktop đóng/mở bằng một nút có `aria-expanded`, lưu trình duyệt. Mobile dùng offcanvas Bootstrap, nút đóng và phím Escape. Menu dùng `details/summary` với nhóm của trang hiện hành được mở mặc định.
- Kanban giữ card tại cột cũ khi POST đang chờ. Sau phản hồi JSON thành công, card và tiến độ cập nhật cùng nhau. Select có nhãn, nút Lưu chạy bằng bàn phím hoặc cảm ứng, focus trở về select của card đã di chuyển. Khi mạng lỗi, khôi phục giá trị đã biết và hiển thị trạng thái kiểm chứng. HTML form truyền thống tiếp tục xử lý khi JavaScript bị tắt.
- AI hiển thị tra cứu, đang nhận nội dung, hoàn thành, lỗi và mất kết nối. Log của chat hỗ trợ bàn phím. Mô tả trạng thái dùng live region riêng; khung nhập nằm trong bố cục của chat.
- Form tự chống gửi đúp hiện có tiếp tục áp dụng cho POST thường. Luồng Kanban và xác nhận thanh toán có chặn yêu cầu song song ở UI và tiếp tục dùng guard, validation và service nghiệp vụ.
- Chế độ giảm chuyển động kết hợp tùy chọn thiết bị và tùy chọn KMG. Thời lượng gần bằng 0 cho phép Bootstrap vẫn xử lý điểm kết thúc chuyển cảnh. Camera, ảnh landmark và canvas giữ hệ tọa độ gốc.
