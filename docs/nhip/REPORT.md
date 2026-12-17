# Nghiệm thu KMG Nhịp · 17/12/2026

Bản duyệt chạy tại [Trang chủ thành viên](http://127.0.0.1:8823/tong-quan/). Quản trị máy chủ có thể mở [trang kiểm tra Nhịp](http://127.0.0.1:8823/dev/kmg-nhip/) từ menu tài khoản trong môi trường phát triển. Tài khoản QA dùng cho bản xem trước được giữ trong tệp `preview-account.txt` đã có ở thư mục tạm của chủ dự án.

[Bảng 32 icon](ICON_MATRIX.md) · [Đường vào theo vai trò](ACCESS_MAP.md)

## Trạng thái bàn giao

| Trạng thái | Phạm vi |
|---|---|
| Đã hoàn thành và có bằng chứng | Trang thử, 32 SVG và chuyển động từng phần, âm thanh tùy chọn, giao diện website, kiểm tra vai trò, ảnh desktop/mobile và video có âm thanh. |
| Chưa hoàn thành | Nghiệm thu trực tiếp bởi chủ dự án và chạy CI trên GitHub. Bản local hiện chờ duyệt. |
| Không áp dụng | Hover cho 20 icon chỉ phản ứng với hành động tương ứng, sóng ghi âm tại trang casting không có nút thu, hiệu ứng trang trí trên mã QR dùng để quét và tài liệu in. |
| Chưa kiểm thử | Thiết bị vật lý, nhà cung cấp bên ngoài và các tình huống nghiệp vụ ghi rõ trong từng hàng của bảng icon. |

## Đối chiếu và phạm vi

Đã mở HTML trong bộ ZIP bằng Chrome qua giao thức file và mở ứng dụng Django trên loopback. Đã thao tác với linh vật, giao diện sáng/tối và điều khiển trải nghiệm. Bản chụp trước dùng giao diện local đã bàn giao ở cổng 8821. Bản sau dùng cùng loại dữ liệu tổng hợp. Thư viện xem trực tiếp ảnh và video là `D:/clubevent/kmg-nhip-evidence/nghiem-thu.html`.

Hệ thống gồm 32 hình SVG riêng, các phần tử có tên, quy tắc chuyển động theo chức năng và cue Web Audio. Trang thử hiển thị cả hai nền với ba cỡ. Sáu hình và linh vật được so tại ba thời điểm bằng 42 ảnh cắt từ trình duyệt. Cassette có thêm nan trên từng cuộn để người xem thấy hai tâm xoay. Menu, thanh dưới, logo, thuật ngữ nghiệp vụ và liên kết theo quyền dùng cấu trúc KMG thật. QR dùng để quét, nội dung hội thoại, bảng chương trình, biểu mẫu vé và vùng luyện đàn tiếp tục dùng bố cục chuyên biệt.

Cổng công khai /portal/ dùng template độc lập và đã được nối vào màu sắc, icon, hiệu ứng và tùy chọn âm thanh chung. Trang lỗi 500 dùng màu Nhịp trong HTML độc lập. Hai tài liệu in vé và chứng nhận giữ định dạng in. Khung chung áp dụng cho màn hình công khai và đăng nhập, trang con, sidebar, dropdown và modal. Django Admin dùng điểm mở rộng giao diện riêng. Các thẻ Lịch tập, Công việc, Sự kiện và vé, Music Coach, Trợ lý và Workspace dẫn tới view nghiệp vụ hiện có. Vé cá nhân, lịch CLB và Góc âm nhạc có điểm vào bổ sung. Đã sửa cách truyền quyền cho điều hướng để Công việc và AI Studio xuất hiện đúng trong vai trò phù hợp. Đối chiếu các điểm vào trước/sau tìm được 24 URL thành viên và 43 URL quản trị, đều trả 200. Đối với khách, bốn URL công khai trả 200 và Vé của tôi chuyển tới đăng nhập.

## Kiểm thử trên Chrome

| Phạm vi | Kết quả |
|---|---|
| Khách, thành viên và quản trị | 618 lượt trên 19 màn hình, 309 sáng và 309 tối. Cả 618 trả HTTP 200, chiều rộng tài liệu nằm trong khung nhìn, không có ngoại lệ JavaScript và không có ảnh hỏng. Bổ sung 34 lượt render /portal/ theo cùng 17 chiều rộng và hai giao diện. Tổng cộng 652 lượt trên 20 màn hình. Đã xác nhận lại 136 lượt ở các màn hình khách và bốn ảnh trang lỗi 500 từ HTML do Django render. |
| Kích thước | 320, 360, 390, 430, 539, 541, 639, 641, 768, 899, 901, 1024, 1189, 1191, 1366, 1440 và 1920 px. Trang thử được chụp tại 320, 390, 1440. |
| Console | Đợt quét ghi một 404 favicon mặc định ở Django Admin. Sau khi nối favicon KMG, đã tải mới Admin 320 px lần lượt ở sáng và tối, kiểm tra 200 cho favicon, không có lỗi console và không tràn ngang. |
| Từng icon | 192 mẫu render. 32/32 đạt thử kích hoạt ở cả hai nền và ngừng hoạt ảnh khi giảm chuyển động. Kiểm tra riêng 12 icon phản ứng khi hover và 20 icon đứng yên để đợi hành động tương ứng. |
| Chuột và bàn phím | Hover im lặng. Vòng chuột xuất hiện sau khi bật tùy chọn, ẩn khi cuộn. Phím Space trên linh vật kích hoạt hai cụm chuyển động. Focus 3 px. ESC đóng modal. Forced colors tắt hoạt ảnh SVG. Sau 20 lần nhấn nhanh và chờ 1,1 giây, số lớp điểm nhấn còn lại bằng 0. |
| Màn hình nhỏ | Desktop dùng CSS zoom 200% với nhãn tiếng Việt dài. Thanh điều hướng co lại, tài liệu không tràn. Ở 320 px, nút cộng đồng và linh vật có hai vùng bấm tách biệt. |
| Bảng tin | Tap Thích phát một POST và nhận trạng thái từ máy chủ. Tap lần hai trả trạng thái ban đầu. Khi chặn mạng ở lần thử kế tiếp, giao diện hoàn tác và hiển thị thông báo. Chọn tệp ảnh thật từ bộ ảnh QA làm mặt trời chuyển động trước khi tải lên. |
| AI, CV, Music Coach | Gửi một câu hỏi mẫu từ form tới backend QA và nhận SSE. Một POST, có trạng thái chờ, kết thúc chờ và tín hiệu gửi thành công. Đã mở phòng luyện đàn, Studio, nghiên cứu và kiểm tra URL CV Debugger. |
| Phân quyền | Trang thử trả 404 cho khách và thành viên. Có test cho quản trị khi DEBUG tắt. |
| Âm thanh | Mặc định tắt. Bật bằng thao tác người dùng. Hai video ghi chuột/cảm ứng cùng âm của ứng dụng. Đã giải mã lại track Opus và đo thấy tín hiệu khác 0 trong cả hai tệp. |

## Tương phản và hiệu năng

Tỷ lệ dưới đây được tính từ màu Chrome thực tế áp dụng cho thẻ thao tác, nút vàng, mục chọn và focus.

| Cặp màu | Sáng | Tối |
|---|---:|---:|
| Chữ chính trên thẻ | 12,09 | 13,27 |
| Chữ phụ trên thẻ | 5,03 | 6,17 |
| Chữ nút vàng | 11,35 | 11,35 |
| Chữ điều hướng đang chọn | 8,05 | 9,31 |
| Dấu trạng thái menu trái | 7,80 | 5,64 |
| Focus trên thẻ | 7,64 | 7,81 |
| Focus linh vật trên banner | 9,82 | 9,82 |

Đo trên cùng máy và Chrome, cùng fixture MySQL, đổi thứ tự hai cổng sau mỗi lượt và bỏ lượt làm nóng. Số liệu là trung vị của năm lần cho mỗi trường hợp. Load là thời gian đến cuối sự kiện load. FCP là thời điểm xuất hiện nội dung đầu tiên. Đơn vị là mili giây.

| Khung nhìn | Màn hình | Load trước → sau | FCP trước → sau |
|---|---|---:|---:|
| 390 | Tổng quan | 69,0 → 80,4 | 88 → 96 |
| 390 | Cộng đồng | 112,9 → 115,8 | 128 → 128 |
| 1440 | Tổng quan | 84,5 → 68,4 | 96 → 88 |
| 1440 | Cộng đồng | 121,4 → 122,6 | 136 → 136 |

Mức thay đổi lớn nhất theo hướng chậm hơn trong phép đo là 11,4 ms cho load và 8 ms cho FCP của Tổng quan ở 390 px. Các con số chỉ mô tả máy QA trên localhost.

## Hồi quy và bảo toàn

Worktree riêng `D:/clubevent/kmg-nhip`, nhánh `feature/kmg-nhip`. Nền là commit vá bảo mật `c0eb72b`, có bản vá phân quyền `8b711f2`. Đã so nhánh remote liên quan `d49bf22` và bảo toàn phần giao diện local mới hơn trong snapshot `62b24ad`. Các worktree nguồn vẫn giữ các thay đổi local của chủ dự án.

Preview dùng MySQL 8.4.13 với 128 bảng trong schema QA `test_kmg_nhip_preview`, Redis tách cache và provider AI mock. Đã kiểm tra đọc/ghi Redis khi khởi động. Không có migration. Dữ liệu thật, nhà cung cấp AI bên ngoài, cổng thanh toán và kênh gửi thư thật nằm ngoài thử nghiệm. GitHub CI chưa chạy cho các commit local.

`manage.py check` đạt, `makemigrations --check --dry-run` báo không có thay đổi. Toàn bộ suite trên config.settings_test dùng SQLite tạm ghi nhận 872 test, 834 đạt và 38 được đánh dấu skip. 443 test hồi quy liên quan đạt ở lần chạy riêng. Nhóm pages và public_portal gồm 38 test cũng đạt. Sau thay đổi cuối cho nút đóng dùng chung, 155 test của pages, public_portal và registrations đạt. Chrome kiểm tra nút đóng drawer 44 px và đổi theme qua menu tài khoản ở 320 px. Ma trận trình duyệt sử dụng MySQL/Redis QA. Bộ đánh giá AI đạt ý định 38/38, 22/22 và 50/50, truy xuất 13/13 và 8/8, che dữ liệu cá nhân 6/6, bảo mật/Music/Companion 7/7 và fallback. Sáu tệp JavaScript thay đổi đã qua kiểm tra cú pháp Node.

## Chưa nghiệm thu trên thiết bị hoặc dữ liệu thật

Chưa thử camera, micro, luyện nhạc với nhạc cụ, quét vé giấy, safe area trên điện thoại có tai thỏ, thông báo tin mới giữa hai phiên, cấp vinh danh và thu hồi phiên qua trình duyệt. Luồng casting khảo sát có giao diện duyệt hồ sơ, không có nút thu trực tiếp nên không hiển thị sóng giả. Không phát hành kết luận về chất lượng suy luận của provider thật hoặc hoạt động thanh toán thực tế. Các trang chi tiết đòi hỏi từng loại bản ghi chưa được chụp toàn bộ. Phạm vi trình duyệt đã đo là Chrome.

## Bằng chứng và hoàn tác

Trong `D:/clubevent/kmg-nhip-evidence/` có 38 ảnh trước, 120 ảnh sau, ảnh demo, hai video `nhip-desktop.webm` và `nhip-touch.webm`, `motion.html` và số đo `browser-matrix.json`, `icon-matrix.json`, `extra.json`, `contrast.json`, `handoff-check.json`. Thư viện HTML cho phép chọn màn hình, chiều rộng, giao diện và mở ảnh gốc. Tệp cấu hình, phiên đăng nhập và log riêng không được đưa vào mã nguồn.

Trang thử và registry nằm ở `ad1afc0`. Bản tích hợp là `56ed438`, điều chỉnh kéo thả ở `f81b412`, favicon quản trị ở `fd7d199`, thời điểm các tư thế SVG ở `e055be8`, cổng công khai và trang 500 ở `3e3981d`, nút đóng chung ở `88da43e`. Dùng `git show --stat <SHA>` để xem danh sách tệp từng đợt. Để xem lại giao diện trước Nhịp, tạo worktree mới từ `62b24ad`. Muốn hoàn tác trên một nhánh đã tích hợp, dùng `git revert` các commit của Nhịp theo thứ tự mới đến cũ, giữ snapshot và nền bảo mật.
