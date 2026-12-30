"""Nạp dữ liệu mẫu cho Kho tri thức CLB (RAG) và Cấu hình Prompt cho cả 8 modun AI."""
from django.core.management.base import BaseCommand

from aiassist.models import (AIPromptProfile, AITaskKey, ClubKnowledge,
                             KnowledgeCategory, KnowledgeVisibility)

DEFAULT_KNOWLEDGE = [
    {
        "title": "Giới thiệu chung về KMG Club",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "kmg, cau lac bo, clb, gioi thieu, am nhac, hoat dong",
        "content": (
            "KMG Club là câu lạc bộ âm nhạc và tổ chức sự kiện dành cho sinh viên. "
            "CLB thường xuyên tổ chức các đêm nhạc Acoustic, workshop kỹ năng, sự kiện giao lưu "
            "và các đợt tuyển thành viên theo học kỳ."
        ),
        "priority": 1,
    },
    {
        "title": "Quy trình tham gia và check-in sự kiện",
        "category": KnowledgeCategory.EVENT,
        "keywords": "tham gia, check in, ma qr, ve dien tu, chuyen nhuong ve",
        "content": (
            "Sinh viên đăng ký vé trực tuyến trên hệ thống. Với vé có phí cần thanh toán qua VietQR "
            "trong thời hạn quy định. Khi đến sự kiện, mở mục 'Vé của tôi' để xuất trình mã QR "
            "cho BTC quét check-in. Để chuyển nhượng vé, chọn Chuyển nhượng và nhập tài khoản người nhận. "
            "Người nhận phải đồng ý trong thời hạn thì vé mới sang tên."
        ),
        "priority": 2,
    },
    {
        "title": "Quy trình tuyển thành viên và phỏng vấn/casting",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "tuyen thanh vien, tuyen quan, casting, phong van, nop don, ban",
        "content": (
            "CLB mở đơn tuyển theo từng đợt trong mục Tuyển thành viên. Ứng viên chọn Ban mong muốn, "
            "điền thế mạnh/kỹ năng, động lực và có thể đính kèm link portfolio/video. Sau vòng duyệt đơn, "
            "Trưởng ban sẽ hẹn lịch phỏng vấn hoặc casting trực tiếp."
        ),
        "priority": 3,
    },
    {
        "title": "Cơ cấu các Ban và hoạt động nội bộ",
        "category": KnowledgeCategory.RULE,
        "keywords": "co cau, ban chuyen mon, noi quy, workspace, nhiem vu",
        "content": (
            "Thành viên chính thức được cấp quyền truy cập Không gian nội bộ (/workspace/) để nhận "
            "nhiệm vụ, tham gia lịch tập, đề xuất chương trình, bảng tin nội bộ và đánh giá định kỳ."
        ),
        "priority": 4,
    },
    {
        "title": "Thanh toán VietQR và hoàn/hủy vé",
        "category": KnowledgeCategory.FINANCE,
        "keywords": "thanh toan, vietqr, chuyen khoan, hoan ve, huy ve",
        "content": (
            "Vé có phí sử dụng mã chuyển khoản VietQR tự động kèm nội dung giao dịch riêng. "
            "Nếu chưa check-in và còn trong thời hạn cho phép, người dùng có thể tự hủy vé ở mục "
            "'Vé của tôi' để nhường suất cho danh sách chờ."
        ),
        "priority": 5,
    },
    {
        "title": "Sổ quỹ bất biến và quy trình duyệt chi hai cấp",
        "category": KnowledgeCategory.FINANCE,
        "keywords": "so quy, ngan sach, duyet chi, maker checker, tai chinh, hoa don",
        "content": (
            "Các khoản thu chi được ghi vào sổ quỹ. Giao dịch cần được duyệt qua "
            "hai cấp độc lập. Chỉ người có quyền mới xem được chứng từ."
        ),
        "priority": 6,
    },
    {
        "title": "Đề xuất hoạt động, đào tạo và lịch tập band",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "de xuat, khoa dao tao, tap band, rehearsal, proposal",
        "content": (
            "Các Ban có thể soạn đề xuất tổ chức sự kiện hoặc khóa đào tạo tại Không gian Đề xuất, "
            "trình Trưởng ban/BCN thẩm định và chuyển thẳng thành Dự thảo Sự kiện hoặc Khóa đào tạo."
        ),
        "priority": 7,
    },
    {
        "title": "Đánh giá định kỳ 7 tiêu chí và Vinh danh thành viên",
        "category": KnowledgeCategory.RULE,
        "keywords": "danh gia, 7 tieu chi, vinh danh, xep loai, ky luat",
        "content": (
            "Thành viên được đánh giá định kỳ theo 7 tiêu chí minh bạch kèm phản hồi hai chiều. "
            "Các cá nhân xuất sắc sẽ được trao danh hiệu vinh danh trên hồ sơ năng lực CLB."
        ),
        "priority": 8,
    },
    {
        "title": "Bảo mật tin nhắn nội bộ và Music Hub",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "nhan tin, ma hoa, music hub, playlist, tang nhac",
        "content": (
            "Tin nhắn nội bộ trong KMG Workspace được mã hóa AES-256-GCM tại máy chủ. "
            "Thành viên cũng có thể tạo playlist âm nhạc và gửi tặng bài hát qua Music Hub."
        ),
        "priority": 9,
    },
    {
        "title": "Người mới học nhạc có vào KMG được không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "moi hoc nhac, chua biet choi nhac cu, khong biet choi nhac cu, moi tap hat, vao clb, vao kmg, tham gia clb, co duoc khong",
        "content": (
            "Có thể nộp đơn khi đợt tuyển đang mở. KMG có việc ở cả ba Ban: chuyên môn âm nhạc, truyền thông và sự kiện, kỹ thuật. Khi casting, hãy nói thật mức hiện tại và phần bạn muốn học."
        ),
        "priority": 10,
    },
    {
        "title": "Chỉ muốn học nhạc, chưa muốn lên sân khấu",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "chi muon hoc nhac, chua muon len san khau, khong muon bieu dien, tham gia",
        "content": (
            "Bạn vẫn có thể nộp đơn và ghi rõ mong muốn này. Thành viên có thể tập luyện hoặc hỗ trợ hậu trường trước. Phần biểu diễn được trao đổi trước khi phân công."
        ),
        "priority": 11,
    },
    {
        "title": "Sinh viên năm cuối vào CLB có muộn không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "nam cuoi, nam 4, nam tu, muon qua khong, vao clb, sinh vien nam",
        "content": (
            "Không có giới hạn năm học trên biểu mẫu. Hãy ghi thời gian bạn còn tham gia được và buổi rảnh trong tuần để Ban tuyển xếp việc phù hợp."
        ),
        "priority": 12,
    },
    {
        "title": "Không học ở Học viện có tham gia được không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "khong hoc o hoc vien, nguoi ngoai hoc vien",
        "content": (
            "Sự kiện công khai mở cho mọi người có tài khoản. Điều kiện trở thành thành viên do từng đợt tuyển quy định, hãy đọc mô tả đợt tuyển hoặc hỏi Ban tuyển trước khi nộp."
        ),
        "priority": 13,
    },
    {
        "title": "Có cần gửi video hay portfolio khi ứng tuyển",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "gui video, video thu am, portfolio, chuyen nghiep, khi ung tuyen, khi nop don, link san pham",
        "content": (
            "Không bắt buộc. Nếu có, bạn dán liên kết video, bản thu hoặc sản phẩm vào đơn. Bản quay bằng điện thoại nghe rõ là đủ để Ban tuyển biết mức hiện tại."
        ),
        "priority": 14,
    },
    {
        "title": "Chưa có nhạc cụ có ứng tuyển được không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "chua co dan, chua co nhac cu, khong co dan, ung tuyen guitar, ung tuyen",
        "content": (
            "Có thể ứng tuyển. Hãy ghi trong đơn là bạn chưa có nhạc cụ để Ban tuyển chuẩn bị khi casting. Đừng mua đàn chỉ để nộp đơn."
        ),
        "priority": 15,
    },
    {
        "title": "Có bắt buộc kinh nghiệm làm sự kiện không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "kinh nghiem lam su kien, bat buoc kinh nghiem, chua co kinh nghiem, vao clb",
        "content": (
            "Biểu mẫu không yêu cầu kinh nghiệm. Hãy nêu một việc bạn từng làm chung với người khác, kể cả bài tập nhóm, và phần bạn muốn học."
        ),
        "priority": 16,
    },
    {
        "title": "Chọn Ban nào phù hợp với sở thích",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "vao ban nao, hop ban nao, chon ban, canva, chup anh, thiet ke, lap trinh, ca hat, am thanh, phan van giua, thich thiet ke, em hoc lap trinh, biet canva",
        "content": (
            "Thích hát, chơi nhạc cụ hoặc dạy nhạc thì xem Ban Chuyên môn. Thích thiết kế, chụp ảnh, viết bài hoặc tổ chức chương trình thì xem Ban Truyền thông và Sự kiện. Thích âm thanh, ánh sáng, thiết bị hoặc lập trình thì xem Ban Kỹ thuật. Bạn có một Ban chính và có thể đăng ký thêm Ban phụ."
        ),
        "priority": 17,
    },
    {
        "title": "KMG có hợp với dòng nhạc của mình không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "nhac co dien, dong nhac, the loai, choi nhac, kmg co hop, hop voi em",
        "content": (
            "Đơn ứng tuyển không giới hạn dòng nhạc. Hãy ghi dòng nhạc bạn chơi và một bài muốn trình bày. Khi vào nhóm, tiết mục được chọn theo người tham gia và chủ đề chương trình."
        ),
        "priority": 18,
    },
    {
        "title": "Trượt đợt trước có nộp lại được không",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "truot dot truoc, truot lan truoc, nop lai, dang ky lai, ung tuyen lai",
        "content": (
            "Mỗi người nộp một đơn cho mỗi đợt tuyển. Nếu không đạt, bạn có thể nộp đơn mới khi đợt sau mở. Hãy đọc lời nhắn của Ban tuyển trong Đơn của tôi để bổ sung."
        ),
        "priority": 19,
    },
    {
        "title": "Chuẩn bị phỏng vấn và casting",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "phong van hoi nhung gi, phong van thuong hoi, cau hoi phong van, luyen phong van, casting can chuan bi, casting lan dau",
        "content": (
            "Chuẩn bị phần giới thiệu một phút, lý do chọn Ban, một ví dụ làm việc nhóm và lịch rảnh trong tuần. Với casting, chọn bài vừa sức dài một đến hai phút và chạy thử với người khác nghe trước."
        ),
        "priority": 20,
    },
    {
        "title": "Phí tham gia và học phí tại KMG",
        "category": KnowledgeCategory.RECRUITMENT,
        "keywords": "hoc phi, phi sinh hoat, mat phi, thu phi, dong tien, hang thang, vao clb co mat phi",
        "content": (
            "Website không ghi một mức phí cố định. Khoản đóng góp nếu có được Ban Chủ nhiệm thông báo và hiện trong mục Tài chính của từng thành viên. Hãy hỏi Ban tuyển trước khi chuyển bất kỳ khoản nào."
        ),
        "priority": 21,
    },
    {
        "title": "Sự kiện bị hủy thì vé xử lý thế nào",
        "category": KnowledgeCategory.EVENT,
        "keywords": "su kien bi huy, show bi huy, huy show, huy su kien, dem nhac bi huy",
        "content": (
            "Khi ban tổ chức hủy sự kiện, vé được hủy theo và vé đã trả tiền được mở yêu cầu hoàn. Việc hoàn tiền do người có quyền duyệt và thực hiện, bạn theo dõi trạng thái trong Vé của tôi."
        ),
        "priority": 22,
    },
    {
        "title": "Danh sách chờ khi hết vé",
        "category": KnowledgeCategory.EVENT,
        "keywords": "danh sach cho, het ve, waitlist, hang cho",
        "content": (
            "Khi loại vé đã hết, bạn có thể vào danh sách chờ. Nếu có người hủy hoặc ban tổ chức tăng số vé, hệ thống cấp vé theo thứ tự đăng ký và gửi thông báo. Vé có phí cần thanh toán trong thời gian giữ chỗ."
        ),
        "priority": 23,
    },
    {
        "title": "Mượn đàn và nhạc cụ của CLB",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "muon dan, muon nhac cu, cho muon dan, lam hong day dan, hong dan muon, dung cu clb",
        "content": (
            "Website chưa có chức năng đăng ký mượn nhạc cụ. Hãy hỏi Ban Kỹ thuật hoặc Ban Chuyên môn về lịch mượn. Nếu làm hỏng, chụp lại tình trạng và báo ngay người giao nhạc cụ, đừng tự sửa."
        ),
        "priority": 25,
    },
    {
        "title": "Đặt phòng tập chung của CLB",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "dat phong tap, phong tap chung, muon phong tap, phong tap clb",
        "content": (
            "Phòng tập được xếp qua lịch tập của Ban. Hãy gửi Trưởng ban ngày giờ, số người và bài tập. Khi được xếp, buổi tập hiện trong mục Đào tạo và tập luyện."
        ),
        "priority": 26,
    },
    {
        "title": "Tài liệu hợp âm và bài luyện cho người mới",
        "category": KnowledgeCategory.MUSIC,
        "keywords": "tai lieu hop am, bai luyen, tai lieu cho nguoi moi, giao trinh cho nguoi moi",
        "content": (
            "Mở Phòng luyện đàn để xem thế bấm tám hợp âm, lên dây và tập với máy đếm nhịp. Thành viên có thể xem thêm tài liệu được chia sẻ trong mục Tài nguyên theo quyền của Ban."
        ),
        "priority": 27,
    },
    {
        "title": "Góp ý ẩn danh cho CLB",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "gop y an danh, an danh, gui y kien kin",
        "content": (
            "Hiện chưa có kênh góp ý ẩn danh. Đề xuất và phản hồi trên website đều gắn với tài khoản. Nếu cần kín đáo, hãy trao đổi riêng với Cố vấn hoặc người bạn tin tưởng."
        ),
        "priority": 28,
    },
    {
        "title": "Ai được xem điểm đánh giá thành viên",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "diem danh gia cua tung nguoi, biet diem danh gia, cong khai diem, xem diem danh gia",
        "content": (
            "Phiếu đánh giá chỉ hiện cho chính thành viên và người có trách nhiệm đánh giá trong phạm vi được giao. CLB không công khai điểm của từng người. Danh hiệu vinh danh chỉ được công khai sau khi duyệt."
        ),
        "priority": 29,
    },
    {
        "title": "Bài hát của mình giống một bài đã có",
        "category": KnowledgeCategory.MUSIC,
        "keywords": "bai hat giong bai khac, giong mot bai, dao nhac, ban quyen sang tac",
        "content": (
            "Ghi lại đoạn giống nhau ở giai điệu, hòa âm hay lời. Trùng vòng hợp âm là chuyện thường, trùng giai điệu dài thì nên viết lại. Ghi nguồn cảm hứng và hỏi ý kiến người có chuyên môn trước khi phát hành."
        ),
        "priority": 30,
    },
    {
        "title": "Báo lỗi website ở đâu",
        "category": KnowledgeCategory.GENERAL,
        "keywords": "bao loi website, bao loi, web bi loi, gap loi, trang bi loi",
        "content": (
            "Chụp màn hình, ghi thời gian và bước bạn vừa làm rồi gửi quản trị viên của KMG. Đừng gửi mật khẩu, mã OTP hoặc mã vé đầy đủ."
        ),
        "priority": 31,
    },
]

