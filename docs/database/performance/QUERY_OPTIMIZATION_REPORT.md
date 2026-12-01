# Tối ưu truy vấn

1. **Hộp thư.** Gom MAX(id) theo các hội thoại còn membership và lấy người gửi theo khóa chính của mỗi tin cuối. MySQL dùng covering index skip scan trên idx_chat_msg_conv_id. Giữ cùng thứ tự theo conversation, phạm vi membership, người gửi và quy tắc last_read_message_id. Đối chiếu hash của danh sách kết quả và query count giữa baseline và candidate.
2. **workspace_home.** Đếm tài liệu chưa lưu trữ bằng cùng kiểm tra VIEW của Vault. Truy vấn chỉ đọc cột phục vụ đếm, bỏ dựng dữ liệu phiên bản/kỹ năng và đánh giá quyền DOWNLOAD/MANAGE vốn dành cho màn hình danh sách. Test so sánh số đếm với danh sách Vault cho Chủ nhiệm, thành viên và Cố vấn.

Trên phép đo service medium Windows gồm 29 hội thoại, có một hội thoại 4.000 tin, bản cuối giảm 32 xuống 5 truy vấn và P95 27,72 xuống 10,36 ms. Tổng rows examined trong 24 mẫu là 10.111 và 10.118. Bản thử subquery tương quan trước đó đọc hơn 40 lần số dòng nên đã thay thế. CI giữ ngưỡng rows examined cho cùng phép đo. [Kết quả tải](LOAD_TEST_REPORT.md)

## Workspace trên cùng DB medium Windows

| Tầng | SQL trước → sau | P95 ms trước → sau | Rows examined/24 trước → sau |
|---|---:|---:|---:|
| Service đếm Vault | 1.233 → 475 | 2.105,985 → 586,553 | 88.004 → 37.874 |
| Request workspace_home | 1.313 → 555 | 2.686,525 → 794,712 | 133.032 → 82.851 |

Cả hai lượt của bản tối ưu đầu tiên trả 30 tài liệu thấy được. Mốc đó còn đọc quyền VIEW theo từng tài liệu. Trang chi tiết Ban đo 611 truy vấn và giữ workflow Vault hiện hành. UAT sử dụng fixture riêng để kiểm tra ngưỡng 30, 45 và 4.

## Kết quả A/B MySQL và Redis trong CI

Mốc mã `16ef603bda37117bf60b84289ebefdb2ef8653b9`. Hai lượt có cùng dữ liệu, cùng 29 hội thoại và hash kết quả danh sách. Vault giữ số đếm 30. Phần đo HTTP công khai chỉ dùng socket loopback. Rows examined là số cộng dồn trong 24 mẫu của từng phép đo.

| Tầng | SQL trung vị trước → sau | P50 ms | P95 ms | P99 ms | Ops/s | Rows examined/24 |
|---|---:|---:|---:|---:|---:|---:|
| Service inbox | 32 → 5 | 37,32 → 12,89 | 38,26 → 13,17 | 44,19 → 14,4 | 26,63 → 77,04 | 10.130 → 10.257 |
| Django inbox | 192 → 165 | 264,1 → 237,56 | 272,98 → 243,51 | 275,4 → 244,48 | 3,77 → 4,2 | 46.394 → 46.425 |
| Django workspace_home | 1.313 → 555 | 2.307,76 → 1.001,4 | 2.370,88 → 1.080,22 | 2.384,04 → 1.175,05 | 0,43 → 0,98 | 133.060 → 82.881 |
| HTTP loopback events | — | 25,22 → 26,64 | 27,87 → 29,19 | 29,05 → 32,95 | 39,14 → 36,92 | 3.951 → 3.969 |

Các cột thời gian và throughput ghi trước → sau. Khác biệt nhỏ ở endpoint công khai chịu ảnh hưởng scheduling và số mẫu. Các đường chạy công khai giữ cùng truy vấn và mã không thuộc hai thay đổi tối ưu. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/artifacts/15512462099)

## PERF-ERR-01 — ACL tài liệu trong Workspace

Bản vá `4507d436e646dc15e4d78af9a9fad4fd4e660cdb` so với `ed22e044d0982a44ad88240d21c14661ce8e77c9` dùng chung chính sách VIEW với `can_access_document()`. Lượt đếm Workspace đọc một lần tư cách Ban, bổ nhiệm, ủy quyền và tác vụ đang phân công. Một truy vấn gom ACL có thể áp dụng cho người dùng, kèm tư cách thành viên và bổ nhiệm ràng buộc. Mỗi quyền nghiệp vụ theo Ban được tính trong lượt đếm. Lượt đếm kế tiếp nạp dữ liệu quyền từ DB. Web/API tài liệu tiếp tục đánh giá quyền theo đối tượng. [CI baseline 46693164994](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46693164994)

### Profile đếm Vault và chi phí Workspace

| Bảng được truy vấn trong service đếm Vault | SQL trước → sau |
|---|---:|
| `organization_appointment` | 220 → 1 |
| `organization_departmentmembership` | 171 → 1 |
| `organization_permissiongrant` | 64 → 1 |
| `programs_documentaclentry` | 19 → 1 |
| `programs_confidentialdocument` | 1 → 1 |
| `operations_clubtaskassignee` | 0 → 1 |
| **Tổng** | **475 → 6** |

