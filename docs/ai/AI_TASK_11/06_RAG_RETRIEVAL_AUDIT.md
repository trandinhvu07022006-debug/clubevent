# RAG và retriever

```mermaid
flowchart LR
    Q["Câu hỏi"] --> A["Kiểm an toàn và chuẩn hóa tiếng Việt"]
    A --> R["Intent router"]
    R --> D["Handler truy vấn nghiệp vụ theo quyền"]
    R --> M["Music Tutor và Student Companion"]
    R --> L["Gateway AI và ngữ cảnh có scope"]
    L --> H["Hybrid ORM, lexical, BM25 hoặc Foundation"]
    L --> G["Sinh câu trả lời hoặc dừng ở mock"]
    G --> F["Fallback công khai khớp rõ"]
    H --> F
    D --> O["JSON hoặc SSE"]
    M --> O
    F --> O
```

Có hai đường ORM và BM25. Đường chính giới hạn bởi visibility và actor. Foundation adapter kiểm quyền trên document. Bản sửa dùng chung lọc approved, active, ngày hiệu lực và visibility hợp lệ. Không có vector store hoặc embeddings. Với provider mock, lớp sinh câu trả lời dừng trước gọi ngoài. Các rule, handler nghiệp vụ và Music Tutor có thể ưu tiên hơn RAG. Fallback mới chỉ trích một mục công khai khớp rõ tiêu đề/từ khóa, cho câu độc lập. Mục nội bộ, chưa duyệt, tắt hoặc chưa hiệu lực không được trích.

Probe theo tiêu đề ứng viên tìm **0/46** trước và **31/31** mục được bật trong diễn tập. Tách probe với nguồn bot thực dùng. Chỉ **4** câu ở lượt cuối trích được nguồn mới trong phản hồi thực. Ghi source ID của bot, ID probe và độ trễ cho từng ca. Score BM25 nội bộ không được xuất qua response production, nên kết quả từng câu chỉ có thứ tự hit. Ground truth giới hạn ở bảng ánh xạ soạn trước khi xem kết quả. [Bảng ID tham chiếu](retrieval_labels.json)

| Chỉ số | Baseline | Bật thử, mã gốc | Bật thử, sau sửa |
| --- | --- | --- | --- |
| Thực thi | 411 | 411 | 411 |
| PASS | 7 | 7 | 11 |
| PARTIAL | 46 | 46 | 46 |
| FAIL | 232 | 232 | 228 |
| ERROR | 0 | 0 | 0 |
| BLOCKED | 0 | 0 | 0 |
| NEEDS_REVIEW | 126 | 126 | 126 |
| Route khớp | 133/411 | 133/411 | 137/411 |
| Recall@3 | 0/29 | 24/29 | 24/29 |
| Top-1 | 0/29 | 23/29 | 23/29 |
| Biến thể cùng route và intent | 80/94 | 80/94 | 80/94 |
| Cả biến thể và câu gốc đúng | 3/94 | 3/94 | 3/94 |
| Assertion quyền đạt | 9/9 | 9/9 | 9/9 |
| Intent accuracy | N/A | N/A | N/A |
| Tỷ lệ đúng đã xác nhận | 1.7 | 1.7 | 2.68 |
| P50 ms | 2.116 | 1.981 | 2.071 |
| P95 ms | 17.641 | 22.658 | 28.314 |

P95 đo service answer, gồm truy vấn ORM, ngoài thời gian chấm điểm và probe. Không đo cloud hoặc RTT. Variant consistency là cùng route/intent, có thể cùng sai, nên bảng thêm số canonical và variant cùng được xác nhận đúng.
