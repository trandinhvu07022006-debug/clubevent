# Tài liệu kỹ thuật KMG WEB V8

Mô tả hệ thống đúng như mã nguồn ở nhánh `feature/kmg-v8-system-consolidation`. Phần nào chưa làm hoặc chưa kiểm được thì ghi rõ, danh sách đầy đủ ở [V8_BLOCKERS.md](../V8_BLOCKERS.md).

| Cần biết | Đọc |
|---|---|
| Hệ thống gồm những phần nào | [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md), [COMPONENT_DIAGRAM.md](COMPONENT_DIAGRAM.md) |
| Chạy ở đâu, cổng nào | [DEPLOYMENT_ARCHITECTURE.md](DEPLOYMENT_ARCHITECTURE.md), [DEPLOYMENT_DIAGRAM.md](DEPLOYMENT_DIAGRAM.md) |
| Ai dùng, ai được làm gì | [ACTOR_CATALOG.md](ACTOR_CATALOG.md), [PERMISSION_MATRIX.xlsx](PERMISSION_MATRIX.xlsx) |
| Quy tắc nghiệp vụ và con số | [BUSINESS_RULES.md](BUSINESS_RULES.md) |
| Chức năng theo use case | [USE_CASE_OVERVIEW.md](USE_CASE_OVERVIEW.md), [USE_CASE_DETAIL.md](USE_CASE_DETAIL.md) |
| Luồng xử lý | [ACTIVITY_DIAGRAMS.md](ACTIVITY_DIAGRAMS.md), [SEQUENCE_DIAGRAMS.md](SEQUENCE_DIAGRAMS.md), [STATE_DIAGRAMS.md](STATE_DIAGRAMS.md) |
| Dữ liệu | [DATABASE_ERD.md](DATABASE_ERD.md), [CLASS_DIAGRAMS.md](CLASS_DIAGRAMS.md), [DATA_DICTIONARY.md](DATA_DICTIONARY.md) |
| Lược đồ SQL, truy vấn bảng theo dõi quỹ | [docs/sql](../sql/README.md) |
| Đường dẫn và API | [API_CATALOG.md](API_CATALOG.md) |
| KMG AI, Music Coach | [AI_ARCHITECTURE.md](AI_ARCHITECTURE.md), [MUSIC_COACH_ARCHITECTURE.md](MUSIC_COACH_ARCHITECTURE.md) |
| Sao lưu, phát hành, quay lui | [BACKUP_RESTORE_GUIDE.md](BACKUP_RESTORE_GUIDE.md), [RELEASE_AND_ROLLBACK_GUIDE.md](RELEASE_AND_ROLLBACK_GUIDE.md) |
| Trình diễn đồ án | [demo/](demo/) |

Bốn tài liệu `DATA_DICTIONARY`, `DATABASE_ERD`, `CLASS_DIAGRAMS`, `API_CATALOG` và bảng quyền Excel do `deployment/v800/docgen.py` sinh ra từ mã nguồn. Sửa mã rồi chạy lại, không sửa tay.

Mã nguồn sơ đồ là PlantUML trong `uml/`, bản vẽ SVG trong `uml/svg/`. Vẽ lại:

```
cd docs/v800/uml
java -Dfile.encoding=UTF-8 -jar plantuml.jar -charset UTF-8 -tsvg -o svg "*.puml"
```
