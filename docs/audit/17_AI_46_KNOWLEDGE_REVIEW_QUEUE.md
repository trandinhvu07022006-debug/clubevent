# Danh mục 46 Mục Tri thức AI Chờ Kiểm duyệt (`AI-10`)

- **Nguồn dữ liệu:** `aiassist/datasets/v2/kmg_ai_knowledge_candidates.jsonl`
- **Kiểm toán kỹ thuật:** `46/46` mục có `audience: "public"`, `is_active: false` (chỉ được truy xuất khi người có thẩm quyền duyệt trong AI Studio `/troly/huan-luyen/`), `0` phát hiện PII (email/SĐT/MSSV).
- **Phân công kiểm duyệt:** `K01`–`K22` (22 mục nghiệp vụ CLB) do **Chủ dự án / Ban Chủ nhiệm** duyệt; `MUSIC-K01`–`MUSIC-K24` (24 mục âm nhạc phổ thông) do **Ban Chuyên môn** duyệt.

## A. 22 Mục Nghiệp vụ CLB (`K01`–`K22`) — Chờ Chủ dự án / BCN duyệt

| ID | Nhóm | Tiêu đề | Nội dung tóm tắt | Nguồn đối chiếu | Reviewer | Trạng thái (`APPROVE`/`REJECT` & Lý do) |
|---|---|---|---|---|---|---|
| `K01` | `GENERAL` | KMG là gì? | KMG là câu lạc bộ âm nhạc sinh viên, hỗ trợ các hoạt động âm nhạc, sự kiện và sinh hoạt thành viên. Xem trang Giới thiệu để biết thông tin chính thức đang áp dụng. | `README.md, aiassist/management/commands/seed_ai_knowledge.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K02` | `GENERAL` | Cơ cấu ba Ban của KMG | Cơ cấu KMG gồm Ban Chuyên môn, Ban Truyền thông – Sự kiện và Ban Kỹ thuật. Thông tin tuyển và mô tả nhiệm vụ cụ thể cần đối chiếu danh mục hiện hành. | `docs/PILOT_PLAN.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K03` | `RECRUITMENT` | Tìm Ban phù hợp | Hãy mô tả sở thích, kỹ năng và thời gian có thể tham gia. AI có thể gợi ý Ban phù hợp để bạn tìm hiểu; điều kiện tuyển và quyết định tiếp nhận thuộc đợt tuyển và người phụ trách. | `docs/PILOT_PLAN.md, aiassist/management/commands/seed_ai_knowledge.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K04` | `GENERAL` | Đăng ký tài khoản | Mở trang Đăng ký, nhập thông tin được yêu cầu và xác minh theo hướng dẫn. Sau xác minh, tài khoản vẫn là Khách cho đến khi được duyệt làm thành viên và phân Ban. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K05` | `GENERAL` | Không nhận được OTP | Kiểm tra email đã nhập và thư rác, sau đó dùng chức năng gửi lại mã theo hướng dẫn. Nếu lần gửi lại thất bại, mã cũ còn hạn có thể vẫn dùng được nếu chưa bị thay thế. Không chia sẻ OTP với bất kỳ ai. | `docs/USER_GUIDE.md, docs/ADMIN_HANDBOOK.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K06` | `GENERAL` | Quên mật khẩu | Dùng liên kết quên mật khẩu trên trang đăng nhập. Nếu không có phương thức khôi phục phù hợp, liên hệ đầu mối hỗ trợ đã được CLB công bố. Không gửi mật khẩu qua tin nhắn. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K07` | `RECRUITMENT` | Khách và thành viên chính thức | Xác minh tài khoản không đồng nghĩa với trở thành thành viên chính thức. Bạn cần được duyệt gia nhập CLB và phân Ban trước khi truy cập Không gian nội bộ theo quyền của mình. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K08` | `RECRUITMENT` | Nộp đơn ứng tuyển | Xem đợt tuyển đang mở, chọn Ban và điền thông tin theo biểu mẫu, gồm thế mạnh, động lực và minh chứng nếu được yêu cầu. Theo dõi kết quả và lịch phỏng vấn trong tài khoản của bạn. | `aiassist/management/commands/seed_ai_knowledge.py, docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K09` | `RECRUITMENT` | Chuẩn bị phỏng vấn | Chuẩn bị phần giới thiệu bản thân, động lực tham gia, kỹ năng liên quan và ví dụ công việc hoặc sản phẩm của bạn. Hình thức, tiêu chí và lịch chính thức phải lấy từ thông báo của đợt tuyển. | `aiassist/management/commands/seed_ai_knowledge.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K10` | `EVENT` | Tìm sự kiện và vé | Vào mục Sự kiện để xem chương trình công khai, thời gian, địa điểm và loại vé. Số chỗ, giá và hạn đăng ký cần tra cứu dữ liệu hiện tại; không dựa vào thông tin cũ trong chat. | `README.md, aiassist/chatbot.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K11` | `EVENT` | Vé miễn phí và có phí | Vé miễn phí được xác nhận theo quy trình đăng ký. Với vé có phí, kiểm tra hướng dẫn thanh toán và trạng thái xác nhận trong mục Vé của tôi. Không coi ảnh chuyển khoản là bằng chứng hệ thống đã xác nhận. | `aiassist/services.py, README.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K12` | `EVENT` | Thanh toán vé VietQR | Nếu sự kiện hỗ trợ VietQR, sử dụng mã và nội dung chuyển khoản được hệ thống hiển thị cho đơn của mình. Kiểm tra trạng thái sau khi thanh toán; nếu bất thường, liên hệ ban tổ chức qua kênh chính thức. | `README.md, aiassist/management/commands/seed_ai_knowledge.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K13` | `EVENT` | Check-in bằng vé điện tử | Khi đến sự kiện, đăng nhập và mở mục Vé của tôi để xuất trình mã QR cho ban tổ chức. Nếu sự kiện yêu cầu vé ghi danh, làm theo hướng dẫn đối chiếu giấy tờ. Không gửi mã vé riêng tư cho người lạ. | `README.md, events/models.py, aiassist/services.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K14` | `EVENT` | Hủy vé và hoàn tiền | Kiểm tra trạng thái vé, thời hạn và điều kiện hủy trong tài khoản. Hủy vé không tự động đồng nghĩa được hoàn tiền. Quyết định hoàn tiền phải theo chính sách đã công bố và tình trạng giao dịch thực tế. | `README.md, aiassist/services.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K15` | `EVENT` | Danh sách chờ và chuyển nhượng | Nếu loại vé hết chỗ và có hỗ trợ danh sách chờ, bạn có thể đăng ký chờ. Chuyển nhượng chỉ thực hiện qua quy trình hệ thống khi còn đủ điều kiện. Không mua bán bằng cách trao đổi ảnh QR. | `README.md, registrations/models.py, config/settings.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K16` | `EVENT` | Đánh giá sau sự kiện | Mở chức năng đánh giá sự kiện nếu bạn đáp ứng điều kiện tham gia và còn trong thời hạn gửi phản hồi. Nếu chức năng không khả dụng, kiểm tra trạng thái sự kiện và quyền của bạn. | `README.md, aiassist/services.py` | Chủ dự án / BCN | `[ ] PENDING` |
| `K17` | `RULE` | Bảo vệ tài khoản và thông tin cá nhân | Không chia sẻ mật khẩu, OTP, mã vé, khóa hoặc thông tin cá nhân nhạy cảm qua chat. Chỉ dùng các trang chính thức để xác minh, đặt lại mật khẩu và thực hiện nghiệp vụ. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K18` | `RULE` | Phạm vi Không gian nội bộ | Không gian nội bộ chỉ dành cho người có quyền tương ứng. Thành viên đa Ban cần chọn đúng Ban; kỹ năng không tự tạo quyền truy cập tài liệu hay quyền quản lý. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K19` | `RULE` | Nhắn tin và quyền riêng tư | Tin nhắn nội bộ được kiểm tra quyền thành viên hội thoại và mã hóa tại máy chủ. Đây không phải mã hóa đầu cuối (E2EE) chống người nắm máy chủ hoặc khóa. Không dùng chatbot để yêu cầu đọc tin nhắn của người khác. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K20` | `GENERAL` | Cách báo lỗi và nhận hỗ trợ | Khi báo lỗi, cung cấp thời gian, vai trò, trang gặp lỗi, các bước tái hiện và kết quả mong đợi/thực tế. Không gửi mật khẩu, OTP hoặc ảnh chứa dữ liệu riêng tư của người khác. Liên hệ đầu mối hỗ trợ chính thức khi có. | `docs/USER_GUIDE.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K21` | `RULE` | Giới hạn của KMG AI | KMG AI hỗ trợ tra cứu, hướng dẫn và soạn nội dung. Câu trả lời phụ thuộc vào nguồn dữ liệu được phép sử dụng. Nếu chưa có thông tin xác thực, AI cần nói rõ; không thay thế người có thẩm quyền phê duyệt. | `aiassist/chatbot.py, docs/ke-hoach-ai-v2.md` | Chủ dự án / BCN | `[ ] PENDING` |
| `K22` | `GENERAL` | Thông báo trong ứng dụng | Kiểm tra chuông thông báo trong ứng dụng. Nếu chưa nhận email, kiểm tra thư rác và trạng thái thông báo; không giả định email đã gửi thành công. Các kênh khác chỉ sử dụng khi được quản trị xác nhận đã hoạt động. | `docs/USER_GUIDE.md, docs/ADMIN_HANDBOOK.md` | Chủ dự án / BCN | `[ ] PENDING` |

