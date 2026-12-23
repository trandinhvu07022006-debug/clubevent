# Cloudflare và vòng đời Windows

**VERIFIED** với fixture staging được phép. edge.log ghi 503 khi bảo trì rồi 200 trên URL ban đầu sau khi phục hồi, cả 3 request là GET. Đã tắt fixture sau thử. worker-final.log ghi 8/8 kiểm thử Node, gồm ngăn truy cập chẩn đoán phiên bản qua proxy. Tệp wrangler.production.jsonc.example để tên miền và VPC dạng chỗ trống, bật bảo trì và tắt workers.dev.

Chưa thử Cloudflare → Django với dữ liệu thật. Không đổi DNS, Worker, Tunnel, Windows service, auto-start hay tác vụ backup vận hành. Trước chuyển bản phải xác minh HTTPS, host, CSRF, secure cookie, header proxy, cache nội dung riêng, giới hạn upload, ngoại tuyến và phục hồi đúng URL. Không phát lại POST sau gián đoạn. Kiểm tra đăng nhập Windows, mất điện, sleep và reboot trước đăng nhập cần lịch riêng. Chưa xác nhận vận hành 24/7.
