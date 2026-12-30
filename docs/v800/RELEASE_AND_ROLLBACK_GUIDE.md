# Phát hành và quay lui

## Điều kiện trước khi phát hành

1. Bộ kiểm thử chạy xanh trên SQLite và trên MySQL kèm Redis.
2. `manage.py makemigrations --check` không báo thiếu.
3. Quét giao diện và dùng thử từng tính năng trên bản tập dượt không còn lỗi.
4. Có bản sao lưu mới và đã thử khôi phục.
5. Commit đã đẩy lên GitHub, `git ls-remote` trả đúng SHA.
6. Chủ dự án xác nhận riêng cho lần phát hành đó nếu chạm bản công khai hoặc bản dùng thật.

## Cập nhật bản V8 trên máy

```
trinh-dien\STOP_KMG_DEMO.bat
git pull --ff-only
trinh-dien\START_KMG_DEMO.bat
trinh-dien\CHECK_KMG_HEALTH.bat
```

Lệnh khởi động tự chạy migration và gom tệp tĩnh.

## Quay lui

| Tình huống | Cách làm |
|---|---|
| V8 lỗi khi đang trình bày | `ROLLBACK_KMG_DEMO.bat`: dừng V8, mở V7.3.6.9 trên đường công khai. Dữ liệu V8 giữ nguyên |
| Mã mới lỗi, dữ liệu còn tốt | Dừng, `git switch --detach <SHA trước>`, khởi động lại |
| Mã mới lỗi và đã đổi cấu trúc bảng | Dừng, chuyển về SHA trước, rồi `RESTORE_KMG_DEMO.bat` với bản sao lưu lúc trước cập nhật |

Migration của V8 chỉ thêm bảng và cột, không xoá bảng cũ. Khi quay về SHA cũ hơn, dùng bản sao lưu thay vì migrate ngược.

## Đưa V8 lên đường công khai

**Chưa thực hiện.** Cần chủ dự án xác nhận. Các bước:

1. Sinh lại danh sách đường dẫn cho Worker. Danh sách hiện tại viết cho V7.3.6.9, có tên tệp tĩnh kèm mã băm nên trang V8 sẽ bị chặn nếu dùng nguyên.
2. Tạo hồ sơ chạy V8 riêng cho đường công khai, với tên miền trong `ALLOWED_HOSTS` và HTTPS bật. Hồ sơ trên máy chỉ nhận `localhost`.
3. Cấu hình gửi thư thật hoặc ghi rõ trên trang là OTP không gửi ra ngoài.
4. Thử Worker mới ở địa chỉ xem trước, chạy lại bài quét giao diện qua địa chỉ đó.
5. Ghi phiên bản Worker và Tunnel hiện tại để quay lui, rồi mới chuyển.

Quay lui đường công khai: khôi phục phiên bản Worker đã ghi ở bước 5. V7.3.6.9 vẫn chạy ở cổng riêng nên chuyển lại ngay được.

## Đưa V8 vào bản dùng thật

**Chưa thực hiện.** Ngoài các bước trên cần diễn tập nâng cấp trên bản sao dữ liệu thật, chạy `manage.py audit_lead_roles` để rà vai trò cũ, giao mảng Nhân sự cho Phó chủ nhiệm đang duyệt thành viên, và chọn giờ ngừng phục vụ.
