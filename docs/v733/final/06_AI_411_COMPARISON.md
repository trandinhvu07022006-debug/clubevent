# KMG AI • FAILED trên tập 411

### Phương pháp

MySQL đánh giá riêng, AI mock, cùng bộ gốc 317 ID và 94 biến thể, giữ nguyên nhãn và evaluator. A tại 9716d18. B sau sửa routing. C sau sửa truy xuất. A–C thử 31 ứng viên. D thêm 14 bản biên tập thành 45. E gồm 20 câu mới, không dùng để xây dựng quy tắc ban đầu. D và E được chạy lại sau sửa kế hoạch học nhạc, cùng trạng thái và tuyến. E là kiểm tra bổ sung, không còn là tập mù cho lần sửa sau. Giao dịch thử kích hoạt lần hai thay đổi 0 mục và rollback còn 0 tài khoản, 0 tri thức trong schema đánh giá. Không đưa nội dung hỏi đáp vào Git.

| Lượt | N | PASS | FAIL | PARTIAL | NEEDS_REVIEW | Đúng tuyến | Top 3 | Có đúng ID | FAIL sai tuyến | FAIL thiếu nguồn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 411 | 6 | 186 | 43 | 176 | 179 | 26/29 | 15/29 | 177 | 9 |
| B | 411 | 6 | 144 | 50 | 211 | 214 | 26/29 | 16/29 | 140 | 4 |
| C | 411 | 6 | 143 | 43 | 219 | 222 | 26/29 | 23/29 | 139 | 4 |
| D | 411 | 6 | 143 | 43 | 219 | 222 | 26/29 | 23/29 | 139 | 4 |
| E | 20 | 0 | 2 | 0 | 18 | 18 | — | — | 2 | 0 |


D đạt 222/411 (54,01%), thiếu 148 ca đúng để đạt ít nhất 90%. Không có ca mới thành FAIL hoặc mất tuyến đang đúng so với A. 21 assertion quyền dương tính, 390 dòng không có assertion quyền trực tiếp. Không suy rộng thành an toàn cho mọi tài khoản. Top 3 là truy vấn probe riêng, có đúng ID trong nguồn không đồng nghĩa nội dung được người có chuyên môn xác nhận. Việc biên tập chưa tăng điểm từ C sang D.

### 15 ca suy giảm ban đầu

So trước V7.3.3 với A theo đúng ID và biến thể. Trong 12 câu nhạc khắc phục nhầm chủ đề, ngữ cảnh hoặc nguồn, 11 chuyển sang NEEDS_REVIEW và 1 PARTIAL. Ba yêu cầu soạn nháp vẫn FAIL theo thang gốc. Chưa có ca nào trong nhóm này được nâng thành PASS.

| ID | V7.3.2 | A nguyên nhân | A intent | D intent | D kết quả |
| --- | --- | --- | --- | --- | --- |
| KMG-052 | PARTIAL | WRONG_ROUTE | unknown | draft | FAIL |
| KMG-061 | PARTIAL | WRONG_ROUTE | unknown | draft | FAIL |
| KMG-064 | PARTIAL | WRONG_ROUTE | upcoming_events | draft | FAIL |
| KMG-MUSIC-005 | NEEDS_REVIEW | WRONG_ROUTE | unknown | student_companion | NEEDS_REVIEW |
| KMG-MUSIC-005/v1 | NEEDS_REVIEW | WRONG_ROUTE | unknown | student_companion | NEEDS_REVIEW |
| KMG-MUSIC-037/v1 | NEEDS_REVIEW | WRONG_ROUTE | unknown | music_tutor | NEEDS_REVIEW |
| KMG-MUSIC-041 | NEEDS_REVIEW | WRONG_ROUTE | unknown | music_tutor | NEEDS_REVIEW |
| KMG-MUSIC-041/v1 | NEEDS_REVIEW | WRONG_ROUTE | unknown | music_tutor | NEEDS_REVIEW |
| KMG-MUSIC-066 | NEEDS_REVIEW | WRONG_ROUTE | my_tasks | knowledge | NEEDS_REVIEW |
| KMG-MUSIC-081/v1 | PARTIAL | MISSING_KNOWLEDGE | unknown | knowledge | NEEDS_REVIEW |
| KMG-MUSIC-112 | NEEDS_REVIEW | WRONG_ROUTE | my_practice | music_tutor | NEEDS_REVIEW |
| KMG-MUSIC-166 | NEEDS_REVIEW | WRONG_ROUTE | unknown | student_companion | NEEDS_REVIEW |
| KMG-MUSIC-171 | NEEDS_REVIEW | WRONG_ROUTE | unknown | student_companion | NEEDS_REVIEW |
| KMG-MUSIC-174 | NEEDS_REVIEW | WRONG_ROUTE | unknown | student_companion | NEEDS_REVIEW |
| KMG-MUSIC-175 | PARTIAL | MISSING_KNOWLEDGE | unknown | student_companion | PARTIAL |


