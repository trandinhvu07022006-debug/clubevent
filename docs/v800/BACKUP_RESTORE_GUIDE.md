# Sao lưu và khôi phục

Dành cho người vận hành bản V8 trình diễn. Bản dùng thật có quy trình riêng ở [docs/BACKUP_RESTORE_GUIDE.md](../BACKUP_RESTORE_GUIDE.md); các lệnh dưới đây không đụng tới bản đó.

## Sao lưu

Mở `trinh-dien\BACKUP_KMG_DEMO.bat`. Kết quả gồm hai tệp trong `D:\KMG\demo-v800\backups`:

- `<ngày-giờ>.zip`: toàn bộ cơ sở dữ liệu và tệp đính kèm.
- `<ngày-giờ>.json`: mã SHA-256 của tệp zip và số dòng từng bảng.

Trang web vẫn chạy trong lúc sao lưu. Lệnh đặt lại và khôi phục luôn tự sao lưu trước.

Hồ sơ CLB (danh sách thành viên thật) sao lưu bằng `BACKUP_KMG_CLB.bat`, kết quả ở `D:\KMG\clb-v800\backups`. Tệp này có họ tên thật, không gửi ra ngoài. Hồ sơ CLB không có lệnh đặt lại.

Bản sao lưu nằm cùng ổ D với dữ liệu. Thỉnh thoảng chép thư mục `backups` sang ổ cứng rời để phòng hỏng ổ đĩa.

## Khôi phục

Mở `trinh-dien\RESTORE_KMG_DEMO.bat`, gõ `RESTORE DEMO`. Mặc định lấy bản mới nhất. Chọn bản khác:

```
trinh-dien\RESTORE_KMG_DEMO.bat --name 20261230-131657-27be
```

Công cụ làm lần lượt: kiểm tra SHA-256, sao lưu dữ liệu hiện tại, nạp vào một cơ sở dữ liệu mới, so số dòng của mọi bảng với biên bản, rồi mới chuyển sang dùng. Nếu một bước lỗi thì dữ liệu cũ được mở lại. Sau khi khôi phục mọi người phải đăng nhập lại.

## Đặt lại dữ liệu trình diễn

Mở `trinh-dien\RESET_KMG_DEMO.bat`, gõ `RESET DEMO`. Mất khoảng một phút rưỡi. Ngày giờ sự kiện được dựng theo hôm nay, mật khẩu các tài khoản giữ nguyên.

## Bản sao lưu không gồm

- Khoá mã hoá và mật khẩu trong `private.json`. Mất tệp này thì không đọc lại được tin nhắn đã mã hoá, dù còn bản sao lưu.
- Mã nguồn. Mã nguồn nằm trên GitHub.

## Kiểm tra sau khi khôi phục

Chạy `trinh-dien\CHECK_KMG_HEALTH.bat`. Chín mục phải ở trạng thái ĐẠT.
