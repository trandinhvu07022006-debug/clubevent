# V8 · Vướng mắc

| Mã | Nội dung | Ảnh hưởng | Cần gì để gỡ |
|---|---|---|---|
| B-01 | `pillow` 13.0.0 có CVE-2026-137940 và chưa có bản vá (13.0.0 là bản mới nhất trên PyPI ngày 30/12/2026) | Job `dependency-audit` trên CI vẫn đỏ. Không tắt cảnh báo | Chờ Pillow phát hành bản vá, rồi nâng `requirements.txt` |
| B-02 | Cổng `ai-quality-411` đòi ít nhất 370 câu đúng tuyến, nhưng bộ chấm `evaluate_kmg_ai.actual_route` không bao giờ trả về `draft`, `clarify` hay `authorized_guide`. 38 câu mang ba nhãn này luôn bị tính sai, nên trần là 373/411 | Job này còn đỏ dù chất lượng đã tăng. Kết quả đo: 230 câu trước V8, xem số mới nhất trong `docs/V8_TEST_MATRIX.md`. Hai mục hồi quy đã có từ trước V8 vẫn còn: KMG-008 trả lời đúng nhưng không trích K12, KMG-099 bị chấm trượt vì từ chối bằng `security_deny` khi phạm vi là `read_only` | Chủ dự án quyết định có cho sửa bộ chấm hay không. Không tự đổi bộ chấm, ngưỡng hay bộ câu hỏi |
| B-03 | Bài diễn tập khôi phục (BK-04) trong `.github/workflows/ci.yml`, dòng 543, so cứng 128 bảng. V8 thêm 5 bảng nên con số đúng là 133 | Job `docker-build-check` đỏ ở phép so này, dù sao lưu và khôi phục đã chạy xong | Đăng nhập GitHub hiện dùng không có quyền `workflow`, nên không đẩy được thay đổi trong `.github/workflows/`. Chủ dự án cấp quyền hoặc tự sửa 128 thành 133 |
