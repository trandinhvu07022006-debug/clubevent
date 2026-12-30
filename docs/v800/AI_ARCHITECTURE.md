# Kiến trúc KMG AI

![Thành phần](uml/svg/ai-kien-truc.svg)

KMG AI trả lời bằng luật, số liệu của CLB và kho tri thức đã duyệt. Mặc định không gọi mô hình ngôn ngữ nào, nên không tốn phí, chạy được khi mất Internet và cho cùng một câu trả lời mỗi lần hỏi. Không nên giới thiệu đây là "AI tự học".

## Thứ tự xử lý một câu hỏi

1. Che số điện thoại, email và mã riêng trong câu hỏi (`privacy.py`).
2. Bắt câu dò mật khẩu, giả vai, hỏi vé người khác (`router.py`). Vi phạm thì từ chối.
3. Ghép câu nối tiếp với câu trước, ví dụ "còn Ban kia thì sao" (`followup.py`). Quyền được kiểm lại từ đầu cho câu đã ghép.
4. Tách thời gian, Ban, sự kiện (`understanding.py`).
5. Khớp với 27 chủ đề số liệu (`insights.py`). Mỗi chủ đề gọi đúng hàm và đúng quyền mà trang web dùng, chỉ đọc.
6. Không có chủ đề số liệu thì tìm trong kho tri thức (`knowledge_match.py`): câu hỏi phải phủ ít nhất 70% từ khoá. Dưới mức đó thì nói không chắc, không đoán.
7. Vẫn không có thì nêu các việc trợ lý làm được.

Trả lời gửi dần về trình duyệt qua SSE, kèm nguồn và liên kết tới trang gốc.

## Quyền và riêng tư

- Trợ lý không có quyền riêng. Người hỏi thấy gì trên web thì trợ lý trả lời tới đó.
- Trợ lý chỉ đọc. Soạn thảo việc hoặc thông báo cho ra bản nháp, người dùng tự bấm lưu.
- Giới hạn lượt hỏi theo người dùng và địa chỉ mạng.

## Khi bật mô hình ngôn ngữ

| `AI_PROVIDER` | Chạy ở đâu | Dữ liệu được gửi |
|---|---|---|
| `mock` (mặc định) | Không gọi mô hình | Không |
| `local`, `ollama` | Máy của CLB | Công khai và nội bộ, trong máy |
| `gemini`, `openai` | Dịch vụ ngoài | Chỉ dữ liệu công khai đã che thông tin riêng |

Hai lựa chọn cuối cần thêm `AI_ALLOW_EXTERNAL_PROVIDERS=1`. Khi đó `egress.py` chặn mọi dữ liệu nội bộ, mật hoặc cá nhân; mô hình chạy tại chỗ lỗi cũng không chuyển sang dịch vụ ngoài với loại dữ liệu này. Có ngắt mạch khi lỗi liên tiếp và hạn mức ký tự mỗi ngày.

## Đo chất lượng

| Bộ đo | Nội dung | Chạy bằng |
|---|---|---|
| 424 câu V8 | Chia 215 câu dùng khi sửa và 209 câu giữ riêng | `aiassist/test_v8_questions.py` |
| Hội thoại nối tiếp và theo tài khoản | Kiểm cả câu trả lời lẫn việc không lộ dữ liệu | `aiassist/test_v8_dialogues.py` |
| 411 câu có từ trước V8 | Chấm theo tuyến xử lý | `deployment/v734/ai_gate.py` |

Kết quả mới nhất nằm ở [V8_TEST_MATRIX.md](../V8_TEST_MATRIX.md), mỗi bộ ghi riêng, không gộp thành một con số.

Giới hạn của phép đo: phần giữ riêng do cùng một người soạn với phần dùng khi sửa, nên chưa thay được câu hỏi thật của thành viên. Bộ 411 câu còn vướng bộ chấm, xem mục B-02 trong [V8_BLOCKERS.md](../V8_BLOCKERS.md).

## Kho tri thức

Mỗi mục có mức hiển thị, ngày hiệu lực và trạng thái duyệt. Chỉ mục đã duyệt, còn hiệu lực và đúng mức hiển thị mới được dùng. Người có quyền AI Studio thêm và duyệt mục mới.