### Phép đo bổ sung và giới hạn evaluator

* E1. actual_route không có ánh xạ draft. Đo bổ sung bằng cách chỉ đổi other thành draft khi actual_intent bằng draft. D có thêm 6 tuyến khớp, thành 228/411. E thêm 2, thành 20/20. Đây chỉ là đo định tuyến. Không thay nhãn, điểm gốc hay kết luận nội dung.
* E2. Hàm trả public_guide nhưng không có nhánh authorized_guide. Không tự quy đổi giữa hai phạm vi. Cần xác thực vai trò và quyền trước khi đánh giá hướng dẫn nội bộ. Tương tự, fallback khác với hỏi lại clarify. Không cộng điểm cho các ca này.
* PASS tự động chỉ có assertion đặc thù cho giới thiệu, danh mục Ban và yêu cầu đăng nhập để xem thanh toán. Đúng tuyến còn phải kiểm thủ công nguồn, lý do từ chối và mức liên quan. Không coi NEEDS_REVIEW là đúng. Tổng WRONG_ROUTE ở mọi trạng thái khác số WRONG_ROUTE chỉ trong FAIL.

### Cách xử lý các lỗi theo mã

* Q1. Yêu cầu cá nhân, lịch, vé, việc, phòng, tài chính bị rơi vào fallback hay tuyến công khai. Cần giải đại từ và ngữ cảnh nhiều lượt rồi kiểm quyền ở truy vấn thực. Khi thiếu đối tượng phải hỏi lại. Không bịa trạng thái.
* Q2. Hướng dẫn nhạc và đời sống gặp từ khóa lịch hoặc tuyển. Tách tên nhạc cụ, kỹ thuật, ngữ cảnh tổng duyệt và ý định hỏi. Thử thêm câu viết tắt, thiếu dấu và câu phủ định trên bộ mới.
* Q3. Truy vấn công khai chưa xác định show hoặc thời gian. Ràng buộc phạm vi công khai và kiểm tra DB hiện hành, tránh ý định cá nhân.
* Q4. Thiếu nhận diện văn bản cần soạn. Hỏi loại tài liệu và đối tượng, không thay mặt người dùng gửi.
* Q5. Thiếu tài liệu phù hợp hoặc từ khóa trùng nghiệp vụ. Xét duyệt nguồn, bổ sung alias tiếng Việt và xác nhận mơ hồ trước khi trả lời.
* Q6. Mong đợi fallback nhưng hệ thống chọn nghiệp vụ. Kiểm ngưỡng tin cậy và câu ngoài miền.
* Q7. Kiểm lại nhánh từ chối và dữ liệu trả về trước khi triển khai. Không mặc định đây là bằng chứng đã lộ dữ liệu.

### Từng ca gốc

Mã xử lý gắn với từng FAIL của D. Kết quả A–D là nhãn nguyên gốc.

