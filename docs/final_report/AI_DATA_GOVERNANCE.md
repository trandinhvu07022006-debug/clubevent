# Quản trị dữ liệu AI và phê duyệt tri thức

## Kiểm kê và chuẩn hóa

| Tập | Hiện trạng tại baseline | Phạm vi đề xuất |
|---|---|---|
| `kmg_ai_scenario_bank.jsonl` | 317 case có ID duy nhất và 94 biến thể. Tất cả `proposed` thuộc `development_scenarios`. | Làm dữ liệu nghiên cứu router, đề cương lỗi và thiết kế fixture. Kiểm tra phát hiện trùng ngữ nghĩa và nguồn trước dùng. |
| `kmg_ai_music_scenarios_delta.jsonl` | 200 case và 64 biến thể. 200/200 bản ghi cũng nằm trong ngân hàng chính. | Giữ provenance của đợt mở rộng, không cộng thêm vào mẫu đánh giá. |
| `kmg_ai_knowledge_candidates.jsonl` | 46 mã duy nhất, 22 `pending_owner_review` và 24 `pending_music_mentor_review`, cả 46 bản ghi file đều `is_active=false`. | Hàng đợi duyệt theo ID. Cập nhật nguồn, phiên bản, visibility, ngày hiệu lực và approver. Không tính làm corpus đã duyệt. |
| `kmg_ai_music_knowledge_delta.jsonl` | 24 bản ghi giống các mục con của tập 46. | Giữ truy vết, đếm một lần. |
| Tương tác, dữ liệu nghiệp vụ, tập export | Log và JSONL export có cơ chế phân loại và che PII riêng; nguồn động có quyền và mục đích ban đầu riêng. | Chỉ dùng dữ liệu tổng hợp hoặc có quyền sử dụng đã xác nhận. Duyệt nội dung và provenance từng mẫu trước khi đưa vào dataset; token phản hồi và log export giữ ngoài benchmark công khai. |

Đã đọc bốn Git blob ở RC, parse JSONL và kiểm **4/4 SHA-256** theo manifest. So sánh nội dung delta với tập chuẩn, đếm case và biến thể. Hàng đợi kỹ thuật có bằng chứng nhập thử cách ly; trạng thái file nguồn và trạng thái DB staging/production là các bằng chứng riêng. [Manifest](../../aiassist/datasets/v2/manifest.json) · [Bộ dữ liệu v2](../../aiassist/datasets/v2/README.md) · [Báo cáo AI-10](../audit/17_AI_46_KNOWLEDGE_REVIEW_QUEUE.md).

Đề xuất record cho nghiên cứu gồm `case_id`, `family_id`, `intent`, `locale`, `persona`, `required_scope`, `question`, `expected_route`, câu trả lời hoặc điều kiện từ chối, source ID+version, classification, consent/quyền dùng, reviewer, split và fixture snapshot. Giữ liên kết đến schema v2; mọi biến thể, câu đồng nghĩa gần, cùng ví dụ nguồn hoặc câu hỏi sinh từ cùng fact thuộc một family. Kiểm NFC, dấu cách, trùng ID/câu chuẩn, near duplicate, scope, source còn hạn và quét PII. Ghi riêng số mục loại cùng lý do; cấp version/hash cho snapshot.

## Quy trình kiểm duyệt 46 mục

1. BCN phân công 22 mục theo nghiệp vụ, Ban Chuyên môn phân công 24 mục âm nhạc. Mỗi mã có người rà soát, nguồn, loại căn cứ, ngày kiểm và người chốt. Đối chiếu quyền dùng và điều kiện trích dẫn.
2. Kiểm tính đúng và hiệu lực. Phân biệt quy định đã ký của CLB với hướng dẫn chung. Với âm nhạc kiểm mức độ an toàn, phạm vi chuyên môn và phiên bản. Kiểm PII và xác định lớp tri thức.
3. Ghi quyết định `approve / revise / reject`, nguồn/phiên bản và lý do. Khi sửa, lưu diff, lấy ý kiến lại đối với các thay đổi có ý nghĩa, và tránh ghi đè mục đã sửa quản trị. Danh sách sau duyệt cần có số lượng từng trạng thái và checklist chênh lệch.
4. Sau phê duyệt của Chủ dự án về phạm vi kích hoạt, đối soát dry-run trên đích cách ly hoặc staging được chỉ định. Kiểm tra mục pending/inactive luôn bị loại, mục đã duyệt chỉ truy được sau ngày hiệu lực và theo đúng visibility, rồi kiểm lại sau archiving. Đối chiếu quyền quản trị và phát hiện FRZ-02 trước khi kích hoạt. [Phát hiện](SYSTEM_OVERVIEW.md).
5. Lập bản ghi ai duyệt, lúc nào, nguồn/version, môi trường, lượt cập nhật và mã test. Khi nguồn sai/hết hạn dùng quy trình lưu trữ/thu hồi theo thẩm quyền. Trigger đánh giá lại các báo cáo có dùng source đó.

## Phân loại và lưu trữ trong nghiên cứu

| Lớp | Quyền và lưu trữ đề xuất |
|---|---|
| PUBLIC | Dữ liệu tự tạo hoặc được cấp quyền sử dụng, xác nhận nguồn và license trước khi xuất bản. benchmark cục bộ theo chỉ thị. |
| INTERNAL | Workspace lưu trữ hạn chế, chỉ nhóm được giao. Tập AI nghiên cứu dùng fixture tổng hợp thay thông tin nghiệp vụ thật. |
| CONFIDENTIAL | Chỉ người có thẩm quyền và môi trường phê duyệt. Tập đánh giá bảo mật dùng canary tổng hợp, quyền cấp/lấy lại theo nhiệm vụ. |
| PRIVATE_PII | Loại khỏi dataset, transcript, artifact và report. Các hồ sơ có mục đích hợp lệ tuân quy định riêng của CLB. Mô phỏng với định danh giả. |

Đề xuất phân quyền file phân tích cho người chạy benchmark và người chấm, lưu bản gốc read-only theo manifest và công bố bảng tổng hợp đã kiểm tra. Quyết định thời hạn giữ, thu hồi quyền và xóa transcript phụ thuộc Chủ dự án trước lần chạy. Redaction hiện tại dựa trên mẫu và dữ liệu tên có sẵn ở một số luồng, cần thêm duyệt nội dung export kể cả khi label là PUBLIC. Thiết kế lớp tri thức và egress khác với lớp Vault. [Redaction](../../aiassist/privacy.py) · [Lớp egress](../../aiassist/egress.py) · [Lớp tri thức](../../aiassist/models.py) · [Quản trị dữ liệu vận hành](../database/real_data_preparation/README.md).
