# Worker chuyển tiếp

Worker nhận yêu cầu từ Internet rồi chuyển vào máy chủ qua VPC Service, trả trang thông báo khi máy chủ tắt hoặc đang bảo trì. V8 không dùng Worker này: bản V8 trên Internet dùng `deployment/v800/edge/worker.mjs`.

- Kiểm thử: chạy `npm test` trong `worker/` bằng Node 24 trở lên. CI cũng chạy bài này.
- Cấu hình: sao chép `wrangler.jsonc.example` thành `wrangler.jsonc` rồi điền `PUBLIC_HOST` và `service_id`. Cấu hình thật và thông tin đăng nhập của Tunnel không đưa vào Git, dòng lệnh hay báo cáo.
