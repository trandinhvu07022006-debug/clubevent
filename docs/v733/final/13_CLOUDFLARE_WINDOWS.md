# Cloudflare và Windows

## Worker và Tunnel

8/8 test Node đạt với origin mô phỏng. Bao gồm multipart, xác thực, query, redirect và cookie, HTTPS và địa chỉ do edge cấp, loại forwarding do client đưa, giữ lỗi và header bảo mật, không lặp thao tác ghi khi đứt kết nối, điều hướng offline và JSON, bảo trì không chạm origin, HEAD không body, chặn host và redirect ngoài, chặn chẩn đoán nội bộ.

BLOCKED cho chu kỳ staging trực tiếp. Cơ chế xét duyệt tự động từ chối lệnh bật Tunnel staging với thông báo “blocked by policy”, không có lý do chi tiết khác. Không thử vượt chặn. [Phiên trước](../15_CLOUDFLARE.md) chỉ chứng minh fixture GET 503 → 200. Không coi đây là thử nghiệm mới. Chưa xác nhận HTTPS → Django, CSRF và session qua proxy, upload, static, media riêng, cache, chat polling, khôi phục URL và không lặp vé, thanh toán hay tin nhắn ở edge thật. Không đổi DNS, Tunnel, Worker hoặc chi phí.

## Launcher

QA đã Start, Stop và Start lại, đối chiếu commit, PID, loopback 19833, MySQL, Redis, 250 static và AI mock. Status chặn khi worktree có báo cáo chưa commit. Đây là hành vi mong đợi. Bản PROD chỉ chuẩn bị mã. Manifest được duyệt cần thêm trường branch bên cạnh các mục nêu trong [hướng dẫn trước](../16_WINDOWS_LAUNCHER.md). Kiểm checkout, SHA, profile, interpreter, settings, UUID, datadir, schema, migration, Redis, static, media, vault, health, PID và port. Dừng khi thiếu manifest hay DDL chat không đầy đủ. Đã thử nhánh từ chối của tám BAT trong sandbox và 3 test launcher ngoại tuyến.

NOT TESTED cho auto-start trước/sau đăng nhập Windows, mất điện, sleep, mất mạng toàn máy, reboot và phục hồi ở máy mới. Không thay service, tác vụ, firewall hay launcher đang chạy. Không coi web bảo trì tự dừng được job ghi nền.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
