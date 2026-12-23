# Kết quả kiểm thử V7.3.2

| Suite | Tổng | Đạt | Lỗi | Skip |
|---|---:|---:|---:|---:|
| Django SQLite, cả bộ, config.settings_test | 894 | 856 | 0 | 38 |
| Django MySQL 8.4.13 + Redis riêng, cả bộ | 894 | 891 | 0 | 3 |
| Playwright UI trên Chrome và MySQL QA | 440 | 440 | 0 | 0 |
| Cốc Cốc render và đo tràn | 552 | 552 | 0 | 0 |
| Worker proxy Node | 7 | 7 | 0 | 0 |
| AI V2 cấu hình D | 411 | 6 | 209 | 0 |

Cột AI còn 37 PARTIAL, 159 NEEDS_REVIEW. Thời gian full suite SQLite 384,134 giây và MySQL 480,807 giây. Baseline 889 Django test, thêm 1 về quyền reply, 1 về tranh vé, 3 AI. Các ca phụ thuộc MySQL/Redis/symlink Windows hoặc sandbox chuyên biệt ghi skip theo decorator hiện hữu. Cả hai lần đầu còn 2 lỗi AI (intent cũ của chuyển khoản, session multi-turn khi mất quyền). Đã sửa routing, chạy bộ liên quan 10/10, sau đó chạy lại đầy đủ hai engine như bảng. Không xóa assertion.

Đã chạy check, makemigrations --check --dry-run, showmigrations, migrate --plan, sqlmigrate trên clone, pip check, ruff E9,F63,F7,F82, node --check, Node camera QA, backup/restore hai lần, evaluate_ai và các luồng có quyền, vé, chat, tài chính, tổ chức, tuyển dụng, scheduler, Coach trong bộ Django. Check --deploy dùng cấu hình HTTPS tổng hợp đạt; trạng thái HTTP loopback có yêu cầu khác khi đưa ra Internet. Pip-audit còn đỏ, xem [dependency](16_SECURITY_AND_DEPENDENCIES.md). Máy không có Docker CLI sẵn dùng trong phiên này. Docker/CI của SHA mới chờ push được duyệt. Không dùng run V7.3.1 để thay kết quả đó.

Đường dẫn bằng chứng cục bộ `D:\clubevent\kmg-v732-qa`. final-sqlite.log, final-mysql.log, audit-final/SUMMARY.md, ui.json, audio-final.log, browser.log, flows.log, long-chat.log, smoke.log, admin-policy.log, edge.log, perf.json, migration.log và A–D.json(l). Bằng chứng tóm tắt đã loại nội dung tin nhắn, danh tính, thông tin đăng nhập và khóa.

Lượt chạy bổ sung để gắn các assertion với route đạt 114/114 trong 45,435 giây (contracts-b.log). Đây là các ca thuộc bộ test hiện hành. Ma trận cuối có 584 PASS, 145 NOT TESTED và 1 NOT APPLICABLE.
