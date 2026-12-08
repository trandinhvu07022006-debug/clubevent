# Giao thức đánh giá

| Phương án | Tín hiệu đầu vào | Câu hỏi kiểm tra |
|---|---|---|
| A | MediaPipe + hình học hiện tại | Baseline hoạt động thế nào trên cùng dữ liệu? |
| B | Đầu ngón được duyệt + hình học A | Với mốc đầu ngón tham chiếu, ánh xạ dây/ngăn còn sai bao nhiêu? |
| C | MediaPipe + hình học có thể hiệu chỉnh hai thanh ngăn trong | Các mốc thanh ngăn có cải thiện dự đoán sau khi đo chi phí đánh dấu không? |

Chốt tham số bằng Validation. Giữ người chơi và các phiên liên thông trong cùng một nhóm. Lượt test đã ghi khóa việc thay đổi split để giữ danh tính giao thức. Corpus 20 ảnh chỉ dùng hồi quy. So sánh mô hình trên cùng checksum manifest, split và phiên bản nhãn.

CLI kiểm tra SHA-256 checkpoint đã đăng ký trong **Thực nghiệm và mô hình**. Chọn adapter MediaPipe cho checkpoint đang chạy. Với adapter khác, viết lớp trả danh sách tay với 21 mốc chuẩn hóa, giữ contract mô hình và một code/version riêng. Chạy smoke test và đóng băng tham số trước khi dùng test.

```powershell
& $researchPython manage.py run_music_coach_research --dataset pilot --dataset-version 1 --model-code hand-landmarker --model-version v1 --experiment-id validation-001 --split validation --checkpoint $env:MUSIC_COACH_MODEL_PATH --settings=config.settings_local
```

Thay các mã bằng metadata đã nhập trên database nghiên cứu. Runner lưu ID, HEAD Git, dấu hiệu mã đang sửa, checksum mã pipeline, split, phiên bản dataset, manifest SHA-256, checkpoint, tham số, runtime, seed và thời gian. Kết quả từng ảnh cùng metrics nằm trong EvaluationRun. Trang Studio có thể so tối đa hai lượt, xem coverage, confusion matrix và trường hợp sai hoặc thiếu bằng chứng rồi tải JSON hoặc Markdown.

Tỷ lệ phát hiện chia số ảnh. Sai số UV được đối chiếu bằng pixel trên khung phân tích và có số mẫu ghép. Accuracy dây/ngăn coi điểm GT bị loại là sai. Exact Match so tập ô quan sát cho mẫu đủ thông tin tiếp xúc. Precision, recall, F1, FPR và FNR dùng nhãn đúng/sai được duyệt. Coverage chia số kết luận cho số ảnh. Selective accuracy chỉ đo trên mẫu có kết luận cùng nhãn đúng/sai. Mẫu số bằng 0 trả N/A. P50/P95 dùng thời gian từng ảnh và công đoạn.

Fixture synthetic đã kiểm chứng chuỗi quản lý dữ liệu, registry và A/B/C. Chất lượng trên ảnh thật độc lập đang chờ dữ liệu đã duyệt. [Kết quả trên corpus hồi quy](EXPERIMENT_RESULTS.json)
