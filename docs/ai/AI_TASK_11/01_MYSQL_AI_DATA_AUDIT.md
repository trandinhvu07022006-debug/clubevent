# Kiểm toán MySQL và dữ liệu AI

Website local phục vụ tại **127.0.0.1:8000**, Django PID 18240 chạy manage.py runserver từ checkout phát triển D:/clubevent/clubevent. Đối chiếu command line, cấu hình Django cùng checkout, metadata MySQL do connection trả về, bàn giao trước và HTTP /health/ **200**. Engine MySQL **8.4.13**, schema **clubevent**, port 3306, **utf8mb4 / utf8mb4_0900_ai_ci**, profile dev. Launcher dùng config.settings mặc định. Tiến trình preview UI trên loopback khác dùng SQLite tạm. Không tìm thấy fallback SQLite trong cấu hình kết nối của website vừa xác minh.

DB có 112 bảng InnoDB. App aiassist có 5 bảng và 3 FK, áp dụng migration 0001–0008. Website chưa có bảng của app music_coach_data trong lượt kiểm kê, mặc dù có app trong mã. Hai model học nhạc của aiassist tồn tại và đang rỗng. Cache hiệu lực là **LocMemCache**. Redis dedicated không được quan sát trên cổng mặc định. Test dùng config.settings_test với SQLite tạm hoặc MySQL instance riêng. Staging và production ngoài phạm vi đã kết nối.

| Nhóm | Lịch sử Recovery 03/12 | Hiện tại | Chênh | Giải thích và hành động |
| --- | --- | --- | --- | --- |
| ClubKnowledge | 55 | 55 | 0 | Có 9 FAQ nền, 46 ứng viên có mã. |
| Approved và active | 9 | 9 | 0 | 9/9 FAQ tìm được theo tiêu đề. |
| Pending và inactive | 46 | 46 | 0 | 46/46 có mã theo v2. |
| AIPromptProfile | 8 | 8 | 0 | Kiểm đếm, giữ nguyên nội dung cục bộ. |
| AIInteractionLog | 10 | 12 | +2 | Số bản ghi hiện tại tăng. Chưa phân định provenance của từng log mới. |
| MusicLearningProfile / MusicPracticeLog | 0 / 0 | 0 / 0 | 0 | Chưa thấy nguồn bản ghi thật để phục hồi. |
| Knowledge K02 | Khôi phục đã sửa theo local | title và content khác file | 2 trường | MySQL có 2 Ban active không phải demo và 1 Ban active demo. Không ghi đè. |

**Chất lượng dữ liệu.** 55 PUBLIC, 0 INTERNAL, 0 CONFIDENTIAL. Có 9 approved/active, 46 pending/inactive, 0 archived và 0 effective_date trong tương lai. Schema hiện không có enum REJECTED. Có 9 FAQ thiếu knowledge_id và metadata nguồn, 0 trùng ID, 0 trùng tiêu đề chuẩn hóa, 0 nội dung rỗng, 0 category/visibility không hợp lệ, 0 mục admin edit, 0 approved/inactive và 0 pending/active. 45/46 ứng viên khớp các trường dữ liệu đã đối chiếu với file; K02 khác có chủ đích. Không có vector/embedding records trong app đã kiểm.

Hội thoại nằm trong Django session, feedback là trường của AIInteractionLog. Chỉ kiểm số liệu tổng hợp theo phân loại. Không xuất nội dung session/log. SQLite cũ mở read-only có 9 tri thức, 8 Prompt, 13 log. Recovery trước chỉ chuyển ba log có provenance phù hợp. Hai kho log khác nhau nên số lượng chưa chứng minh sự mất dữ liệu do chuyển DB. [Mã nguồn model](../../../aiassist/models.py) · [Bàn giao lịch sử](../../AI_DEVELOPMENT_STATE.md)

## Nhánh đối chiếu

Mốc mã website là feature/music-coach-integration tại 69155f9, có thay đổi cục bộ ở tài liệu/công cụ SQL và template tài chính. Nhánh nghiệm thu lấy đúng HEAD đã commit và giữ nguyên các thay đổi đang làm ở checkout đó. Mốc Experiences khác có commit mới hơn về giao diện. Giữ các branch độc lập và chỉ chuyển đúng phần vá importer/test từ nhánh recovery.

| Ref | SHA rút gọn | Commit riêng của ref / riêng của HEAD website |
|---|---|---|
| main | 315535c | 0 / 36 |
| docs/kmg-feature-freeze | 42dc3e0 | 27 / 4 |
| feature/mysql-production-readiness | a2b12f8 | 0 / 4 |
| feature/sql-task-06-final-integration | 7922824 | 25 / 4 |
| fix/kmg-ai-mysql-data-recovery | cd06ad4 | 28 / 4 |
| feature/kmg-ai-v2 | 57ad934 | 0 / 32 |
| feature/kmg-ai-staging-verification | b4c4507 | 10 / 4 |
| feature/kmg-experience-3.0 | 4bdd04c | 10 / 0 |
| feature/kmg-synthetic-dataset-evaluation | 98bc2f0 | 4 / 0 |

Đối chiếu read-only lần cuối cho thấy nguyên trạng của aggregates, migrations và metadata 46 bản ghi. Không kết luận về thay đổi ngoài các chỉ số quan sát.
