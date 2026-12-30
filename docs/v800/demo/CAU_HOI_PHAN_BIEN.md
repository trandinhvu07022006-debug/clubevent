# Câu hỏi phản biện

60 câu, trả lời ngắn để nói trong khoảng 30 giây. Cột Xem là nơi mở mã nguồn khi được hỏi sâu. Số liệu kiểm thử mới nhất nằm ở [V8_TEST_MATRIX.md](../../V8_TEST_MATRIX.md).

## Bài toán và phạm vi

**1. Hệ thống giải quyết vấn đề gì?**
CLB quản lý vé, công việc, quỹ và thành viên bằng bảng tính và nhóm chat rời nhau. KMG WEB đặt chúng vào một chỗ, một nguồn số liệu, có phân quyền và lịch sử.

**2. Khác gì Google Forms và bảng tính?**
Ba thứ bảng tính không làm được: không bán quá số vé khi nhiều người đặt cùng lúc, mỗi người chỉ thấy phần mình được xem, và người lập phiếu chi không tự duyệt.

**3. Phạm vi có quá rộng không?**
Có, đây là điểm yếu. V8 vì vậy không thêm module mới mà gộp các phần trùng: một trang chủ, một nguồn tổ chức, một cách đếm công việc. Xem `docs/V8_DECISION_LOG.md`.

**4. Hệ thống đã dùng thật chưa?**
Bản V8 chưa. Nó chạy với dữ liệu mẫu trên máy em và chờ quyết định phát hành riêng.

**5. Bao nhiêu người dùng được cùng lúc?**
Máy chủ nhận tối đa 450 kết nối, mỗi trình duyệt giữ khoảng 6, tức chừng 75 người mở trang cùng một lúc. Đủ cho CLB. Em chưa đo tải ngoài thực tế. Xem `deployment/v800/server.py`.

## Kiến trúc

**6. Vì sao chọn Django?**
Có sẵn phân quyền, chống CSRF, ORM và migration. Dự án thiên về nghiệp vụ và dữ liệu, ít tương tác thời gian thực.

**7. Vì sao không tách microservice?**
Đặt vé, đối soát và sổ quỹ cần chung giao dịch cơ sở dữ liệu. Một người vận hành một máy thì tách dịch vụ chỉ thêm chỗ hỏng.

**8. Vì sao không dùng React?**
Trang chủ yếu là biểu mẫu và bảng. Dựng ở máy chủ thì quyền và dữ liệu nằm một chỗ, trang chạy cả khi JavaScript lỗi ở phần lớn chức năng.

**9. Redis dùng làm gì?**
Đếm giới hạn lượt và cache. Dữ liệu nghiệp vụ không nằm ở Redis, mất Redis thì không mất dữ liệu.

**10. Vì sao có hai bảng công việc?**
Phiên bản cũ có công việc theo sự kiện, sau thêm công việc CLB. V8 đọc cả hai qua một hàm gộp nên số liệu khớp. Gộp hẳn hai bảng cần di chuyển dữ liệu thật nên em để thành một đợt riêng. Đây là nợ kỹ thuật em biết. Xem `operations/worklist.py`.

**11. Tác vụ định kỳ hỏng thì sao?**
Các giới hạn quan trọng kiểm lại ngay lúc thao tác. Ví dụ vé quá hạn giữ chỗ không xác nhận được, dù chưa bị dọn. Xem `events/management/commands/run_periodic.py`.

**12. Mở rộng lên hàng nghìn người thì làm gì?**
Chạy nhiều tiến trình web sau một cân bằng tải, đưa tệp lên kho đối tượng, tách MySQL sang máy riêng. Mã không giữ trạng thái trong tiến trình nên làm được.

## Đặt vé và đồng thời

**13. Hai người cùng đặt vé cuối cùng thì sao?**
Hàm đặt vé khoá dòng người dùng rồi dòng loại vé trong một giao dịch. Người thứ hai chờ, đọc lại số còn và nhận thông báo hết chỗ. Xem `registrations/services.py`, hàm `book_tickets`.

**14. Có chứng minh được không?**
Có bài kiểm thử chạy nhiều luồng trên MySQL thật: `registrations/test_rc1_concurrency.py` và `core/test_mysql_performance.py`.

