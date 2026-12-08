# Kiến trúc Research Lab

```mermaid
flowchart TD
  S[AI Studio và PermissionEngine] --> D[CV Debug API]
  D --> M[MediaPipe và hình học A hoặc C]
  S --> L[Dataset Lab]
  L --> V[Private vault]
  L --> T[Dataset, Subject, Sample]
  T --> X[Manifest đã duyệt và kiểm tra SHA-256]
  X --> E[CLI đánh giá A/B/C]
  E --> R[EvaluationRun và ModelVersion]
  R --> S
```

- URL Django nằm dưới `/troly/huan-luyen/music-coach/`. Quyền AI Studio và cờ môi trường áp dụng cho mọi URL. Bộ dữ liệu có một chủ và một người duyệt độc lập được giao. Mã bộ dữ liệu/ảnh trong URL luôn được kiểm tra trong phạm vi quyền.
- `music_coach_data.studio` thực thi quyền sở hữu, kiểm tra ảnh, quy trình nhãn và xuất dữ liệu. Ghi dữ liệu khóa dòng Dataset trong giao dịch để tuần tự hoá upload, nhãn, chia tập và thu hồi. AuditLog lưu loại thao tác, đối tượng kỹ thuật và phiên bản nhãn.
- Migration `0002_research_dataset_ownership` thêm `owner`, `reviewer` và `research_config` vào bảng hiện có. Bản ghi seed và bộ dùng CLI cũ có owner rỗng. Các bộ Studio dùng quy trình duyệt và xuất của Studio.
- Hậu tố ảnh được suy ra từ nội dung thực. Private vault chứa ảnh theo khóa do server sinh. Django kiểm tra quyền trước khi gửi ảnh. Debugger đọc ảnh trong bộ nhớ và chỉ trả tọa độ qua API.
- CLI đọc manifest có quyền, kiểm tra checkpoint với ModelVersion, chạy bên ngoài request HTTP và ghi một EvaluationRun bất biến. Nếu có thu hồi, kết quả phụ thuộc chuyển sang invalidated và nội dung chi tiết bị xóa.