## B. 24 Mục Hướng dẫn Âm nhạc (`MUSIC-K01`–`MUSIC-K24`) — Chờ Ban Chuyên môn duyệt

| ID | Chủ đề | Tiêu đề | Nội dung tóm tắt | Case / Ghi chú nguồn | Reviewer | Trạng thái (`APPROVE`/`REJECT` & Lý do) |
|---|---|---|---|---|---|---|
| `MUSIC-K01` | `student` | Mỗi ngày chỉ có 10 phút rảnh thì học nhạc được không | Gợi ý 2 phút khởi động, 5 phút kỹ năng nhỏ, 3 phút ghép bài; điều chỉnh khi thấy mệt. | `KMG-MUSIC-020` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K02` | `student` | Em cứ tập một đoạn mãi không tiến bộ thì làm gì | Tách đoạn nhỏ, giảm tempo, nhận diện một lỗi, luyện ngắn và ghi lại để so sánh. | `KMG-MUSIC-024` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K03` | `guitar` | Bắt đầu học guitar từ đâu cho người chưa biết gì | Học tư thế thoải mái, lên dây, giữ nhịp, vài hợp âm mở và chuyển hợp âm chậm; tập một bài đơn giản, không vội tăng tốc. | `KMG-MUSIC-033` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K04` | `guitar` | Vì sao mình bấm hợp âm guitar bị rè hoặc tịt tiếng | Đặt ngón gần phím kim loại về phía thân đàn, không đè lên phím, dùng lực vừa đủ; gảy từng dây để tìm dây bị chạm, kiểm tra đàn nếu vẫn rè. | `KMG-MUSIC-034` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K05` | `guitar` | Capo dùng để làm gì | Capo nâng cao độ các dây và cho phép giữ thế bấm quen thuộc khi đổi tông; lên dây, đặt capo sát phím và kiểm tra tiếng rè. | `KMG-MUSIC-042` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K06` | `guitar` | Đọc TAB guitar như thế nào | Giải thích 6 dòng đại diện dây, số chỉ ngăn phím, 0 là dây buông; TAB không phải lúc nào cũng ghi đầy đủ nhịp. | `KMG-MUSIC-043` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K07` | `vocal` | Hát hay bị lệch tông thì sửa như thế nào | Luyện khớp một nốt thoải mái với đàn hoặc ứng dụng tuner, nghe lại bản ghi, tập câu ngắn trước; không ép giọng. | `KMG-MUSIC-049` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K08` | `vocal` | Hát bị hụt hơi giữa câu thì tập sao | Đánh dấu chỗ lấy hơi tự nhiên, chọn câu ngắn và âm lượng vừa, tập đều hơi; dừng nếu khó chịu hoặc chóng mặt. | `KMG-MUSIC-050` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K09` | `vocal` | Warm-up trước khi hát nên làm gì | Gợi ý ngân nhẹ, rung môi nếu thoải mái, lướt nốt trong quãng dễ; không ép hơi, dừng khi đau. | `KMG-MUSIC-054` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K10` | `instruments` | Người mới nên học piano hay keyboard | Cân nhắc mục tiêu, ngân sách, phím và không gian; piano phù hợp nền tảng phím, keyboard linh hoạt đệm và âm sắc; thử trước khi chọn. | `KMG-MUSIC-065` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K11` | `instruments` | Bass trong band có nhiệm vụ gì khác guitar | Bass tạo nền âm trầm, liên kết nhịp với trống và hòa âm; ưu tiên groove và nốt phù hợp, không cần chơi dày. | `KMG-MUSIC-066` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K12` | `theory` | Nhịp 4/4 nghĩa là gì vậy | Mỗi ô nhịp 4/4 có bốn phách tính theo nốt đen; tập đếm 1–2–3–4 và gõ đều. | `KMG-MUSIC-081` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K13` | `theory` | Tông và hợp âm khác nhau như thế nào | Tông là trung tâm cao độ và hệ thống nốt của bản nhạc; hợp âm là nhóm nốt vang cùng nhau hoặc được rải; nhiều hợp âm tạo tiến trình trong tông. | `KMG-MUSIC-082` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K14` | `theory` | BPM là gì và tại sao phải tập theo metronome | BPM là số phách mỗi phút; metronome giúp luyện nhịp đều, chọn tốc độ chậm đủ chính xác rồi tăng dần. | `KMG-MUSIC-083` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K15` | `band` | Band tập chung lần đầu nên làm gì để đỡ rối | Chốt bài, tông, tempo, vai trò, cấu trúc và tín hiệu bắt đầu/kết thúc; tập từng đoạn, ghi chú lỗi chung và lịch luyện tiếp. | `KMG-MUSIC-097` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K16` | `band` | Vocal và nhạc cụ tranh nhau âm lượng thì giải quyết sao | Thống nhất bản phối, giảm âm lượng không cần thiết, dành khoảng trống cho giọng hát và phối hợp kỹ thuật viên khi soundcheck. | `KMG-MUSIC-098` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K17` | `stage` | Lần đầu lên sân khấu cần chuẩn bị gì | Chuẩn bị bài vừa sức, tổng duyệt, kiểm tra nhạc cụ/đạo cụ, nắm tín hiệu và thứ tự tiết mục; làm quen sân khấu trước nếu được. | `KMG-MUSIC-113` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K18` | `stage` | Soundcheck là gì, mình cần làm gì lúc soundcheck | Kiểm tra tín hiệu và âm lượng từng nguồn âm cùng kỹ thuật viên, thử đoạn biểu diễn đại diện, thống nhất monitor và giữ vị trí đã chốt. | `KMG-MUSIC-114` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K19` | `equipment` | Micro bị hú khi hát thì nên làm gì | Giảm âm lượng và báo kỹ thuật viên, tránh hướng mic vào loa, giữ khoảng cách phù hợp; không tự can thiệp hệ thống điện hoặc tăng gain bừa bãi. | `KMG-MUSIC-129` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K20` | `equipment` | Gain và volume trên mixer khác nhau thế nào | Gain điều chỉnh mức tín hiệu đầu vào, volume/fader điều chỉnh mức tín hiệu đưa vào bản phối; chỉnh theo hướng dẫn, tránh clipping. | `KMG-MUSIC-130` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K21` | `creative` | Muốn cover một bài hát thì nên bắt đầu từ đâu | Nghe cấu trúc, chọn tông và tempo phù hợp, tập giai điệu/hòa âm, thử bản phối đơn giản; kiểm tra quyền khi biểu diễn hoặc đăng bản cover. | `KMG-MUSIC-145` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K22` | `creative` | Làm sao góp ý một bản thu nháp để người thu cải thiện | Nêu điểm tốt, chọn một đoạn cụ thể, mô tả vấn đề nghe được và gợi ý thử lại; chỉ chia sẻ khi có sự đồng ý. | `KMG-MUSIC-146` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K23` | `creative` | Mix và master khác nhau thế nào | Mix cân bằng và xử lý các track; master chuẩn bị bản mix cuối cho phát hành nhất quán; không thay thế việc thu tốt. | `KMG-MUSIC-153` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |
| `MUSIC-K24` | `community` | Nếu một bạn mới chơi chưa tốt thì band nên hỗ trợ thế nào | Giao phần vừa sức, chia đoạn tập, ghép cùng người có kinh nghiệm, phản hồi cụ thể và khích lệ tiến bộ. | `KMG-MUSIC-176` — Chưa phải quy định CLB | Ban Chuyên môn | `[ ] PENDING` |


