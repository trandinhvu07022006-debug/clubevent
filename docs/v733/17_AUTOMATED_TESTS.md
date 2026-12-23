# Kiểm thử tự động ngày 24/12/2026

| Bộ | Kết quả | Bằng chứng cục bộ |
|---|---|---|
| MySQL 8.4.13 và Redis QA | 901 trong 452,119 giây, 898 đạt, 3 skip, 0 fail | mysql-release.log |
| SQLite biệt lập | 901 trong 357,031 giây, 863 đạt, 38 skip, 0 fail | sqlite-release.log |
| Scheduler và backup | 23 đạt, 1 skip | backup-scheduler.log |
| Worker Node | 8 đạt, 0 skip | worker-final.log |
| Kiểm tra cấu hình HTTPS mô phỏng | 0 vấn đề | https-check.log |
| Route bổ sung | 57 và 33 assertion theo route, rollback | extra-final.json và pages2.json |
| UI, media và AI | Kết quả và giới hạn riêng ở 08, 10–12 | Không cộng vào số test Django |
| Docker | BLOCKED do thiếu Docker CLI | Chưa build |
| Dependency audit | FAILED | Xem 13 |

Ba ca bỏ qua MySQL gồm sandbox riêng của check_databases.py, ca dành cho SQLite và tạo symlink không khả dụng. Suite đầy đủ chạy với settings_test, không dùng DB thật. Những thay đổi sau suite chỉ bổ sung kịch bản QA ngoài bộ Django và tài liệu. Không thay chuẩn test. Tải MySQL tổng hợp LOAD kiểm tra check-in 200/200 P95 9,0 ms, chat 200/200 P95 11,3 ms. PILOT đặt đồng thời 100 yêu cầu cho 60 chỗ, bán 60 và từ chối 40, P95 103 ms.

| Tái hiện | Nguyên nhân và file sửa | Kiểm chứng sau |
|---|---|---|
| Lọc show đang diễn và đã tham gia | Mốc bắt đầu không xác định kết thúc hoặc chủ vé, events/views.py và templates/events/list.html | registrations/test_v731_flows.py kiểm biên thời gian, quyền và chuyển vé |
| Mở Workspace nhiều bài | Kiểm quyền, bình luận lặp ở social/services.py và organization/views.py | 84 → 42 SQL, xem 14 và social/test_phase4_social.py |
| Hỏi việc CLB có từ “trong” hoặc hỏi kỹ thuật cụ thể | Khớp từ quá rộng trong aiassist/router.py, music_tutor.py và chatbot.py | aiassist/test_v732.py đạt. 411 câu còn lỗi |
| Gọi chẩn đoán qua edge | Bổ sung chặn đường dẫn tại worker/src/index.ts | proxy.mjs kiểm 404 no-store, không gọi origin |
| Audit chặn các bước độc lập | Tách job trong .github/workflows/ci.yml | Chờ CI thật sau duyệt. Audit cục bộ vẫn đỏ |
| QA đọc nhầm dãy số trong thư thử | Kịch bản chọn số 6 chữ số từ thân thư có định danh ngẫu nhiên | page_qa.py và route_qa.py đọc cuối tiêu đề, xác nhận trạng thái trong DB |

Một lần chạy lại route_qa trả 400 ở auth_register. Hai lần tiếp theo đạt đủ 57, chưa xác định nguyên nhân và chưa chứng minh hết lỗi không ổn định. Không lưu token hoặc phản hồi đăng ký. Không có phép đo đỏ trước sửa cho mọi thay đổi. Các số liệu chỉ áp dụng trong môi trường đã nêu.
