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
| V8 lỗi khi đang trình bày | `ROLLBACK_KMG_DEMO.bat`: dừng V8, mở V7.3.6 trên đường công khai. Dữ liệu V8 giữ nguyên. Nếu bản cũ không trả lời thì V8 vẫn chạy |
| Mã mới lỗi, dữ liệu còn tốt | Dừng, `git switch --detach <SHA trước>`, khởi động lại |
| Mã mới lỗi và đã đổi cấu trúc bảng | Dừng, chuyển về SHA trước, rồi `RESTORE_KMG_DEMO.bat` với bản sao lưu lúc trước cập nhật |

Migration của V8 chỉ thêm bảng và cột, không xoá bảng cũ. Khi quay về SHA cũ hơn, dùng bản sao lưu thay vì migrate ngược.

## V8 trên Internet

V8 chạy tại `https://kmg-v8.vudz.workers.dev` từ ngày 30/12/2026, bằng hồ sơ riêng với dữ liệu mẫu. Địa chỉ cũ `https://kmg.vudz.workers.dev` vẫn phục vụ V7.3.6.

Cập nhật sau khi đổi mã:

```
trinh-dien\STOP_KMG_ONLINE.bat
trinh-dien\START_KMG_ONLINE.bat
trinh-dien\CHECK_KMG_ONLINE.bat
```

Nếu đổi `deployment/v800/edge/worker.mjs`: chạy `node --test deployment/v800/edge/test_worker.mjs`, chép tệp sang `D:\KMG\demo-v800-online\edge` rồi `wrangler deploy` trong thư mục đó.

Gỡ V8 khỏi Internet: `STOP_KMG_ONLINE.bat`. Trang báo "Tạm mất kết nối", bản localhost và địa chỉ cũ không bị ảnh hưởng.

Chưa làm: chuyển địa chỉ cũ sang V8. Việc đó cần chủ dự án xác nhận riêng.

## Đưa V8 vào bản dùng thật

**Chưa thực hiện.** Ngoài các bước trên cần diễn tập nâng cấp trên bản sao dữ liệu thật, chạy `manage.py audit_lead_roles` để rà vai trò cũ, giao mảng Nhân sự cho Phó chủ nhiệm đang duyệt thành viên, và chọn giờ ngừng phục vụ.
