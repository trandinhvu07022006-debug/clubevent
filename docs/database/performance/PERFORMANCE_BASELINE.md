# Baseline hiệu năng MySQL

Mốc `7d06ff537b576ec85f119485f71384d519350324` đạt CI 4/4 và 757 test Django. Coverage tổng 80%, migration 90,72%, importer 91,57%. TASK 01 và 02 đã đóng. TASK 03 tạm hoãn ở AWAITING_DATA. [CI baseline 46662474055](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46662474055)

## Điều kiện đo và cách chạy

Dùng server MySQL tạm loopback, một DB rỗng có tiền tố `test_kmg_perf_` và tên trùng `KMG_TEST_DB_NAME` / `KMG_TEST_DB_TEST_NAME`. Cấu hình `config.settings_test` với biến `KMG_TEST_DB_*` riêng. Script xác minh phiên bản MySQL 8.4, đúng tên DB đang chọn, UUID server, FK checks, charset và Performance Schema trước mọi thao tác seed. Phép thử CI dùng Redis loopback DB 2 có key prefix riêng và kiểm tra PING, phiên bản cùng cache round-trip. Redis DB 1 dành cho regression suite.

Đặt biến `KMG_PERF_SCRIPT` trỏ đến đường dẫn tuyệt đối của `benchmark.py` ở nhánh TASK 04. Đặt `KMG_PERF_MODE=setup` và `KMG_PERF_SCALE=smoke` hoặc `medium` cho lần seed trên DB rỗng. Đặt lại `KMG_PERF_MODE=measure` rồi chạy cùng lệnh ở checkout baseline và checkout tối ưu với cùng DB, Python và cấu hình. Đặt `KMG_PERF_REDIS_URL=redis://127.0.0.1:6379/2` khi dùng Redis tạm. Trình đo yêu cầu `AI_PROVIDER=mock` từ test settings.

```sh
python manage.py shell --settings=config.settings_test -c 'import os,runpy; runpy.run_path(os.environ["KMG_PERF_SCRIPT"], run_name="__main__")'
```

Dữ liệu dùng bootstrap, seed_kmg và seed_staging seed 2026, thêm 24 hội thoại hai thành viên với tin nhắn tổng hợp có mã hóa. Các lượt trước/sau dùng cùng lô DB. Mỗi thao tác đơn có 4 lượt warm-up và 24 mẫu, percentile theo nearest-rank. Rows examined là chênh lệch tổng digest của schema thử trong 24 mẫu, gồm chi phí truy vấn telemetry nhỏ. Thời gian bao gồm xử lý Python theo từng tầng. Bộ đếm cache và DB đo riêng theo quy trình.

## Smoke Windows, MySQL 8.4.13 và LocMemCache

Host 16 luồng logic, Python 3.14.7, MySQL InnoDB `utf8mb4_0900_ai_ci`, READ COMMITTED, buffer pool 128 MiB, max_connections 151, CONN_MAX_AGE=0. 57 tài khoản, 9 sự kiện, 120 vé, 35 ClubTask, 83 lượt điểm danh, 28 giao dịch, 30 hội thoại, 227 tin nhắn và 224 thông báo sau khi gộp seed. Số chuẩn là SQL/request, thời gian ms, throughput thao tác/giây. Smoke này dùng để nhận diện truy vấn tốn chi phí.

| Tầng và thao tác | SQL trung vị | P50 | P95 | P99 | Ops/s | Rows examined/24 | Lỗi / timeout |
|---|---:|---:|---:|---:|---:|---:|---:|
| Service ai_internal_finance | 9 | 6.263 | 7.413 | 7.431 | 156.54 | 7537 | 0 / 0 |
| Service finance | 9 | 5.901 | 7.513 | 7.584 | 163.09 | 7537 | 0 / 0 |
| Service inbox | 31 | 24.288 | 27.6 | 27.712 | 41.05 | 8367 | 0 / 0 |
| Service permissions | 3 | 4.023 | 4.6 | 4.695 | 247.28 | 2609 | 0 / 0 |
| Django attendance_hub | 35 | 47.413 | 50.974 | 51.964 | 20.98 | 7215 | 0 / 0 |
| Django dashboard | 23 | 23.88 | 27.211 | 27.738 | 40.98 | 4097 | 0 / 0 |
| Django department | 276 | 353.632 | 399.832 | 463.711 | 2.79 | 25928 | 0 / 0 |
| Django evaluation_hub | 44 | 56.481 | 60.314 | 62.894 | 17.58 | 6328 | 0 / 0 |
| Django events | 3 | 7.923 | 9.049 | 9.199 | 124.36 | 2986 | 0 / 0 |
| Django finance_hub | 30 | 36.415 | 42.208 | 43.359 | 26.43 | 14179 | 0 / 0 |
| Django history | 7 | 26.004 | 29.676 | 33.493 | 37.45 | 17378 | 0 / 0 |
| Django inbox | 125 | 135.955 | 154.75 | 176.36 | 7.19 | 23567 | 0 / 0 |
| Django members | 10 | 14.667 | 15.634 | 19.17 | 67.81 | 5337 | 0 / 0 |
| Django notifications | 14 | 14.854 | 16.514 | 16.653 | 66.67 | 4585 | 0 / 0 |
| Django task_list | 56 | 82.07 | 100.939 | 118.003 | 11.74 | 8724 | 0 / 0 |
| Django tickets | 12 | 15.368 | 19.382 | 20.242 | 63.07 | 3611 | 0 / 0 |
| Django workspace_home | 464 | 587.356 | 684.758 | 750.393 | 1.66 | 46896 | 0 / 0 |
| HTTP loopback events | — | 39.02 | 64.066 | 65.649 | 21.88 | 3036 | 0 / 0 |

