# Music Coach v0.3.1 Research Baseline

Baseline `69155f96a1f99b17e3f328affb569598fe1e5a1b`. Worktree nghiên cứu `feature/kmg-music-coach-research-lab`. Đối chiếu nguồn ngày 08/12/2026.

## Dataset Research

Kiểm tra 144 PNG cục bộ trong manifest gốc. SHA-256 và kích thước ảnh khớp. Ghép theo đúng thành phần ZIP, phân vùng công bố và tên ảnh trong COCO. Tìm thấy 144/144 polygon trong 32 nhóm video nguồn. Có 116 ảnh từ nhánh train nguồn và 28 từ nhánh test nguồn. Trong 144 polygon, 130 có bốn đỉnh, 13 có năm và một có sáu. Sáu ảnh được xem trực tiếp cùng lớp phủ polygon. Các polygon đánh dấu đường bao gỗ của cần đàn. Chúng dùng được làm vùng tìm kiếm khi đề xuất điểm và lọc tay bấm. Bốn mốc hiệu chỉnh cần các giao điểm dây ngoài cùng tại đầu lược và thanh ngăn 3, vì vậy cần xác minh trực tiếp trên ảnh. [Nguồn Kaggle v1](https://www.kaggle.com/dsv/2873933)

| Tệp đã kiểm tra | Số ảnh toàn tệp | SHA-256 |
|---|---:|---|
| `fretboard_labels_train_coco.json` | 250 | `f92cac01df3caa76d562a0473fb0cf39665b9bd7182ffe10c75d10ab50cab213` |
| `fretboard_labels_test_coco.json` | 105 | `58585ac9041515cecca90e6b9fcbb679991418fe2ca628560af5c12a88c006c8` |

Mỗi bản ghi COCO có tên khung hình, kích thước và ID ảnh. Tiền tố tên ảnh cho biết nhóm video nguồn. Chưa xác minh được mã giả danh của người chơi hoặc quan hệ giữa nhóm video và phiên ghi hình thực. Mô tả nguồn cho biết hai bộ ảnh/ký âm lấy từ cùng video nhưng tên khung hình giữa hai bộ khác nhau. Timestamps của tập tablature chỉ đủ để liên kết khung hình tablature với thời gian âm thanh trong chính tập đó. Chưa tìm thấy ánh xạ thời gian hoặc ảnh trùng khớp được kiểm chứng giữa hai bộ. Số người chơi xác minh theo từng ảnh và số khung hình ghép được tablature đều bằng 0. [Mô tả cấu trúc và quy ước nhãn nguồn](https://www.kaggle.com/dsv/2873933)

Để ghép ở bước sau, yêu cầu bảng ánh xạ của nguồn hoặc đối chiếu cả hai bộ với cùng mốc thời gian video, sau đó kiểm tra thủ công khung hình trước và sau quanh điểm đổi thế. Nếu dùng trùng nội dung ảnh, dùng hash ảnh đã giải mã và chỉ nhận cặp ghép một-một. Để chia tập theo người và phiên, cần bảng xác nhận từ nguồn hoặc hồ sơ do chủ dự án cung cấp. Giữ cả 144 ảnh ở trạng thái chưa chia tập KMG. Hai tệp JSON gốc và `PILOT_POLYGON_AUDIT.json` lưu cục bộ bên cạnh `pilot-media`. [Kiểm tra nguồn có thể chạy lại](../../aiassist/music_coach/research/source_audit.py)

## Research Lab

Mở **AI Studio → Nghiên cứu Music Coach → Dữ liệu và nhãn**. Chỉ chủ bộ dữ liệu và reviewer được chỉ định mới truy cập bộ ảnh riêng. Dùng quyền AI Studio hiện có cho cả hai. Chủ tạo đề xuất và sửa nhãn. Reviewer đối chiếu đề xuất trên ảnh, cho phép dùng trong bản nháp hoặc loại bỏ. Chủ lưu và gửi nhãn sau khi kiểm tra. Reviewer duyệt lại bản nhãn hoàn chỉnh. Lịch sử giữ phiên bản, ảnh chụp dữ liệu nhãn và nguồn của nhãn. Bộ lọc hỗ trợ ảnh theo hợp âm, người chơi, phiên, điều kiện, loại lỗi, trạng thái nhãn và đề xuất chờ duyệt.

Đề xuất dùng MediaPipe Hand Landmarker cho đầu ngón. Polygon nguồn giúp xác định tay gần vùng cần đàn khi có nhiều tay. Để đề xuất hai giao điểm tại ngăn 3, cung cấp hai giao điểm đầu lược theo thứ tự dây 6 và dây 1 cùng polygon bốn đỉnh hoặc điểm theo hướng thân đàn sau ngăn 4. Thuật toán đo các đỉnh tương phản dọc cần đàn và bỏ qua trường hợp khoảng cách thanh ngăn không đủ rõ. Mốc đề xuất lưu riêng dưới trạng thái chờ duyệt. Các trường tiếp xúc, dây, ngăn, hợp âm và verdict cần gán bằng quan sát. Mẫu test chỉ dùng nhãn độc lập. Mẫu từng hiển thị đề xuất bị loại khỏi test ngay cả khi đề xuất bị từ chối. [Thuật toán đề xuất và CLI Python](../../aiassist/music_coach/research/suggestions.py)

Với một ảnh thật từ phần train nguồn, kết hợp polygon gốc và hai mốc đầu lược đặt để thử, CLI trả bốn đầu ngón chờ duyệt và từ chối đưa ra mốc cần đàn vì `ambiguous_spacing`. Đây là một lần chạy kiểm tra luồng trên ảnh thật. Chưa định lượng được độ chính xác của đầu ngón hoặc tỷ lệ mốc cần đàn hữu ích.

## Nhập bộ ảnh thật

Tạo phiên bản bộ ảnh, xác nhận phạm vi đồng ý và chỉ định reviewer trong AI Studio. Giữ ảnh gốc và hồ sơ đồng ý ở ngoài Git. Lập manifest JSON với `schema_version` bằng `1` và danh sách `samples` gồm tối đa 500 ảnh. Mỗi hàng có `media_ref` tương đối trong thư mục ảnh, `sha256`, `subject_code` giả danh, `session_id` đã xác minh, `consent_ref` tham chiếu hồ sơ, `consent_confirmed` bằng `true`, và `conditions` từ lựa chọn trong Lab. Có thể thêm `board_roi` là polygon chuẩn hóa theo ảnh đã xoay EXIF. Quy ước mã phiên dùng nhất quán giữa tất cả ảnh để các ảnh cùng phiên luôn vào cùng một nhóm.

```powershell
python manage.py intake_music_coach_images --settings=config.settings_local --dataset PILOT_CODE --dataset-version VERSION --owner OWNER --manifest PRIVATE_MANIFEST.json --media-root PRIVATE_MEDIA
```

Lệnh mặc định chỉ kiểm tra. Thêm `--apply` sau khi đối chiếu đích DB, quyền dùng và kết quả kiểm tra manifest. Ảnh trùng có cùng metadata được giữ nguyên khi chạy lại. Công cụ dừng nếu dữ liệu trùng khác metadata hoặc thuộc corpus hồi quy cũ. Khi phải chạy lại một đợt nhập đã gián đoạn, công cụ kiểm tra lại các ảnh đã lưu rồi tiếp tục phần còn lại. Chia tập trước khi dùng đề xuất. Nếu chưa biết người hoặc phiên, giữ nguồn ngoài Dataset Lab cho đến khi xác minh. [Lệnh nhập](../../music_coach_data/management/commands/intake_music_coach_images.py)

Các lệnh ghi Research Lab đối chiếu kết nối hoạt động với DB đã chỉ định. SQLite cục bộ được ghim vào `.local-pilot/db.sqlite3` của worktree. Cấu hình MySQL nghiên cứu dùng tên chuyên dụng `kmg_research_*` và xác nhận tên qua `SELECT DATABASE()`. Production khóa Lab. Audit lưu thao tác duyệt và thay đổi quyền. Nội dung ảnh phục vụ qua route kiểm tra quyền và private vault. Lịch sử nhãn và đề xuất sử dụng JSON annotation hiện có của `DatasetSample`. V0.3.1 dùng 16 bảng Data Foundation hiện hành.

## Experimental Evaluation

A sử dụng MediaPipe và hình học gốc. C giữ nguyên biến thể chiếu phối cảnh đã khóa. B nhận đầu ngón độc lập đã được duyệt và dùng hình học gốc để cô lập lỗi ánh xạ. Tiếp xúc đã xác minh dùng để đo dây, ngăn và exact match. Trường hợp thiếu nhãn tiếp xúc làm giảm số mẫu đủ điều kiện thay vì biến nó thành nhãn lỗi. Cả hai baseline được chạy lại trên bộ 20 ảnh thăm dò. Mỗi baseline trả 0 khớp, 7 khác biệt, 13 thiếu bằng chứng. Tỷ lệ một bàn tay đủ 21 điểm là 13/20. Đây là số trạng thái thực thi trên ảnh hiệu chỉnh gần đúng. [Giao thức đánh giá](EVALUATION_PROTOCOL.md)

Coverage tính trên toàn bộ ảnh. Labeled coverage tính riêng trên verdict đã biết. Selective accuracy và selective confusion chỉ tính thuộc giao của verdict đã biết với dự đoán quyết định. Báo riêng abstention theo verdict `correct`, `incorrect`, `unknown`. Tỷ lệ cảnh báo sai và bỏ sót của luồng đánh giá sử dụng cả abstention vì kết quả thiếu bằng chứng không tạo cảnh báo. Mẫu số bằng 0 trả `null`. Loại bỏ kết luận về cải thiện cho đến khi có kết quả trên test độc lập đã khóa.

Metadata sử dụng `EvaluationRun` và `ModelVersion` hiện có. CLI lưu Git HEAD, trạng thái dirty, hash mã nguồn, tham số, phiên bản và checksum manifest/split, phiên bản thư viện và SHA-256 checkpoint. Runner xác minh các giá trị thay đổi trước khi lưu. Dùng Python 3.12 cho MediaPipe. Công cụ hoạt động qua CLI ngoài tiến trình web khi cần. [Lệnh thực nghiệm](../../music_coach_data/management/commands/run_music_coach_research.py)

## Vấn đề đang mở

| Vấn đề | Trạng thái | Điều kiện để hoàn thành |
|---|---|---|
| Phân nhóm 144 ảnh để dùng cho đánh giá | BLOCKED | Có roster nguồn hoặc người chơi và phiên được chủ dự án xác nhận cho corpus thay thế |
| Ground truth cho B và đo cải thiện A/C | BLOCKED | Ảnh thật có quyền, split độc lập, đầu ngón/tiếp xúc đã được chuyên môn duyệt |
| Đề xuất bốn mốc từ ảnh chưa hiệu chỉnh | BLOCKED | Đề xuất thanh ngăn hiện cần hai điểm đầu lược và hướng. Đánh giá độ hữu ích khi có mẫu duyệt |
| Tái sử dụng tablature | BLOCKED | Bằng chứng liên kết khung hình, timestamp và quy ước mã nhãn đã xác minh |
| Đánh giá audio trên GuitarSet/IDMT | NOT RUN | Thiết kế có sẵn. Cần duyệt phạm vi tải và bản ghi |

[Thiết kế audio](AUDIO_BASELINE_DESIGN.md) · [Kết quả kiểm thử và bàn giao](V031_TEST_REPORT.md)
