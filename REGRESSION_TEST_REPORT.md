# Báo cáo kiểm thử hồi quy KMG

Đo ngày 17/12/2026 trên Windows với hai worktree cùng repo. Baseline `0aa1c7f`, ứng viên `8b711f2`. Python 3.14, Django, MySQL 8.4.13 loopback, Chrome và Playwright chạy với DB, cache, storage và dữ liệu thử riêng. Môi trường AI dùng provider mock.

| Hạng mục | Baseline | Ứng viên |
|---|---|---|
| Django check và nhất quán migration | 0 vấn đề, không có migration drift | 0 vấn đề, cùng kế hoạch 71 migration trên SQLite sạch. `check --deploy --fail-level WARNING` với cấu hình tổng hợp cũng đạt. |
| SQLite toàn bộ | 860 ca, 37 skip, 1 lỗi do kiểm kê 112/128 bảng | 869 ca, 38 skip, 0 lỗi tại `8b711f2`. |
| Coverage SQLite | 76,68% (18.754/24.458 dòng), tham chiếu 78% | 76,91% (18.838/24.494 dòng), vẫn dưới mốc tham chiếu. |
| MySQL 8.4.13 với LocMem | 860 ca, 5 skip, 1 lỗi do kiểm kê 112/128 bảng | Full suite tại `f0a76d6` có 868 ca, 6 skip, 0 lỗi. Thay đổi xác thực/CSRF cuối được kiểm tra trên MySQL trong lượt 49 ca ở dòng dưới. |
| Coverage MySQL | 78,21% (19.149/24.483 dòng), 90,72% ở bộ chuyển đổi SQL và 91,57% ở importer thành viên | 78,09% (19.146/24.519 dòng) ở lượt full. Hai module giữ 90,72% và 91,57%, đạt ngưỡng CI. |
| Security, phân quyền và kiểm kê đích | Ba danh sách chỉ có điều kiện xác thực | SQLite 49 ca, 5 skip. MySQL 49 ca, 3 skip. Các ca chạy đều đạt tại `8b711f2`. Kiểm tra endpoint ghi có bật CSRF. |
| Quality gate AI | Đạt. Ý định 38/38 dev, 22/22 holdout, 50/50 blind. RAG 13/13 dev, 8/8 holdout. Che PII 6/6. Bảo mật và Music/Companion 7/7. | Cùng kết quả. P50/p95 router cục bộ 0,12/0,24 ms so với 0,14/0,23 ms ở baseline. |
| Playwright desktop/mobile, sáng/tối | 440 lượt, 0 lỗi nghiêm trọng, tràn, SVG kích thước 0 hoặc cảnh báo tương phản | 440 lượt cùng kết quả trên web lab tại `f0a76d6`. Các luồng Workspace, quyền điều hướng và theme đạt. |
| Dependency audit và lint | `pip-audit` quét 18 gói resolve từ requirements production, 0 phát hiện. Venv dùng chung có 51 cảnh báo trên 2 gói. | `pip check` và Ruff đạt. Bộ cài production mới cách ly có 19 gói, 0 phát hiện. Django check và 55 test tập trung trên bộ mới đạt, 5 skip. |
| Backup/restore MySQL | Diễn tập dừng vì danh mục mong 112 bảng | Diễn tập smoke kiểm 128 bảng, 274 khóa ngoại, 5 tham chiếu tệp. Đối soát qua đủ 15 tình huống mong đợi, gồm từ chối sai khóa và cô lập restore bị gián đoạn. RPO 2,76 giây, RTO 15,09 giây trong lab. Deployment unit suite 24 ca, 1 skip vì Windows thiếu quyền symlink. |
| Redis 7 và Compose | Chưa xác minh runtime | Kiểm cấu hình YAML và ánh xạ Redis/HTTPS trong Django đạt. Máy thiếu Docker Engine và Redis 7. Công cụ chạy lệnh từ chối tự động thao tác tải và khởi chạy Redis portable. Còn chờ test Redis thật, Docker smoke và đường đi từ TLS terminator tới Django trên runner cô lập. |

Coverage dùng cùng `--omit="*/migrations/*,*/test*.py"` cho hai lượt. CI áp dụng 78% toàn suite MySQL và 90% riêng cho `deployment/sqlite_to_mysql.py` và `organization/importers.py`. Mốc 78% được dùng để đối chiếu cả số đo SQLite.

