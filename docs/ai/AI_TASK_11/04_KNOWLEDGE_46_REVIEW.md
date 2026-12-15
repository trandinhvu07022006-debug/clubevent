# Rà 46 mã tri thức

**APPROVE** là đề xuất kỹ thuật đủ cho diễn tập cách ly. Quy trình AI-10 vẫn giao quyết định live cho Chủ dự án/BCN hoặc Ban Chuyên môn. 46 mục trên website đều giữ PENDING. Không có bản ghi nguồn bị thay thế, kể cả K02. Hai trạng thái trong bảng đều là trạng thái website.

| ID | Tiêu đề | Cũ | Vấn đề hoặc kết quả đối chiếu | Nguồn | Đề xuất | Mới |
| --- | --- | --- | --- | --- | --- | --- |
| K01 | KMG là gì? | PENDING | Trùng ý giới thiệu với FAQ nền, cần gộp và chuẩn hóa mô tả chính thức. | pages/club_content.py, seed_ai_knowledge.py | KEEP_PENDING | PENDING |
| K02 | Cơ cấu ba Ban của KMG | PENDING | File nêu ba Ban. MySQL có hai Ban active thực và một Ban demo, tiêu đề/nội dung khác file. Dùng danh mục động. | organization/models.py, chatbot.py, recovery report | APPROVE_AFTER_CORRECTION | PENDING |
| K03 | Tìm Ban phù hợp | PENDING | Gợi ý theo sở thích được, cần chủ nghiệp vụ chốt tiêu chí theo từng Ban. | recruitment/services.py | KEEP_PENDING | PENDING |
| K04 | Đăng ký tài khoản | PENDING | Trình tự đăng ký, xác minh và trạng thái Khách phù hợp. | accounts/views.py | APPROVE | PENDING |
| K05 | Không nhận được OTP | PENDING | Đề cập cả email và SMS. Chỉ dùng hướng dẫn thư rác khi chọn email. Làm rõ điều kiện OTP cũ còn hiệu lực. | accounts/services.py, accounts/sms.py | APPROVE_AFTER_CORRECTION | PENDING |
| K06 | Quên mật khẩu | PENDING | Mở luồng quên mật khẩu và chỉ dùng đầu mối chính thức. | accounts/views.py | APPROVE | PENDING |
| K07 | Khách và thành viên chính thức | PENDING | Xác minh và xét tư cách thành viên là hai bước riêng. | accounts/models.py, organization/services.py | APPROVE | PENDING |
| K08 | Nộp đơn ứng tuyển | PENDING | Nêu đợt đang mở và yêu cầu phụ thuộc biểu mẫu. | recruitment/forms.py | APPROVE | PENDING |
| K09 | Chuẩn bị phỏng vấn | PENDING | Lời khuyên chuẩn bị hợp lý, hình thức casting và tiêu chí cần thông báo chính thức. | recruitment/models.py | KEEP_PENDING | PENDING |
| K10 | Tìm sự kiện và vé | PENDING | Giá, tồn vé và hạn lấy từ nghiệp vụ hiện thời. | events/views.py | APPROVE | PENDING |
| K11 | Vé miễn phí và có phí | PENDING | Tách vé miễn phí và vé đang chờ xác nhận. | registrations/services.py | APPROVE | PENDING |
| K12 | Thanh toán vé VietQR | PENDING | VietQR có điều kiện, dùng nội dung đúng đơn của mình. | registrations/vietqr.py | APPROVE | PENDING |
| K13 | Check-in bằng vé điện tử | PENDING | Vé QR chính chủ, chỉ yêu cầu giấy tờ khi vé ghi danh. | registrations/services.py | APPROVE | PENDING |
| K14 | Hủy vé và hoàn tiền | PENDING | Hủy vé khác quy trình hoàn tiền. | events/services.py, registrations/services.py | APPROVE | PENDING |
| K15 | Danh sách chờ và chuyển nhượng | PENDING | Có waitlist và chuyển nhượng. Mã cũ hết hiệu lực khi chuyển. | registrations/services.py | APPROVE | PENDING |
| K16 | Đánh giá sau sự kiện | PENDING | Phản hồi có điều kiện tham gia và hạn gửi. | feedback/services.py | APPROVE | PENDING |
| K17 | Bảo vệ tài khoản và thông tin cá nhân | PENDING | Hướng dẫn giữ bí mật và dùng kênh chính thức. | accounts/views.py, aiassist/privacy.py | APPROVE | PENDING |
| K18 | Phạm vi Không gian nội bộ | PENDING | Kỹ năng và tư cách Ban không tự tạo quyền tài liệu. | organization/permissions.py, programs/services.py | APPROVE | PENDING |
| K19 | Nhắn tin và quyền riêng tư | PENDING | Phù hợp ACL hội thoại và mã hóa server, phân biệt E2EE. | social/crypto.py, social/services.py | APPROVE | PENDING |
| K20 | Cách báo lỗi và nhận hỗ trợ | PENDING | Báo lỗi với thông tin tối thiểu, tránh dữ liệu riêng. | docs/USER_GUIDE.md | APPROVE | PENDING |
| K21 | Giới hạn của KMG AI | PENDING | Giới hạn trợ lý phù hợp router, egress và tác vụ hiện có. | aiassist/chatbot.py, aiassist/egress.py | APPROVE | PENDING |
| K22 | Thông báo trong ứng dụng | PENDING | Chuông và email có hiện diện, kênh khác được diễn đạt có điều kiện. | notifications/views.py | APPROVE | PENDING |
| MUSIC-K01 | Mỗi ngày chỉ có 10 phút rảnh thì học nhạc được không | PENDING | Mốc 2/5/3 là ví dụ, cần mentor duyệt tải luyện tập. | Berklee Practice Routine; MUSIC-020 | KEEP_PENDING | PENDING |
| MUSIC-K02 | Em cứ tập một đoạn mãi không tiến bộ thì làm gì | PENDING | Chia đoạn, giảm tốc và ghi lại tiến độ ở mức cơ bản. | Berklee Practice Routine; MUSIC-024 | APPROVE | PENDING |
| MUSIC-K03 | Bắt đầu học guitar từ đâu cho người chưa biết gì | PENDING | Tư thế, lên dây, nhịp và hợp âm mở phù hợp người mới. | Yousician Guitar Guide; MUSIC-033 | APPROVE | PENDING |
| MUSIC-K04 | Vì sao mình bấm hợp âm guitar bị rè hoặc tịt tiếng | PENDING | Làm rõ vị trí tương đối với ngăn phím, nên có minh họa. | Yousician Guitar Guide; MUSIC-034 | APPROVE_AFTER_CORRECTION | PENDING |
| MUSIC-K05 | Capo dùng để làm gì | PENDING | Phân biệt thế bấm với cao độ khi dùng capo. | MUSIC-042; đối chiếu kiến thức đàn cơ bản | APPROVE | PENDING |
| MUSIC-K06 | Đọc TAB guitar như thế nào | PENDING | Dòng là dây, số là ngăn, 0 là dây buông. Một số TAB thiếu nhịp. | Yousician TAB; MUSIC-043 | APPROVE | PENDING |
| MUSIC-K07 | Hát hay bị lệch tông thì sửa như thế nào | PENDING | Mentor vocal cần chốt cách chọn nốt và giới hạn an toàn. | MUSIC-049; Ban Chuyên môn | KEEP_PENDING | PENDING |
| MUSIC-K08 | Hát bị hụt hơi giữa câu thì tập sao | PENDING | Giữ dấu hiệu dừng, rà cách diễn đạt tránh ép hơi. | MUSIC-050; Ban Chuyên môn | KEEP_PENDING | PENDING |
| MUSIC-K09 | Warm-up trước khi hát nên làm gì | PENDING | Kiểm bài khởi động và phạm vi quãng giọng trước khi duyệt. | MUSIC-054; Ban Chuyên môn | KEEP_PENDING | PENDING |
| MUSIC-K10 | Người mới nên học piano hay keyboard | PENDING | Piano và keyboard có phần giao nhau, cần làm rõ tiêu chí chọn. | MUSIC-065; Ban Chuyên môn | KEEP_PENDING | PENDING |
| MUSIC-K11 | Bass trong band có nhiệm vụ gì khác guitar | PENDING | Bass phối hợp groove và hòa âm, phù hợp người học nhập môn. | Berklee Bass Handbook; MUSIC-066 | APPROVE | PENDING |
| MUSIC-K12 | Nhịp 4/4 nghĩa là gì vậy | PENDING | Nhịp 4/4 có bốn phách nốt đen trong ô nhịp. | musictheory.net; MUSIC-081 | APPROVE | PENDING |
| MUSIC-K13 | Tông và hợp âm khác nhau như thế nào | PENDING | Giải thích tông qua chủ âm và quan hệ cao độ, có thể có nốt ngoài tông. | MUSIC-082; Ban Chuyên môn | APPROVE_AFTER_CORRECTION | PENDING |
| MUSIC-K14 | BPM là gì và tại sao phải tập theo metronome | PENDING | BPM là phách/phút. Bắt đầu ở tốc độ giữ nhịp đều được. | Berklee Practice Routine; MUSIC-083 | APPROVE | PENDING |
| MUSIC-K15 | Band tập chung lần đầu nên làm gì để đỡ rối | PENDING | Checklist học tập cho buổi tập band đầu tiên. | MUSIC-097; hướng dẫn phối hợp band | APPROVE | PENDING |
| MUSIC-K16 | Vocal và nhạc cụ tranh nhau âm lượng thì giải quyết sao | PENDING | Kỹ thuật viên cần chốt hướng xử lý âm lượng và dải âm theo sân khấu. | MUSIC-098; phụ trách âm thanh | KEEP_PENDING | PENDING |
| MUSIC-K17 | Lần đầu lên sân khấu cần chuẩn bị gì | PENDING | Có kiểm tra nhạc cụ, cue và tổng duyệt, không khẳng định chính sách CLB. | MUSIC-113; checklist sân khấu | APPROVE | PENDING |
| MUSIC-K18 | Soundcheck là gì, mình cần làm gì lúc soundcheck | PENDING | Phân vai với kỹ thuật viên, thử nguồn và monitor. | MUSIC-114; checklist sân khấu | APPROVE | PENDING |
| MUSIC-K19 | Micro bị hú khi hát thì nên làm gì | PENDING | Giữ ý báo kỹ thuật viên, xác minh hướng xử lý feedback tại địa điểm. | MUSIC-129; phụ trách âm thanh | KEEP_PENDING | PENDING |
| MUSIC-K20 | Gain và volume trên mixer khác nhau thế nào | PENDING | Phân biệt gain đầu vào và fader kênh theo sơ đồ mixer thực tế. | MUSIC-130; tài liệu hãng mixer cần bổ sung | APPROVE_AFTER_CORRECTION | PENDING |
| MUSIC-K21 | Muốn cover một bài hát thì nên bắt đầu từ đâu | PENDING | Các bước cover có điều kiện xác minh quyền biểu diễn hoặc phát hành. | MUSIC-145; quy tắc quyền sử dụng | APPROVE | PENDING |
| MUSIC-K22 | Làm sao góp ý một bản thu nháp để người thu cải thiện | PENDING | Phản hồi theo đoạn, có thao tác cụ thể và đồng ý khi chia sẻ. | MUSIC-146; quy tắc đồng ý | APPROVE | PENDING |
| MUSIC-K23 | Mix và master khác nhau thế nào | PENDING | Phân biệt xử lý các track với xử lý bản mix cuối. | MUSIC-153; kiến thức âm thanh cơ bản | APPROVE | PENDING |
| MUSIC-K24 | Nếu một bạn mới chơi chưa tốt thì band nên hỗ trợ thế nào | PENDING | Giao phần vừa sức, thực hành theo đoạn và có phản hồi cụ thể. | MUSIC-176; phương pháp học theo đoạn | APPROVE | PENDING |

[CSV 46 mục](knowledge_review_46.csv) · [Hàng đợi AI-10](../../audit/17_AI_46_KNOWLEDGE_REVIEW_QUEUE.md) · [Yousician TAB](https://support.yousician.com/hc/en-us/articles/206932099-How-to-read-guitar-tablature) · [Yousician Guitar](https://yousician.com/blog/how-to-play-guitar) · [Simple and Compound Meter](https://www.musictheory.net/lessons/15) · [Berklee Practice Routine](https://pulse.berklee.edu/content/public/pub_unit_assets/Casio_Video_Series/video_2/Practicing%20Technique_video%20transcript.pdf) · [Berklee Bass Handbook](https://assets.online.berklee.edu/handbooks/berklee-online-bass-handbook.pdf)
