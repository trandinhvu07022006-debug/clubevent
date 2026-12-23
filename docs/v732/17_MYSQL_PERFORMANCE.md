# Hiệu năng trên MySQL QA

Django test client cùng schema v732_qa, cùng máy, fixture smoke và account quyền Chủ nhiệm. Từng tác vụ có 2 lượt khởi động và 100 phép đo. Thành viên dùng trang lịch sử của chính tài khoản, payment là GET danh sách. Poll dùng tối đa 3 phòng. Thời gian gồm ORM, xử lý và render trong process có CaptureQueriesContext. Không gồm RTT Internet. Các suite QA khác cũng chạy trên laptop nên không coi đây là benchmark tải production. Cột SQL lấy từ lần đo cuối.

| Tác vụ | Mẫu | SQL | TB ms | P50 ms | P95 ms | P99 ms |
|---|---|---|---|---|---|---|
| dashboard | 100 | 23 | 60.21 | 59.39 | 78.01 | 96.23 |
| workspace | 100 | 84 | 252.94 | 251.07 | 300.75 | 360.29 |
| events | 100 | 15 | 58.03 | 56.84 | 71.87 | 72.48 |
| show | 100 | 23 | 67.97 | 66.9 | 81.53 | 87.92 |
| tickets | 100 | 13 | 49.82 | 49.52 | 65.28 | 72.63 |
| payments | 100 | 12 | 57.44 | 55.8 | 74.8 | 79.01 |
| members | 100 | 16 | 27.02 | 25.84 | 37.88 | 48.16 |
| training | 100 | 31 | 115.57 | 111.5 | 147.85 | 157.51 |
| chat | 100 | 19 | 82.61 | 83.39 | 94.65 | 97.23 |
| poll | 100 | 9 | 26.27 | 26.13 | 29.59 | 30.76 |
| RAG | 100 | 1 | 10.31 | 10.24 | 11.5 | 12.06 |
| Redis | 100 | 0 | 0.47 | 0.42 | 0.74 | 1.25 |
| MySQL | 100 | 1 | 0.4 | 0.4 | 0.49 | 0.54 |

Workspace có 84 truy vấn, P95 khoảng 301 ms; cần log SQL theo kích thước fixture để xác định N+1 và so trước/sau trước khi tối ưu. Dữ liệu chat 1000 tin đã thử theo 20 trang riêng. Static thư mục source 2.796.685 byte. Mẫu Waitress sau khởi động dùng khoảng 96,5 MB working set và 81,0 MB private bytes. Chưa đo soak đủ dài để kết luận không rò bộ nhớ hay connection. Không thay index performance. Dữ liệu RSVP, poll khi tab ẩn và giải phóng camera được kiểm qua browser/test V7.3.1 và bổ sung lần này.