**15. Khoá dòng có gây deadlock không?**
Mọi luồng khoá theo cùng thứ tự: người dùng, loại vé, vé. Nếu MySQL vẫn báo deadlock thì giao dịch chạy lại vài lần.

**16. Người dùng bấm nút hai lần?**
Biểu mẫu mang mã dùng một lần, lần gửi thứ hai không tạo thêm vé. Xem `core/test_once.py`.

**17. Vì sao giữ chỗ 15 phút?**
Đủ để mở ứng dụng ngân hàng, không khoá vé quá lâu. Bấm "Tôi đã chuyển khoản" được thêm 24 giờ một lần, vì nhân sự đối soát bằng tay.

**18. Chống đầu cơ vé thế nào?**
Email phải xác minh, tối đa 4 vé mỗi người, mỗi vé chuyển nhượng một lần và phải qua hệ thống. Không chặn được người lập nhiều email.

**19. Chụp màn hình mã QR gửi cho bạn thì sao?**
Mỗi vé vào cửa một lần, người đến trước vào được. Chuyển nhượng chính thức cấp mã mới và huỷ mã cũ. Nhân sự có thể đối chiếu tên.

**20. Mất mạng tại cửa thì check-in thế nào?**
Bản này cần kết nối tới máy chủ. Có thể chạy trên máy đặt tại cửa qua mạng nội bộ. Chế độ quét ngoại tuyến chưa làm.

## Thanh toán và tài chính

**21. Có tự nhận tiền từ ngân hàng không?**
Có mã nguồn nhận báo có từ SePay và bài kiểm thử, nhưng chưa nối tài khoản thật. Mã QR trỏ đúng tài khoản nhận của nhóm và điền sẵn số tiền, nội dung; tiền có về hay không thì nhân sự đối soát theo sao kê rồi bấm xác nhận.

**22. Khách chuyển thiếu, thừa hoặc trễ?**
Ghi thành sáu loại: khớp, thiếu, thừa, trùng, muộn, sai nội dung. Vé chỉ xác nhận khi khớp; các loại khác chờ người xử lý.

**23. Ngân hàng gửi báo có hai lần?**
Mã giao dịch ngân hàng là khoá duy nhất nên lần hai không ghi thêm.

**24. Hoàn tiền có tự động không?**
Không. Hệ thống chỉ ghi các bước kiểm tra, duyệt, đã chuyển. Người thật chuyển tiền rồi nhập mã giao dịch.

**25. Maker-Checker là gì?**
Người lập phiếu và người duyệt phải khác nhau. Máy chủ kiểm tra điều này, không chỉ ẩn nút. Một người cũng không được giao cả hai gói quyền.

**26. Sửa phiếu đã ghi sổ được không?**
Không. Model từ chối sửa và xoá. Sai thì lập bút toán điều chỉnh, cũng qua hai người.

**27. Quản trị viên sửa thẳng cơ sở dữ liệu thì sao?**
Người có quyền MySQL sửa được. Hệ thống không chống được người giữ máy chủ; cách giảm rủi ro là sao lưu có mã SHA-256 và hạn chế người giữ mật khẩu.

**28. Doanh thu vé và sổ quỹ có đếm hai lần không?**
Trước đây có nguy cơ. V8 bỏ các phiếu kết chuyển khi tính ngân sách sự kiện, có bài kiểm thử ở `operations/test_v8_worklist.py`.

## Phân quyền

**29. Phân quyền theo mô hình nào?**
Kết hợp vai trò, chức vụ có nhiệm kỳ, phạm vi Ban, phân công theo sự kiện và quyền trên từng tài liệu. Tất cả đi qua một hàm `authorize`.

**30. Vì sao không chỉ dùng vai trò?**
Trưởng ban Kỹ thuật không được xem việc Ban khác, người soát vé chỉ được làm ở một sự kiện. Vai trò toàn hệ thống không diễn tả được.

**31. Gõ thẳng đường dẫn thì sao?**
Máy chủ trả 403. Em chạy thử 21 vai trò trên hơn 50 trang và hơn 40 thao tác ghi, so dữ liệu trước và sau. Xem `organization/test_v8_actor_matrix.py`.

**32. Hết nhiệm kỳ thì quyền mất khi nào?**
Ngay lúc đó, vì mỗi lần kiểm quyền đều so ngày hiệu lực. Chu trình 15 phút chỉ dọn hồ sơ.

