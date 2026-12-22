# KMG WEB V7.3.1 — FINAL ACCEPTANCE REPORT

Ngày 23/12/2026. **BLOCKED**. Được duyệt đồng bộ nhánh riêng cho kiểm duyệt độc lập. Chưa được phép phát hành. Không dùng dữ liệu thật trên staging.

## 1. Phiên bản

- Repository [trandinhvu07022006-debug/clubevent](https://github.com/trandinhvu07022006-debug/clubevent).
- Baseline branch origin/feature/kmg-v73-cloudflare-deployment, SHA `6824e2c50b946249651c01c101465840e2175543`.
- Working branch fix/kmg-v7.3.1-stability, mốc chạy staging trước bàn giao `704eb1911c9196ff12c47b0cb279eefd6191fa0c`.
- Commit mã và test trước tài liệu bàn giao là `fd597ccd633defc1d9169da5a0808ad001c4afa8`. Xác minh SHA cuối bằng git rev-parse HEAD và git ls-remote origin refs/heads/fix/kmg-v7.3.1-stability.
- Runtime QA 7.3.1, PID 19440, Waitress 19881, SQLite tạm, LocMem, mock. Đã đối chiếu SHA và byte của 3 tài nguyên JS/CSS cùng trang chat và đào tạo 320px.
- Production PID 26100, Waitress 8080, `535243051621dced0fcb99770481b3f82486b5da`, MySQL 8.4.13 InnoDB, Redis. Không chuyển phiên bản.

## 2. Tổng hợp kết quả

| Hạng mục | Trước sửa | Sau sửa | Kết quả |
|---|---|---|---|
| Dữ liệu | 128 bảng | Khớp 128 bảng và 26 tệp | PASS theo phép đo |
| Chat | Mất nháp, đóng cả ba phòng, lọc tin đã tải | Giữ nháp và A/C, tìm đến trang 3 | PASS các ca đã thử |
| Sidebar | Lưu 120px, reload còn 4px | 120px | PASS |
| Đào tạo | Chuỗi thử dài gây tràn 834px | 0px, xác nhận và xin vắng thành công | PASS |
| Camera | Thiếu ca USB và lỗi thiết bị | Đã kiểm tra bằng mock | Thiết bị thật NOT TESTED |
| AI | 229 FAIL trên 411 | Không đổi | FAIL |
| Cloudflare | Fixture | 503 rồi trở lại đúng URL | PASS fixture |
| Dependency | Pillow 13.0.0 | Vẫn báo CVE | BLOCKED |

## 3. Danh sách lỗi đã sửa

| ID | Mức độ | Nguyên nhân | File | Cách sửa | Test |
|---|---|---|---|---|---|
| CHAT-01 | Cao | Batch hủy khi B rời | social/chat_sync.py và kmg-chat.js | Lỗi từng phòng, bỏ preview và bộ đếm | Mixed, race, Chrome |
| CHAT-02 | Cao | Hủy DOM xóa nháp | kmg-chat.js | RAM theo tài khoản và phòng, giữ nonce xuyên retry | Đổi phòng, đăng xuất, đổi tài khoản |
| CHAT-03 | Cao | Chỉ lọc trang hiện tại | kmg-chat.js và kmg-chat.css | Truy vấn 50 tin/lần, hủy, trước và sau | 111 tin và truy vấn không dấu |
| CHAT-04 | Vừa | Badge và UI phụ có thể cũ | kmg-chat.js | Cập nhật badge, xóa menu và ảnh khi thu hồi, bỏ kết quả muộn | Recall, 500/502/503 và reconnect |
| SIDEBAR-01 | Vừa | Tự cuộn tới mục active khi reload | experience.js | Ưu tiên snapshot đúng tài khoản | Reload, Back, Forward |
| RESPONSIVE-01 | Vừa | Chuỗi liền dài vượt flex item | training_practice_hub, workspace_home, department_detail | Giới hạn chiều rộng và ngắt chuỗi cục bộ | 320px, RSVP, audit |
| CAM-01 | Vừa | USB dự phòng dùng hướng camera cũ | music_coach.js | Dùng hướng đang chọn, hủy phân tích cũ | Node và Chrome fake |
| CI-01 | Cao | Workflow chưa nhận nhánh fix này | .github/workflows/ci.yml | Thêm đúng tên nhánh | YAML đọc được, xem Actions |

## 4. Danh sách lỗi còn tồn tại

| ID | Mức độ | Ảnh hưởng | Nguyên nhân | Hướng xử lý |
|---|---|---|---|---|
| SEC-01 | Chặn phát hành | Audit thất bại | [Pillow advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) ghi 13.1.0, [PyPI](https://pypi.org/project/pillow/) mới có 13.0.0 | Chờ bản chính thức, kiểm thử lại. Không bỏ qua CVE |
| DB-01 | Cao | Runtime thiếu cột phục vụ chat mới | 11 migration từ trước | Backup mới, thử trên clone rồi xin duyệt riêng |
| AI-01 | Cao | Trả lời chưa đủ tin cậy | Lỗi phân luồng và nguồn ứng viên chờ duyệt | Rà từng trường hợp, gồm 10 ca chưa xác nhận quyền |
| QA-01 | Cao | Chưa chứng minh mọi chức năng | 280 route chưa có ca dương đủ bằng chứng | Mở rộng UAT theo vai trò và dữ liệu được phép |
| QA-02 | Vừa | Coach tắt trả 404, trang debug tràn 3 cỡ | Feature flag và trang DEBUG của Django | Giữ DEBUG tắt ở production, thử trên thiết bị thật |
| OPS-01 | Cao | Chưa xác nhận kiểm soát mạng và bảo đảm release | MySQL nghe wildcard, chưa rà firewall, Docker CLI vắng, cần xác minh CI | Rà firewall, chạy Docker và đủ 4 job |

## 5. Đối soát dữ liệu MySQL

| Nhóm dữ liệu | Trước | Sau | Chênh lệch | Kết luận |
|---|---:|---:|---:|---|
| Bảng / tổng dòng | 128 / 1.363 | 128 / 1.363 | 0 | Khớp |
| Tài khoản / hồ sơ / thành viên | 15 / 15 / 11 | 15 / 15 / 11 | 0 | Khớp |
| Sự kiện / loại vé / vé | 6 / 4 / 4 | 6 / 4 / 4 | 0 | Khớp cả trạng thái vé |
| Giao dịch / nhiệm vụ | 4 / 3 | 4 / 3 | 0 | Khớp |
| Phòng / tin / file chat | 5 / 3 / 0 | 5 / 3 / 0 | 0 | Khớp |
| Tri thức / tương tác AI | 55 / 17 | 55 / 17 | 0 | Khớp |
| Media / vault | 6 / 20 | 6 / 20 | 0 | Khớp checksum |

[Chi tiết 128 bảng và 42 nhóm](01_MYSQL_INTEGRITY.md). 274 FK, không phát hiện mồ côi hay vi phạm 92 unique ngoài PK. Snapshot chỉ đọc và manifest khớp. Không kết luận từng giá trị bất biến từ số dòng. [Rollback](02_BACKUP_AND_ROLLBACK.md) dùng biên nhận diễn tập trước, chưa diễn tập nâng cấp clone mới.

## 6. Kiểm thử chức năng cũ

Đơn vị đại diện là URL pattern. Tổng 730 gồm 89 API. Đã có ca dương đạt 450. Chưa có bằng chứng dương đầy đủ 280, bao gồm các route mới thử từ chối. Không ghi nhận route mất, thay đổi định danh hay lỗi HTTP 5xx trong 1.119 GET mỗi phiên bản. 0 khác biệt về mã HTTP giữa hai lượt. Không suy ra toàn bộ chức năng nghiệp vụ đạt. Có 8 nhóm sửa đổi hành vi và cấu hình nêu ở mục 3. [Ma trận 1.312 dòng](07_FEATURE_REGRESSION_MATRIX.md) bao gồm phụ lục kỹ thuật.

## 7. Kiểm thử desktop và mobile

| Thiết bị | Trình duyệt | Độ phân giải | Thật/Giả lập | Kết quả |
|---|---|---|---|---|
| Windows | Chrome 159 | 1280×720, 1366×768, 1440×900, 1536×864, 1920×1080 | Cài thật, Playwright headless | Đạt luồng đã thử |
| Tablet | Chrome | 768×1024, 820×1180, 1024×768 | Giả lập | Đạt khi bật Coach |
| Mobile | Chrome | 320×640, 360×800, 375×812, 390×844, 393×852, 412×915, 430×932, 844×390 | Giả lập | Đạt khi bật Coach, ngoại lệ DEBUG ở mục 4 |
| Android, iOS và thao tác desktop bằng tay | Chưa thử | N/A | Vật lý | NOT TESTED |

## 8. Camera và Music Coach

Camera trước, sau, chuyển thiết bị, mirror và capture đạt mock. Chrome dùng nguồn video giả, không track âm thanh, chụp và dừng đạt. Kiểm tra payload ảnh và tọa độ với phản hồi AI mock. Chưa thử suy luận CV thật, webcam, mic, ghi và phát lại âm thanh thật. 18 hiệu ứng âm thanh UI đã được kiểm tra riêng.

## 9. KMG AI

55 trước và sau, active 9, pending đồng thời inactive 46. Không thiếu ID ứng viên. Một mục gốc khác lời so với seed mới và một ứng viên khác nội dung. Không ghi đè. 9 mục không URL hoặc ghi chú nguồn. 411 câu mock không thay đổi kết quả so với baseline. 3 PASS, 229 FAIL, 45 PARTIAL, 134 NEEDS_REVIEW, 0 SKIP. Đúng route 133/411, trích đúng nguồn 0/29 ca có nhãn. [Kết quả chi tiết](06_AI_DATA_AND_EVALUATION.md).

## 10. Automated tests

| Test suite | Total | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| SQLite | 887 | 849 | 0 | 38 |
| MySQL và Redis | 887 | 884 | 0 | 3 |
| Django UAT, tập con | 3 | 3 | 0 | 0 |
| Chat, tập con | 9 | 9 | 0 | 0 |
| Backup và scheduler | 24 | 23 | 0 | 1 |
| Playwright audit | 440 | 440 | 0 | 0 |
| Worker | 7 | 7 | 0 | 0 |

[Nguyên nhân skip và phạm vi chạy](11_TEST_RESULTS.md). Bộ đầy đủ chạy trong quá trình sửa. Trước push, chạy lại các nhóm 17, 153 và 4 ca trên DB riêng, tất cả đạt. Các nhóm có giao nhau. Hai test vé được thêm sau bộ 887.

## 11. GitHub Actions

[GitHub Actions của nhánh](https://github.com/trandinhvu07022006-debug/clubevent/actions/workflows/ci.yml?query=branch%3Afix%2Fkmg-v7.3.1-stability). Đối chiếu head SHA của từng run với commit cần duyệt. Bốn job cần kiểm tra là test-sqlite, test-mysql-redis, playwright-ui-audit và docker-build-check. Báo cáo này được lập trước khi chạy CI, không gán kết quả từ commit cũ. Xem kết quả sau push trong phản hồi bàn giao.

## 12. Hiệu năng

| Metric | Baseline | V7.3.1 | Chênh lệch |
|---|---:|---:|---:|
| SQL poll | 10 | 9 | −1 |
| SQL sync | 35 | 34 | −1 |
| P95 sync 3 phòng ms | 74,13 | 64,71 | −9,42 |
| P95 gửi ms | 26,50 | 25,46 | −1,04 |
| P95 dashboard ms | 40,64 | 43,45 | +2,81 |
| P95 sự kiện ms, đo lại 100 lượt | 29,86 | 28,69 | −1,17 |
| P99 sự kiện ms | 34,06 | 30,13 | −3,93 |

[Đo hiệu năng, ngoại lệ và giới hạn](10_PERFORMANCE.md). Chỉ đo local, không đủ để cam kết SLA.

## 13. Git status

6 commit ban đầu từ 0d8c62a tới 704eb19, sau đó thêm kiểm thử vé fd597cc và hồ sơ bàn giao. Mốc so sánh là 6824e2c. Không merge, không đổi production, Cloudflare hay auto-start.

## 14. Bằng chứng

- [Trích log đã lọc](evidence/local-checks.txt) và [kết quả kiểm thử](11_TEST_RESULTS.md).
- [Chat](03_CHAT_REGRESSION.md), [camera](04_MUSIC_COACH_CAMERA.md), [kiểm tra desktop và mobile](08_DESKTOP_MOBILE_QA.md). Ảnh và log gốc giữ ngoài Git.
- [Chẩn đoán phiên bản](12_VERSION_AND_RUNTIME.md), [Cloudflare](09_CLOUDFLARE_RUNTIME.md) và [bảo mật](05_SECURITY_AND_DEPENDENCIES.md). Cloudflare chỉ dùng fixture phase01.

## 15. Kết luận

**BLOCKED.** Giữ nguyên production cho tới khi có phương án xử lý CVE đã kiểm chứng, rà chất lượng và phân quyền AI, diễn tập migration trên clone, hoàn tất kiểm thử còn thiếu hoặc chấp nhận rủi ro có căn cứ và CI của SHA phát hành đạt đủ 4 job. Merge và chuyển production cần phê duyệt tách biệt.
