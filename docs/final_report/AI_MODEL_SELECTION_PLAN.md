# Phương án chọn mô hình Local LLM

Máy dev đã ghi nhận Intel Core i5-12500H, RAM 16 GB và RTX 3050 Laptop 4 GB VRAM. Những tài nguyên này xác định dải thí nghiệm ban đầu. KV cache, phiên bản runtime, context, lượt song song và phần VRAM của hệ điều hành phải đo cùng trọng số. [Phần cứng trong hồ sơ trạng thái](../AI_DEVELOPMENT_STATE.md) · [Mốc Local LLM](../LOCAL_LLM_READINESS.md).

| Cấu hình | Mục đích và điều kiện vào vòng đo |
|---|---|
| R0 · Rules + Business Queries + retrieval hiện có | Mốc chất lượng, độ phủ câu trả lời có nguồn và chi phí khi không có mô hình. Sử dụng cùng snapshot/context và các cơ chế từ chối hiện tại cho phần so được. |
| L1 · Qwen2.5-1.5B-Instruct-GGUF Q4_K_M | Ứng viên đầu vì quy mô nhỏ; model card ghi Apache 2.0. Khóa revision/sha, xác minh giấy phép của bản đã chọn và test tiếng Việt trên tập riêng. [Model card Qwen 1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF). |
| L2 · Qwen2.5-3B-Instruct-GGUF Q4_K_M | Ứng viên so sánh gần cấu hình local hiện có. Model card ghi `qwen-research`. Chủ dự án xác nhận phạm vi sử dụng phù hợp trước khi đưa vào vòng thí nghiệm hoặc dùng rộng hơn. Hạn chế 4 GB được đánh giá bằng peak VRAM và OOM thực tế. [Model card Qwen 3B](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF). |

## Ma trận phần cứng đề xuất

1. Chọn **một** runtime và giữ cố định giữa hai mô hình. `llama.cpp` có máy chủ tương thích OpenAI; đối chiếu yêu cầu JSON/SSE, thành phần request và giới hạn endpoint của gateway. Ollama là khả năng theo cấu hình đã có, chỉ dùng làm phương án dự phòng nếu runtime được duyệt không chạy được. [Tài liệu llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [Gateway KMG](../../aiassist/providers.py).
2. Kiểm tra context 2.048 rồi 4.096 token, một luồng, prompt/cap giống nhau. Ghi GPU offload, loại KV cache, driver, quantization, tokenizer/template, bộ nhớ còn trống và quyền truy cập endpoint loopback. Cố định cấu hình cho benchmark chính sau vòng hiệu chỉnh trên tập dev.
3. Đo peak RAM/VRAM, OOM, TTFT/tokens mỗi giây, p50/p95 cuối luồng, lỗi parsing/timeout. Đo riêng warm/cold. Nếu 3B chịu áp lực bộ nhớ thì đánh dấu cấu hình đó fail; nếu thử offload/CPU thì báo cáo riêng để tránh so với GPU thuần như cùng cấu hình.
4. Chọn cấu hình rẻ và nhanh nhất qua gate chất lượng/an toàn. Khi chưa qua gate, giữ Rules/RAG và báo lỗi hoặc độ phủ. Không gán hiệu năng dự kiến cho phần cứng trước đo. [Protocol và ngưỡng](AI_EXPERIMENT_DESIGN.md).

Kế hoạch dùng cùng snapshot KMG, không đưa dữ liệu ra Cloud, chưa cài runtime và chưa tải trọng số trong giai đoạn đóng băng.
