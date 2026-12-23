# Hiệu năng MySQL QA

Cùng bộ dữ liệu tổng hợp, tài khoản và máy. Mỗi phép đo dùng Django test client hoặc gọi trực tiếp dịch vụ, làm nóng hai lần rồi 100 mẫu. So V7.3.2 → V7.3.3, thời gian tính bằng ms. SQL lấy mẫu cuối, byte phản hồi đo riêng trước nén. Dấu gạch là phép đo không trả HTML hay JSON HTTP. Lần đầu URL thành viên trả 404 ở cả hai bản. Đã loại số đo sai và đo lại bằng organization:member_lifecycle với đúng ID.

| Luồng | SQL | Trung bình | P50 | P95 | P99 | Byte |
| --- | --- | --- | --- | --- | --- | --- |
| dashboard | 23 → 23 | 32.56 → 33.44 | 31.43 → 31.73 | 36.91 → 38.36 | 47.07 → 44.76 | 92724 → 92724 |
| workspace | 84 → 42 | 100.43 → 64.62 | 98.35 → 61.34 | 110.82 → 81.08 | 150.38 → 115.77 | 94463 → 94463 |
| events | 15 → 15 | 22.65 → 24.75 | 22.49 → 23.86 | 24.57 → 28.68 | 27.46 → 30.43 | 125091 → 126472 |
| show | 23 → 23 | 25.09 → 25.38 | 24.42 → 24.34 | 26.98 → 31.69 | 30.51 → 41.36 | 97129 → 97129 |
| tickets | 13 → 13 | 18.3 → 17.1 | 17.54 → 16.78 | 21.88 → 19.98 | 28.66 → 21.11 | 74320 → 74320 |
| payments | 12 → 12 | 23.02 → 22.73 | 22.44 → 21.86 | 26.13 → 25.6 | 28.39 → 28.26 | 110805 → 110805 |
| members | 16 → 16 | 32.65 → 29.85 | 31.44 → 29.41 | 44.86 → 37.76 | 47.59 → 46.61 | 73194 → 73194 |
| training | 31 → 31 | 41.32 → 40.62 | 39.21 → 39.3 | 49.77 → 47.8 | 52.63 → 51.52 | 101761 → 101761 |
| chat | 19 → 19 | 23.77 → 22.45 | 22.58 → 22.09 | 31.44 → 25.18 | 36.87 → 26.1 | 69847 → 69847 |
| poll | 9 → 9 | 8.28 → 7.58 | 8.21 → 7.45 | 10.21 → 8.53 | 11.14 → 10.87 | 481 → 481 |
| RAG | 1 → 1 | 3.03 → 3.31 | 3.0 → 3.29 | 3.31 → 3.73 | 3.6 → 3.87 | — |
| Redis | 0 → 0 | 0.15 → 0.19 | 0.12 → 0.14 | 0.29 → 0.41 | 0.41 → 0.45 | — |
| MySQL | 1 → 1 | 0.09 → 0.11 | 0.06 → 0.07 | 0.18 → 0.26 | 0.22 → 0.33 | — |
| history | 14 → 14 | 26.84 → 26.07 | 23.7 → 22.7 | 41.73 → 41.55 | 57.47 → 47.1 | — |

Workspace giảm một nửa truy vấn nhờ tái sử dụng phạm vi quyền của người xem trong request và prefetch bình luận chưa xóa. Không chia sẻ cache quyền giữa tài khoản. P95 giảm 110,82 → 81,08 ms. Một số trang tăng thời gian, kể cả chi tiết show. Không quy hết chênh lệch cho code khi có tải nền. Mốc 301 ms cũ đo ở điều kiện khác.

Redis QA dùng tiền tố riêng. Bài Redis đo đọc một khóa, không phản ánh hit rate tổng thể. Working set trước/sau 100 lượt lịch sử chat là 98.66 → 99.4 MiB ở V7.3.2 và 98.44 → 98.95 MiB ở V7.3.3. Mẫu ngắn chưa chứng minh hết rò bộ nhớ, timer, listener hay kết nối tồn đọng. Chưa đo đường truyền Cloudflare thật. Tệp số liệu ngoài Git gồm paired-before/after cùng các tệp members và size.
