# Tối ưu truy vấn

1. **Hộp thư.** Gom MAX(id) theo các hội thoại còn membership và lấy người gửi theo khóa chính của mỗi tin cuối. MySQL dùng covering index skip scan trên idx_chat_msg_conv_id. Giữ cùng thứ tự theo conversation, phạm vi membership, người gửi và quy tắc last_read_message_id. Đối chiếu hash của danh sách kết quả và query count giữa baseline và candidate.
2. **workspace_home.** Đếm tài liệu chưa lưu trữ bằng cùng kiểm tra VIEW của Vault. Truy vấn chỉ đọc cột phục vụ đếm, bỏ dựng dữ liệu phiên bản/kỹ năng và đánh giá quyền DOWNLOAD/MANAGE vốn dành cho màn hình danh sách. Test so sánh số đếm với danh sách Vault cho Chủ nhiệm, thành viên và Cố vấn.

Trên phép đo service medium Windows gồm 29 hội thoại, có một hội thoại 4.000 tin, bản cuối giảm 32 xuống 5 truy vấn và P95 27,72 xuống 10,36 ms. Tổng rows examined trong 24 mẫu là 10.111 và 10.118. Bản thử subquery tương quan trước đó đọc hơn 40 lần số dòng nên đã thay thế. CI giữ ngưỡng rows examined cho cùng phép đo. [Kết quả tải](LOAD_TEST_REPORT.md)

## Workspace trên cùng DB medium Windows

| Tầng | SQL trước → sau | P95 ms trước → sau | Rows examined/24 trước → sau |
|---|---:|---:|---:|
| Service đếm Vault | 1.233 → 475 | 2.105,985 → 586,553 | 88.004 → 37.874 |
| Request workspace_home | 1.313 → 555 | 2.686,525 → 794,712 | 133.032 → 82.851 |

Cả hai lượt trả 30 tài liệu thấy được. Workspace medium vẫn có chi phí kiểm tra quyền VIEW theo từng tài liệu. Trang chi tiết Ban đo 611 truy vấn và giữ workflow Vault hiện hành. UAT sử dụng fixture riêng để kiểm tra ngưỡng 30, 45 và 4.

## Kết quả A/B MySQL và Redis trong CI

Mốc mã `16ef603bda37117bf60b84289ebefdb2ef8653b9`. Hai lượt có cùng dữ liệu, cùng 29 hội thoại và hash kết quả danh sách. Vault giữ số đếm 30. Phần đo HTTP công khai chỉ dùng socket loopback. Rows examined là số cộng dồn trong 24 mẫu của từng phép đo.

| Tầng | SQL trung vị trước → sau | P50 ms | P95 ms | P99 ms | Ops/s | Rows examined/24 |
|---|---:|---:|---:|---:|---:|---:|
| Service inbox | 32 → 5 | 37,32 → 12,89 | 38,26 → 13,17 | 44,19 → 14,4 | 26,63 → 77,04 | 10.130 → 10.257 |
| Django inbox | 192 → 165 | 264,1 → 237,56 | 272,98 → 243,51 | 275,4 → 244,48 | 3,77 → 4,2 | 46.394 → 46.425 |
| Django workspace_home | 1.313 → 555 | 2.307,76 → 1.001,4 | 2.370,88 → 1.080,22 | 2.384,04 → 1.175,05 | 0,43 → 0,98 | 133.060 → 82.881 |
| HTTP loopback events | — | 25,22 → 26,64 | 27,87 → 29,19 | 29,05 → 32,95 | 39,14 → 36,92 | 3.951 → 3.969 |

Các cột thời gian và throughput ghi trước → sau. Khác biệt nhỏ ở endpoint công khai chịu ảnh hưởng scheduling và số mẫu. Các đường chạy công khai giữ cùng truy vấn và mã không thuộc hai thay đổi tối ưu. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/artifacts/15512462099)
