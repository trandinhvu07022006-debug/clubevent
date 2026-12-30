# Tổng quan use case

![Tổng quan](uml/svg/usecase-tong-quan.svg)

| Mã | Tên | Actor chính | Trang bắt đầu |
|---|---|---|---|
| UC01 | Tài khoản và xác minh | Khách vãng lai, Người có tài khoản, Quản trị kỹ thuật | `/taikhoan/dangky/` |
| UC02 | Tuyển thành viên | Ứng viên, Cán bộ Ban, Phó chủ nhiệm nhân sự | `/tuyen-thanh-vien/` |
| UC03 | Tổ chức và phân quyền | Ban Chủ nhiệm, Trưởng ban, Quản trị kỹ thuật | `/workspace/` |
| UC04 | Sự kiện | Cán bộ Ban, Ban Chủ nhiệm, Khách vãng lai | `/sukien/` |
| UC05 | Vé, thanh toán và check-in | Người có tài khoản, Nhân sự sự kiện | `/ve/` |
| UC06 | Công việc | Thành viên CLB, Cán bộ Ban | `/workspace/cong-viec/` |
| UC07 | Tài chính | Người phụ trách tài chính, Ban Chủ nhiệm, Cố vấn | `/workspace/tai-chinh/` |
| UC08 | Tài liệu và đào tạo | Thành viên CLB, Cán bộ Ban | `/workspace/tai-lieu/` |
| UC09 | Cộng đồng và nhắn tin | Thành viên CLB | `/workspace/mang-xa-hoi/` |
| UC10 | Đánh giá và vinh danh | Cán bộ Ban, Thành viên CLB | `/workspace/danh-gia/` |
| UC11 | Chuyên cần và kỷ luật | Thành viên CLB, Ban Chủ nhiệm | `/workspace/ky-luat/` |
| UC12 | KMG AI và Music Coach | Khách vãng lai, Thành viên CLB | `/troly/` |

## Chi tiết hai nhóm có nhiều actor

![Vé, thanh toán, check-in](uml/svg/usecase-ve.svg)

![Tổ chức](uml/svg/usecase-to-chuc.svg)

Đặc tả từng use case: [USE_CASE_DETAIL.md](USE_CASE_DETAIL.md). Định nghĩa actor: [ACTOR_CATALOG.md](ACTOR_CATALOG.md).