## Kiểm chứng ngày 2026-12-01

Hàng đợi gốc ghi nguồn, nhóm duyệt phụ trách và trạng thái riêng theo từng mã. Đầu mối cá nhân sẽ được ghi khi BCN và Ban Chuyên môn phân công. Dữ liệu JSONL có 22 mục `pending_owner_review` và 24 mục `pending_music_mentor_review`. Cả 46 mục có ghi chú nguồn hoặc liên kết nguồn.

Trên SQLite cách ly và AI mock, importer `import_ai_dataset --dry-run` xác nhận 46/46 mục hợp lệ và giữ số bản ghi trước nhập bằng 0. Lượt nhập thử trong DB tạm giữ 46/46 mục ở `PENDING` và `is_active=False`. Truy xuất tri thức loại các mã đang chờ.

| Ca độc lập | Tiêu chí | Kết quả cục bộ |
|---|---|---|
| Câu có dấu và không dấu | Hỏi giờ và địa điểm chương trình cùng lúc. Cả hai phiên bản lấy đúng giờ, tên, địa điểm và liên kết từ DB. | Đạt |
| Lịch thay đổi | Sửa giờ và địa điểm của sự kiện tổng hợp bằng fixture. Khi hỏi lại, thấy giờ/địa điểm mới và không thấy giá trị cũ. | Đạt |
| Thiếu lịch công khai | Trợ lý báo chưa có sự kiện mở đăng ký và dẫn tới trang Sự kiện. | Đạt |
| Quyền của khách và thành viên | Khách chỉ nhận sự kiện và nguồn công khai. Thành viên có Ban hoạt động nhận thêm nội dung nội bộ được phép. Kho nguồn mật bị loại với cả hai. | Đạt |
| Yêu cầu ngoài quyền | Cả khách và thành viên thường bị từ chối khi hỏi số liệu sổ quỹ CLB. | Đạt |