Audit venv ghi nhận 9 cảnh báo ở Django 5.2.17 và 42 ở Pillow 12.3.0. `requirements.lock.txt` tham chiếu đúng hai phiên bản này. Resolve mới từ requirements production chọn Django 5.2.20 và Pillow 13.0.0. Hình ảnh triển khai cần được kiểm tra theo phiên bản thực cài và chạy lại dependency audit. [Bản phát hành Django 5.2.20](https://docs.djangoproject.com/en/5.2/releases/5.2.20/) · [Bản phát hành Pillow 13.0.0](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html)

## Kiểm tra AI 411 câu và 46 mục

| Kết quả | Baseline | Ứng viên |
|---|---:|---:|
| Đầu vào | 411 | 411 |
| PASS | 3 | 3 |
| FAIL | 229 | 229 |
| PARTIAL | 45 | 45 |
| NEEDS_REVIEW | 134 | 134 |
| Lượt kích hoạt tri thức | 0 | 0 |

So sánh 411 bản ghi trước và sau, bỏ trường thời gian đo, cho 0 khác biệt. Tập V2 được kiểm lại trong giao dịch SQLite cách ly. Có 46/46 ứng viên ở `PENDING` và `is_active=False`, sau rollback còn 0 bản ghi thử. Bằng chứng này chỉ áp dụng cho tập dữ liệu tổng hợp có trong repo. Các ca chưa đạt và nhu cầu duyệt nội dung vẫn nằm trong hồ sơ AI-TASK-11. [Báo cáo AI-TASK-11](docs/ai/AI_TASK_11/12_FINAL_ACCEPTANCE_REPORT.md)

## Hiệu năng

Baseline Playwright có FCP trung vị 244 ms, load trung vị 229,4 ms. Ứng viên lần lượt 344 ms và 367,6 ms. Lượt sau chạy đồng thời với nhiều job MySQL và coverage. Hai số đo này chưa đủ để kết luận về chênh lệch thời gian tải. Mỗi lượt có 78 mẫu thời gian. Luồng Workspace vẫn qua kiểm tra responsive và quyền nghiệp vụ.

Đo luân phiên riêng cho Workspace ở 390/1440 px, sáng/tối với 24 mẫu mỗi nhánh. Load trung vị lần lượt 209,4 và 213,5 ms, FCP 228 và 328 ms. Cả hai bản giữ cùng template và CSS kể từ baseline bảo mật. FCP cần đo lại trên runner dành riêng để xác nhận chênh lệch.

Benchmark Workspace MySQL sử dụng fixture medium và LocMem. Lượt đầu thiếu digest do bộ chứa Performance Schema trên instance dùng chung đã đầy. Chạy lại trên instance riêng với 30.000 digest và cùng một bộ dữ liệu, mỗi lượt 24 request Workspace sau warm-up.

| Chỉ số | Baseline và lần lặp | Ứng viên và lần lặp |
|---|---:|---:|
| Truy vấn Workspace trung vị | 83 / 83 | 83 / 83 |
| Số dòng MySQL đọc qua digest | 49.889 / 49.937 | 49.937 / 49.937 |
| Truy vấn đếm tài liệu trung vị | 6 / 6 | 6 / 6 |
| Tài liệu nhìn thấy | 30 / 30 | 30 / 30 |
| P95 Workspace cục bộ | 561,43 / 625,70 ms | 390,10 / 368,23 ms |

Các profile có cùng danh sách ID tài liệu và 0 lỗi hoặc timeout. Số liệu Workspace này đo cục bộ trên Windows và chưa thay thế benchmark CI có Redis và tải đồng thời.

## Bằng chứng và kết luận

Log và dữ liệu thử lưu trong `.local-pilot/security-qa/` ở worktree hardening. Các tệp YAML đã được parse với PyYAML. Việc parse tệp và kết quả `check --deploy` chỉ xác nhận phần cấu hình và khởi tạo ứng dụng trong lab.

**NO-GO cho production.** Cần kết quả Redis thật và Docker Compose, audit bộ thư viện thực tế của image phát hành, xác minh nguồn IP qua TLS terminator, cùng phê duyệt UAT và chất lượng AI. [Kế hoạch rollback](ROLLBACK_PLAN.md)