Profile nhóm truy vấn theo bảng đầu tiên xuất hiện trong câu SQL. Workspace sau vá dùng 86 truy vấn, gồm 6 của lượt đếm và 80 của phần còn lại. Trong 80 truy vấn còn lại có 26 truy vấn vào membership, 10 vào bổ nhiệm, 4 vào quyền ủy quyền, 6 vào tài khoản, 13 vào bài viết/tệp đính kèm/khán giả/bình luận/cảm xúc và 21 vào các bảng khác. Các truy vấn này phục vụ quyền và dữ liệu của trang Workspace ngoài phần đếm Vault.

| Số tài liệu thử với ACL TASK | VIEW theo từng tài liệu | Lượt đếm Workspace |
|---:|---:|---:|
| 5 | 42 | 7 |
| 45 | 362 | 7 |
| 150 | 1.202 | 7 |

Các số 5/45/150 được xác nhận trên SQLite và MySQL 8.4.13 cách ly với actor mới mỗi phép đo, gồm truy vấn đọc tư cách CLB. Test chạy trên cả hai backend trong CI, yêu cầu số truy vấn ngang nhau ở ba mức và tối đa 8. Test thứ hai đối chiếu tập ID cho năm phân loại và các vai trò, quyền sở hữu, ACL USER/POSITION/TASK/DEPARTMENT, thời hạn và thu hồi. Test vòng đời kiểm tra lượt đếm mới sau khi thu hồi ACL, chuyển Ban hoặc bổ nhiệm hết hạn.

### A/B cục bộ trên cùng MySQL

Windows, Intel i5-12500H 16 luồng logic, RAM 15,71 GiB, MySQL 8.4.13, Django 5.2.17, Python 3.14.7 và LocMemCache. Lượt A/B dùng cùng DB medium seed 2026 gồm 45 tài liệu do `seed_staging` tạo và 4 tài liệu từ `seed_kmg`. Hai lượt trả cùng 30 ID. Mỗi phép đo có 4 lượt warm-up và 24 mẫu.

| Luồng | SQL trước → sau | P95 ms trước → sau | Rows examined/24 trước → sau |
|---|---:|---:|---:|
| Service đếm Vault | 475 → 6 | 700,90 → 9,54 | 37.744 → 5.118 |
| Request Workspace | 555 → 86 | 1.270,60 → 233,59 | 82.778 → 50.118 |
| Dashboard | 23 → 23 | 47,40 → 33,68 | 4.381 → 4.422 |
| Danh sách sự kiện | 3 → 3 | 11,46 → 10,28 | 3.861 → 3.894 |
| Finance hub | 30 → 30 | 46,62 → 48,30 | 36.613 → 36.630 |
| Request Inbox | 165 → 165 | 440,58 → 204,65 | 46.339 → 46.374 |
| HTTP WSGI loopback sự kiện | — | 66,75 → 66,24 | 3.915 → 3.918 |

Mốc cục bộ ghi nhận độ trễ biến động ở cả các luồng đối chứng có cùng số SQL. Dùng `KMG_PERF_MODE=measure_workspace` với [lệnh benchmark](PERFORMANCE_BASELINE.md) để lặp phép đo tập trung.

### Xác nhận A/B trên CI 46704332588

Runner AMD EPYC 7763, 4 vCPU, RAM 15,61 GiB, Python 3.12.16, Django 5.2.19, MySQL 8.4.13 và Redis 7.4.12. CI dùng cùng DB medium, chạy lần lượt baseline rồi bản vá, sau đó đo lặp theo thứ tự bản vá rồi baseline. Các giá trị trong bảng luôn ghi baseline → bản vá.

| Luồng | SQL cả hai cặp | P95 ms cặp đầu | P95 ms cặp đảo |
|---|---:|---:|---:|
| Service đếm Vault | 475 → 6 | 785,90 → 12,51 | 787,66 → 10,29 |
| Request Workspace | 555 → 86 | 1.043,50 → 262,66 | 1.066,73 → 253,96 |
| Dashboard | 23 → 23 | 33,57 → 32,71 | 35,19 → 37,16 |
| Danh sách sự kiện | 3 → 3 | 12,27 → 13,04 | 12,45 → 13,36 |
| Finance hub | 30 → 30 | 68,89 → 59,18 | 60,61 → 59,05 |
| Request Inbox | 165 → 165 | 240,15 → 238,98 | 241,12 → 236,60 |
| HTTP WSGI loopback sự kiện | — | 28,98 → 26,05 | 25,61 → 28,48 |

Workspace đọc 82.799 → 50.175 hàng trong 24 mẫu, và 82.888 → 50.175 ở cặp đảo. Tập 30 ID giữ nguyên qua cả bốn lượt. Dashboard và HTTP loopback đổi chiều biến động giữa hai cặp. Sự kiện Django tăng P95 dưới 1 ms ở cả hai cặp, với 3 truy vấn và số hàng đọc bằng nhau ở cặp đảo. Chi phí SQL của các luồng đối chứng giữ nguyên về số truy vấn. CI ghi 0 lỗi và timeout. `revisions.txt` trong artifact lưu cả hai SHA. [CI 46704332588](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46704332588) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46704332588/artifacts/15517643827)
