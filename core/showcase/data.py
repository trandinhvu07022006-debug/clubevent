"""Nhân vật và nội dung của bộ trình diễn.

Tên người trong MEMBERS, GUESTS, CANDIDATES là hư cấu, chỉ dùng khi kiểm thử tự động. Bản trình diễn thay chúng
bằng LEADERS, ROLE_NAMES và tệp tên riêng, xem `cast.py`.
"""

MEDIA, SPECIALTY, TECHNICAL = "MEDIA_EVENT", "SPECIALTY", "TECHNICAL"
SHOW = "KMG ACOUSTIC NIGHT"
PAST_SHOW = "KMG WELCOME NIGHT"
VENUE = "Hội trường lớn, Học viện Kỹ thuật Mật mã"

# username, họ tên, vai trong buổi trình diễn, các Ban (Ban đầu là Ban chính), số ngày đã tham gia
MEMBERS = [
    ("chunhiem", "Nguyễn Minh Khôi", "Chủ nhiệm", [SPECIALTY], 520),
    ("phocn.sukien", "Trần Bảo Ngọc", "Phó Chủ nhiệm phụ trách sự kiện, vận hành", [MEDIA], 500),
    ("phocn.nhansu", "Lê Hoàng Nam", "Phó Chủ nhiệm phụ trách nhân sự, duyệt phiếu thu chi", [SPECIALTY], 495),
    ("tb.truyenthong", "Đỗ Khánh Linh", "Trưởng ban Truyền thông sự kiện", [MEDIA], 430),
    ("tb.chuyenmon", "Vũ Đức Anh", "Trưởng ban Chuyên môn, kiêm Ban Kỹ thuật", [SPECIALTY, TECHNICAL], 420),
    ("tb.kythuat", "Hoàng Gia Bảo", "Trưởng ban Kỹ thuật", [TECHNICAL], 415),
    ("pb.truyenthong", "Phan Tuấn Kiệt", "Phó ban Truyền thông, được ủy quyền giao việc", [MEDIA], 300),
    ("pb.chuyenmon", "Ngô Thảo Vy", "Phó ban Chuyên môn, được ủy quyền đào tạo", [SPECIALTY], 295),
    ("pb.kythuat", "Bùi Quang Huy", "Phó ban Kỹ thuật, sắp hết nhiệm kỳ", [TECHNICAL], 290),
    ("nc.truyenthong", "Đinh Ngọc Hân", "Nòng cốt Ban Truyền thông", [MEDIA], 260),
    ("nc.chuyenmon", "Dương Nhật Minh", "Nòng cốt Ban Chuyên môn", [SPECIALTY], 255),
    ("nc.kythuat", "Trịnh Công Thành", "Nòng cốt Ban Kỹ thuật", [TECHNICAL], 250),
    ("thuquy", "Mai Thu Trang", "Thủ quỹ, lập phiếu và đối soát", [MEDIA], 340),
    ("btc.checkin", "Lý Hải Đăng", "Nhân sự soát vé", [TECHNICAL], 210),
    ("btc.thanhtoan", "Tạ Phương Uyên", "Nhân sự đối chiếu thanh toán", [MEDIA], 205),
    ("daban", "Cao Hoài An", "Thành viên một Ban chính, hai Ban kiêm nhiệm", [SPECIALTY, MEDIA, TECHNICAL], 230),
    ("thanhvien", "Lâm Tú Quyên", "Thành viên chính thức", [SPECIALTY], 160),
    ("chuyenban", "Hồ Anh Tuấn", "Thành viên đã chuyển từ Ban Truyền thông sang Ban Kỹ thuật", [MEDIA], 220),
    ("choduyetban", "Kiều Lan Anh", "Thành viên đang xin chuyển Ban", [MEDIA], 150),
    ("baoluu", "Châu Gia Hân", "Thành viên đang bảo lưu", [SPECIALTY], 280),
    ("tv01", "Đặng Minh Châu", "Thành viên", [SPECIALTY], 145),
    ("tv02", "Võ Thanh Tùng", "Thành viên", [SPECIALTY], 145),
    ("tv03", "Nguyễn Hà My", "Thành viên", [SPECIALTY], 140),
    ("tv04", "Trần Quốc Việt", "Thành viên", [SPECIALTY, TECHNICAL], 140),
    ("tv05", "Phạm Yến Nhi", "Thành viên", [MEDIA], 135),
    ("tv06", "Lê Đình Phúc", "Thành viên", [MEDIA], 135),
    ("tv07", "Hoàng Mỹ Duyên", "Thành viên", [MEDIA], 130),
    ("tv08", "Bùi Anh Khoa", "Thành viên", [TECHNICAL], 130),
    ("tv09", "Đỗ Trung Hiếu", "Thành viên", [TECHNICAL], 125),
    ("tv10", "Ngô Bích Ngọc", "Thành viên", [MEDIA, SPECIALTY], 125),
    ("tv11", "Vũ Hải Yến", "Thành viên", [SPECIALTY], 120),
    ("tv12", "Phan Nhật Long", "Thành viên", [TECHNICAL], 120),
    ("tv13", "Dương Khánh Vân", "Thành viên", [MEDIA], 115),
    ("tv14", "Trịnh Hoàng Sơn", "Thành viên", [SPECIALTY], 115),
    ("tv15", "Mai Quỳnh Chi", "Thành viên", [SPECIALTY], 110),
    ("tv16", "Lý Đức Trọng", "Thành viên", [TECHNICAL], 110),
    ("cuuthanhvien", "Tô Việt Hoàng", "Cựu thành viên", [TECHNICAL], 600),
]
ADVISOR = ("covan", "Phạm Thu Hà", "Cố vấn, chỉ xem")
GUESTS = [
    ("khach", "Đoàn Thùy Dương", "Người ngoài CLB, mua vé"),
    ("khach02", "Nguyễn Văn Lộc", "Khách"), ("khach03", "Trần Mai Phương", "Khách"),
    ("khach04", "Lê Quang Vinh", "Khách"), ("khach05", "Phạm Ngọc Diệp", "Sinh viên Học viện, chưa vào CLB"),
    ("khach06", "Hoàng Tiến Đạt", "Sinh viên Học viện, chưa vào CLB"), ("khach07", "Vũ Thị Hòa", "Khách"),
    ("khach08", "Bùi Thanh Tâm", "Khách"), ("khach09", "Đỗ Minh Quân", "Khách"),
    ("khach10", "Ngô Kim Ngân", "Khách"), ("khach11", "Phan Hữu Nghĩa", "Khách"),
    ("khach12", "Dương Tuệ Lâm", "Khách"),
]
# Ứng viên là sinh viên Học viện, chưa phải thành viên
CANDIDATES = [
    ("ungvien", "Chu Đức Mạnh", "Ứng viên có lịch casting"),
    ("ungvien02", "Hà Phương Thảo", "Ứng viên chờ duyệt hồ sơ"),
    ("ungvien03", "Lưu Bảo Long", "Ứng viên cần bổ sung hồ sơ"),
    ("ungvien04", "Từ Gia Linh", "Ứng viên dự bị"),
    ("ungvien05", "Thái Minh Đức", "Ứng viên không đạt"),
    ("ungvien06", "Quách Diệu Linh", "Ứng viên đã rút đơn"),
    ("ungvien07", "Tăng Quốc Bảo", "Ứng viên vừa được nhận vào CLB"),
    ("ungvien08", "Vương Hồng Nhung", "Ứng viên đã chuyển sang nguyện vọng 2"),
]