DEFAULT_PROFILES = [
    {
        "task_key": AITaskKey.CHATBOT,
        "brand_voice": "Thân thiện, gần gũi kiểu sinh viên, chính xác, súc tích và luôn hỗ trợ nhiệt tình.",
        "extra_instructions": "Luôn ưu tiên hướng dẫn người dùng bấm đúng mục trên website khi cần thao tác.",
        "few_shot_examples": [
            {
                "input": "Mình muốn vào CLB thì làm thế nào?",
                "output": "Bạn có thể vào mục Tuyển thành viên trên thanh menu để xem đợt tuyển đang mở, chọn Ban phù hợp và nộp đơn trực tuyến nhé!",
            }
        ],
    },
    {
        "task_key": AITaskKey.SUGGEST_TASKS,
        "brand_voice": "Thực tế, chi tiết, rõ đầu việc theo quy trình tổ chức sự kiện CLB sinh viên.",
        "extra_instructions": "Phân bổ công việc cân đối giữa các Ban chuyên môn và Ban Truyền thông & Sự kiện.",
        "few_shot_examples": [
            {
                "input": "Đêm nhạc Acoustic 150 người, còn 14 ngày",
                "output": '{"title": "Khảo sát âm thanh và test micro tại hội trường", "days_before": 3, "note": "Kiểm tra mixer, loa kiểm âm và dây kết nối nhạc cụ", "department": "Ban Chuyên môn", "priority": "HIGH"}',
            }
        ],
    },
    {
        "task_key": AITaskKey.EVENT_MARKETING,
        "brand_voice": "Trẻ trung, giàu năng lượng sinh viên, truyền cảm hứng âm nhạc & gắn kết cộng đồng.",
        "extra_instructions": "Bài đăng Fanpage phải mở đầu bằng tiêu đề thu hút, nêu rõ Thời gian - Địa điểm và Call-to-Action đặt vé trên KMG Club Event.",
        "few_shot_examples": [
            {
                "input": "Đêm nhạc Acoustic Dưới Ánh Đèn",
                "output": "Đêm nhạc acoustic Dưới ánh đèn. Hẹn bạn cùng KMG nghe những bản nhạc mộc mạc sau giờ học. Đặt vé tại trang Sự kiện.",
            }
        ],
    },
    {
        "task_key": AITaskKey.SCREEN_APPLICATION,
        "brand_voice": "Khách quan, khích lệ tinh thần học hỏi, đánh giá đúng thế mạnh ứng viên.",
        "extra_instructions": "Câu hỏi phỏng vấn/casting cần gắn trực tiếp với tình huống thực tế của Ban ứng tuyển.",
        "few_shot_examples": [
            {
                "input": "Ứng tuyển Ban Truyền thông, biết chụp ảnh & Canva, chưa có kinh nghiệm chạy event",
                "output": "Điểm 8/10. Ứng viên có nền tảng hình ảnh tốt và tinh thần cầu tiến. Câu hỏi gợi ý: Nếu sự kiện diễn ra vào buổi tối thiếu sáng, bạn xử lý bố cục và hậu kỳ ảnh thế nào để kịp đăng recap trong 24h?",
            }
        ],
    },
    {
        "task_key": AITaskKey.POSTMORTEM,
        "brand_voice": "Chuyên nghiệp, súc tích, định hướng hành động rõ ràng cho Ban Chủ nhiệm.",
        "extra_instructions": "Đối chiếu chặt chẽ tỷ lệ check-in, cân đối thu-chi và phản hồi khán giả để đề xuất cải tiến thực tế.",
        "few_shot_examples": [
            {
                "input": "Check-in 75%, thặng dư 500.000đ, đánh giá 4.6/5",
                "output": "Sự kiện vận hành hiệu quả và cân đối tài chính dương (+500.000đ). Cần bổ sung tin nhắn nhắc lịch trước 12h để nâng tỷ lệ check-in vượt mốc 85%.",
            }
        ],
    },
    {
        "task_key": AITaskKey.PROPOSAL_REVIEW,
        "brand_voice": "Xây dựng, thực tế, nhìn thẳng vào tính khả thi và dự phòng rủi ro.",
        "extra_instructions": "Kiểm tra sự phù hợp giữa mục tiêu đề xuất, ngân sách dự trù và năng lực triển khai của Ban.",
        "few_shot_examples": [
            {
                "input": "Workshop guitar cơ bản, dự trù 500.000đ, 40 người",
                "output": "Điểm 8/10. Đề xuất rõ ràng, chi phí hợp lý. Lưu ý chuẩn bị thêm đàn guitar dự phòng và phân công 2 người hướng dẫn chính.",
            }
        ],
    },
    {
        "task_key": AITaskKey.OPERATIONS_ANALYTICS,
        "brand_voice": "Khách quan, bám sát số liệu KPI và chỉ ra điểm nghẽn cụ thể.",
        "extra_instructions": "Không suy diễn ngoài các chỉ số thống kê được cung cấp.",
        "few_shot_examples": [
            {
                "input": "Hoàn thành task 72%, chuyên cần sự kiện 68%",
                "output": "Công việc đang theo kịp tiến độ. Hãy nhắc thành viên xác nhận tham gia trước sự kiện 24 giờ.",
            }
        ],
    },
    {
        "task_key": AITaskKey.SOCIAL_DIGEST,
        "brand_voice": "Tích cực, gắn kết, cô đọng đúng tinh thần sinh hoạt CLB sinh viên.",
        "extra_instructions": "Tuyệt đối không nhắc tên cá nhân, chỉ tổng hợp chủ đề nổi bật.",
        "few_shot_examples": [
            {
                "input": "Chia sẻ lịch tập tối thứ 5 và ảnh recap show acoustic",
                "output": "CLB đang sôi nổi chuẩn bị lịch tập cuối tuần và lan tỏa nhiều hình ảnh đẹp từ đêm nhạc Acoustic vừa qua.",
            }
        ],
    },
]


class Command(BaseCommand):
    help = "Nạp dữ liệu tri thức nền tảng CLB (RAG) và cấu hình Prompt cho cả 8 modun AI."

    def handle(self, *args, **options):
        created_kb = 0
        for item in DEFAULT_KNOWLEDGE:
            defaults = {**item, "visibility": item.get("visibility", KnowledgeVisibility.PUBLIC)}
            _, created = ClubKnowledge.objects.get_or_create(
                title=item["title"],
                defaults=defaults,
            )
            if created:
                created_kb += 1

        created_profiles = 0
        for prof in DEFAULT_PROFILES:
            _, created = AIPromptProfile.objects.get_or_create(
                task_key=prof["task_key"],
                defaults={
                    "brand_voice": prof["brand_voice"],
                    "extra_instructions": prof["extra_instructions"],
                    "few_shot_examples": prof["few_shot_examples"],
                    "is_active": True,
                },
            )
            if created:
                created_profiles += 1

        self.stdout.write(self.style.SUCCESS(
            f"Đã nạp {created_kb} mục Kho tri thức mới và {created_profiles} cấu hình Prompt modun AI mới."
        ))