**33. Quản trị viên đọc được tin nhắn không?**
Qua giao diện thì không. Tin nhắn mã hoá, và chỉ người đang trong hội thoại mở được. Người giữ cả máy chủ lẫn khoá mã hoá thì về lý thuyết giải mã được; đây không phải mã hoá đầu cuối.

**34. Cố vấn làm được gì?**
Chỉ đọc số liệu tổng hợp. Có danh sách quyền đọc cố định, mọi thao tác ghi đều bị chặn.

**35. Ai cấp quyền cho ai?**
Quản trị viên bổ nhiệm Chủ nhiệm và Cố vấn. Chủ nhiệm bổ nhiệm Phó chủ nhiệm và Trưởng ban. Trưởng ban bổ nhiệm Phó ban. Không ai cấp được quyền mình không có.

## Bảo mật

**36. Mật khẩu lưu thế nào?**
Băm Argon2id. Không ai xem lại được, kể cả quản trị viên.

**37. OTP có an toàn không?**
Mã 6 số ngẫu nhiên, sống 5 phút, sai tối đa 5 lần. Cơ sở dữ liệu chỉ lưu HMAC, nên lộ bảng cũng không ra mã.

**38. Chống dò mật khẩu ra sao?**
10 lần sai mỗi tài khoản trong 15 phút, 20 lần sai mỗi địa chỉ mạng trong 5 phút. Lượt đúng không tính, vì cả lớp có thể dùng chung một Wi-Fi.

**39. SQL injection, XSS, CSRF?**
Truy vấn qua ORM có tham số. Template tự mã hoá ký tự. Biểu mẫu ghi dữ liệu có mã CSRF; webhook SePay dùng khoá riêng thay cho CSRF.

**40. Tải tệp độc hại lên thì sao?**
Kiểm đuôi, dung lượng và chữ ký đầu tệp, chặn HTML, SVG, tệp chạy. Tệp nằm ngoài thư mục công khai và tải qua hàm kiểm quyền. Chưa có quét virus.

**41. Đã kiểm thử xâm nhập chưa?**
Chưa có kiểm thử xâm nhập độc lập. Em có bài kiểm thử phòng thủ và rà soát cấu hình.

**42. Có lỗ hổng nào đang biết không?**
Thư viện Pillow có một CVE chưa có bản vá vào ngày 30/12/2026. Hệ thống kiểm tra phụ thuộc vẫn báo đỏ, em không tắt cảnh báo. Xem `docs/V8_BLOCKERS.md`.

**43. Xử lý dữ liệu cá nhân thế nào?**
Chỉ hỏi ba thông tin khi đăng ký. Số điện thoại và email bị che với người không có nhiệm vụ. Phân bố đánh giá chỉ người làm đánh giá thấy.

## KMG AI

**44. AI này dùng mô hình gì?**
Mặc định không dùng mô hình ngôn ngữ. Trợ lý hiểu câu hỏi bằng luật, lấy số liệu qua cùng dịch vụ với trang web và tra kho tri thức. Có thể nối mô hình chạy trên máy, nhưng bản trình diễn không bật.

**45. Vậy có gọi là AI được không?**
Đúng hơn là trợ lý hỏi đáp dựa trên luật và truy hồi tri thức. Đổi lại câu trả lời lặp lại được, không bịa số, không tốn phí.

**46. AI có bịa không?**
Phần số liệu lấy thẳng từ cơ sở dữ liệu. Phần tri thức chỉ trả lời khi câu hỏi phủ đủ từ khoá của một mục đã duyệt, không đủ thì nói không chắc.

**47. Độ chính xác bao nhiêu?**
Em có ba bộ đo khác nhau và không gộp thành một số. Bộ 424 câu V8: phần dùng khi sửa đạt hết, phần giữ riêng đạt khoảng 97%. Bộ 411 câu cũ chỉ đạt khoảng 80% và chưa qua ngưỡng của chính nó. Số chính xác ở V8_TEST_MATRIX.

**48. Vì sao bộ 411 câu chưa đạt?**
38 câu mang nhãn mà bộ chấm không bao giờ trả về, nên luôn tính sai. Phần còn lại là trợ lý xếp sai tuyến. Em không sửa bộ chấm hay ngưỡng để cho đạt.

