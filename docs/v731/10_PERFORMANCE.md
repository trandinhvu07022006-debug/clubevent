# Đo hiệu năng

Cùng laptop, Python 3.14, Django test client, config.settings_test, SQLite tạm, LocMem, seed smoke và ba phòng tổng hợp. Chạy song song hai checkout, một lượt làm nóng và 12 lượt đo mỗi tác vụ bằng perf_counter và CaptureQueriesContext. Dọn bộ đếm truy vấn trước mỗi phép đo. Bỏ lần đầu bị đầy giới hạn 9.000 truy vấn. Đây là mẫu so sánh cục bộ khi máy đang chạy các bài kiểm tra khác. P95 theo nearest rank bằng giá trị cao nhất với 12 mẫu. Chưa đủ cho P99. Đo tại thời điểm sửa chat trước tinh chỉnh CSS trang lịch và xử lý reload sidebar.

| Luồng | SQL cũ → mới | TB ms cũ → mới | P50 ms cũ → mới | P95 ms cũ → mới | Δ TB ms |
|---|---|---|---|---|---:|
| Dashboard | 23 → 23 | 31,93 → 33,37 | 33,00 → 34,96 | 40,64 → 43,45 | +1,44 |
| Sự kiện | 16 → 16 | 34,09 → 59,39 | 37,10 → 36,49 | 49,38 → 307,38 | +25,30 |
| Đào tạo | 41 → 41 | 44,44 → 45,97 | 38,77 → 39,71 | 65,45 → 63,14 | +1,53 |
| Hộp thư | 20 → 20 | 22,85 → 21,96 | 18,76 → 19,10 | 38,34 → 36,20 | −0,89 |
| Sync 3 phòng | 35 → 34 | 44,77 → 45,47 | 41,74 → 45,21 | 74,13 → 64,71 | +0,70 |
| Poll không có tin | 10 → 9 | 6,87 → 6,78 | 6,54 → 6,21 | 8,55 → 9,12 | −0,09 |
| Gửi | 18 → 18 | 19,78 → 18,53 | 18,72 → 17,09 | 26,50 → 25,46 | −1,25 |

Sự kiện có một mẫu chậm 307,38ms. Không kết luận cải thiện chung. Số SQL trong bảng là lượt cuối, chưa chứng minh không có N+1 ở mọi quy mô. Truy vấn membership khi ghi nhận đã đọc còn phụ thuộc số phòng, tối đa ba. Không dùng mốc lịch sử 555 → 86 để suy kết quả.

Chrome DevTools sau GC ở lần đóng 3 và 16. Nền 179 → 179 listener, heap 2.222.272 → 2.310.696 byte. Bản vá 181 → 181, heap 2.240.864 → 2.347.708 byte. DOM nodes bản vá 1.653 → 1.645. Không tăng số listener theo số lần mở trong mẫu này. Chưa loại trừ rò rỉ dài hạn. Mô phỏng visibilitychange trên danh sách ẩn 4,2 giây không có request, hiện lại nhận sync cả hai bản. Khoảng này ngắn hơn chu kỳ idle 10 giây. Camera giả dừng track sau chụp.

Static nguồn 2.786.660 → 2.792.213 byte. Lượt Playwright bổ sung có 78 mẫu FCP trung vị 148,0ms, load trung vị 146,6ms, tối đa 320,4ms. Snapshot processlist hiển thị một kết nối tới schema trong phạm vi tài khoản đọc. Không đo peak connection, hit/miss cache và tải static trùng toàn site. Mọi con số đều thuộc môi trường đo chỉ định.

## Đo lại danh sách sự kiện

Vì mẫu 12 lượt có ngoại lệ, chạy thêm 100 lượt sau làm nóng trên mỗi checkout với cùng fixture. Cả hai dùng 16 SQL/lượt cuối. Trung bình 22,43 → 21,77ms, P50 18,97 → 18,64ms, P95 29,86 → 28,69ms, P99 34,06 → 30,13ms, tối đa 203,35 → 173,95ms. Không thấy tăng P95 trong mẫu mở rộng. Số liệu này không đại diện cho độ trễ mạng công cộng.
