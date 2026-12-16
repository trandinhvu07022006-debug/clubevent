# Kiểm thử tải

Medium seed 2026 chạy 10, 25, 50, 100 và 200 virtual users trên request Django inbox. Virtual users ở đây là số request mô phỏng mỗi lượt. Tối đa 16 worker xử lý đồng thời, mỗi worker có session riêng và tất cả session đăng nhập cùng một tài khoản tổng hợp. Phép đo đánh giá tải Inbox của một danh tính và chưa đo tải của nhiều tài khoản người dùng thật. Có 3 lượt mỗi mức, warm-up từng worker và barrier đồng bộ. P50/P95/P99 và req/s lấy trung vị giữa ba lượt. Latency tính khi worker bắt đầu xử lý. Throughput tính cả thời gian hoàn thành toàn đợt. Bộ đếm lock gồm warm-up và đo.

| Virtual users | Workers | Peak in-flight | P50 ms | P95 ms | P99 ms | Req/s | Lock waits | Lock wait tổng ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 10 | 10 → 10 | 2.327,66 → 2.070,62 | 2.354,52 → 2.139,56 | 2.354,52 → 2.139,56 | 4,24 → 4,67 | 0 → 0 | 0 → 0 |
| 25 | 16 | 16 → 16 | 3.579,09 → 3.329,93 | 3.910,89 → 4.283,55 | 4.009,81 → 4.313,09 | 4,26 → 4,51 | 2 → 0 | 0 → 0 |
| 50 | 16 | 16 → 16 | 3.838,94 → 3.459,86 | 5.975,82 → 5.684,73 | 6.132,03 → 5.903,3 | 4,11 → 4,44 | 0 → 0 | 0 → 0 |
| 100 | 16 | 16 → 16 | 3.900,95 → 3.546,26 | 5.621,38 → 5.144,66 | 6.139,36 → 6.104,97 | 4,11 → 4,53 | 2 → 0 | 2 → 0 |
| 200 | 16 | 16 → 16 | 3.932,35 → 3.482,65 | 4.833,73 → 4.381,78 | 5.908,14 → 5.598,69 | 4,07 → 4,6 | 1 → 0 | 1 → 0 |

Các cột cặp ghi trước → sau. Mỗi pha hoàn thành 1.155 request đo, với 0 lỗi, 0 timeout và 0 deadlock. Ở 10 virtual users, throughput sau tối ưu là 4,67 req/s và P95 là 2.139,56 ms. Khi tăng lên 25 virtual users và 16 request đồng thời, throughput là 4,51 req/s và P95 là 4.283,55 ms. Các mức 50–200 dùng cùng trần 16 worker. Tại 200, mức max_used_connections ghi nhận trong server là 18/151, CPU trung vị 45,83 giây mỗi lượt và peak RSS 156,5 MiB.

Ở mức 25, P95 tăng từ 3.910,89 lên 4.283,55 ms dù throughput tăng từ 4,26 lên 4,51 req/s. Kết quả ba lượt cho thấy cải thiện throughput có thể đi cùng tail latency biến động khi nhóm worker tăng từ 10 lên 16. Bản tối ưu không ghi nhận lock wait ở các mức medium đã đo. Full Windows tải đơn đã đo riêng. Bài full/200 Windows vượt giới hạn 60 giây chờ worker cả khi dùng session riêng và được ghi BLOCKED. HTTP qua WSGI loopback có phép đo riêng trong report tối ưu. Đo tải qua reverse proxy trên staging đại diện còn BLOCKED vì phạm vi này chỉ có runner CI và máy Windows thử nghiệm. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/artifacts/15512462099)

CI của PERF-ERR-01 giữ bài tải trên để kiểm tra hồi quy Inbox so với `ed22e04`. Cả hai bản chạy 1.155 request đo với 0 lỗi, timeout hoặc deadlock. Ở mức 200, throughput trung vị 4,58 → 4,60 req/s và P95 trung vị 4.134,45 → 4.337,45 ms, với các giá trị giữa ba lượt có khoảng chồng lấp và 165 SQL mỗi request. Workspace được đo ở tầng service và Django request với cùng tập ID tài liệu trước/sau. [Phép đo ACL](QUERY_OPTIMIZATION_REPORT.md) · [CI 46704332588](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46704332588)
