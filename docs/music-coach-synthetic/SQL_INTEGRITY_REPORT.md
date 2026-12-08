# Toàn vẹn SQL và ranh giới dữ liệu

Runner xác minh media trước khi gọi SQL QA. `--validate-only` dùng để preflight. Test tích hợp kiểm migration drift, 16 model/bảng, FK của DatasetSubject/DatasetSample/EvaluationRun, JSON round-trip, unique code/version và catalog đủ tám thế bấm CV theo FingerPosition.

Một bản ghi Dataset thuộc namespace `kmg-synthetic-test-kit` được thử trong transaction với trạng thái `reference_only`, không có owner/reviewer hoặc nhân thân. Lượt gọi thứ hai nhận lại cùng bản ghi; insert trùng bị unique chặn. Guard export chặn metadata synthetic ngay cả khi trạng thái trong bộ nhớ bị đổi sang `approved`. Probe rollback xong giữ 196 media và annotation trong manifest độc lập. Kiểm thử ghi **0 Subject, 0 consent và 0 sample được phê duyệt**.

| Catalogue | Dòng seed |
|---|---:|
| Instrument | 4 |
| Chord | 30 |
| Voicing | 60 |
| FingerPosition | 360 |
| ErrorType | 15 |
| Exercise | 30 |
| MetricDefinition | 10 |
| Dataset metadata | 7 |
| ModelVersion | 3 |
| Tổng | 519 |

7 Dataset là metadata tham chiếu. Lượt hai tạo 0 dòng, giữ nguyên snapshot. Probe yêu cầu `config.settings_test`. SQLite dùng path temp đã ghim và bật FK. MySQL dùng cổng động loopback, schema QA và datadir do runner tạo. Schema Music Coach vẫn có 16 bảng. [Kết quả kiểm thử](TEST_REPORT.md)
