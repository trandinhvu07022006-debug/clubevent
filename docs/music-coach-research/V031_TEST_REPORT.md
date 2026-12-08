# Kiểm thử và bàn giao Music Coach v0.3.1

Cập nhật ngày 08/12/2026 trên `feature/kmg-music-coach-research-lab` tại baseline `69155f96a1f99b17e3f328affb569598fe1e5a1b` với thay đổi trong worktree.

| Kiểm tra | Trạng thái | Bằng chứng |
|---|---|---|
| Django regression toàn hệ thống, SQLite | PASS | 785 ca, 21 skip. DB và kho tệp tạm từ `config.settings_test`. |
| Django regression toàn hệ thống, MySQL 8.4.13 | PASS | 785 ca, 3 skip. MySQL dùng cổng localhost và datadir tạm. |
| Schema, migration drift và seed idempotent | PASS | SQLite và MySQL, danh mục 16 bảng, tạo 519 dòng ở lượt đầu và giữ 519 ở lượt hai |
| KMG AI `evaluate_ai --with-migrate` | PASS | Ý định dev 38/38, holdout 22/22, blind 50/50. Truy xuất dev 13/13, holdout 8/8. Che PII 6/6 và bảo mật/Music/Companion 7/7. |
| Kiểm thử v0.3.1 riêng | PASS | 7 ca về ROI và thanh ngăn, proposal, nhãn unknown/abstention, giới hạn quyền ghi, holdout và nhập lại |
| Music Coach và Data Foundation với Python 3.12 | PASS | 59 ca tập trung sau rà soát mã |
| Chrome cục bộ | PASS | Debugger với checkpoint thật trên 390px và 1280px, giao diện sáng/tối. Hai tài khoản kiểm tra luồng đề xuất qua duyệt, lưu bản nháp, gửi và duyệt nhãn. Luồng duyệt dùng fixture UI. |
| Đối chiếu COCO v1 | PASS | 144/144 ảnh khớp nguồn và polygon. 0 người chơi được xác minh theo ảnh, 0 khung hình ghép tablature |
| Hồi quy A/C | PASS | 20/20 bản ghi từng mẫu giống lần chạy trước khi bỏ trường thời gian. Mỗi phương pháp trả 0 khớp, 7 khác biệt, 13 thiếu bằng chứng. |
| Thực nghiệm B và đánh giá trên test độc lập | BLOCKED | Chưa có ground truth đầu ngón/tiếp xúc đã duyệt và split độc lập |
| Chạy benchmark audio | NOT RUN | Chỉ đối chiếu nguồn và thiết kế thử nghiệm |
| GitHub Actions tại baseline | PASS | 4/4 job gồm SQLite, MySQL/Redis, Playwright và Docker |
| GitHub Actions trên worktree v0.3.1 | NOT RUN | Không có commit mới trên GitHub |

[GitHub Actions run 47881368153](https://github.com/trandinhvu07022006-debug/clubevent/actions/runs/47881368153)

So sánh SHA-256 của SQLite chính trước và sau kiểm tra cho cùng giá trị `9040ccfbde95c10564c5d4eeb713bfc3ee1817b731df389effb6f33f17386b38`. Ruff trên mã Python đã chỉnh, kiểm tra cú pháp JavaScript và `git diff --check` đều đạt.

## Tái lập tại máy phát triển

- SQLite dùng `python manage.py test --settings=config.settings_test --noinput`. Schema và seed dùng `python deployment/music_coach_qa/check_databases.py sqlite`. MySQL sử dụng cùng cấu hình test trên công cụ QA, thay nhóm test theo mặc định bằng toàn bộ `manage.py test --noinput`. Giữ KMG_ENV ở `test`.
- Trình đối chiếu nguồn là `python -m aiassist.music_coach.research.source_audit --media-root PILOT_MEDIA --manifest PILOT_SOURCE_MANIFEST.json --coco-dir SOURCE_LABELS --out AUDIT.json`. Đặt tệp đầu ra ở kho riêng.
- Hồi quy dùng `python -m aiassist.music_coach.research.experiment --model HAND_LANDMARKER.task --regression-media QA_PHOTOS --out REGRESSION.json` trong runtime Python 3.12.16, MediaPipe 0.10.21, Pillow 13.0.0 và NumPy 1.26.4. Manifest SHA-256 `91089173e033204e3558a7828ed5411863a046d60a53ea0e2161dd1abd81d622`. Checkpoint SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`.
- Độ trễ detector có khởi tạo trên 20 ảnh đạt P50 79,666 ms và P95 88,105 ms trong lượt đối chiếu. Một lần chạy chỉ mô tả máy kiểm thử. Báo cáo độ chính xác cần tập độc lập có nhãn.

## Commit đề xuất

`feat(music-coach): add reviewed annotation suggestions and research intake`

Worktree chứa thay đổi Research Foundation chưa commit từ lượt trước. Phạm vi đề xuất gồm mã và kiểm thử Research Lab, cấu hình DB nghiên cứu, giao diện AI Studio, CLI nhận dữ liệu và tài liệu nghiên cứu. Giữ bản sửa tài chính ở commit riêng `60e6cc21ca5638492f2822fc7e147fc282b4a281`. Lần bàn giao này chỉ chuẩn bị thay đổi cục bộ. HEAD vẫn là `69155f9`.

[Báo cáo kỹ thuật, giao thức nhập và vấn đề đang mở](V031_TECHNICAL_REPORT.md)
