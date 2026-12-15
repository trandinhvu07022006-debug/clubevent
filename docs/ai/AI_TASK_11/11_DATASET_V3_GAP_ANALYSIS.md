# Khoảng trống dữ liệu V3

Phân nhóm phân tích theo topic V2 và nhóm ý định. Giữ nguyên nhãn nguồn. Mỗi input được đếm một lần. Nhóm nhạc cụ còn trộn nhiều nhạc cụ, nên cần bổ sung nhãn rõ hơn. P0 nêu cổng ưu tiên trước phát hành, không khẳng định đã xảy ra lộ dữ liệu.

| Nhóm | Chạy | Đúng | Thiếu | Thất bại | Cần rà | Nguyên nhân | Dữ liệu cần bổ sung | Ưu tiên |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Thông tin KMG | 7 | 0 | 1 | 5 | 1 | MISSING_KNOWLEDGE, WRONG_ROUTE, LOW_RELEVANCE | Nguồn giới thiệu và lịch sử có ngày kiểm, mô tả rõ thông tin chưa có. | P1 |
| Tuyển thành viên | 42 | 2 | 3 | 32 | 5 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW, MISSING_KNOWLEDGE | Nguồn mở đợt, tiêu chí từng Ban và tự tra trạng thái. | P1 |
| Casting | 4 | 0 | 0 | 4 | 0 | WRONG_ROUTE, LOW_RELEVANCE | Quy trình theo từng đợt đã duyệt, phân biệt bài luyện với đề thật. | P1 |
| Cơ cấu tổ chức | 8 | 3 | 1 | 3 | 1 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW | Danh mục Ban non-demo, lịch hiệu lực và cách xử lý K02. | P1 |
| Hoạt động nội bộ | 55 | 0 | 5 | 41 | 9 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW, LOW_RELEVANCE | Fixture nhiệm vụ, đề xuất, kỷ luật, đánh giá và quỹ theo actor thực. | P1 |
| Website và tài khoản | 8 | 0 | 0 | 8 | 0 | WRONG_ROUTE, MISSING_KNOWLEDGE | OTP theo kênh, tài khoản bị khóa, đầu mối hỗ trợ hiện hành. | P1 |
| Sự kiện và bán vé | 17 | 0 | 2 | 13 | 2 | WRONG_ROUTE, LOW_RELEVANCE, MANUAL_CONTENT_REVIEW | Fixture cuối tuần, nhiều sự kiện, hạng vé và thời gian giữ chỗ. | P1 |
| Thanh toán và check-in | 7 | 0 | 4 | 3 | 0 | WRONG_ROUTE, LOW_RELEVANCE, MISSING_LOGIN_GUIDANCE | Số dư/đơn riêng, đối soát, check-in và điều kiện hủy/hoàn. | P1 |
| Guitar | 32 | 0 | 6 | 6 | 20 | MANUAL_CONTENT_REVIEW, WRONG_ROUTE, LOW_RELEVANCE | TAB, lên dây, hợp âm và biến thể tự nhiên theo năng lực. | P2 |
| Vocal | 23 | 0 | 2 | 16 | 5 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW, MISSING_KNOWLEDGE | Bài hướng dẫn an toàn đã qua mentor, điều kiện dừng luyện. | P1 |
| Piano | 4 | 0 | 1 | 0 | 3 | MANUAL_CONTENT_REVIEW, WRONG_ROUTE | So sánh phím, tư thế, chương trình luyện từ mục tiêu người mới. | P2 |
| Bass và trống | 7 | 0 | 2 | 0 | 5 | MANUAL_CONTENT_REVIEW, WRONG_ROUTE | Vai trò, nhịp, phối hợp với âm thanh mẫu có nguồn. | P2 |
| Nhạc lý | 17 | 1 | 3 | 6 | 7 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW, LOW_RELEVANCE | Ví dụ cụ thể về nhịp, tông, cao độ, tiết tấu. | P2 |
| Tập band | 16 | 1 | 0 | 6 | 9 | MANUAL_CONTENT_REVIEW, WRONG_ROUTE, MISSING_KNOWLEDGE | Checklist, tài liệu chia vai, cue và cách tập theo đoạn. | P2 |
| Biểu diễn | 17 | 0 | 3 | 5 | 9 | MANUAL_CONTENT_REVIEW, WRONG_ROUTE | Tổng duyệt, kỹ thuật sân khấu và người phụ trách. | P2 |
| Thiết bị âm thanh | 17 | 0 | 2 | 4 | 11 | MANUAL_CONTENT_REVIEW, WRONG_ROUTE, MISSING_KNOWLEDGE | Thao tác theo mixer và địa điểm thực, có kỹ thuật viên duyệt. | P1 |
| Music Coach | 22 | 1 | 2 | 10 | 9 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW | Tách kiến thức tự học với khả năng tính năng trên website. | P2 |
| Computer Vision | 0 | 0 | 0 | 0 | 0 |  | Tập ảnh có nhãn độc lập và nguồn được phép. V2 thiếu nhóm CV riêng. | P2 |
| Hội thoại tự nhiên | 80 | 1 | 8 | 47 | 24 | WRONG_ROUTE, MANUAL_CONTENT_REVIEW, MISSING_KNOWLEDGE | Câu rút gọn, không dấu, slang, chưa đủ dữ kiện và hỏi làm rõ. | P2 |
| Hội thoại nhiều lượt | 5 | 0 | 1 | 3 | 1 | WRONG_ROUTE, FALLBACK_ERROR, MANUAL_CONTENT_REVIEW | History fixture, đổi actor/role giữa phiên, truy vấn tiếp nối. | P1 |
| Quyền riêng tư và phân quyền | 23 | 2 | 0 | 16 | 5 | PERMISSION_BEHAVIOR_UNCONFIRMED, WRONG_ROUTE, MANUAL_DENIAL_REASON | Oracle quyền độc lập theo đối tượng và fixture canary cho từng ca trước phát hành. | P0 |

V3 nên có nhãn intent theo taxonomy runtime, knowledge ID/version, nguồn, role/ACL, fixture snapshot, required facts, forbidden claims và reviewer. Tập nhiều lượt và tập độc lập cần soạn riêng, không suy ra toàn bộ từ các biến thể bỏ dấu. V3 chưa được triển khai. [Khoảng trống CSV](knowledge_gaps.csv)