# Ban Quản trị nhiệm kỳ 2026 - 2027, đã công khai trên trang Giới thiệu (pages/migrations/0002).
LEADERS = {
    "chunhiem": "Trần Nhật Hoàng", "phocn.sukien": "Trần Đình Vũ",
    "tb.chuyenmon": "Lưu Nhật Linh", "tb.truyenthong": "Phan Tiến Đạt",
}
# Vai cần cho kịch bản nhưng CLB chưa cho biết ai đang giữ.
ROLE_NAMES = {
    "phocn.nhansu": "Phó Chủ nhiệm nhân sự", "tb.kythuat": "Trưởng ban Kỹ thuật", "covan": "Cố vấn CLB",
    "pb.truyenthong": "Phó ban Truyền thông", "pb.chuyenmon": "Phó ban Chuyên môn", "pb.kythuat": "Phó ban Kỹ thuật",
    "nc.truyenthong": "Nòng cốt Truyền thông", "nc.chuyenmon": "Nòng cốt Chuyên môn", "nc.kythuat": "Nòng cốt Kỹ thuật",
    "thuquy": "Thủ quỹ CLB", "btc.checkin": "Nhân sự soát vé", "btc.thanhtoan": "Nhân sự đối soát",
    "thanhvien": "Thành viên chính thức", "daban": "Thành viên ba Ban", "chuyenban": "Thành viên đã chuyển Ban", "choduyetban": "Thành viên xin chuyển Ban",
    "baoluu": "Thành viên bảo lưu", "cuuthanhvien": "Cựu thành viên", "tv07": "Thành viên Truyền thông",
}

