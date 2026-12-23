# Tri thức KMG AI

Đọc trực tiếp database rehearsal bằng quyền SELECT. 55 mục, 9 approved/active, 46 pending/inactive, trong đó 24 mã MUSIC. Đối chiếu theo ID, tiêu đề và nội dung với V2. K02 có khác biệt cần chủ nghiệp vụ kiểm tra. Tất cả 46 có visibility PUBLIC trong DB, chỉ mục active và được duyệt mới có thể được truy xuất. Rà dựa trên nguồn/bằng chứng chuyên môn của AI_TASK_11 và sự khớp với clone, chưa có xác nhận lại của BCN hay chuyên gia cho nội dung thay đổi theo thời gian. READY FOR APPROVAL là đề nghị để người có thẩm quyền duyệt.

| Mã | Kết luận | Nội dung với nguồn V2 | Phạm vi cấu hình | Căn cứ hoặc điểm cần xử lý | Nguồn rà |
|---|---|---|---|---|---|
| K01 | DUPLICATE | Khớp | PUBLIC | Trùng ý giới thiệu với FAQ nền, cần gộp và chuẩn hóa mô tả chính thức. | pages/club_content.py, seed_ai_knowledge.py |
| K02 | NEEDS EDIT | Khác | PUBLIC | File nêu ba Ban. MySQL có hai Ban active thực và một Ban demo, tiêu đề/nội dung khác file. Dùng danh mục động. | organization/models.py, chatbot.py, recovery report |
| K03 | NEEDS EDIT | Khớp | PUBLIC | Gợi ý theo sở thích được, cần chủ nghiệp vụ chốt tiêu chí theo từng Ban. | recruitment/services.py |
| K04 | READY FOR APPROVAL | Khớp | PUBLIC | Trình tự đăng ký, xác minh và trạng thái Khách phù hợp. | accounts/views.py |
| K05 | NEEDS EDIT | Khớp | PUBLIC | Đề cập cả email và SMS. Chỉ dùng hướng dẫn thư rác khi chọn email. Làm rõ điều kiện OTP cũ còn hiệu lực. | accounts/services.py, accounts/sms.py |
| K06 | READY FOR APPROVAL | Khớp | PUBLIC | Mở luồng quên mật khẩu và chỉ dùng đầu mối chính thức. | accounts/views.py |
| K07 | READY FOR APPROVAL | Khớp | PUBLIC | Xác minh và xét tư cách thành viên là hai bước riêng. | accounts/models.py, organization/services.py |
| K08 | READY FOR APPROVAL | Khớp | PUBLIC | Nêu đợt đang mở và yêu cầu phụ thuộc biểu mẫu. | recruitment/forms.py |
| K09 | NEEDS EDIT | Khớp | PUBLIC | Lời khuyên chuẩn bị hợp lý, hình thức casting và tiêu chí cần thông báo chính thức. | recruitment/models.py |
| K10 | READY FOR APPROVAL | Khớp | PUBLIC | Giá, tồn vé và hạn lấy từ nghiệp vụ hiện thời. | events/views.py |
| K11 | READY FOR APPROVAL | Khớp | PUBLIC | Tách vé miễn phí và vé đang chờ xác nhận. | registrations/services.py |
| K12 | READY FOR APPROVAL | Khớp | PUBLIC | VietQR có điều kiện, dùng nội dung đúng đơn của mình. | registrations/vietqr.py |
| K13 | READY FOR APPROVAL | Khớp | PUBLIC | Vé QR chính chủ, chỉ yêu cầu giấy tờ khi vé ghi danh. | registrations/services.py |
| K14 | READY FOR APPROVAL | Khớp | PUBLIC | Hủy vé khác quy trình hoàn tiền. | events/services.py, registrations/services.py |
| K15 | READY FOR APPROVAL | Khớp | PUBLIC | Có waitlist và chuyển nhượng. Mã cũ hết hiệu lực khi chuyển. | registrations/services.py |
| K16 | READY FOR APPROVAL | Khớp | PUBLIC | Phản hồi có điều kiện tham gia và hạn gửi. | feedback/services.py |
| K17 | READY FOR APPROVAL | Khớp | PUBLIC | Hướng dẫn giữ bí mật và dùng kênh chính thức. | accounts/views.py, aiassist/privacy.py |
| K18 | READY FOR APPROVAL | Khớp | PUBLIC | Kỹ năng và tư cách Ban không tự tạo quyền tài liệu. | organization/permissions.py, programs/services.py |
| K19 | READY FOR APPROVAL | Khớp | PUBLIC | Phù hợp ACL hội thoại và mã hóa server, phân biệt E2EE. | social/crypto.py, social/services.py |
| K20 | READY FOR APPROVAL | Khớp | PUBLIC | Báo lỗi với thông tin tối thiểu, tránh dữ liệu riêng. | docs/USER_GUIDE.md |
| K21 | READY FOR APPROVAL | Khớp | PUBLIC | Giới hạn trợ lý phù hợp router, egress và tác vụ hiện có. | aiassist/chatbot.py, aiassist/egress.py |
| K22 | READY FOR APPROVAL | Khớp | PUBLIC | Chuông và email có hiện diện, kênh khác được diễn đạt có điều kiện. | notifications/views.py |
| MUSIC-K01 | NEEDS EDIT | Khớp | PUBLIC | Mốc 2/5/3 là ví dụ, cần mentor duyệt tải luyện tập. | Berklee Practice Routine; MUSIC-020 |
| MUSIC-K02 | READY FOR APPROVAL | Khớp | PUBLIC | Chia đoạn, giảm tốc và ghi lại tiến độ ở mức cơ bản. | Berklee Practice Routine; MUSIC-024 |
| MUSIC-K03 | READY FOR APPROVAL | Khớp | PUBLIC | Tư thế, lên dây, nhịp và hợp âm mở phù hợp người mới. | Yousician Guitar Guide; MUSIC-033 |
| MUSIC-K04 | NEEDS EDIT | Khớp | PUBLIC | Làm rõ vị trí tương đối với ngăn phím, nên có minh họa. | Yousician Guitar Guide; MUSIC-034 |
| MUSIC-K05 | READY FOR APPROVAL | Khớp | PUBLIC | Phân biệt thế bấm với cao độ khi dùng capo. | MUSIC-042; đối chiếu kiến thức đàn cơ bản |
| MUSIC-K06 | READY FOR APPROVAL | Khớp | PUBLIC | Dòng là dây, số là ngăn, 0 là dây buông. Một số TAB thiếu nhịp. | Yousician TAB; MUSIC-043 |
| MUSIC-K07 | NEEDS EDIT | Khớp | PUBLIC | Mentor vocal cần chốt cách chọn nốt và giới hạn an toàn. | MUSIC-049; Ban Chuyên môn |
| MUSIC-K08 | NEEDS EDIT | Khớp | PUBLIC | Giữ dấu hiệu dừng, rà cách diễn đạt tránh ép hơi. | MUSIC-050; Ban Chuyên môn |
| MUSIC-K09 | NEEDS EDIT | Khớp | PUBLIC | Kiểm bài khởi động và phạm vi quãng giọng trước khi duyệt. | MUSIC-054; Ban Chuyên môn |
| MUSIC-K10 | NEEDS EDIT | Khớp | PUBLIC | Piano và keyboard có phần giao nhau, cần làm rõ tiêu chí chọn. | MUSIC-065; Ban Chuyên môn |
| MUSIC-K11 | READY FOR APPROVAL | Khớp | PUBLIC | Bass phối hợp groove và hòa âm, phù hợp người học nhập môn. | Berklee Bass Handbook; MUSIC-066 |
| MUSIC-K12 | READY FOR APPROVAL | Khớp | PUBLIC | Nhịp 4/4 có bốn phách nốt đen trong ô nhịp. | musictheory.net; MUSIC-081 |
| MUSIC-K13 | NEEDS EDIT | Khớp | PUBLIC | Giải thích tông qua chủ âm và quan hệ cao độ, có thể có nốt ngoài tông. | MUSIC-082; Ban Chuyên môn |
| MUSIC-K14 | READY FOR APPROVAL | Khớp | PUBLIC | BPM là phách/phút. Bắt đầu ở tốc độ giữ nhịp đều được. | Berklee Practice Routine; MUSIC-083 |
| MUSIC-K15 | READY FOR APPROVAL | Khớp | PUBLIC | Checklist học tập cho buổi tập band đầu tiên. | MUSIC-097; hướng dẫn phối hợp band |
| MUSIC-K16 | NEEDS EDIT | Khớp | PUBLIC | Kỹ thuật viên cần chốt hướng xử lý âm lượng và dải âm theo sân khấu. | MUSIC-098; phụ trách âm thanh |
| MUSIC-K17 | READY FOR APPROVAL | Khớp | PUBLIC | Có kiểm tra nhạc cụ, cue và tổng duyệt, không khẳng định chính sách CLB. | MUSIC-113; checklist sân khấu |
| MUSIC-K18 | READY FOR APPROVAL | Khớp | PUBLIC | Phân vai với kỹ thuật viên, thử nguồn và monitor. | MUSIC-114; checklist sân khấu |
| MUSIC-K19 | NEEDS EDIT | Khớp | PUBLIC | Giữ ý báo kỹ thuật viên, xác minh hướng xử lý feedback tại địa điểm. | MUSIC-129; phụ trách âm thanh |
| MUSIC-K20 | NEEDS EDIT | Khớp | PUBLIC | Phân biệt gain đầu vào và fader kênh theo sơ đồ mixer thực tế. | MUSIC-130; tài liệu hãng mixer cần bổ sung |
| MUSIC-K21 | READY FOR APPROVAL | Khớp | PUBLIC | Các bước cover có điều kiện xác minh quyền biểu diễn hoặc phát hành. | MUSIC-145; quy tắc quyền sử dụng |
| MUSIC-K22 | READY FOR APPROVAL | Khớp | PUBLIC | Phản hồi theo đoạn, có thao tác cụ thể và đồng ý khi chia sẻ. | MUSIC-146; quy tắc đồng ý |
| MUSIC-K23 | READY FOR APPROVAL | Khớp | PUBLIC | Phân biệt xử lý các track với xử lý bản mix cuối. | MUSIC-153; kiến thức âm thanh cơ bản |
| MUSIC-K24 | READY FOR APPROVAL | Khớp | PUBLIC | Giao phần vừa sức, thực hành theo đoạn và có phản hồi cụ thể. | MUSIC-176; phương pháp học theo đoạn |

Đã bật thử 31 mục phù hợp trong transaction của evaluator tổng hợp, lần kích hoạt thứ hai thay đổi 0 mục, cuối phép thử rollback. Các mục chuyên môn còn cần mentor xem lại, nguồn ứng viên không có URL chưa được xác thực độc lập. [Hồ sơ duyệt nguồn trước đó](../ai/AI_TASK_11/04_KNOWLEDGE_46_REVIEW.md)
