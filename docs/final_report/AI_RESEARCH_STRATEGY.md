# Chiến lược nghiên cứu KMG AI

Mục tiêu là chọn phương án cục bộ có chất lượng tiếng Việt và an toàn theo quyền, bảo toàn router, dữ liệu doanh nghiệp và RC. Nghiên cứu tiến theo từng quyết định, với bộ câu hỏi kiểm tra độc lập và cấu hình có thể tái lập. [Năng lực hiện có](AI_CURRENT_CAPABILITIES.md).

| Bước | Đầu ra để duyệt | Điều kiện chuyển bước |
|---|---|---|
| 1. Chuẩn hóa dữ liệu | Manifest, schema trường, case family, provenance, classification, scope, dedupe và liên kết evidence | Kiểm hash và trạng thái v2. Bộ 317 case ở `development_scenarios` chỉ dùng phát triển. Nhánh delta lưu xuất xứ và chọn một nguồn chuẩn khi tính mẫu. [Quản trị dữ liệu](AI_DATA_GOVERNANCE.md). |
| 2. Kiểm duyệt 46 mục | 22 quyết định từ nhóm BCN/chủ nội dung và 24 từ Ban Chuyên môn, theo từng ID, phiên bản và nguồn | Hai nhóm phân công, chốt nguồn và độ an toàn, lưu biên bản; kích hoạt sau phê duyệt riêng. [Hàng đợi AI-10](../audit/17_AI_46_KNOWLEDGE_REVIEW_QUEUE.md). |
| 3. Chọn ứng viên cục bộ | Baseline Rules/RAG và hai ứng viên tham số nhỏ cùng backend, bảng license và kịch bản tải | Chủ dự án duyệt runtime/weights, máy và giới hạn dữ liệu trước khi thực thi. [Kế hoạch mô hình](AI_MODEL_SELECTION_PLAN.md). |
| 4. Chạy benchmark riêng | Bộ test khóa trước, role fixtures giống nhau, A/B cùng câu hỏi, số liệu latency/tài nguyên và kết quả chấm | Người chấm duyệt rubrics trước; chạy cách ly sau phê duyệt. [Thiết kế thí nghiệm](AI_EXPERIMENT_DESIGN.md). |
| 5. Phân tích lỗi theo tầng | Ma trận lỗi router, thiếu tri thức hoặc scope, sai retrieval, sai synthesis, lỗi từ chối, timeout; báo cáo chênh lệch theo tầng | Sửa dữ liệu/quy tắc hoặc đề xuất thay đổi đã duyệt theo nguyên nhân. Xác minh lại bằng tập holdout mới khi đã mở nhãn đánh giá cũ. |
| 6. Quyết định fine-tuning | Biên bản go/no-go, dự kiến lợi ích, chi phí và kế hoạch rollback thử nghiệm | Cần lỗi lặp lại do mô hình, dữ liệu hợp lệ và cải thiện trên bộ riêng. Không dùng tuning để thay phân quyền, dữ liệu sống hoặc nguồn dẫn. |

## Điều kiện xét fine-tuning

- Nếu lỗi do intent sai, quyền sai, thiếu nguồn duyệt, dữ liệu nghiệp vụ hoặc retrieval, ưu tiên sửa tầng tương ứng. Chỉ yêu cầu xem xét tuning khi lỗi hành vi/diễn đạt có mẫu ổn định sau thử prompt và RAG, lặp trên ít nhất hai lát cắt nguồn/intent độc lập.
- Đề xuất đưa hội đồng xem xét khi lỗi quy được cho synthesis/định dạng còn ít nhất 10% case thuộc nhóm mục tiêu, sau phân tích nguyên nhân và khi đủ dữ liệu có quyền sử dụng. So sánh với best prompt+RAG và model nhỏ phù hợp trước khi quyết định.
- Điều kiện thắng đề xuất khi xin phép thử: tăng ít nhất 5 điểm phần trăm trên nhóm lỗi ở holdout so với best prompt+RAG, giữ mọi gate an toàn và không suy giảm trên truy vấn động. Ghi cỡ mẫu và khoảng tin cậy cặp trước kết luận. Nếu chưa đủ mẫu hoặc license/quyền dùng chưa rõ, giữ quyết định ở trạng thái chờ.
- Bất kỳ bước cài đặt, tải model, training, Cloud, kích hoạt mục tri thức và thay đổi RC đều là quyết định riêng của Chủ dự án. Baseline hồ sơ giữ các bước thực thi ở trạng thái chờ.
