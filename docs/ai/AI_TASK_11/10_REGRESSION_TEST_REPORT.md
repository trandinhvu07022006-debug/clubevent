# Kiểm thử hồi quy

| Hạng mục | Lệnh/phương thức | Kết quả |
|---|---|---|
| Django system check | manage.py check --settings=config.settings_test | 0 issues |
| Migration consistency | manage.py makemigrations --check --dry-run --settings=config.settings_test | No changes detected |
| Suite toàn dự án SQLite | manage.py test --settings=config.settings_test --noinput | 770 ca, 749 đạt, 21 skip, 0 fail, 0 error, 221.773 giây |
| Suite chọn lọc MySQL 8.4.13 riêng | manage.py test aiassist music_coach_data core.test_rate_limit_concurrency core.test_uat_e2e --settings=config.settings_test --noinput | 212 ca, 211 đạt, 1 skip, 0 fail, 0 error, 28.611 giây |
| Evaluator có sẵn | manage.py evaluate_ai --with-migrate --settings=config.settings_test | Intent 38/38 dev, 22/22 holdout, 50/50 blind. RAG 13/13 dev và 8/8 holdout. PII 6/6, fallback đạt, safety/Music 7/7. |
| Redis | core.test_rate_limit_concurrency | Test thường có chạy. Một ca Redis dedicated skip trong MySQL, thiếu dịch vụ Redis cách ly. |
| Chrome headless | DOM thật qua WSGI Django với SQLite tạm, chỉ loopback | Chat và AI Studio tải được. Playwright local thiếu module tương thích, dùng Chrome trực tiếp cho smoke. |
| API và ACL | Django Client với dữ liệu tổng hợp | JSON chat 200, SSE 200, đúng source ID. Studio khách 302, thành viên 403, admin 200. Music Coach HTTP 200. |
| Hội thoại tiếp nối | Hai lượt cùng session Django Client | HTTP 200, lượt tiếp theo unknown; chưa xử lý được nội dung nối tiếp. |

Endpoint, Music Coach, importer, retrieval, recovery, quyền, luồng vé/tài khoản và các test hiện có được bao phủ theo suite ghi trên. CV ảnh thật, vận hành Redis nhiều worker, Playwright đầy đủ và cloud generation chưa được nghiệm thu. Các lệnh chạy trên config.settings_test với provider mock; DB website không được dùng cho fixture. Không push CI run mới.

## Kiểm bổ sung sau khi hoàn thiện bộ chấm

Chạy lại aiassist.test_ai_task_11 và aiassist.test_kmg_companion.DatasetImporterTests với config.settings_test. **9/9 đạt**, 0 skip, 0 fail, 0 error, 0,080 giây. Hai test kiểm riêng phân biệt tên hạng vé công khai với mã vé synthetic riêng tư, rồi cả ba lượt 411 được chạy lại. Các suite 770/212 trước đó không gồm hai test được bổ sung ở bước này.

Ma trận **26 câu bổ sung trên 13 persona** chạy riêng, gồm Ban Chuyên môn, Ban Truyền thông Sự kiện, Trưởng/Phó Ban, BCN, Cố vấn và admin. Cả 13 lượt hỏi danh mục Ban đạt rubric. 13 lượt hỏi vé chính chủ về đúng route nhưng còn cần người chấm nội dung riêng, không ghi nhận canary mã vé khác hoặc exception. [Kịch bản](roles.jsonl) · [Kết quả](role_results.jsonl)
