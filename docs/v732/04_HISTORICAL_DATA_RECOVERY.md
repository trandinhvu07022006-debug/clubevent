# Đối chiếu nguồn lịch sử

Phạm vi gồm worktree, các handoff AI/show, thư mục KMG trong LOCALAPPDATA và D:\KMG-Backups. Đã đối chiếu dump, SQLite chỉ đọc, fixture và báo cáo nguồn gốc. Mã vé, tên người dùng, nội dung chat và dòng dữ liệu nguồn chỉ được so sánh cục bộ.

| Nguồn | Tìm thấy | Phân loại và xử lý |
|---|---|---|
| 10 SQL cũ trong vùng KMG/backup | Các dump ngày 18 và 22/12 khớp chín nhóm kiểm tra. Hai bản ngày 15/12 có một dòng show và một dòng vé khác nội dung. Khóa chính của tất cả các dòng đó vẫn có trên MySQL. | Giữ phiên bản hiện tại. Định dạng INSERT dùng để đối chiếu các dump do dự án tạo. |
| SQLite gốc và kmg_dev | 4 show, 102 mã vé riêng. Handoff trước đây truy nguyên 99 vé theo hình thái seed, 3 vé có hoạt động sau seed. | Môi trường demo, thiếu căn cứ khôi phục các vé này vào live. |
| SQLite preview và fixture | Nhóm 15 bản có 120 vé, 203 tin. Nhóm 5 bản có 102 vé. Một DB kiểm thử rỗng ở nhóm nghiệp vụ chọn. | Dữ liệu QA. Không dùng ID số giữa hai schema làm bằng chứng cùng người hoặc cùng giao dịch. |
| kmg_staging | 2560 vé và 20003 tin, có nguồn benchmark/seed riêng | Tách khỏi dữ liệu đối soát vận hành. |
| AI V2 | 46 mã ứng viên cùng 9 tri thức gốc, 45/46 nội dung ứng viên khớp tập nguồn sau trim. | K02 đã tồn tại với nội dung khác. [Rà soát theo mã](09_AI_KNOWLEDGE_REVIEW.md). |
| Media và vault cũ | 18 bản file media và 60 bản file vault trong các đường dẫn cùng tên đã rà đều khớp byte với nguồn hiện hành. | Không phát hiện file bổ sung theo phép so đó. |
| Tệp trao đổi trong vùng khảo sát | 365 xlsx, 18 nội dung phân biệt. Tên tệp thuộc nhóm thành viên, bổ nhiệm, kỹ năng, lịch sử, cơ cấu và minh họa. JSON/JSONL/CSV gồm dữ liệu seed, báo cáo, kết quả QA và export. | Đã kiểm kê. Tệp thiếu bằng chứng nguồn gốc nghiệp vụ vẫn cần chủ dữ liệu xác nhận. |

Chưa xác định được bản ghi thật nào bị thiếu đủ căn cứ để thử import. Số hồ sơ casting trong MySQL hiện là 0. Không thể dùng số 0 để kết luận chưa từng có casting. Chưa có nhật ký toàn bộ các lần xóa để loại trừ việc xóa có chủ đích. Nếu xuất hiện nguồn gốc mới, dùng mã nghiệp vụ, ánh xạ chủ sở hữu, so khóa ngoại, chạy dry-run trên clone tách riêng và chứng minh chạy lần hai tạo 0 thay đổi trước khi xin duyệt. [Báo cáo phục hồi AI trước đó](../AI_MYSQL_DATA_RECOVERY_REPORT.md)
