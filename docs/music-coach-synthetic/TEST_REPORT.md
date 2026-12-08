# Báo cáo kiểm thử và bàn giao v0.4.1

| Kiểm tra | Trạng thái | Bằng chứng |
|---|---|---|
| Django system check và migration drift | PASS | SQLite và MySQL trả 0 vấn đề và 0 migration mới |
| Music Coach, Data Foundation, quyền truy cập, cách ly synthetic | PASS | 69 ca tập trung, gồm 8 ca mới, 4,645 giây |
| SQLite toàn hệ thống | PASS | 795 ca, 774 đạt, 21 skip theo cấu hình backend, 236,732 giây |
| MySQL 8.4.13 toàn hệ thống cách ly | PASS | 795 ca, 791 đạt, 4 skip theo cấu hình, 299,243 giây |
| SQL seed, schema và rollback | PASS | 16 bảng, 8 voicing CV, 519 dòng seed, lần hai thêm 0 dòng trên cả hai backend |
| Synthetic media · CV · WAV | PASS | 196 checksum, 288/288 lượt CV, 92/92 audio có tiêu chí |
| Node Audio DSP hiện hành | PASS | 6 ca |
| KMG AI `evaluate_ai` | PASS | Ý định 38/38 dev, 22/22 holdout, 50/50 blind. Truy xuất 13/13 dev, 8/8 holdout. Che PII 6/6, bảo mật và Music/Companion 7/7, fallback đạt |
| Chrome qua Playwright | PASS | 4 cấu hình 1366/390 px × sáng/tối. Dashboard, PNG 960 px, lọc mẫu thiếu tay, biểu đồ và WAV mẫu trả A3. Lượt riêng trên cổng 8767 chạy CV Debugger với ảnh QA số 13 và đủ 21 mốc, render phép chiếu và kết quả |
| MediaPipe hồi quy ảnh QA | PASS | 20/20 ảnh giữ kết quả baseline khi bỏ độ trễ |
| Đo độ chính xác trên người chơi guitar thật | BLOCKED | Chờ dữ liệu có consent và ground truth được duyệt độc lập |
| Chấm tên hợp âm đa âm | NOT RUN | 8 WAV xử lý để thăm dò phổ. YIN dùng để đo nốt đơn |
| CI tại baseline `0ec9eb1` | PASS | [GitHub Actions, 4/4 job](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/48072732139) |
| CI trên nhánh v0.4.1 | NOT RUN | Commit bàn giao cục bộ, chờ phê duyệt push |

Hai lượt toàn hệ thống chạy **795 ca mỗi backend**, gồm KMG AI, Knowledge/RAG, Show, Ticketing, Finance, Accounts, Workspace và Chat. Lượt tập trung có phần trùng với full suite. CV, audio, Chrome và hồi quy ảnh là các phép đo riêng. Các cổng bắt buộc đã chạy đều đạt.

Log SQL và báo cáo từng mẫu nằm tại `.local-pilot/synthetic-runs/20261208T145943Z-8da3a946/`. [Kết quả và sai số](EXPERIMENT_RESULTS.md) · [Hướng dẫn trình diễn 5 phút](DEMO_GUIDE.md)

## Phạm vi thay đổi

| Nhóm | Tệp |
|---|---|
| Research | `aiassist/music_coach/research/{demo,urls,synthetic_demo,synthetic_kit,synthetic_runner,test_synthetic}.py` |
| SQL | `music_coach_data/{research,synthetic_sql}.py` |
| Công cụ QA | `deployment/music_coach_qa/{check_databases.py,run_academic_demo.py,run_synthetic_audio.mjs}` |
| Cấu hình | `config/settings.py` |
| Giao diện | `static/js/music_audio_demo.js`, `templates/aiassist/research/{audio_demo,demo,synthetic_demo}.html` |
| Tài liệu | `docs/AI_DEVELOPMENT_STATE.md` và 13 tệp dưới `docs/music-coach-synthetic/` |

Worktree bàn giao `D:\clubevent\kmg-synthetic-dataset-evaluation`, nhánh `feature/kmg-synthetic-dataset-evaluation`. Bộ ZIP, media, checkpoint, DB tạm, tài khoản tạm và log chi tiết ở máy chạy. Bộ hồ sơ bàn giao gồm mã nguồn, báo cáo tổng hợp và manifest trống cho ảnh thật.

Lệnh push đề xuất chờ chủ dự án duyệt.

```powershell
git push -u origin feature/kmg-synthetic-dataset-evaluation
```
