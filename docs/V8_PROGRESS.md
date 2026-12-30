# V8 · Tiến độ

Cập nhật ngày 30/12/2026, nhánh `feature/kmg-v8-system-consolidation`.

| Giai đoạn | Trạng thái | Commit chính | Còn lại |
|---|---|---|---|
| 00 Kiểm toán | Xong | 5744379 | |
| 01 Bản trình diễn an toàn | Nhánh đã đẩy lên GitHub | e61de0c |  |
| 02 Vai trò và phân quyền | Xong | 5744379, d1fd910, 9504894 | |
| 03 Cơ cấu Ban | Xong | 5744379, d1fd910 | |
| 04 Giao diện | Xong trên trình duyệt máy tính | cfe8134, 12829d9, 51acd9e | Chưa thử điện thoại thật |
| 05 Tài khoản và thành viên | Xong | cef178f, 4859c69, 2daa7c1 | OTP qua Gmail thật, xem B-05 |
| 06 Sự kiện và vé | Xong | 5327248 | |
| 07 Công việc, lịch, phê duyệt | Xong phần giao diện và số liệu | 2b493e2, cfe8134 | Gộp hai bảng công việc |
| 08 Đánh giá và kỷ luật | Xong | 7a54940 | |
| 09 Tài chính | Xong, thêm kỳ quỹ thành viên theo bảng tính của CLB | 2b493e2, 5327248, d65c376 | Chủ dự án bổ nhiệm người thu và người duyệt trong hồ sơ CLB |
| 10 KMG AI | Xong | 3ba578c, 90d3064 | Bộ 411 câu chưa đạt ngưỡng, xem B-02 |
| 11 Music Coach | Xong phần hợp âm, lên dây chỉnh được, đếm nhịp, nhật ký tập. Chế độ trực tiếp ở mức thử nghiệm | 237cc42, 9504894, 8577a0c | Phân tích âm thanh bài đàn; đo độ chính xác với người đàn thật |
| 12 Quyền riêng tư | Xong | 5744379 | |
| 13 Bảo mật phòng vệ | Xong phần rà soát | 7a54940 | CVE của Pillow, xem B-01 |
| 14 Windows và Cloudflare | Xong. Dữ liệu và công cụ đã chuyển hết sang ổ D | 021b39a, 575c0df, 1c325c1 | Máy bật lại thì phải mở lại bằng tay |
| 15 Dữ liệu trình diễn | Xong | 80659e5 | |
| 16, 17 Kiểm thử và cổng phát hành | Xem [V8_TEST_MATRIX.md](V8_TEST_MATRIX.md) | 7a54940, 59fa566, 51acd9e, 4541f7f | |
| 18, 19 Tài liệu và kịch bản | Xong | 2367dfa, 59fa566 | |
| 20 Gói nghiệm thu | Tạo bằng script, nằm ngoài Git | | |
| Mã nguồn tiếng Việt | Xong. Biến trong hàm của 16 module và toàn bộ chú thích, xem [quy ước](QUY_UOC_DAT_TEN.md) | 5f146ce, 29b7ede, 6b2289a, 3be7e98 | |
| Dọn tệp cũ | Xong. Gỡ 473 tệp của các bản trước V8, xem lại ở `e8f77b2` | 3833959, 67d334b | |

## Lỗi tìm thấy khi kiểm thử lại và đã sửa

Danh sách này chỉ gồm những lỗi lộ ra khi dùng thử thật, sau khi mã đã viết xong.

| Lỗi | Cách phát hiện |
|---|---|
| Music Coach không dùng được khi máy thiếu mô hình bàn tay | Dùng thử từng tính năng |
| Giấy chứng nhận: MSSV và mã tra cứu chìm vào nền tối | Chấm khả năng tiếp cận |
| Chữ phụ và chữ màu chủ đạo không đủ tương phản ở trang sự kiện, lịch, công việc, giá vé | Chấm khả năng tiếp cận |
| Bảng rộng không cuộn được bằng bàn phím; thanh tiến độ không có tên | Chấm khả năng tiếp cận |
| Máy đếm nhịp im lặng, không giải thích, trên trình duyệt thiếu Web Audio | Chạy kịch bản trên WebKit |
| Thành viên nòng cốt có chức vụ nhưng không giao được quyền | Đối chiếu quyết định 12 |
| Trên bản Internet, thông báo sau thao tác không hiện vì cookie của nó bị chặn | Dùng thử từng tính năng qua Internet |
| Trang Sự kiện xếp sự kiện xa nhất lên đầu | Dùng thử từng tính năng qua Internet |
| Phó chủ nhiệm mảng Sự kiện mở được phiếu nộp quỹ của thành viên khi phiếu gắn với Ban | Ma trận quyền |
| Mỗi lần kiểm thử để lại vài chục thư mục tạm trên máy | Rà ổ C |
| Câu SQL theo dõi quỹ báo lỗi trên MySQL khi phiếu có bút toán điều chỉnh giảm | Bộ kiểm thử trên MySQL |
| Lệnh quay về bản cũ luôn báo bản cũ không phản hồi vì Cloudflare chặn cách gọi mặc định của Python, và đã tắt V8 trước khi kiểm tra | Diễn tập quay lui |
| Nút xem hồ sơ trong tin nhắn riêng chỉ cao 32 px trên điện thoại, khó bấm trúng | Quét giao diện |

## Tiếp tục từ đâu

1. Gỡ các vướng mắc cần chủ dự án trong [V8_BLOCKERS.md](V8_BLOCKERS.md).
2. Đợt sau: gộp `organizing_task` vào `operations_clubtask`, rồi bỏ bảng phản chiếu Ban cũ.
3. Trước khi dùng dữ liệu thật: chạy `deployment/v800/upgrade_rehearsal.py` theo cách tương tự trên bản sao dữ liệu thật.