**49. Bộ câu hỏi do ai soạn?**
Cùng một người soạn cả phần giữ riêng, nên nó chưa thay được câu hỏi thật của thành viên. Bước tiếp theo là thu câu hỏi thật.

**50. Hỏi trợ lý để lấy dữ liệu người khác thì sao?**
Trợ lý kiểm quyền của người hỏi như trang web. Bộ kiểm thử theo tài khoản có các câu cố hỏi vượt quyền, không câu nào làm lộ dữ liệu.

**51. Có tốn tiền API không?**
Không. Nhà cung cấp ngoài bị tắt trong cấu hình, muốn bật phải đặt thêm một cờ riêng.

## Music Coach

**52. Nhận diện bàn tay bằng gì?**
MediaPipe tìm 21 điểm bàn tay. Với ảnh thì chạy trên máy chủ của nhóm, với camera trực tiếp thì chạy ngay trong trình duyệt. Không có mô hình hoặc máy nhận sai thì người dùng tự chỉ đầu ngón, khi đó ảnh không rời khỏi máy.

**53. Độ chính xác?**
Chưa đo, nên em không nêu phần trăm. Em đã kiểm phép biến đổi hình học, phép so thế bấm, và thử với hai ảnh cùng một đoạn video người đàn thật. Ảnh chụp chếch từ phía đầu đàn thì chỉ đúng ngón sai; ảnh chụp chính diện ngón co lại thì mô hình không thấy tay và trang nói rõ là chưa thấy, không đoán.

**54. Có biết bấm đúng hay chưa?**
Không. Ảnh 2D chỉ cho biết vị trí ngón, không biết dây có kêu không. Trang ghi rõ giới hạn này.

**55. Ảnh có bị lưu không?**
Không. Ảnh xử lý trong bộ nhớ rồi bỏ. Ở chế độ trực tiếp, hình camera không rời khỏi trình duyệt; em đã theo dõi mạng khi chạy và không có kết nối nào ra ngoài.

**55a. Chế độ trực tiếp phát hiện lỗi nhanh cỡ nào?**
Trên máy trình diễn, mỗi khung hình xử lý khoảng 28 ms nên theo kịp camera 25 khung một giây. Trang chờ kết quả giống nhau trong 0,3 giây rồi mới báo, để chữ không nhấp nháy. Đây là bản thử nghiệm, chưa đưa vào sử dụng thật và mặc định tắt trong cấu hình.

**55b. Sao không dùng bản MediaPipe mới nhất?**
Bản mới hơn tự gửi số liệu sử dụng về Google. Em ghim bản cuối cùng không có phần đó để giữ lời hứa "không gửi gì ra ngoài".

## Kiểm thử và vận hành

**56. Kiểm thử thế nào?**
Bốn lớp: gần 1.300 bài tự động trên SQLite, chạy lại trên MySQL và Redis, ma trận quyền 21 vai trò, và trình duyệt thật dùng thử từng tính năng.

**57. Kiểm thử tự động xanh thì hết lỗi chưa?**
Chưa. Khi dùng thử bằng trình duyệt thật em còn tìm ra lỗi mà bài tự động không thấy, ví dụ tiến độ Ban luôn hiện 0%, hoặc sửa phiếu đánh giá rồi chốt thì mất phần vừa sửa.

**58. Mất dữ liệu thì khôi phục thế nào?**
Khôi phục nạp vào cơ sở dữ liệu mới, so số dòng mọi bảng với biên bản rồi mới chuyển sang. Lỗi giữa chừng thì mở lại bản cũ. Em đã diễn tập.

**59. Phần nào chưa hoàn thành?**
Gửi OTP thật qua Gmail trên V8 chưa kiểm; Music Coach mới thử vài ảnh và video, chưa đo độ chính xác, chế độ trực tiếp còn thử nghiệm; bộ 411 câu chưa đạt ngưỡng; chưa thử trên điện thoại thật.

**60. Em làm phần nào, AI làm phần nào?**
Trả lời theo `docs/khai-bao-su-dung-ai.md`: yêu cầu, quy tắc và quyết định là của em; phần lớn mã và bài kiểm thử của V8 do công cụ AI viết theo đó. Commit có dòng `Co-Authored-By` là commit AI viết.
