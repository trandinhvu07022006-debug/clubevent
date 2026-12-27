# V7.3.5 · Nghiệm thu ứng viên local

**Production NO_GO.** Baseline trực tiếp 942cecfb9489a244339474361fefce6fefe34bd4. SHA ứng dụng cbde17b49f23fec702cc486e3df01bec975ccda8. Chỉ commit sau cùng cập nhật hồ sơ.

| Phạm vi | Kết quả |
|---|---|
| Regression | MySQL 949 PASS, 3 SKIP. SQLite 914 PASS, 38 SKIP. Playwright 440 phép thử, 0 lỗi cứng. Worker 14/14. |
| MySQL QA | 11 migration, 128 bảng, 274 FK, 0 orphan. Chỉ ledger migration thay đổi. Phục hồi SQL 7,78 giây. |
| Điều phối và quyền | 602 route có resolver và hai vai GET. Cần kiểm chứng đầy đủ hợp đồng nghiệp vụ từng route. |
| Build và rollback | Blue/green, rollback và recover kiểm tra SHA và endpoint. 128 bảng giữ nguyên. |
| Hiệu năng | Đo hai revision với cùng fixture, ba vòng. Soak ghi 1804.859 giây. |
| Bảo mật | Hai audit báo CVE-2026-137940. PyPI công bố Pillow 13.0.0 ở thời điểm kiểm tra. |
| CI | Sáu job remote chưa chạy. Ngưỡng coverage 78% trên venv sạch Python 3.12 có exit 0. |
| AI và CV | 227/411 đúng tuyến, cổng yêu cầu 370. 27 ảnh tĩnh. Cần nhãn độc lập và thiết bị thật. |
| Vận hành | Chưa xác minh cold boot, EFS khác máy, hoặc HTTPS xuyên Tunnel vào SHA ứng viên. |

Chỉ QA local dùng fixture và mock được GO. Staging cách ly có điều kiện. Phải có phê duyệt riêng trước push, thay cấu hình, dữ liệu, dịch vụ hoặc phát hành. Bằng chứng chi tiết nằm trong gói KMG_WEB_V735_FINAL_HANDOVER.zip.
