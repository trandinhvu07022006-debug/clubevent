# Đặc tả các use case chính

Use case tham chiếu [mã danh mục](FUNCTION_CATALOG.md) và [ma trận quyền](ACTOR_PERMISSION_MATRIX.md). Đây là đặc tả quan sát từ mã và test tại baseline.

| Mã | Tiền điều kiện và tác nhân | Luồng chính và kết quả | Ngoại lệ cần duyệt |
|---|---|---|---|
| UC-01 · ACC-01/02 | Người dùng có danh tính đăng ký hợp lệ | Đăng ký → xác minh → đăng nhập → quản lý phiên hoặc xem trạng thái | OTP sai/hết hạn, bị giới hạn thử, tài khoản khóa; phiên thu hồi mất hiệu lực. |
| UC-02 · ORG-01/02/03/04 | Ứng viên đăng nhập; người sàng lọc hoặc duyệt có scope | Nộp đơn → sàng lọc/duyệt → xem tư cách trong Workspace → bổ nhiệm và cấp quyền nếu đủ điều kiện | Sai ban, chức vụ hết hạn, quyền thu hồi, tài khoản đình chỉ; ghi nhật ký vòng đời khi có thay đổi liên quan. |
| UC-03 · EVT-01/02, TKT-01/02/03 | Sự kiện nhận đăng ký và loại vé hợp lệ | Tạo booking → xử lý thanh toán nếu có → vé có thể dùng → BTC check-in → chứng nhận theo điều kiện | Hết suất, join waitlist, hủy/chuyển, trùng thanh toán/quét, ngoài phạm vi sự kiện. |
| UC-04 · OPS-01/02/03 | Thành viên/điều phối viên đúng phạm vi | Giao việc → cập nhật tiến độ → nộp → duyệt; sự kiện nội bộ xét duyệt/công bố và RSVP; kỷ luật có kênh khiếu nại | Truy cập khác ban, nộp/tải không có quyền, trạng thái không hợp lệ, xử lý khiếu nại không có quyền. |
| UC-05 · DOC-01 | Người dùng vào Vault có quyền phù hợp | Chọn tài liệu → đánh giá quyền VIEW → kiểm tra DOWNLOAD độc lập → ghi sự kiện truy cập tương ứng | ACL hết hiệu lực/thu hồi, sai chủ thể, mất quyền, phiên bản/tệp thiếu; truy cập khẩn cấp theo quyền và audit. |
| UC-06 · PRG-01/02 | Người gửi, người duyệt và người quản lý khóa có quyền | Nộp đề xuất → xét duyệt → chuyển đổi theo loại; mở khóa/buổi tập → ghi danh → theo dõi tham gia | Không vượt phạm vi ban, trạng thái xét duyệt hay điều kiện học viên. |
| UC-07 · SOC-01/02/03, NTF-01 | Thành viên hợp lệ; quy định đối tượng theo nội dung | Tương tác bảng tin, hội thoại/playlist, đọc thông báo; báo cáo nội dung theo luồng moderation | Thành viên ngoài hội thoại, TTL/trạng thái thu hồi, visibility bài, người nhận playlist, tùy chọn thông báo. |
| UC-08 · FIN-01/02 | Người lập có quyền; người duyệt độc lập có scope | Tạo phiếu → xét duyệt → ghi sổ → điều chỉnh khi có lý do → xem/xuất theo quyền | Chặn tự duyệt, chứng từ sai hoặc ngoài scope, xử lý thay đổi sổ theo quy tắc điều chỉnh. |
| UC-09 · EVA-01/02, FDB-01 | Người được đánh giá hoặc người quản lý đúng scope | Lập và hoàn tất đánh giá → người liên quan phản hồi → ghi nhận/xác minh → dashboard tổng hợp | Hạn chế đọc bản nháp, đánh giá cá nhân, CSV và phản hồi theo người sở hữu hoặc quyền phù hợp. |
| UC-10 · AI-01/02/03/04/05 | Khách/thành viên theo bề mặt, Studio có quyền riêng | Router áp chính sách → trả từ quy tắc, truy vấn backend có scope, truy xuất tri thức hoặc gateway đủ điều kiện → phản hồi tùy chọn | Thiếu đăng nhập/quyền/nguồn, dữ liệu nhạy cảm, backend hỏng, timeout, tri thức pending; trả từ chối hoặc fallback theo nhánh. |
| UC-11 · OPS-04/05/06 | Quản trị lab và danh tính DB đích được kiểm tra | Chuẩn bị dữ liệu → dry-run → phê duyệt manifest → đối soát → áp dụng lab. Luồng DR kiểm backup → restore đích cách ly → đối soát | Manifest thay đổi, sai DB, FK/field mismatch, file ref lỗi, restore không phù hợp. Quy trình dừng hoặc rollback theo hợp đồng. |

```mermaid
sequenceDiagram
    actor U as Thành viên
    participant V as Workspace hoặc Vault view
    participant S as Chính sách tài liệu
    participant D as MySQL
    participant F as Private Vault
    U->>V: Yêu cầu danh sách hoặc tải
    V->>S: Actor phiên và hành động
    S->>D: Tài liệu và context quyền hiệu lực
    alt Được xem danh sách
        S-->>V: Tập tài liệu theo VIEW
        V-->>U: Danh sách hoặc số lượng
    else Được tải tài liệu
        S-->>V: Quyết định DOWNLOAD
        V->>F: Đọc phiên bản được phép
        V-->>U: Tệp theo route có kiểm quyền
    else Từ chối
        V-->>U: Phản hồi theo bề mặt hiện hành
    end
```

Nguồn đối chiếu tiêu biểu gồm [đăng ký sự kiện](../../registrations/views.py), [vận hành](../../operations/services.py), [Vault](../../programs/services.py), [ledger](../../finance/services.py), [nhắn tin](../../social/services.py) và [AI](../../aiassist/chatbot.py).
