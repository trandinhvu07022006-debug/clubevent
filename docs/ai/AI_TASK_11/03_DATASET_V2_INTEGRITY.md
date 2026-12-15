# Dataset v2

| Tệp | Dòng | SHA-256 | Khớp |
| --- | --- | --- | --- |
| kmg_ai_knowledge_candidates.jsonl | 46 | 4114ccc2d92a996da3930ab1f7027ab9034e8a3e7be1170477c369ee224d5ab1 | True |
| kmg_ai_music_knowledge_delta.jsonl | 24 | 66df87699c2560a1a927bc44daf490e8db973ca2c3019635d94e468aaaeffa8f | True |
| kmg_ai_music_scenarios_delta.jsonl | 200 | 8f38c5cfd89ca92a876cb2dc0b82fccf9aaa6abd92c4a3fa362421688e9b473e | True |
| kmg_ai_scenario_bank.jsonl | 317 | f054a0171fb5d5cb2099b1a671bde3548deffe005733da97387bb2ddfaf1f560 | True |

JSONL đọc UTF-8 strict và parse đủ. NFC câu gốc 317/317. Validator dự án chấp nhận 46/46 knowledge. Trùng ID, nội dung chuẩn hóa, câu gốc chuẩn hóa và query variant chuẩn hóa đều **0**. 24/24 dòng delta tri thức và 200/200 dòng delta scenario giống hệt phần tử của tập chính. Không thiếu linked_case_id. Tổng **94** variant, **411** input. 24 mục âm nhạc không có URL nguồn trong file, dù có ghi chú và case tham chiếu. Văn bản và schema hợp lệ không thay cho duyệt nội dung.

| Route | Canonical |
| --- | --- |
| public_kb | 43 |
| public_db | 16 |
| clarify | 5 |
| authorized_db | 63 |
| draft | 19 |
| authorized_guide | 11 |
| deny | 14 |
| fallback | 5 |
| general_coaching | 141 |

Toàn bộ kịch bản đang là proposed trong development_scenarios. Giữ nguyên các file v2 và expected_behavior. Delta không nhập thêm. Dữ liệu benchmark không dùng huấn luyện trực tiếp. [Manifest](../../../aiassist/datasets/v2/manifest.json)
