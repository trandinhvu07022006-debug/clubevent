# Báo cáo khôi phục dữ liệu KMG AI trên MySQL

Ngày kiểm chứng 2026-12-03. Baseline `42dc3e0d68d871fc7e7603b30d3ed51c6b43e63a`. Nhánh `fix/kmg-ai-mysql-data-recovery`.

## Môi trường và bản sao lưu

- Tiến trình Django đang phục vụ `http://127.0.0.1:8000` chạy từ checkout phát triển, dùng `config.settings` và MySQL 8.4.13 trên `127.0.0.1:3306`, schema `clubevent`. Đã đối chiếu cấu hình hiệu lực của tiến trình với tên schema, phiên bản và cổng do MySQL trả về. Phạm vi ghi dữ liệu là website phát triển local.
- MySQL cách ly chạy trên cổng `33437` với datadir và schema riêng `kmg_ai_recovery_stage`. Bản sao nhất quán ban đầu có 112 bảng InnoDB và 1.176 dòng. Đã phục hồi dump và so khớp DDL, số dòng và SHA-256 của nội dung từng bảng. Ứng dụng staging dùng cấu hình test và provider mock.
- Hoạt động đăng nhập local thay đổi ba bảng tài khoản và phiên trong lúc diễn tập. Kiểm tra trước ghi đã dừng lượt áp dụng đầu tiên. Sau đó đã sao lưu lại và khôi phục thử vào schema cách ly `kmg_ai_recovery_prewrite`. Bản sao trước lúc ghi khớp 112 bảng, 1.178 dòng và có SHA-256 `f0df6916767b78083bcf7bc5328a3ded94547672ae9993179f245dcc19f7a9e5` (306.836 byte). Bản dump nằm ngoài Git trong thư mục có ACL giới hạn, `%LOCALAPPDATA%/KMG/ai-recovery-20261203/prewrite/clubevent-before.sql`.
- SQLite nguồn được mở chỉ đọc và sao lưu bằng SQLite Backup API. Bản sao đạt `integrity_check`, có 0 lỗi `foreign_key_check`. Tệp gốc giữ nguyên SHA-256 `9040ccfbde95c10564c5d4eeb713bfc3ee1817b731df389effb6f33f17386b38`.

## Kiểm toán nguồn và schema

| Nguồn | Kết quả |
|---|---|
| SQLite phát triển `db.sqlite3` | Migration AI `0004`. Có 9 tri thức nền tảng, 8 Prompt và 13 log. Hai bảng học nhạc và các trường nguồn, phiên bản, chủ sở hữu, phê duyệt chưa tồn tại ở schema nguồn. Lịch sử Django Admin của app AI có 0 mục. |
| `test_db.sqlite3` | Migration AI `0004`. Ba bảng AI đều rỗng. |
| Git worktrees, bản bàn giao và archive trong workspace | Dataset v2, các export Gemini/OpenAI cục bộ và bằng chứng kiểm thử. Export phục vụ phát triển có nguồn gốc tạo từ lệnh xuất, thiếu các trường và bằng chứng để phục hồi thành bản ghi nghiệp vụ hoặc hội thoại gốc. Hai archive bàn giao trong workspace không chứa DB hoặc JSONL. |
| SQLite tạm và backup kiểm thử | Bản browser staging có 9 tri thức, 8 Prompt, 150 log kiểm thử và 0 hồ sơ hoặc nhật ký học nhạc. Các bản test khác chứa dữ liệu thử của importer, đánh giá AI và diễn tập migration. Dữ liệu thử được loại khỏi kế hoạch đồng bộ. |
| MySQL website trước khi ghi | AI `0001` đến `0008` đã được áp dụng. Có đủ 5 bảng và 3 FK của AI. Kiểm tra model và migration drift đạt. |

Dùng `task_key` cho Prompt, `knowledge_id` và tiêu đề chuẩn hóa cho ứng viên và tiêu đề kèm đối chiếu nội dung seed cho 9 mục nền tảng. Đối chiếu log theo thời điểm UTC, ý định, nguồn và câu hỏi, rồi kiểm bản ghi đầy đủ. Hai lượt hỏi đăng ký vé cùng nội dung có thời điểm khác nhau, nên giữ cả hai. Các nguồn xác thực không có bản ghi thuộc AI cần ánh xạ tài khoản. Số FK cần ánh xạ trong lượt này bằng 0. ID tài khoản SQLite không được sử dụng để ghép đích. Hồ sơ có chủ sở hữu trong nguồn bổ sung cần khóa nghiệp vụ được xác minh ở cả hai hệ, ví dụ mã thành viên duy nhất hoặc email chuẩn hóa đã xác minh.

## Kết quả đồng bộ