Budget UAT 30 / 45 / 4 tương ứng Dashboard, workspace_home, events:list kiểm tra trên các fixture gốc. Số SQL workspace trên smoke này cao do Vault và số lượng dữ liệu khác fixture chuẩn. [Ma trận truy vấn](QUERY_INVENTORY.md)

## Medium cục bộ trước tối ưu

Máy Windows Intel Core i5-12500H có 12 lõi, 16 luồng và 15,71 GiB RAM. MySQL 8.4.13 và LocMem trên cùng cấu hình smoke, Django 5.2.17, Python 3.14.7. Dữ liệu sau gộp có 205 tài khoản, 18 sự kiện, 600 vé, 163 ClubTask, 611 lượt điểm danh, 84 giao dịch, 30 hội thoại, 4.027 tin nhắn và 2.074 thông báo. Các lượt đo Redis trong CI được ghi riêng vì môi trường và fixture hội thoại stress khác phép đo Windows đầu tiên.

| Django request | SQL trung vị | P50 ms | P95 ms | P99 ms | Ops/s | Rows examined/24 |
|---|---:|---:|---:|---:|---:|---:|
| attendance_hub | 35 | 51,979 | 68,664 | 73,68 | 18,4 | 8.655 |
| dashboard | 23 | 28,67 | 58,56 | 64,867 | 26,32 | 4.368 |
| department | 611 | 866,956 | 941,892 | 1.001,852 | 1,15 | 52.425 |
| evaluation_hub | 44 | 55,323 | 65,204 | 76,779 | 17,48 | 6.328 |
| events | 3 | 9,44 | 10,961 | 11,942 | 104,01 | 3.898 |
| finance_hub | 30 | 40,013 | 42,203 | 44,104 | 24,87 | 36.643 |
| history | 7 | 28,291 | 31,11 | 34,37 | 35,04 | 133.778 |
| inbox | 191 | 203,011 | 233,617 | 233,714 | 4,78 | 45.311 |
| members | 10 | 16,376 | 17,721 | 18,24 | 60,06 | 9.729 |
| notifications | 14 | 14,699 | 16,398 | 19,18 | 66,69 | 4.585 |
| task_list | 56 | 82,716 | 114,817 | 119,965 | 11,67 | 9.372 |
| tickets | 12 | 13,437 | 14,588 | 15,821 | 74,49 | 3.611 |
| workspace_home | 1.313 | 1.854,945 | 2.686,525 | 3.167,046 | 0,51 | 133.032 |

## Full cục bộ với bản tối ưu

Full seed 2026 tạo 120 thành viên staging, 500 khách, 2.500 vé, 150 tài liệu và 50.000 log. Sau khi gộp bootstrap và các fixture, DB có 635 tài khoản, 43 sự kiện, 643 ClubTask, 3.011 điểm danh, 304 giao dịch, 20.027 tin nhắn và 10.074 thông báo. Môi trường Windows MySQL 8.4.13 dùng LocMem như phép đo cục bộ.

| Tầng | SQL trung vị | P50 ms | P95 ms | P99 ms | Ops/s | Rows examined/24 |
|---|---:|---:|---:|---:|---:|---:|
| Service inbox | 5 | 8,62 | 10,69 | 11,33 | 110,06 | 10.604 |
| Django workspace_home | 1.569 | 2.082,91 | 2.234,77 | 2.264,79 | 0,48 | 225.622 |
| HTTP loopback events | — | 48,08 | 62,17 | 68,05 | 19,61 | 4.792 |

Các phép đo tải đơn full có 0 lỗi và 0 timeout. MySQL đạt tối đa 2 kết nối trong lượt tải đơn. Tiến trình đo đạt peak RSS 125,2 MiB. Plan gom tin cuối vẫn trả 28 khóa từ covering index skip scan trên tập 20.027 tin.

Bài full/200 Windows trước đó vượt timeout 60 giây chờ worker. Báo cáo tải ghi trạng thái BLOCKED cho phép thử này. Tải đơn full dùng riêng bản tối ưu để quan sát độ lớn dữ liệu. [Kết quả tải](LOAD_TEST_REPORT.md)

## Môi trường A/B trong CI

Runner Linux AMD EPYC 7763 64-Core Processor, 4 vCPU báo bởi hệ điều hành, 15,61 GiB RAM. Python 3.12.16, Django 5.2.19, MySQL 8.4.13, Redis 7.4.12. Buffer pool 128 MiB, max_connections 151, CONN_MAX_AGE=0. Hai lượt dùng cùng DB medium, cùng Redis chuyên dụng, cùng danh mục endpoint và số worker. Các phép đo ghi 0 timeout và lỗi ở các luồng service/request đã xác nhận. [CI 46687777682](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682) · [Artifact benchmark](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46687777682/artifacts/15512462099)
