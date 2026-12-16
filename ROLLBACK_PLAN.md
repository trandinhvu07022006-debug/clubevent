# Kế hoạch rollback KMG

Các lệnh dưới đây dành cho người phụ trách phê duyệt và thực hiện. Điểm về mã trước hardening là `backup/kmg-security-integrated-baseline` tại `0aa1c7f2b6cebe674a4dea078fc98306f063e5e2`. Điểm này giữ UI/AI và nhánh SQL đã tích hợp, đồng thời có các lỗi baseline ghi trong [báo cáo hồi quy](REGRESSION_TEST_REPORT.md).

## Đối chiếu và trình duyệt nhánh

```powershell
git -C D:/clubevent/kmg-security-hardening status --short --branch
git -C D:/clubevent/kmg-security-hardening rev-parse fix/kmg-security-hardening
git -C D:/clubevent/kmg-security-hardening log --first-parent --oneline backup/kmg-security-integrated-baseline..fix/kmg-security-hardening
git -C D:/clubevent/kmg-security-hardening diff --stat backup/kmg-security-integrated-baseline..fix/kmg-security-hardening
# Sau phê duyệt công bố nhánh để chạy CI
git -C D:/clubevent/kmg-security-hardening push -u origin fix/kmg-security-hardening
```

## Phục hồi mã và cấu hình

1. Ghi nhận commit, image digest, cấu hình proxy và định danh bộ volume đang sử dụng. Ưu tiên image đã qua nghiệm thu gần nhất phù hợp với chính schema đang chạy.
2. Nếu cần tái hiện baseline hoặc so sánh, tạo worktree mới từ ref backup. Mỗi worktree dùng DB, cache và file thử riêng.

   ```powershell
   git -C D:/clubevent/kmg-security-hardening worktree add -b rollback/kmg-security-review D:/clubevent/kmg-security-rollback backup/kmg-security-integrated-baseline
   ```

3. Đợt hardening này không có migration Django mới so với baseline tích hợp. Rollback ứng dụng trên cùng schema dùng lại secrets hiện hành, project Compose và volumes đã xác minh. Dùng lại cặp cấu hình proxy/ứng dụng đã qua kiểm tra. Với sự cố riêng của tuyến TLS, rà nguồn IP nhìn từ container, bản ghi đè `X-Real-IP`, `PROXY_SCHEME` và `USE_HTTPS` trước khi mở traffic.
4. Nếu quay lại image trước khi có Music Coach, đối chiếu migration và khả năng đọc schema trên bản sao cách ly trước. Những bảng Music Coach chứa dữ liệu cần giữ. Backup cũ phải đi cùng đúng phiên bản mã và khóa ban đầu để kiểm tra chứng nhận, phiên và tin nhắn mã hoá.
5. Chỉ thực hiện restore dữ liệu khi có sự cố dữ liệu đã xác minh và người phụ trách phê duyệt. Chọn backup có manifest và checksums hợp lệ, restore vào project/instance tách riêng, kiểm tra số bảng và dữ liệu, media/Vault, chữ ký chứng nhận, giải mã chat và phân quyền trước khi chọn điểm chuyển traffic. [Runbook backup và restore](docs/deployment/DEPLOYMENT_AND_BACKUP.md)

Sau rollback, xác nhận health, migration status, phiên và OTP, quyền Workspace, đặt vé, check-in và quyền của ba API nội bộ. Nếu rollback làm mất chốt truy cập trên API, giữ ứng dụng sau biện pháp kiểm soát truy cập nội bộ cho đến khi đưa lại bản vá đã xác minh.
