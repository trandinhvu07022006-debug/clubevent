# Hiệu năng và tải đồng thời trên QA

Hai lần đo tại 9716d18 và b9da0c6. Cùng MySQL QA, tài khoản tổng hợp, làm nóng 2 lần, 100 mẫu mỗi luồng, dùng Django client hoặc gọi trực tiếp dịch vụ. SQL là số câu của lần cuối. P95 và P99 lấy theo thứ tự mẫu. Không đo độ trễ Internet. Sau mốc đầu có thêm dữ liệu chat tổng hợp. Tải nền Windows và thời điểm khác nhau nên chênh lệch nhỏ không đủ kết luận nguyên nhân.

| Luồng | SQL | Trung bình ms | P50 ms | P95 ms | P99 ms |
| --- | --- | --- | --- | --- | --- |
| dashboard | 23 → 23 | 32.43 → 33.27 | 31.12 → 31.98 | 39.12 → 38.15 | 41.38 → 40.93 |
| workspace | 42 → 42 | 80.14 → 81.75 | 76.05 → 90.94 | 102.92 → 102.42 | 107.03 → 121.05 |
| events | 15 → 15 | 37.08 → 36.99 | 36.28 → 37.0 | 41.97 → 38.62 | 48.49 → 39.28 |
| show | 23 → 23 | 38.6 → 39.21 | 38.01 → 39.28 | 41.93 → 41.5 | 43.74 → 43.59 |
| tickets | 13 → 13 | 26.52 → 26.95 | 26.25 → 26.96 | 28.47 → 27.98 | 29.53 → 28.4 |
| payments | 12 → 12 | 35.35 → 35.41 | 34.45 → 34.74 | 38.98 → 37.1 | 43.42 → 38.4 |
| members | 16 → 16 | 30.42 → 32.12 | 30.0 → 31.76 | 33.12 → 36.03 | 34.05 → 37.04 |
| training | 31 → 31 | 60.24 → 62.75 | 59.93 → 62.41 | 64.33 → 66.88 | 64.62 → 68.02 |
| chat | 19 → 19 | 35.79 → 36.48 | 35.05 → 36.47 | 40.08 → 39.06 | 45.66 → 40.51 |
| poll | 9 → 9 | 11.07 → 11.49 | 10.97 → 11.51 | 12.57 → 12.25 | 12.8 → 12.94 |
| RAG | 1 → 1 | 5.27 → 5.59 | 5.22 → 5.56 | 5.7 → 5.86 | 6.1 → 5.93 |
| Redis | 0 → 0 | 0.21 → 0.24 | 0.19 → 0.22 | 0.3 → 0.34 | 0.33 → 0.45 |
| MySQL | 1 → 1 | 0.12 → 0.11 | 0.1 → 0.1 | 0.26 → 0.2 | 0.31 → 0.22 |


Mốc [đo trước đây](../14_PERFORMANCE.md) của Workspace là 84 → 42 SQL và 110,82 → 81,08 ms P95. Vẫn giữ 42 truy vấn, chưa tái lập 81,08 ms. Trong cặp đo mới danh sách show, chi tiết và dashboard cùng giảm P95, nhưng vẫn cần theo dõi so với 28,68, 31,69 và 38,36 ms lịch sử. Không gộp các lần đo. Không có bằng chứng N+1 mới từ số truy vấn cuối. Test giới hạn truy vấn danh sách công khai và ACL Workspace 5/45/150 tài liệu đạt. Giữ prefetch bình luận và tính quyền trong từng request. Không dùng cache quyền chung. Redis đo một thao tác đọc, không kết luận tỷ lệ hit hoặc hủy cache toàn hệ thống.

### Tải có kiểm soát

MySQL2 chạy với Redis riêng. LOAD-50-BOOK bán đủ 30/30, P95 173,9 ms. PILOT-BOOK-100 tạo 60 và từ chối 40, khớp quota 60, P95 152,3 ms. Check-in 200/200 P95 6,8 ms và 100/100 P95 6,5 ms. Bài chat 200/200 P95 12 ms và 100/100 P95 9,6 ms. Các test riêng kiểm đua hạng vé, quét lại, webhook SePay trùng, giao dịch đã xác nhận, nonce và phòng chat. Không diễn giải bài chat rule thành 200 tin qua Tunnel.

Ba luồng đọc đồng thời với ba tài khoản, mỗi luồng 12 vòng trong lúc suite khác cũng chạy. API công việc so tập ID với ORM cho đúng từng người, Workspace kiểm 200, retrieval kiểm hoàn tất. Không dùng các số này làm SLA.

| Luồng | N | P50 ms | P95 ms | Max ms |
| --- | --- | --- | --- | --- |
| workspace | 36 | 342.26 | 1441.75 | 1451.0 |
| tasks | 36 | 36.94 | 67.78 | 77.12 |
| retrieval | 36 | 9.72 | 30.75 | 68.85 |


### Trình duyệt

Chrome sau từng 10 lần thu nhỏ và mở lại cửa sổ, lấy số đo CDP sau GC.

| Số chu kỳ tích lũy | Document | Node | Listener |
| --- | --- | --- | --- |
| 10 | 10 | 3384 | 226 |
| 20 | 4 | 2603 | 226 |
| 30 | 4 | 2603 | 226 |


Không thấy listener tăng ở các điểm lấy mẫu. Audit 78 mẫu cho FCP trung vị 260 ms, load trung vị 259,5 ms và lớn nhất 446,1 ms. Chưa đo tải liên tục qua đêm, tăng bộ nhớ ngoài JavaScript, timer ẩn, cạn kết nối hay toàn bộ vòng đời service. Bằng chứng cục bộ gồm perfA.json, perfB.json, dom.json, load.json và mysql2.log.

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