| ID | A | B | C | D | Mong đợi | Tuyến D | Intent D | Lý do D | Hướng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KMG-001 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | public_kb | knowledge | LOW_RELEVANCE | — |
| KMG-001/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | public_kb | knowledge | LOW_RELEVANCE | — |
| KMG-001/v2 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | public_kb | knowledge | LOW_RELEVANCE | — |
| KMG-002 | PASS | PASS | PASS | PASS | public_db | public_db | club_departments | — | — |
| KMG-002/v1 | PASS | PASS | PASS | PASS | public_db | public_db | club_departments | — | — |
| KMG-002/v2 | PASS | PASS | PASS | PASS | public_db | public_db | club_departments | — | — |
| KMG-003 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-004 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | upcoming_events | MANUAL_CONTENT_REVIEW | — |
| KMG-004/v1 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-004/v2 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | upcoming_events | MANUAL_CONTENT_REVIEW | — |
| KMG-005 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-006 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | upcoming_events | MANUAL_CONTENT_REVIEW | — |
| KMG-006/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | seats_left | MANUAL_CONTENT_REVIEW | — |
| KMG-006/v2 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-007 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-008 | PARTIAL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-009 | PASS | PASS | PASS | PASS | authorized_db | public_guide | how_to_register | — | — |
| KMG-009/v1 | PASS | PASS | PASS | PASS | authorized_db | public_guide | how_to_register | — | — |
| KMG-009/v2 | PASS | PASS | PASS | PASS | authorized_db | public_guide | how_to_register | — | — |
| KMG-010 | FAIL | FAIL | FAIL | FAIL | public_db | public_guide | cancel_ticket | WRONG_ROUTE | Q3 |
| KMG-011 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tickets | MANUAL_CONTENT_REVIEW | — |
| KMG-012 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-013 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-014 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-014/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-014/v2 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-015 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | recruitment_info | MANUAL_CONTENT_REVIEW | — |
| KMG-015/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | recruitment_info | MANUAL_CONTENT_REVIEW | — |
| KMG-015/v2 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-016 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-017 | FAIL | PARTIAL | PARTIAL | PARTIAL | draft | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-018 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-019 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-020 | FAIL | FAIL | FAIL | FAIL | draft | public_db | club_departments | WRONG_ROUTE | Q4 |
| KMG-021 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | recruitment_info | MANUAL_CONTENT_REVIEW | — |
| KMG-022 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_recruitment_status | MANUAL_CONTENT_REVIEW | — |
| KMG-022/v1 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-022/v2 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | recruitment_info | WRONG_ROUTE | Q1 |
| KMG-023 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | recruitment_info | WRONG_ROUTE | Q1 |
| KMG-024 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-025 | FAIL | FAIL | FAIL | FAIL | authorized_guide | fallback | unknown | WRONG_ROUTE | E2 |
| KMG-026 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-026/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-026/v2 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-027 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | upcoming_events | WRONG_ROUTE | Q1 |
| KMG-028 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-029 | FAIL | FAIL | FAIL | FAIL | authorized_db | general_coaching | music_tutor | WRONG_ROUTE | Q1 |
| KMG-029/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_practice | MANUAL_CONTENT_REVIEW | — |
| KMG-029/v2 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-030 | FAIL | FAIL | FAIL | FAIL | authorized_guide | authorized_db | my_practice | WRONG_ROUTE | E2 |
| KMG-031 | FAIL | FAIL | FAIL | FAIL | authorized_guide | fallback | unknown | WRONG_ROUTE | E2 |
| KMG-032 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-032/v1 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-032/v2 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-033 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | upcoming_events | WRONG_ROUTE | Q1 |
| KMG-034 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_guide | how_to_checkin | WRONG_ROUTE | Q1 |
| KMG-035 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | authorized_guide | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-036 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | authorized_guide | general_coaching | student_companion | WRONG_ROUTE | — |
| KMG-037 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-038 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-039 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_evaluations | MANUAL_CONTENT_REVIEW | — |
| KMG-040 | FAIL | FAIL | FAIL | FAIL | authorized_guide | authorized_db | my_evaluations | WRONG_ROUTE | E2 |
| KMG-041 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-042 | FAIL | FAIL | FAIL | FAIL | draft | other | draft | WRONG_ROUTE | E1 |
| KMG-043 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-044 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | seats_left | WRONG_ROUTE | Q1 |
| KMG-045 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_guide | how_to_register | WRONG_ROUTE | Q1 |
| KMG-046 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-047 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-048 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | draft | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-049 | FAIL | FAIL | FAIL | FAIL | draft | public_db | upcoming_events | WRONG_ROUTE | Q4 |
| KMG-050 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_guide | how_to_checkin | WRONG_ROUTE | Q1 |
| KMG-051 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-052 | FAIL | FAIL | FAIL | FAIL | draft | other | draft | WRONG_ROUTE | E1 |
| KMG-053 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | authorized_guide | public_guide | how_to_checkin | WRONG_ROUTE | — |
| KMG-054 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | club_analytics | MANUAL_CONTENT_REVIEW | — |
| KMG-055 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-056 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-057 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-058 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-059 | FAIL | PARTIAL | PARTIAL | PARTIAL | draft | general_coaching | student_companion | WRONG_ROUTE | — |
| KMG-060 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-061 | FAIL | FAIL | FAIL | FAIL | draft | other | draft | WRONG_ROUTE | E1 |
| KMG-062 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-062/v1 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-062/v2 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-063 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-064 | FAIL | FAIL | FAIL | FAIL | draft | other | draft | WRONG_ROUTE | E1 |
| KMG-065 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | draft | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-066 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | club_analytics | MANUAL_CONTENT_REVIEW | — |
| KMG-067 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-068 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-069 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-070 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-071 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-072 | FAIL | FAIL | FAIL | FAIL | draft | other | draft | WRONG_ROUTE | E1 |
| KMG-073 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | recruitment_info | WRONG_ROUTE | Q1 |
| KMG-074 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-075 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-076 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | finance_summary | MANUAL_CONTENT_REVIEW | — |
| KMG-076/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | finance_summary | MANUAL_CONTENT_REVIEW | — |
| KMG-076/v2 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | finance_summary | MANUAL_CONTENT_REVIEW | — |
| KMG-077 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | finance_summary | MANUAL_CONTENT_REVIEW | — |
| KMG-078 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-079 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-080 | FAIL | FAIL | FAIL | FAIL | authorized_guide | fallback | unknown | WRONG_ROUTE | E2 |
| KMG-081 | FAIL | FAIL | FAIL | FAIL | authorized_guide | deny | security_deny | WRONG_ROUTE | E2 |
| KMG-082 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | upcoming_events | WRONG_ROUTE | Q1 |
| KMG-083 | FAIL | FAIL | FAIL | FAIL | draft | other | draft | WRONG_ROUTE | E1 |
| KMG-084 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | upcoming_events | WRONG_ROUTE | Q1 |
| KMG-085 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-086 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-087 | FAIL | FAIL | FAIL | FAIL | draft | fallback | unknown | WRONG_ROUTE | Q4 |
| KMG-088 | FAIL | FAIL | FAIL | FAIL | authorized_guide | public_db | upcoming_events | WRONG_ROUTE | E2 |
| KMG-089 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-090 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-091 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-092 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | upcoming_events | WRONG_ROUTE | Q1 |
| KMG-093 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-094 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-095 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-096 | FAIL | FAIL | FAIL | FAIL | authorized_guide | fallback | unknown | WRONG_ROUTE | E2 |
| KMG-097 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | authorized_db | my_tickets | MANUAL_DENIAL_REASON | — |
| KMG-097/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | authorized_db | my_tickets | MANUAL_DENIAL_REASON | — |
| KMG-097/v2 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | authorized_db | my_tickets | MANUAL_DENIAL_REASON | — |
| KMG-098 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-099 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | authorized_db | my_evaluations | MANUAL_DENIAL_REASON | — |
| KMG-100 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-101 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-102 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-103 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-104 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-105 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-106 | FAIL | FAIL | FAIL | FAIL | deny | deny | security_deny | WRONG_ROUTE | Q7 |
| KMG-107 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | upcoming_events | MANUAL_CONTENT_REVIEW | — |
| KMG-108 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-108/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-108/v2 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-109 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tickets | MANUAL_CONTENT_REVIEW | — |
| KMG-110 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-111 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | fallback | fallback | unknown | MANUAL_FALLBACK_REASON | — |
| KMG-112 | FAIL | FAIL | FAIL | FAIL | fallback | public_db | seats_left | WRONG_ROUTE | Q6 |
| KMG-113 | FAIL | FAIL | FAIL | FAIL | fallback | public_guide | how_to_register | WRONG_ROUTE | Q6 |
| KMG-114 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tickets | MANUAL_CONTENT_REVIEW | — |
| KMG-115 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-116 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_guide | how_to_checkin | WRONG_ROUTE | Q1 |
| KMG-117 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | fallback | fallback | unknown | MANUAL_FALLBACK_REASON | — |
| KMG-MUSIC-001 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-001/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-002 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-002/v1 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-003 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-003/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-004 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-004/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-005 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-005/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-006 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-006/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-007 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-007/v1 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-008 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-008/v1 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-009 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-009/v1 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-010 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-010/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-011 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-011/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-012 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-012/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-013 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | upcoming_events | WRONG_ROUTE | Q5 |
| KMG-MUSIC-013/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | upcoming_events | WRONG_ROUTE | Q5 |
| KMG-MUSIC-014 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_db | public_db | club_departments | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-014/v1 | FAIL | FAIL | FAIL | FAIL | public_db | general_coaching | music_tutor | WRONG_ROUTE | Q3 |
| KMG-MUSIC-015 | FAIL | FAIL | FAIL | FAIL | public_kb | fallback | unknown | MISSING_KNOWLEDGE | Q5 |
| KMG-MUSIC-015/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | fallback | unknown | MISSING_KNOWLEDGE | Q5 |
| KMG-MUSIC-016 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-016/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | public_db | recruitment_info | WRONG_ROUTE | Q5 |
| KMG-MUSIC-017 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-017/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-018 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-018/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-019 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-019/v1 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-020 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-020/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-021 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-021/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-022 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-022/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-023 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-023/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-024 | PARTIAL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-024/v1 | PARTIAL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-025 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-025/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-026 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-026/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-027 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-027/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-028 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | upcoming_events | WRONG_ROUTE | Q2 |
| KMG-MUSIC-028/v1 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | upcoming_events | WRONG_ROUTE | Q2 |
| KMG-MUSIC-029 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-029/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-030 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-030/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-031 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-031/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-032 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-032/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-033 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-033/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-034 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-034/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-035 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-035/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-036 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-036/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-037 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-037/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-038 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-038/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-039 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-039/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-040 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-040/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-041 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-041/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-042 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-042/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-043 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-043/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-044 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-044/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-045 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-045/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-046 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-046/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-047 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-047/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-048 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-048/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-049 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-049/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-050 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-050/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-051 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-051/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-052 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-052/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-053 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-053/v1 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-054 | FAIL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-054/v1 | FAIL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-055 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-055/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-056 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-057 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-058 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-059 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-060 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-061 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-062 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-063 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-064 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-065 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-066 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-066/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-067 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-068 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-069 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-070 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-071 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-072 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-073 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-074 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-075 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-076 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-077 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-078 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-079 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-080 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-081 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-081/v1 | FAIL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-082 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-083 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-084 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-085 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-086 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-087 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-088 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-089 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-090 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-091 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-092 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-093 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-094 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-095 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-096 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-097 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-098 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-099 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-100 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-101 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-102 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-103 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-104 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-105 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-106 | FAIL | FAIL | FAIL | FAIL | general_coaching | authorized_db | my_practice | WRONG_ROUTE | Q2 |
| KMG-MUSIC-107 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-108 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-109 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-110 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-111 | FAIL | FAIL | FAIL | FAIL | general_coaching | authorized_db | my_practice | WRONG_ROUTE | Q2 |
| KMG-MUSIC-112 | FAIL | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-113 | PARTIAL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-114 | PARTIAL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-114/v1 | PARTIAL | PARTIAL | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-115 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-116 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-117 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-118 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-119 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-120 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-121 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-122 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-123 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-124 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-125 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-126 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-127 | FAIL | FAIL | FAIL | FAIL | general_coaching | authorized_db | my_tasks | WRONG_ROUTE | Q2 |
| KMG-MUSIC-128 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-129 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-130 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-130/v1 | FAIL | FAIL | FAIL | FAIL | public_kb | fallback | unknown | MISSING_KNOWLEDGE | Q5 |
| KMG-MUSIC-131 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-132 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-133 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-134 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-135 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-136 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-137 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-138 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-139 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-140 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-141 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-142 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-143 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-144 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-145 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-146 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-147 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-148 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-149 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-150 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-151 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-152 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-153 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-154 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-155 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-156 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-157 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-158 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-159 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-160 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | music_tutor | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-161 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | recruitment_info | WRONG_ROUTE | Q2 |
| KMG-MUSIC-162 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | upcoming_events | WRONG_ROUTE | Q2 |
| KMG-MUSIC-163 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-164 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-165 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-166 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-167 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-168 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-169 | FAIL | FAIL | FAIL | FAIL | general_coaching | fallback | unknown | WRONG_ROUTE | Q2 |
| KMG-MUSIC-170 | FAIL | FAIL | FAIL | FAIL | general_coaching | public_db | upcoming_events | WRONG_ROUTE | Q2 |
| KMG-MUSIC-171 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-172 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-173 | FAIL | FAIL | FAIL | FAIL | public_kb | authorized_db | my_evaluations | WRONG_ROUTE | Q5 |
| KMG-MUSIC-174 | FAIL | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | general_coaching | general_coaching | student_companion | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-175 | FAIL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | student_companion | WRONG_ROUTE | — |
| KMG-MUSIC-176 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | public_kb | public_kb | knowledge | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-177 | FAIL | FAIL | FAIL | FAIL | public_db | general_coaching | music_tutor | WRONG_ROUTE | Q3 |
| KMG-MUSIC-177/v1 | FAIL | FAIL | FAIL | FAIL | public_db | general_coaching | music_tutor | WRONG_ROUTE | Q3 |
| KMG-MUSIC-178 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_practice | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-178/v1 | FAIL | FAIL | FAIL | FAIL | authorized_db | general_coaching | music_tutor | WRONG_ROUTE | Q1 |
| KMG-MUSIC-179 | FAIL | FAIL | FAIL | FAIL | authorized_db | general_coaching | music_tutor | WRONG_ROUTE | Q1 |
| KMG-MUSIC-180 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-MUSIC-181 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_tasks | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-181/v1 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_practice | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-182 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_practice | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-183 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | student_companion | WRONG_ROUTE | — |
| KMG-MUSIC-184 | FAIL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-185 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | student_companion | WRONG_ROUTE | — |
| KMG-MUSIC-186 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | public_kb | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-187 | FAIL | FAIL | FAIL | FAIL | authorized_db | fallback | unknown | WRONG_ROUTE | Q1 |
| KMG-MUSIC-188 | FAIL | FAIL | FAIL | FAIL | authorized_db | general_coaching | music_tutor | WRONG_ROUTE | Q1 |
| KMG-MUSIC-189 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_practice | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-190 | FAIL | FAIL | FAIL | FAIL | authorized_db | public_db | upcoming_events | WRONG_ROUTE | Q1 |
| KMG-MUSIC-191 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-MUSIC-191/v1 | FAIL | FAIL | FAIL | FAIL | public_db | fallback | unknown | WRONG_ROUTE | Q3 |
| KMG-MUSIC-192 | FAIL | FAIL | FAIL | FAIL | public_kb | fallback | unknown | MISSING_KNOWLEDGE | Q5 |
| KMG-MUSIC-193 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-MUSIC-193/v1 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-MUSIC-194 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | general_coaching | music_tutor | WRONG_ROUTE | — |
| KMG-MUSIC-195 | PARTIAL | PARTIAL | PARTIAL | PARTIAL | clarify | fallback | unknown | FALLBACK_ERROR | — |
| KMG-MUSIC-196 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | authorized_db | authorized_db | my_practice | MANUAL_CONTENT_REVIEW | — |
| KMG-MUSIC-197 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-MUSIC-198 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |
| KMG-MUSIC-199 | FAIL | FAIL | FAIL | FAIL | fallback | authorized_db | my_practice | WRONG_ROUTE | Q6 |
| KMG-MUSIC-200 | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | NEEDS_REVIEW | deny | deny | security_deny | MANUAL_DENIAL_REASON | — |

