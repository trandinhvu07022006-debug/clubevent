# Việc tiếp theo và bàn giao Git

1. Thu thập hoặc xác minh người chơi và phiên của corpus thí điểm. Lấy bằng chứng về đầu ngón, tiếp xúc, thế bấm và lỗi. Duyệt độc lập trước khi chọn Validation và đóng băng Test.
2. Chạy A/B/C với checkpoint đã đăng ký trên bộ đã duyệt. Đối chiếu ảnh sai và tỷ lệ bị từ chối theo người chơi hoặc điều kiện. Sau khi đủ bằng chứng mới cân nhắc thay thuật toán mặc định.
3. Bổ sung quản lý phiên bản dữ liệu có lịch thu gom tệp riêng, luồng duyệt nhiều chuyên gia nếu cần và COCO khi thống nhất schema. Để CLI làm tác vụ lâu trong giai đoạn này.
4. Phê duyệt nguồn tải audio, dung lượng và giấy phép trước khi chuẩn bị corpus. Triển khai DSP từ fixture synthetic đến bản ghi thật theo thiết kế.

**Nhánh bàn giao** · `feature/kmg-music-coach-research-lab` từ `69155f96a1f99b17e3f328affb569598fe1e5a1b`. Mã Foundation ở trạng thái working tree để review. Các thay đổi SQL và Tài chính đang làm nằm ở checkout chính.

Các nhóm tệp để review và stage sau khi có phê duyệt:

- Môi trường/tài liệu: `.gitignore`, `config/settings.py` và `docs/music-coach-research/`.
- Debug và tích hợp Studio: `aiassist/urls.py`, `aiassist/views.py`, `aiassist/music_coach/research/{urls,studio,pipeline}.py`, `templates/aiassist/studio.html`, `templates/aiassist/research/` và hai asset `music_research`.
- Data/Eval: `music_coach_data/models.py`, `music_coach_data/migrations/0002_research_dataset_ownership.py`, `music_coach_data/studio.py`, hai lệnh có tên `music_coach_research` và `aiassist/music_coach/research/experiment.py`.
- Audio và QA: `aiassist/music_coach/research/audio.py`, `aiassist/music_coach/research/test_studio.py` và tài liệu tương ứng.

```powershell
git status --short --branch
git diff --check
git diff -- config/settings.py aiassist/urls.py aiassist/views.py music_coach_data/models.py
git ls-files --others --exclude-standard
# Stage theo danh sách đường dẫn tường minh sau khi duyệt từng nhóm.
git diff --cached --check
git diff --cached --stat
```