| Model | SQLite cũ | MySQL local trước → sau | Xử lý |
|---|---:|---:|---|
| `ClubKnowledge` | 9 | 0 → 55 | Seed 9 FAQ khớp toàn bộ nội dung, metadata nền, trạng thái đang dùng và dấu vết FAQ công khai trong migration `0006`. Giữ thời điểm cập nhật gốc. Nhập thêm 46 ứng viên chờ duyệt. |
| `AIPromptProfile` | 8 | 0 → 8 | Khôi phục từ SQLite theo tác vụ, gồm giọng văn, chỉ dẫn, ví dụ, trạng thái và thời điểm cập nhật. |
| `AIInteractionLog` | 13 | 7 → 10 | Giữ đủ 7 log đích. Khôi phục 3 log quy tắc có phạm vi và mẫu câu trả lời xác minh được, giữ thời điểm và phân loại nội bộ. |
| `MusicLearningProfile` | Chưa có bảng | 0 → 0 | Chưa tìm thấy bản ghi thật có provenance để phục hồi. |
| `MusicPracticeLog` | Chưa có bảng | 0 → 0 | Chưa tìm thấy bản ghi thật có provenance để phục hồi. |

9 FAQ khớp mẫu công khai của migration `0006`. Trạng thái `APPROVED` theo tương thích của migration `0008` cho 9 mục vốn đã active. SQLite cũ không có lịch sử phê duyệt theo từng mục để khôi phục. Tám Prompt đều giữ cấu hình nguồn. `suggest_tasks` là mục duy nhất khác seed hiện tại và đã được giữ theo SQLite. Bảy mục còn lại khớp seed gồm `chatbot`, `event_marketing`, `screen_application`, `postmortem`, `proposal_review`, `operations_analytics` và `social_digest`.

Mười log được giữ trong nguồn. Bốn thuộc phạm vi cá nhân hoặc các ý định có thể trả dữ liệu nội bộ theo quyền. Sáu do AI cũ sinh ra thiếu phân loại đủ tin cậy. Ba log đủ điều kiện gồm hai lượt hỏi đăng ký và một lượt hỏi tuyển thành viên. Nội dung của ba log vượt qua kiểm tra mẫu PII, họ tên đã biết, tín hiệu prompt injection và đối chiếu mẫu trả lời của luồng quy tắc.

Bản ghi hiện hữu được so sánh từng trường trước khi commit. Sau ghi, trong 112 bảng chỉ có ba bảng AI ở trên thay đổi. Cả staging và MySQL local được chạy lại, đều tạo 0 ứng viên, 0 FAQ, 0 Prompt và 0 log. Mỗi đích có 0 tiêu đề AI trùng theo chuẩn hóa và 0 FK mồ côi trên 255 ràng buộc đã kiểm tra. Hai lần chạy dùng giao dịch ghi bổ sung và giữ các bản ghi hiện có.

## Kiểm toàn vẹn dataset v2

| Tệp | Kết quả |
|---|---|
| `kmg_ai_knowledge_candidates.jsonl` | SHA-256 khớp manifest. 46 mã, 46 tiêu đề chuẩn hóa duy nhất, đủ 22 nghiệp vụ và 24 âm nhạc. |
| `kmg_ai_music_knowledge_delta.jsonl` | SHA-256 khớp manifest. 24/24 dòng bằng chính các mục con trong tập ứng viên. |
| `kmg_ai_scenario_bank.jsonl` | SHA-256 khớp manifest. 317 ID và câu hỏi chuẩn duy nhất, 94 biến thể, toàn bộ thuộc `development_scenarios`. |
| `kmg_ai_music_scenarios_delta.jsonl` | SHA-256 khớp manifest. 200/200 dòng đã có trong ngân hàng chính, 64 biến thể. Số lượng theo chủ đề và route khớp manifest. |

Hash được tính trên Git blob LF. Bản checkout Windows có CRLF và khớp byte sau khi chuẩn hóa xuống LF. Dry-run mặc định báo 46/46 hợp lệ và 0 lỗi. Mọi dòng của tệp nhập tạm được kiểm tra schema, model, liên kết nguồn và xung đột với dữ liệu đích. Hai tệp delta và ngân hàng kịch bản giữ nguyên trong tập phát triển và đánh giá. [Manifest dataset](../aiassist/datasets/v2/manifest.json)

## Đối soát 46 ứng viên

Có sẵn ở đích trước đồng bộ 0, mới nhập 46, xung đột DB 0. Lượt chạy lại nhận diện đủ 46 mục hiện hữu. K02 có một chênh lệch nội dung giữa nguồn dataset và danh mục đang dùng. Tệp nhập tạm dùng tên chính xác của hai Ban đang hoạt động chính thức và ghi Ban Kỹ thuật đang thử nghiệm theo `organization.Department`. K02 giữ trạng thái chờ Ban Chủ nhiệm duyệt, dữ liệu v2 gốc giữ nguyên.

