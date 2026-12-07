# Báo cáo kiểm thử · KMG Music Coach v0.3

Ngày 07/12/2026. Nhánh `feature/music-coach-integration`, baseline `66612ef`. Bản sửa Tài chính được chốt riêng trong `60e6cc21ca5638492f2822fc7e147fc282b4a281`.

| Kiểm tra | Kết quả |
|---|---|
| Hồi quy Django toàn dự án trên SQLite cách ly | 764 ca, 743 đạt và 21 skip. Dùng snapshot Git của bản sửa Tài chính cộng mã nghiên cứu. |
| MySQL 8.4.13 cách ly | 312 ca, 311 đạt và 1 skip. Phạm vi gồm SQL import/migration, MySQL readiness, bảo mật, Accounts, KMG AI và Music Coach. |
| Music Coach và Dataset Lab trên MySQL | Kiểm tra lại checkout cuối bằng runner MySQL, 38/38 ca đạt. |
| Schema và dữ liệu Music Coach | `check` và `makemigrations --check --dry-run` đạt trên MySQL. Migration và `check_music_coach` đạt. Đủ 16 model. Lần seed đầu tạo 519 bản ghi, lần hai tạo 0 và snapshot dữ liệu giữ nguyên. |
| Mã nghiên cứu trên Python 3.12 | 11/11 ca đạt trên SQLite, gồm đối chứng hình học và ranh giới nhập/xuất nhãn. Resolver đối chiếu đủ 25 gói CV đã ghim. |
| Finance trên checkout đang làm | 36/36 ca đạt, gồm phân quyền Cố vấn. |
| `evaluate_ai --with-migrate` | Đạt. Intent 38/38, 22/22, 50/50. RAG 13/13 và 8/8. Che PII 6/6, bảo mật Music/Companion 7/7. |
| CV Debug Mode và Dataset Lab | Chrome 390 px và 1280 px đạt với checkpoint thật. Đã thử gọi tầng đối chiếu độc lập, phát hiện 21 mốc, chiếu, xem lưới và kết quả, lưu và nạp lại JSON. Yêu cầu thiếu token bị từ chối. |
| Media và dữ liệu hiện hữu | Xác minh SHA-256 của 144 ảnh pilot và bộ 20 ảnh hồi quy. `db.sqlite3` của checkout có cùng SHA-256 trước và sau kiểm thử. |

Kiểm thử hồi quy dùng `config.settings_test`. Các thay đổi SQL cục bộ có sẵn nằm ngoài snapshot và có thể cần một lượt kiểm thử riêng khi chúng được chốt. Báo cáo nghiệm thu nhận diện và dữ liệu thí điểm nằm trong [báo cáo nghiên cứu](CV_RESEARCH_REPORT.md) và [kết quả máy đọc](EXPERIMENT_RESULTS.json).

```powershell
$env:PYTHONUTF8 = '1'
$env:KMG_TEST_DB_ENGINE = 'sqlite'
python manage.py test --settings=config.settings_test --noinput
python manage.py evaluate_ai --with-migrate --settings=config.settings_test
python deployment/music_coach_qa/check_databases.py mysql --mysqld 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe'
```

Runner MySQL dựng một instance tạm trên loopback. Lượt 312 ca dùng cùng môi trường cách ly với các nhãn `aiassist accounts music_coach_data core.test_importers_and_migration core.test_mysql_migration_matrix core.test_phase7_mysql_readiness core.test_security_phase1 core.test_security_phase2`.