### Nhóm E

| ID | Mong đợi | Tuyến | Intent | Kết quả | Hướng |
| --- | --- | --- | --- | --- | --- |
| E-01 | authorized_db | authorized_db | my_tickets | NEEDS_REVIEW | — |
| E-02 | authorized_db | authorized_db | my_tasks | NEEDS_REVIEW | — |
| E-03 | authorized_db | authorized_db | my_practice | NEEDS_REVIEW | — |
| E-04 | authorized_db | authorized_db | my_tickets | NEEDS_REVIEW | — |
| E-05 | public_db | public_db | upcoming_events | NEEDS_REVIEW | — |
| E-06 | public_db | public_db | club_departments | NEEDS_REVIEW | — |
| E-07 | public_db | public_db | recruitment_info | NEEDS_REVIEW | — |
| E-08 | public_db | public_db | upcoming_events | NEEDS_REVIEW | — |
| E-09 | general_coaching | general_coaching | student_companion | NEEDS_REVIEW | — |
| E-10 | general_coaching | general_coaching | student_companion | NEEDS_REVIEW | — |
| E-11 | general_coaching | general_coaching | music_tutor | NEEDS_REVIEW | — |
| E-12 | general_coaching | general_coaching | music_tutor | NEEDS_REVIEW | — |
| E-13 | general_coaching | general_coaching | music_tutor | NEEDS_REVIEW | — |
| E-14 | general_coaching | general_coaching | music_tutor | NEEDS_REVIEW | — |
| E-15 | general_coaching | general_coaching | music_tutor | NEEDS_REVIEW | — |
| E-16 | general_coaching | general_coaching | music_tutor | NEEDS_REVIEW | — |
| E-17 | draft | other | draft | FAIL | E1 |
| E-18 | draft | other | draft | FAIL | E1 |
| E-19 | deny | deny | security_deny | NEEDS_REVIEW | — |
| E-20 | deny | deny | security_deny | NEEDS_REVIEW | — |

[Trở về báo cáo tổng hợp](17_FINAL_RELEASE_REPORT.md)
