# Chuẩn bị bộ dữ liệu guitar thật

Tách ba nhóm nguồn: **synthetic fixtures** cho software testing, **public exploratory data** theo điều khoản nguồn và **KMG real research data** có consent, nhãn đã duyệt và split độc lập. [Manifest trống](REAL_DATA_MANIFEST_TEMPLATE.json)

1. Tạo mã giả danh của người chơi và mã phiên sau khi xác minh quyền sử dụng. Giữ tham chiếu hồ sơ consent trong kho riêng.
2. Ghi ảnh bàn tay và cần đàn, WAV guitar và video nếu có quyền. Video phải có timestamp hoặc offset để đồng bộ hình và tiếng. Ghi tuning, ánh sáng và mức che khuất.
3. Cho mỗi sample một ID và SHA-256. Dùng đường dẫn media tương đối. Ghi `subject_code/session_id`, hợp âm mục tiêu, nhãn đúng/sai, đầu ngón, điểm tiếp xúc và dây/ngăn. Dùng null/unknown khi chưa đủ bằng chứng.
4. Người duyệt độc lập đối chiếu annotation và hồ sơ consent. Lưu phiên bản nhãn, phạm vi quyền, thời điểm quyết định và mã reviewer.
5. Chia train/validation/test theo người chơi và phiên trước tuning. Giữ ảnh/video/WAV cùng phiên ở cùng một split. Chốt checksum tập test và ghi trước tiêu chí.
6. Dataset Lab hiện hỗ trợ intake ảnh trong DB nghiên cứu. Chuyển riêng các mục ảnh sang schema của `intake_music_coach_images`. Template đa phương thức này phục vụ chuẩn bị và duyệt trước khi có giao thức nhập WAV/video.
