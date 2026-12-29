# V8 · Vướng mắc

| Mã | Nội dung | Ảnh hưởng | Cần gì để gỡ |
|---|---|---|---|
| B-01 | `pillow` 13.0.0 có CVE-2026-137940 và chưa có bản vá (13.0.0 là bản mới nhất trên PyPI ngày 30/12/2026) | Job `dependency-audit` trên CI vẫn đỏ. Không tắt cảnh báo | Chờ Pillow phát hành bản vá, rồi nâng `requirements.txt` |