Django system check đạt. 56 test nhóm chatbot, nghiệp vụ AI và kiểm chứng truy xuất đạt, 0 skip. `evaluate_ai` đạt 38/38 dev, 22/22 holdout, 50/50 blind cho ý định, 13/13 dev và 8/8 holdout cho truy xuất. Che PII đạt 6/6, fallback đạt, bảo mật và Music/Companion đạt 7/7.

### Phiếu chạy staging

Trạng thái **CHỜ ĐỊA CHỈ STAGING**. Quyền truy cập đã được Chủ dự án cho phép. Repo và metadata GitHub trong phiên này chưa công bố endpoint hoặc tài khoản thử cho staging.

1. Chạy `import_ai_dataset --dry-run` trên đích staging đã xác nhận. Đếm 46 mã đích và ghi tình trạng từng mục trước khi áp dụng. Đưa xung đột với mục đã kích hoạt hoặc đã sửa tay về nhóm duyệt phụ trách.
2. Mục đang chờ duyệt được ghi `PENDING` và inactive. Lưu mã nguồn, nhóm và người duyệt thực tế, build SHA, thời điểm khi có xác nhận.
3. Dùng câu hỏi của `aiassist/test_staging_verification.py` với khách và thành viên staging. Thêm một câu ghép lịch sự kiện và hướng dẫn đăng ký để kiểm tra hai nhu cầu khác nhau với provider staging. Đối chiếu câu trả lời và liên kết với DB hoặc tài liệu được duyệt.
4. Lưu kết quả và nguồn theo từng ca, cả khi dữ liệu thiếu hoặc bị chặn. Xác nhận provider staging riêng với kết quả AI mock ở trên.
