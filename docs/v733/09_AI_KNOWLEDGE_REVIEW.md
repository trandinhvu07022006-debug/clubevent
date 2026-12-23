# Rà soát 46 mục tri thức

MySQL có 55 mục. 9 đang hoạt động, 46 chờ duyệt đều inactive. Đã so lại trạng thái, phạm vi, tiêu đề và nội dung với V2. Khớp 45/46. K02 cần xác nhận danh mục thực tế. Phần khuyến nghị và căn cứ kế thừa [rà soát V7.3.2](../v732/09_AI_KNOWLEDGE_REVIEW.md). Chưa có phê duyệt nội dung mới của BCN hay chuyên gia.

Đề xuất 31 mục có thể trình duyệt, 14 cần biên tập, 1 trùng. Đã thử 31 mục trong giao dịch đánh giá riêng. Lượt lặp không kích hoạt thêm mục nào. Sau rollback không còn tài khoản hay tri thức ở schema đánh giá. Không kích hoạt trên PROD.

| Mã | Trạng thái | Active | Phạm vi | So V2 | Đề nghị | Căn cứ | Nguồn |
| --- | --- | --- | --- | --- | --- | --- | --- |
| K01 | PENDING | False | PUBLIC | Khớp | DUPLICATE | Trùng ý giới thiệu với FAQ nền, cần gộp và chuẩn hóa mô tả chính thức. | pages/club_content.py, seed_ai_knowledge.py |
| K02 | PENDING | False | PUBLIC | Khác | NEEDS EDIT | File nêu ba Ban. MySQL có hai Ban active thực và một Ban demo, tiêu đề/nội dung khác file. Dùng danh mục động. | organization/models.py, chatbot.py, recovery report |
| K03 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Gợi ý theo sở thích được, cần chủ nghiệp vụ chốt tiêu chí theo từng Ban. | recruitment/services.py |
| K04 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Trình tự đăng ký, xác minh và trạng thái Khách phù hợp. | accounts/views.py |
| K05 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Đề cập cả email và SMS. Chỉ dùng hướng dẫn thư rác khi chọn email. Làm rõ điều kiện OTP cũ còn hiệu lực. | accounts/services.py, accounts/sms.py |
| K06 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Mở luồng quên mật khẩu và chỉ dùng đầu mối chính thức. | accounts/views.py |
| K07 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Xác minh và xét tư cách thành viên là hai bước riêng. | accounts/models.py, organization/services.py |
| K08 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Nêu đợt đang mở và yêu cầu phụ thuộc biểu mẫu. | recruitment/forms.py |
| K09 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Lời khuyên chuẩn bị hợp lý, hình thức casting và tiêu chí cần thông báo chính thức. | recruitment/models.py |
| K10 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Giá, tồn vé và hạn lấy từ nghiệp vụ hiện thời. | events/views.py |
| K11 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Tách vé miễn phí và vé đang chờ xác nhận. | registrations/services.py |
| K12 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | VietQR có điều kiện, dùng nội dung đúng đơn của mình. | registrations/vietqr.py |
| K13 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Vé QR chính chủ, chỉ yêu cầu giấy tờ khi vé ghi danh. | registrations/services.py |
| K14 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Hủy vé khác quy trình hoàn tiền. | events/services.py, registrations/services.py |
| K15 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Có waitlist và chuyển nhượng. Mã cũ hết hiệu lực khi chuyển. | registrations/services.py |
| K16 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Phản hồi có điều kiện tham gia và hạn gửi. | feedback/services.py |
| K17 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Hướng dẫn giữ bí mật và dùng kênh chính thức. | accounts/views.py, aiassist/privacy.py |
| K18 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Kỹ năng và tư cách Ban không tự tạo quyền tài liệu. | organization/permissions.py, programs/services.py |
| K19 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Phù hợp ACL hội thoại và mã hóa server, phân biệt E2EE. | social/crypto.py, social/services.py |
| K20 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Báo lỗi với thông tin tối thiểu, tránh dữ liệu riêng. | docs/USER_GUIDE.md |
| K21 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Giới hạn trợ lý phù hợp router, egress và tác vụ hiện có. | aiassist/chatbot.py, aiassist/egress.py |
| K22 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Chuông và email có hiện diện, kênh khác được diễn đạt có điều kiện. | notifications/views.py |
| MUSIC-K01 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Mốc 2/5/3 là ví dụ, cần mentor duyệt tải luyện tập. | Berklee Practice Routine; MUSIC-020 |
| MUSIC-K02 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Chia đoạn, giảm tốc và ghi lại tiến độ ở mức cơ bản. | Berklee Practice Routine; MUSIC-024 |
| MUSIC-K03 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Tư thế, lên dây, nhịp và hợp âm mở phù hợp người mới. | Yousician Guitar Guide; MUSIC-033 |
| MUSIC-K04 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Làm rõ vị trí tương đối với ngăn phím, nên có minh họa. | Yousician Guitar Guide; MUSIC-034 |
| MUSIC-K05 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Phân biệt thế bấm với cao độ khi dùng capo. | MUSIC-042; đối chiếu kiến thức đàn cơ bản |
| MUSIC-K06 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Dòng là dây, số là ngăn, 0 là dây buông. Một số TAB thiếu nhịp. | Yousician TAB; MUSIC-043 |
| MUSIC-K07 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Mentor vocal cần chốt cách chọn nốt và giới hạn an toàn. | MUSIC-049; Ban Chuyên môn |
| MUSIC-K08 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Giữ dấu hiệu dừng, rà cách diễn đạt tránh ép hơi. | MUSIC-050; Ban Chuyên môn |
| MUSIC-K09 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Kiểm bài khởi động và phạm vi quãng giọng trước khi duyệt. | MUSIC-054; Ban Chuyên môn |
| MUSIC-K10 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Piano và keyboard có phần giao nhau, cần làm rõ tiêu chí chọn. | MUSIC-065; Ban Chuyên môn |
| MUSIC-K11 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Bass phối hợp groove và hòa âm, phù hợp người học nhập môn. | Berklee Bass Handbook; MUSIC-066 |
| MUSIC-K12 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Nhịp 4/4 có bốn phách nốt đen trong ô nhịp. | musictheory.net; MUSIC-081 |
| MUSIC-K13 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Giải thích tông qua chủ âm và quan hệ cao độ, có thể có nốt ngoài tông. | MUSIC-082; Ban Chuyên môn |
| MUSIC-K14 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | BPM là phách/phút. Bắt đầu ở tốc độ giữ nhịp đều được. | Berklee Practice Routine; MUSIC-083 |
| MUSIC-K15 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Checklist học tập cho buổi tập band đầu tiên. | MUSIC-097; hướng dẫn phối hợp band |
| MUSIC-K16 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Kỹ thuật viên cần chốt hướng xử lý âm lượng và dải âm theo sân khấu. | MUSIC-098; phụ trách âm thanh |
| MUSIC-K17 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Có kiểm tra nhạc cụ, cue và tổng duyệt, không khẳng định chính sách CLB. | MUSIC-113; checklist sân khấu |
| MUSIC-K18 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Phân vai với kỹ thuật viên, thử nguồn và monitor. | MUSIC-114; checklist sân khấu |
| MUSIC-K19 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Giữ ý báo kỹ thuật viên, xác minh hướng xử lý feedback tại địa điểm. | MUSIC-129; phụ trách âm thanh |
| MUSIC-K20 | PENDING | False | PUBLIC | Khớp | NEEDS EDIT | Phân biệt gain đầu vào và fader kênh theo sơ đồ mixer thực tế. | MUSIC-130; tài liệu hãng mixer cần bổ sung |
| MUSIC-K21 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Các bước cover có điều kiện xác minh quyền biểu diễn hoặc phát hành. | MUSIC-145; quy tắc quyền sử dụng |
| MUSIC-K22 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Phản hồi theo đoạn, có thao tác cụ thể và đồng ý khi chia sẻ. | MUSIC-146; quy tắc đồng ý |
| MUSIC-K23 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Phân biệt xử lý các track với xử lý bản mix cuối. | MUSIC-153; kiến thức âm thanh cơ bản |
| MUSIC-K24 | PENDING | False | PUBLIC | Khớp | READY FOR APPROVAL | Giao phần vừa sức, thực hành theo đoạn và có phản hồi cụ thể. | MUSIC-176; phương pháp học theo đoạn |