| ID | Kết quả ở MySQL local | Trạng thái sau nhập |
|---|---|---|
| `K01` | Mới nhập | `PENDING`, inactive |
| `K02` | Mới nhập, đã đối chiếu cơ cấu Ban | `PENDING`, inactive |
| `K03` | Mới nhập | `PENDING`, inactive |
| `K04` | Mới nhập | `PENDING`, inactive |
| `K05` | Mới nhập | `PENDING`, inactive |
| `K06` | Mới nhập | `PENDING`, inactive |
| `K07` | Mới nhập | `PENDING`, inactive |
| `K08` | Mới nhập | `PENDING`, inactive |
| `K09` | Mới nhập | `PENDING`, inactive |
| `K10` | Mới nhập | `PENDING`, inactive |
| `K11` | Mới nhập | `PENDING`, inactive |
| `K12` | Mới nhập | `PENDING`, inactive |
| `K13` | Mới nhập | `PENDING`, inactive |
| `K14` | Mới nhập | `PENDING`, inactive |
| `K15` | Mới nhập | `PENDING`, inactive |
| `K16` | Mới nhập | `PENDING`, inactive |
| `K17` | Mới nhập | `PENDING`, inactive |
| `K18` | Mới nhập | `PENDING`, inactive |
| `K19` | Mới nhập | `PENDING`, inactive |
| `K20` | Mới nhập | `PENDING`, inactive |
| `K21` | Mới nhập | `PENDING`, inactive |
| `K22` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K01` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K02` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K03` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K04` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K05` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K06` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K07` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K08` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K09` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K10` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K11` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K12` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K13` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K14` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K15` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K16` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K17` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K18` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K19` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K20` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K21` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K22` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K23` | Mới nhập | `PENDING`, inactive |
| `MUSIC-K24` | Mới nhập | `PENDING`, inactive |

## Kiểm chứng AI Studio và KMG AI

- MySQL staging, `/troly/huan-luyen/` trả 302 cho khách ẩn danh, 403 cho khách đăng nhập và thành viên thường, 200 cho quản trị viên. Studio hiển thị 55 mục, 46 chờ duyệt, 9 mục đang dùng, 8 cấu hình Prompt và 6 log trong phạm vi (2 mục cần xem lại). Bốn log `PRIVATE_PII` có sẵn ở MySQL bị loại khỏi thống kê và danh sách.
- Câu hỏi giới thiệu KMG được kiểm thử với test double ở biên gọi mô hình, xác minh ngữ cảnh PUBLIC chứa đúng FAQ đã khôi phục và trả nguồn tương ứng. Provider mock mặc định cố ý dừng ở bước gọi mô hình, nên câu hỏi mở này chỉ có câu trả lời có nội dung khi test double trả kết quả từ ngữ cảnh. Tuyển thành viên, câu hỏi âm nhạc, công việc và lịch tập dùng luồng quy tắc. Khách không thấy dữ liệu canary công việc và lịch tập của thành viên. Câu trả lời riêng tư cũng không xuất hiện trong preview log.
- Kiểm tra RAG với 46 tiêu đề cho khách ẩn danh, khách đăng nhập, thành viên và quản trị. Chỉ tri thức đã duyệt và đúng visibility được truy xuất. Mục canary PENDING dù bật cờ active vẫn bị loại. Dữ liệu thử được rollback trên staging. Luồng kiểm chứng không gọi Cloud.
- Website local sau đồng bộ trả 200 cho `/health/` và `/troly/`, 302 cho khách ẩn danh ở AI Studio. Ảnh chụp từ AI Studio qua trình duyệt trên staging MySQL dùng tài khoản tổng hợp và che nội dung Prompt, câu hỏi và preview.
- Importer được vá để bảo toàn mục đã phê duyệt ngay cả khi thiếu cờ chỉnh sửa của quản trị viên, bỏ qua dòng không thay đổi và dừng cả lượt khi tệp có lỗi. Đã thêm hồi quy cho các trường hợp này. Workflow CI nhận sự kiện push của nhánh bàn giao. [Importer](../aiassist/management/commands/import_ai_dataset.py) · [Test](../aiassist/test_kmg_companion.py) · [CI nhánh](https://github.com/trandinhvu07022006-debug/clubevent/actions?query=branch%3Afix%2Fkmg-ai-mysql-data-recovery)
- `manage.py check`, kiểm tra migration drift và `evaluate_ai` đều đạt trên cấu hình kiểm thử. Hồi quy AI đạt 167/167 trên SQLite và 167/167 trên MySQL 8.4.13. Suite đầy đủ trước bản vá trên SQLite đạt 779 test với 37 skip. Kết quả suite đầy đủ của commit bàn giao, gồm MySQL + Redis, được theo dõi trên GitHub Actions.

Phạm vi phát hành vẫn là dữ liệu local và nhánh phục hồi. Không chạy migration trên cơ sở dữ liệu hiện hữu, không chạy pipeline hoặc fine-tuning, không tải dữ liệu lên Cloud, không merge và không thực thi trên production.
