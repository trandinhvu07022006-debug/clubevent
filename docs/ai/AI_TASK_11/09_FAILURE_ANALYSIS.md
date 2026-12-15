# Nhóm lỗi và thay đổi

| Mã lý do cuối | Số ca |
| --- | --- |
| WRONG_ROUTE | 226 |
| MANUAL_CONTENT_REVIEW | 120 |
| MISSING_KNOWLEDGE | 22 |
| LOW_RELEVANCE | 11 |
| PERMISSION_BEHAVIOR_UNCONFIRMED | 10 |
| MANUAL_DENIAL_REASON | 4 |
| FALLBACK_ERROR | 4 |
| MANUAL_FALLBACK_REASON | 2 |
| MISSING_LOGIN_GUIDANCE | 1 |

| Thay đổi | Nguyên nhân gốc | Mã và test | Rủi ro còn lại |
|---|---|---|---|
| Fallback tri thức công khai | Provider dừng và các câu không khớp rule nhận một câu fallback chung dù đã có mục khớp rõ | chatbot.py; test JSON/SSE, không dấu, alias trùng, quyền và lịch sử | Câu paraphrase, nhiều ý và handler rộng vẫn cần sửa theo nhóm. |
| Thống nhất ngày hiệu lực | Foundation chưa lọc ngày hiệu lực và dùng default với visibility lạ | services.py, adapters.py; test RAG/Foundation/fallback với ngày tương lai, pending, tắt và confidential | Cần thử thêm corpus lớn và dữ liệu quyền thực tế đã được phép. |
| Bảo toàn dữ liệu importer | Checkout đang chạy thiếu bản vá có sẵn cho bản ghi đã duyệt, input lỗi và timestamp khi import lại | Đưa đúng phần vá importer và test từ cd06ad4; test admin edit, approved, lỗi partial file và chạy hai lần | Quy trình live vẫn yêu cầu approver và audit. |

Những câu vướng còn lớn gồm: lịch cuối tuần chưa giới hạn thời gian, sale/availability nói có sự kiện mà thiếu số chỗ, hoàn tiền trả hướng dẫn hủy, câu guitar/TAB khớp tư vấn chung, câu vocal hụt hơi rơi vào unknown và nhiều câu thao tác nội bộ chưa có oracle theo quyền. Các ví dụ và kết quả ở báo cáo 12. [Ca không đạt hoặc còn rà](failed_cases.csv)