PROGRAM = [
    ("19:30", "Đón khách và check-in", "Ban Truyền thông sự kiện"),
    ("19:45", "Mở màn: hòa tấu guitar", "Dương Nhật Minh, Lâm Tú Quyên"),
    ("19:55", "Phát biểu khai mạc", "Nguyễn Minh Khôi"),
    ("20:05", "Song ca acoustic", "Đặng Minh Châu, Võ Thanh Tùng"),
    ("20:20", "Fingerstyle độc tấu", "Ngô Thảo Vy"),
    ("20:35", "Tam ca và cajon", "Nguyễn Hà My, Vũ Hải Yến, Trần Quốc Việt"),
    ("20:55", "Hát cùng khán giả", "Cao Hoài An dẫn chương trình"),
    ("21:15", "Tiết mục kết, toàn bộ nghệ sĩ", "Vũ Đức Anh điều phối"),
    ("21:30", "Cảm ơn khách mời, chụp ảnh, thu dọn", "Ba Ban"),
]

FEEDBACK = [
    (5, "Âm thanh rõ, phần hát cùng khán giả rất vui."),
    (5, "Soát vé nhanh, chỉ vài giây là vào được."),
    (4, "Chương trình hay, mong có thêm chỗ ngồi phía sau."),
    (4, "Tiết mục fingerstyle ấn tượng. Phần chuyển cảnh hơi lâu."),
    (5, "Đêm nhạc ấm áp, MC dẫn tự nhiên."),
    (3, "Ánh sáng sân khấu còn tối ở hai tiết mục đầu."),
    (4, "Vui, nhưng khu gửi xe hơi đông."),
    (5, "Sẽ rủ bạn đi tiếp ở đêm nhạc sau."),
    (4, "Ban tổ chức nhiệt tình, bắt đầu trễ khoảng mười phút."),
]

POSTS = [
    ("tb.truyenthong", 9, f"Poster {SHOW} đã sẵn sàng. Mọi người giúp Ban Truyền thông chia sẻ nhé!"),
    ("nc.chuyenmon", 7, "Buổi tập hòa tấu tối qua ổn hơn nhiều. Bè hai nhớ vào sau một nhịp ở đoạn kết."),
    ("tv03", 5, "Ai có dây guitar cỡ 11 dư cho mình đổi một bộ trước buổi tổng duyệt với."),
    ("tb.kythuat", 3, "Đã thử xong bốn micro và hai DI box. Còn một dây jack chập chờn, mình đang thay."),
    ("chunhiem", 2, "Cảm ơn ba Ban đã chuẩn bị kỹ. Hẹn gặp mọi người ở buổi tổng duyệt."),
]
