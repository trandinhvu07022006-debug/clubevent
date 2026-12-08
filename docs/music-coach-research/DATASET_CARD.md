# Dataset Card · Pilot ảnh guitar

## Nguồn và hiện trạng

- **144 ảnh PNG riêng biệt** lấy từ 32 video trong phần phân đoạn cần đàn của Guitar Transcription Dataset v1. Hai tác giả Dhiren Wijesinghe và Jackson Lightfoot ghi hình và gán nhãn nguồn. Chọn đều theo video và theo chỉ số khung hình, trước khi chạy dự đoán. Mỗi ảnh có đường dẫn chính xác trong ZIP, mã video nguồn và SHA-256. [Công bố và giấy phép nguồn](https://www.kaggle.com/datasets/jacksonlightfoot/guitar-transcription-dataset/versions/1) · [Manifest nguồn](PILOT_SOURCE_MANIFEST.json)
- Tệp gốc nằm tại `.local-pilot/venv/music-coach-research/pilot-media`. Giấy phép CC BY-NC-SA 4.0 áp dụng cho nghiên cứu phi thương mại. Kho Git chỉ chứa metadata và ghi công nguồn. [Điều khoản CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- **0 ảnh đã duyệt cho benchmark KMG**. Tất cả 144 ảnh đang chờ xác minh người chơi, gán nhãn và phân tập. Mã video nhận diện nhóm video nguồn. Công bố ghi nhận hai người chơi nhưng chưa cung cấp ánh xạ người chơi cho từng khung hình trong manifest pilot. Hai tệp COCO v1 khớp 144 ảnh qua đường dẫn gốc và kích thước. Polygon được giữ làm vùng gợi ý. Tablature vẫn chưa có bằng chứng ghép khung hình. [Đối chiếu nguồn v0.3.1](V031_TECHNICAL_REPORT.md)
- Tập hồi quy v0.2.1 gồm 20 ảnh đã hiệu chỉnh với nhãn hợp âm tác giả và mốc gần đúng. Tất cả 27 checksum trong manifest QA đều bị chặn khi nhập pilot. [Manifest hồi quy](../music-coach-qa/PHOTO_MANIFEST.json)

## Ghi hình, gán nhãn và duyệt

1. Ghi nhận quyền sử dụng và mã người chơi giả danh trước khi thu ảnh KMG. Gán mã phiên toàn cục, mã ảnh và hợp âm/thế bấm mục tiêu đã yêu cầu người chơi thực hiện. Nên có đủ mẫu đúng, sai, che khuất, nhiều góc và ánh sáng. Nguồn public hiện hữu có thể dùng chuẩn bị công cụ và duyệt tư liệu trong giới hạn giấy phép.
2. Mở ảnh trong Dataset Lab. Đánh dấu bốn mốc cần đàn và đo hai đầu thanh ngăn 1 và 2 khi nhìn rõ. Với từng ngón, đánh dấu đầu ngón, độ che khuất, trạng thái tiếp xúc và vị trí dây/ngăn. Chuyên môn đối chiếu điểm tiếp xúc với góc chụp bổ sung hoặc quan sát lúc ghi hình. Chọn `unknown` nếu bằng chứng thiếu.
3. Dùng mã người duyệt và ngày duyệt để xác nhận thủ công. Lab lưu riêng tọa độ đầu ngón và điểm tiếp xúc. Đề xuất detector chỉ xuất hiện trong ảnh ngoài test và phải qua duyệt riêng trước khi đưa vào bản nháp. Bản nháp chưa có xác nhận vẫn có thể lưu và nạp lại trên đúng ảnh theo checksum.
4. Phân cả người chơi và toàn bộ phiên vào cùng một nhóm. Khi một phiên có nhiều người, phân toàn bộ người và phiên liên quan như một nhóm. Tránh khung liền kề ở các tập khác nhau. Chốt độc lập train/validation/test sau khi có đủ người chơi đã xác minh. Để nguyên trạng thái chờ đối với 144 ảnh nguồn cho đến khi có thông tin này.

## Tích hợp schema đang có

Với bộ dữ liệu đã đăng ký chủ trong AI Studio, dùng các trang upload, duyệt và xuất trong [hướng dẫn Dataset Lab](DATASET_GUIDE.md). Ví dụ CLI bên dưới áp dụng cho bộ offline đã có hồ sơ duyệt thủ công.

Dataset Lab xuất JSON theo `DatasetSample.annotation`, kèm mã mẫu, mã người, split, khóa tương đối trong kho riêng và SHA-256. Các bảng `Dataset`, `DatasetSubject` và `DatasetSample` được dùng nguyên trạng. Duyệt quyền sử dụng của Dataset và đăng ký DatasetSubject có bằng chứng đồng ý hợp lệ trước khi nhập. Dùng một cơ sở dữ liệu nghiên cứu riêng.

```powershell
python manage.py music_coach_research_dataset import --dataset kmg-cv-pilot --dataset-version 1 --file sample.json --private-media D:/private-pilot --reviewed
python manage.py music_coach_research_dataset import --dataset kmg-cv-pilot --dataset-version 1 --file sample.json --private-media D:/private-pilot --reviewed --apply
python manage.py music_coach_research_dataset export --dataset kmg-cv-pilot --dataset-version 1 --file reviewed.json --private-media D:/private-pilot
```

Lượt đầu chỉ kiểm tra. `--reviewed` dành cho JSON đã được chuyên môn xác nhận. Lượt có `--apply` chèn một mẫu mới và từ chối ghi đè. Giữ bản nháp ngoài SQL trong lúc duyệt nếu dự định giữ cùng mã khi nhập bộ đã duyệt. Export chỉ nhận mẫu có quyền và trạng thái duyệt hợp lệ rồi kiểm tra checksum, trùng ảnh và trùng nhóm giữa các tập.
