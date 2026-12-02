# Năng lực hiện tại của KMG AI

Snapshot `7922824b545db1c17cf6fc442acc29bd36fb299b`. Có ba loại bằng chứng trong bảng: mã được gọi ở luồng hiện tại và test thực thi logic, test với mock hoặc stub cho biên provider, và phần đang chờ nghiệm thu hoặc chỉ có trong định hướng. [CI RC](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/46821618964) · [Kế hoạch nghiên cứu](AI_RESEARCH_STRATEGY.md).

| Thành phần | Năng lực thấy trong luồng thực thi | Bằng chứng và trạng thái |
|---|---|---|
| Intent Router | Chuẩn hóa tiếng Việt, nhận diện intent theo cụm từ, chặn đầu vào vi phạm, yêu cầu đăng nhập theo intent. JSON và SSE có nhánh quy tắc, companion, fallback và AI khi cho phép | Logic chạy trực tiếp trong test. Độ chính xác trên bộ tiếng Việt độc lập chưa đo. [Router](../../aiassist/router.py) · [Chatbot](../../aiassist/chatbot.py) · [Tests](../../aiassist/test_chatbot.py). |
| RAG | Truy xuất hybrid từ khóa/BM25; lọc DB theo hoạt động, phê duyệt, ngày hiệu lực, quyền và visibility trước xếp hạng; trả metadata nguồn. Foundation có adapter BM25 riêng | Test retrieval chạy với dữ liệu Django. Test có câu trả lời sinh/kết quả provider dùng mock. Chưa đo groundedness mô hình thật hoặc có vector index đã triển khai. [RAG](../../aiassist/services.py#L1132) · [Adapters](../../aiassist/adapters.py) · [LLMOps tests](../../aiassist/test_llmops.py). |
| Music Tutor | Tư vấn âm nhạc theo rule, hướng dẫn an toàn, kế hoạch luyện, tiến độ, hồ sơ và log luyện tập theo tài khoản khi người dùng sử dụng tính năng cá nhân hóa | Test logic rule/profile với DB test. Nhận diện nốt, pitch/rhythm từ bản thu hoặc huấn luyện nghe/giọng tự động còn là định hướng. [Music Tutor](../../aiassist/music_tutor.py) · [Tests](../../aiassist/test_kmg_companion.py). |
| Student Companion | Hướng dẫn học tập, thói quen luyện và các câu hỏi thích hợp ở nhánh có quy tắc, kèm giới hạn an toàn; hỏi nghiệp vụ chuyển vào handler tương ứng | Test ba nhóm năng lực và các biến thể tiếng Việt. Chưa có đo tác động học tập thực tế, thời khóa biểu học viện động hay năng lực tư vấn chuyên gia được nghiệm thu. [Companion](../../aiassist/music_tutor.py) · [Tests](../../aiassist/test_ai_consolidation.py). |
| AI Studio | Quản lý tri thức/prompt, trạng thái duyệt, xem thống kê, chạy eval/pipeline và xuất JSONL. Web gọi management command; pipeline mặc định có tác động nội bộ đến seed/post-mortem/output trong môi trường chạy | Test quyền, bộ lệnh và định dạng xuất trong môi trường test. AI-10 chờ duyệt. Nhánh CLI gửi tuning là mã tùy chọn, chưa nghiệm thu submit hoặc mô hình fine-tune. [Studio](../../aiassist/views.py) · [Command](../../aiassist/management/commands/run_training_pipeline.py) · [Phát hiện](SYSTEM_OVERVIEW.md). |
| Business Queries | Các handler backend xử lý lịch luyện, hồ sơ tuyển, đào tạo, đánh giá, tiến độ ban, tóm tắt tài chính và phân tích CLB; intent cá nhân khác xử lý vé/việc/sự kiện theo handler | Test dùng dữ liệu DB cách ly và actor thật trong Django. Đây là đọc nghiệp vụ có kiểm quyền; chưa có action AI tự ghi dữ liệu hoặc duyệt giao dịch được nghiệm thu. [Queries](../../aiassist/business_queries.py) · [Tests](../../aiassist/test_business_queries.py). |
| Provider Gateway | Hợp đồng Gemini/OpenAI-compatible, local/Ollama và mock; có chuyển provider theo cấu hình, timeout, circuit, giới hạn và fallback. SSE có nhánh đọc stream provider khi đủ điều kiện | Test bộ phân tích và luồng HTTP với stub/mocks, kể cả test có chữ live trong tên. Bằng chứng là contract transport, chưa có benchmark Local LLM trên máy dự án. [Provider](../../aiassist/providers.py) · [Tests](../../aiassist/test_providers.py). |
| Egress Policy | Xếp lớp payload, kiểm endpoint local tin cậy; gateway Cloud chỉ với PUBLIC đã được xử lý redaction, chặn Cloud cho nhóm cao hơn kể cả fallback. App kiểm thêm phiên/log/citation theo luồng | Test lớp bảo vệ, redaction, lịch sử và không lộ context. Phạm vi kết luận là gateway đang test; lệnh tuning có đường HTTP riêng cần kiểm duyệt FRZ-01. [Egress](../../aiassist/egress.py) · [Privacy](../../aiassist/privacy.py) · [Test RC](../../aiassist/test_rc1_security.py). |
| Foundation agent | Tạo Actor ở server, adapter retrieval/tool registry đọc có quyền và thử khi `AI_FOUNDATION_AGENT` bật; luồng JSON dùng nhánh này khi không có history rồi fallback về đường thường khi cần | Flag mặc định tắt. Tool roundtrip dùng mock, test retrieval lọc scope chạy logic thật. Chưa có năng lực tác tử Cloud/local được nghiệm thu. [Settings](../../config/settings.py) · [Tests](../../aiassist/test_foundation_integration.py). |

```mermaid
flowchart LR
    Q[Chat JSON hoặc SSE] --> S[Chuẩn hóa và kiểm chính sách]
    S --> I[Intent đã biết]
    I --> B[Rules hoặc truy vấn backend theo actor]
    S --> M[Music Tutor hoặc Student Companion]
    S --> R[RAG và nhánh Foundation tùy cờ]
    R --> A[Lọc nguồn và phân loại context]
    A --> G[Gateway và egress]
    G --> F[Provider cho phép hoặc fallback]
```

`AIInteractionLog` giữ trường nội dung đã lọc và metadata cho luồng phù hợp, không có FK người dùng hoặc IP. Feedback dùng token ký, giới hạn thời gian và ghi một lần. Hồ sơ luyện tập có quan hệ với người dùng và chính sách riêng. [Models](../../aiassist/models.py) · [View](../../aiassist/views.py).
