"""
Music Knowledge System, Personalized Music Tutor & Student Companion for KMG AI.

Safety invariants:
  - Never encourage vocal practice when experiencing throat pain or hoarseness; never diagnose.
  - Never instruct dangerous electrical/high-voltage equipment repair.
  - Never copy copyrighted song lyrics or paid textbooks.
  - Progress metrics are computed strictly from real logs/skills/enrollments (never fabricated).
"""
from __future__ import annotations

import re
from typing import Any

from .router import prepare_query


# Structured topic guides (concise, practical, student-friendly, safety-checked)
_MUSIC_TOPICS: list[dict[str, Any]] = [
    {
        "keys": ("bam f", "hop am chan", "barre", "f truong"),
        "title": "Kỹ thuật bấm hợp âm chặn (F trưởng) trên Guitar",
        "answer": (
            "Hợp âm F là thử thách quen thuộc khi mới tập guitar. Bạn thử 3 bước này nhé:\n"
            "1. Dùng cạnh ngoài (hơi nghiêng về phía ngón cái) của ngón trỏ ép sát ngay sát thanh phím ngăn 1 thay vì đặt chính giữa phím.\n"
            "2. Hạ nhẹ ngón cái xuống giữa mặt sau cần đàn để tạo lực đòn bẩy, giữ khuỷu tay thả lỏng.\n"
            "3. Nếu còn rè, tập trước thế Fmaj7 hoặc F chặn 4 dây dưới trong 5 phút/ngày rồi nâng dần lên chặn 6 dây."
        ),
    },
    {
        "keys": ("hop am co ban", "chuyen hop am", "dem hat", "quat cha", "rai ngon", "capo", "fingerstyle"),
        "title": "Đệm hát Guitar cơ bản & chuyển hợp âm",
        "answer": (
            "Để chuyển hợp âm mượt khi đệm hát:\n"
            "1. Tập vòng hợp âm C - G - Am - F (hoặc G - D - Em - C) thật chậm với metronome ở 60 BPM.\n"
            "2. Giữ nhịp tay phải đều (Down-Down-Up-Up-Down-Up) và đừng dừng tay phải khi tay trái đang đổi thế.\n"
            "3. Dùng Capo kẹp lên ngăn phù hợp để giữ tông hát thoải mái mà vẫn dùng thế bấm quen thuộc."
        ),
    },
    {
        "keys": ("len day", "tieng re", "chon dan", "bao quan dan", "guitar", "doc tab", "day dan", "len day dan", "tu the cam dan"),
        "title": "Làm quen & bảo quản đàn Guitar",
        "answer": (
            "Với người mới tập guitar: ưu tiên đàn action vừa phải (dây không quá cao ở ngăn 12), lên dây chuẩn E-A-D-G-B-E trước mỗi buổi tập bằng app tuner.\n"
            "Nếu bị rè dây: kiểm tra xem ngón tay có đặt sát thanh phím chưa; nếu rè cả khi buông dây thì có thể mang tới Ban Kỹ thuật CLB kiểm tra cong cần hoặc độ cao lược đàn. "
            "Cất đàn nơi khô thoáng, tránh nắng gắt hoặc cốp xe nóng."
        ),
    },
    {
        "keys": ("dau hong", "khan giong", "khan tieng", "rat hong", "mat giong", "ep giong"),
        "title": "An toàn giọng hát",
        "answer": (
            "Nếu bạn đang đau rát họng hoặc khàn tiếng, hãy **dừng luyện thanh ngay** để tránh tổn thương dây thanh quản. "
            "Uống nước ấm, nghỉ nói chuyện nhiều và không cố ép lên nốt cao. "
            "Mình không thể thay thế bác sĩ. Nếu khàn tiếng kéo dài trên 1 đến 2 tuần, bạn nên đi khám chuyên khoa Tai Mũi Họng nhé."
        ),
    },
    {
        "keys": ("thanh nhac", "luyen hoi", "cao do", "truong do", "quang giong", "chon tong", "luyen nghe", "phat am", "hat be", "luyen thanh", "hat cao", "hut hoi", "lay hoi", "luyen giong", "giong hat", "hat lech", "hat phoi", "hat dung", "giu hoi", "vocal"),
        "title": "Luyện thanh nhạc & hơi thở cơ bản",
        "answer": (
            "Nền tảng thanh nhạc gồm 3 phần: hơi thở bụng, giữ cao độ và mở khẩu hình tự nhiên.\n"
            "• Luyện hơi: hít sâu làm phồng nhẹ bụng dưới, xì hơi 'sss' đều 15 đến 20 giây không giật.\n"
            "• Khởi động giọng: lip trill (rung môi) từ quãng trung lên nhẹ nhàng 5 phút trước khi hát.\n"
            "• Chọn tông: hát thử đoạn điệp khúc; nếu phải gồng cổ hoặc hụt hơi, hãy hạ 1 đến 2 nửa cung cho vừa quãng giọng thoải mái."
        ),
    },
    {
        "keys": ("nhac ly", "not nhac", "hop am", "gam", "dieu thuc", "giu nhip", "lech nhip", "bat nhip", "go nhip", "nhip phach", "metronome", "phach manh", "thang am", "tempo", "tiet tau", "vong hoa am", "chuyen tong", "cam am", "doc ban nhac", "hoa am"),
        "title": "Nhạc lý ứng dụng cho sinh viên",
        "answer": (
            "Bạn nên học nhạc lý gắn liền với nhạc cụ thay vì học thuộc lòng:\n"
            "1. Nắm 7 nốt tự nhiên (C-D-E-F-G-A-B) và quy luật cung - nửa cung (E-F và B-C cách nhau nửa cung).\n"
            "2. Học cấu tạo hợp âm trưởng/thứ cơ bản và vòng bậc I - V - vi - IV (vd ở giọng C: C - G - Am - F).\n"
            "3. Tập gõ nhịp 4/4 và 3/4 với metronome 10 phút/ngày để vững tiết tấu và dễ cảm âm khi chơi cùng band."
        ),
    },
    {
        "keys": ("piano", "keyboard", "bass", "danh trong", "choi trong", "tap trong", "bo trong", "trong dien", "ukulele", "cajon"),
        "title": "Hướng dẫn làm quen các nhạc cụ khác",
        "answer": (
            "Mỗi nhạc cụ có điểm khởi đầu riêng:\n"
            "• Ukulele / Cajon: dễ tiếp cận nhất cho người mới, chỉ 1 đến 2 tuần là đệm được bài đơn giản.\n"
            "• Piano / Keyboard: tập tay phải giai điệu + tay trái hợp âm gốc trước khi chạy arpeggio.\n"
            "• Bass / Trống: ưu tiên giữ chắc nhịp với metronome và lắng nghe kick-bass ăn khớp nhau khi vào band."
        ),
    },
    {
        "keys": ("tap band", "thanh lap band", "phan vai", "rehearsal", "can bang am luong", "ghep band", "tap nhom nhac", "ban nhac", "chon bai"),
        "title": "Kỹ năng tập luyện cùng Band",
        "answer": (
            "Để buổi tập band hiệu quả:\n"
            "1. Chốt trước tông bài hát, cấu trúc (Intro - Verse - Chorus - Bridge - Outro) và mỗi người tự tập phần mình ở nhà trước.\n"
            "2. Khi ghép band, đặt âm lượng vừa phải để nghe được nhau, bám chắc nhịp trống/cajon.\n"
            "3. Góp ý theo hướng xây dựng (chỉ rõ đoạn nào cần chỉnh nhịp/tông) để giữ tinh thần thoải mái cho cả nhóm."
        ),
    },
    {
        "keys": ("soundcheck", "san khau", "micro", "mixer", "loa", "thiet bi", "setlist", "tong duyet", "quen loi", "sai hop am", "su co thiet bi", "tam ly bieu dien", "chap dien", "su co dien"),
        "title": "Kỹ năng biểu diễn & Soundcheck an toàn",
        "answer": (
            "Khi chuẩn bị sân khấu và soundcheck:\n"
            "• Thử micro, monitor và cân bằng âm lượng từng nhạc cụ trước giờ diễn; giữ khoảng cách micro ổn định và tránh chĩa thẳng vào loa để hạn chế hú (feedback).\n"
            "• Nếu lỡ quên lời hoặc sai hợp âm trên sân khấu: giữ nhịp tiếp tục, mỉm cười hoặc ra hiệu nhẹ cho band. Khán giả ít để ý nếu bạn không dừng lại.\n"
            "• Lưu ý an toàn: nếu có sự cố điện, chập cháy hoặc mùi khét từ thiết bị âm thanh, **ngắt nguồn và báo ngay Ban Kỹ thuật**, tuyệt đối không tự tháo sửa điện."
        ),
    },
    {
        "keys": ("sang tac", "cover", "phoi khi", "thu am", "viet loi", "viet nhac", "viet bai hat", "lam beat", "ban phoi", "phong cach bieu dien", "ban quyen"),
        "title": "Sáng tạo âm nhạc & Cover đúng bản quyền",
        "answer": (
            "Khi cover, phối khí hoặc sáng tác: hãy bắt đầu từ vòng hợp âm đơn giản, thử thay đổi tiết tấu hoặc chuyển tông phù hợp chất giọng để tạo dấu ấn riêng. "
            "Khi thu âm tại nhà, chọn phòng ít vang và kiểm tra mức gain tránh bị rè (clipping). "
            "Luôn tôn trọng bản quyền tác giả khi đăng tải sản phẩm và không sao chép trái phép giáo trình/bản nhạc có bản quyền."
        ),
    },
]

_PRACTICE_GUIDES = [
    (
        ("nhac dem", "dem piano", "hai tay", "tay trai", "tay phai", "phim dan"),
        "Ghép hai tay trên đàn phím",
        "Nếu bạn đang tập piano, hãy chọn hai ô nhịp. Chơi tay phải theo giai điệu, "
        "rồi chơi riêng nốt gốc của hợp âm bằng tay trái. Ghép hai tay ở tốc độ mà "
        "bạn vẫn đếm thành tiếng được. Khi vấp, tập lại riêng chỗ chuyển giữa hai ô.",
    ),
    (
        ("phach yeu", "phach manh", "giu nhip", "lech nhip", "metronome", "chay nhip", "dung nhip", "bpm"),
        "Tập giữ phách",
        "Thử một đoạn nhịp 4/4 ở 60 BPM. Gõ đều bốn phách và nhấn nhẹ phách đầu. "
        "Khi đã đều, thay tiếng gõ bằng một nốt. Ghi lại đoạn tập để nghe xem bạn "
        "vào sớm hay muộn ở đầu mỗi ô nhịp.",
    ),
    (
        ("hat phoi", "hat be", "chong giong", "hat doi", "be tren", "be duoi"),
        "Tập bè",
        "Chọn một câu ngắn và tập riêng đường bè bằng một nguyên âm. Đánh dấu nốt "
        "bắt đầu của bè trên đàn, rồi hát với giai điệu chính ở âm lượng nhỏ. "
        "Nếu bị cuốn theo giai điệu chính, quay lại hai nốt đầu và ghép chậm.",
    ),
    (
        ("nghe nhac", "cam am", "nghe hop am", "bat tong", "do not", "le tong", "hat pho", "hat sai", "dung tong", "lay tong"),
        "Tự kiểm tra cao độ",
        "Chọn một nốt vừa tầm trên đàn, nghe hết tiếng rồi hát lại thật nhẹ. "
        "Đánh lại nốt để so sánh. Khi đã khớp, thử hai nốt liền nhau và ghi lại "
        "đoạn nào bị cao hoặc thấp hơn mẫu.",
    ),
    (
        ("tap dan", "tu hoc dan", "hoc nhac", "tu hoc nhac", "luyen tap moi ngay", "tap moi ngay", "chia thoi gian tap", "tap bao lau", "tap bai moi"),
        "Chia nhỏ buổi tập",
        "Thử chia một buổi 15 phút thành ba phần. Giữ nhịp chậm trong ba phút, "
        "tập riêng hai ô khó nhất trong tám phút, rồi ghép cả câu và ghi lại "
        "điểm cần sửa trong bốn phút cuối. Bạn đang luyện nhạc cụ hay giọng hát?",
    ),
    (
        ("hat live", "bieu dien", "di dien", "len san khau", "truoc khi dien", "run khi hat", "run tay"),
        "Chuẩn bị phần biểu diễn",
        "Chạy thử đoạn mở đầu và đoạn kết ở đúng tông. Thống nhất với người đệm "
        "tín hiệu vào bài, cách trở lại sau một nhịp lỡ và điểm kết. Hãy thử một "
        "lượt trước một người bạn rồi xin góp ý về một đoạn cụ thể.",
    ),
]

_STUDENT_COMPANION_CASES: list[tuple[tuple[str, ...], str]] = [
    (
        ("khong biet hat", "chua biet choi", "chua tung choi", "chua co kinh nghiem", "khong co nang khieu", "chua tu tin", "ngai bieu dien", "so sai", "so bi che", "so len san khau", "mat tu tin", "moi nguoi gioi hon", "tu ti", "mai khong tien bo"),
        "Đừng quá áp lực nhé. Gần như ai mới bắt đầu ở KMG cũng từng thấy ngợp khi nhìn các anh chị chơi mượt. "
        "Âm nhạc phần lớn đến từ thói quen tập đều 15 đến 20 phút mỗi ngày chứ không phải năng khiếu bẩm sinh. "
        "Bạn có thể chọn một mục tiêu nhỏ trong 7 ngày (ví dụ chuyển mượt 3 hợp âm) và tập cùng bạn hoặc mentor Ban Chuyên môn để thấy tiến bộ rõ hơn.",
    ),
    (
        ("so casting truot", "casting", "chua biet dan", "chua biet gi"),
        "Không sao cả! KMG đón nhận cả các bạn chưa biết chơi nhạc cụ nhưng có đam mê âm nhạc hoặc muốn đóng góp ở mảng Truyền thông · Sự kiện, Kỹ thuật hậu cần. "
        "Khi đi casting, CLB đánh giá cao sự chân thành, tinh thần học hỏi và khả năng phối hợp hơn là kỹ thuật quá cao siêu. Bạn cứ tự tin chuẩn bị phần thể hiện vừa sức nhất nhé!",
    ),
    (
        ("chua co nhac cu", "khong co dan", "muon dan"),
        "Nếu chưa có nhạc cụ riêng, bạn vẫn có thể tham gia sinh hoạt CLB và mượn/tập chung nhạc cụ tại các buổi tập hoặc phòng tập của CLB (tùy lịch sắp xếp của Ban Chuyên môn). "
        "Khi nào muốn mua đàn đầu tiên, bạn có thể nhắn các anh chị Ban Chuyên môn tư vấn mẫu vừa túi tiền sinh viên để tránh mua nhầm đàn khó bấm.",
    ),
    (
        ("chua than voi ai", "ngai hoi anh chi", "ngai giao tiep", "tim ban cung tap"),
        "Mới vào CLB ai cũng hơi ngại lúc đầu hết. Cách nhanh nhất để làm quen là đi đều các buổi sinh hoạt/tập chung của Ban hoặc rủ 1 đến 2 bạn mới khác cùng tập một bài đơn giản. "
        "Các anh chị ở KMG rất thoải mái, bạn cứ mạnh dạn hỏi trực tiếp hoặc nhắn trong nhóm Ban nhé!",
    ),
    (
        ("sap thi", "mai thi", "lich thi", "trung gio", "ban thi", "on thi", "lich hoc", "can bang viec hoc", "nghi tap", "ban hoc", "muon nghi clb", "khong muon bieu dien", "trung lich"),
        "Việc học và thi cử của sinh viên luôn là ưu tiên hàng đầu. Nếu trùng lịch thi, bạn chỉ cần báo sớm cho Trưởng ban hoặc người phụ trách buổi tập để xin phép nghỉ/dời lịch hoặc điều chỉnh lộ trình tập nhẹ xuống 10 phút/ngày. "
        "Nếu chưa sẵn sàng lên sân khấu, bạn hoàn toàn có thể sinh hoạt, tập luyện và hỗ trợ hậu trường trước. CLB không ép buộc biểu diễn đâu nhé.",
    ),
    (
        ("doi nhac cu", "chuyen ban"),
        "Nếu bạn muốn thử đổi nhạc cụ hoặc chuyển Ban cho phù hợp hơn với sở thích hiện tại, hãy trao đổi thẳng thắn với Trưởng ban hiện tại và Ban Chủ nhiệm để được hỗ trợ chuyển tiếp thuận lợi nhé.",
    ),
    (
        ("mau thuan", "bi gop y", "bat dong", "xich mich", "tranh cai", "bi phe binh", "mat long"),
        "Khi tập nhóm khó tránh khỏi lúc bất đồng quan điểm. Bạn nên giữ bình tĩnh, tách riêng góp ý về kỹ thuật/bài nhạc với cảm xúc cá nhân, và nếu khó tự giải quyết thì nhờ Trưởng ban hoặc Cố vấn đứng ra điều phối giúp hai bên hiểu nhau hơn.",
    ),
]


_GUIDANCE = (
    ("student_companion", ("qua suc", "tu choi", "khong dong y nhan"),
     "Bạn có quyền từ chối phần việc quá sức. Hãy nói sớm, nêu phần bạn làm được và đề xuất người hoặc cách thay thế, ví dụ nhận bè hai thay vì hát chính."),
    ("student_companion", ("treu", "dang clip", "che gieu", "noi xau", "gop y nang loi", "hoi buon"),
     "Cảm giác khó chịu của bạn là có lý do. Hãy nhắn riêng người đó, nói rõ điều bạn muốn họ gỡ hoặc dừng. Nếu vẫn tiếp diễn, báo Trưởng ban hoặc dùng nút báo cáo tin nhắn."),
    ("student_companion", ("so phien", "ru moi nguoi", "nhan the nao", "nhan cho em", "ngai noi chuyen"),
     "Nhắn ngắn gọn: bạn muốn làm gì, khi nào, mất bao lâu, và nói rõ người kia có thể từ chối. Ví dụ: Tối thứ Năm mình tập một bài khoảng 45 phút, ai rảnh thì qua nhé."),
    ("student_companion", ("khong chiu lam", "khong lam viec", "tu doi lich", "den muon", "khong thuoc bai", "tre gio"),
     "Hỏi riêng nguyên nhân trước, rồi chốt lại một thỏa thuận cụ thể: giờ có mặt, phần phải thuộc và ai báo khi có thay đổi. Nếu lặp lại, nhờ người phụ trách buổi tập hoặc Trưởng ban phân lại việc."),
    ("student_companion", ("chua quen ai", "moi vao", "khong than ai"),
     "Bạn có thể bắt đầu với một người ngồi gần trong buổi sinh hoạt: hỏi họ chơi gì và rủ tập chung một bài ngắn. Nếu ngại, nhờ Trưởng ban ghép bạn vào một nhóm nhỏ."),
    ("student_companion", ("bi run", "quen bai", "do run", "hoi hop"),
     "Dừng một nhịp thở, nói ngắn rằng bạn bắt đầu lại từ đoạn vừa rồi, rồi chơi tiếp. Trước đó hãy tập chỗ vào lại ở ba điểm khác nhau của bài để không phải quay về đầu."),
    ("music_tutor", ("phut co tien bo", "tap 15 phut", "moi ngay tap", "phut moi ngay", "10 phut", "15 phut"),
     "Có, nếu mỗi buổi chỉ nhắm một việc. Ví dụ 3 phút khởi động, 9 phút tập một chỗ khó ở tốc độ chậm, 3 phút ghép vào bài. Ghi lại một câu sau mỗi buổi để thấy thay đổi theo tuần."),
    ("student_companion", ("uu tien gi", "vua hoc vua", "di hoc ca ngay", "hoc va clb", "nghi tap"),
     "Việc học có hạn cố định nên xếp trước. Chọn hai khung ngắn trong tuần cho CLB, mỗi khung 20 đến 30 phút, và báo sớm phần bạn không kịp nhận."),
    ("music_tutor", ("mc", "dan chuong trinh", "goi nham ten"),
     "Chuẩn bị thẻ ghi tên tiết mục, nghệ sĩ và một câu dẫn dự phòng. Nếu gọi nhầm, đính chính ngắn, đọc lại tên đúng rồi đi tiếp. Giữa hai tiết mục, nhắc tiết mục vừa xong và nói một chi tiết về bài kế tiếp."),
    ("music_tutor", ("nhan xet tiet muc", "sau show", "nghe lai ban thu", "thu lai"),
     "Nghe lại bản thu cùng nhau trong hai ngày. Mỗi người nêu một điểm giữ lại và một điểm sửa, kèm phút cụ thể, rồi chốt tối đa ba việc cho buổi tập sau."),
    ("music_tutor", ("solo", "gioi han thoi gian", "keo dai bai"),
     "Tính thời lượng bằng số ô nhịp và BPM. Với giới hạn chặt, để solo 8 hoặc 16 ô và thống nhất câu nhạc báo kết. Bản dài có thể giữ cho buổi jam."),
    ("music_tutor", ("acoustic", "phoi lai", "phoi mot bai", "phoi bai"),
     "Giữ giai điệu và vòng hợp âm, bỏ bớt lớp nhạc cụ. Hạ tempo khoảng 10 đến 20 BPM, chuyển nhịp trống sang cajon hoặc quạt chả, rồi thử lại tông cho giọng hát. Thêm từng lớp ở điệp khúc cuối."),
    ("music_tutor", ("playlist", "chu de", "setlist"),
     "Chọn một cảm xúc chính và mở bằng bài dễ nghe, dồn bài mạnh vào hai phần ba chương trình rồi kết ấm. Tránh ba bài cùng tông hoặc cùng tempo liền nhau, và kiểm tra thời gian đổi nhạc cụ."),
    ("music_tutor", ("rap",),
     "Chọn beat hoặc vòng hợp âm 80 đến 95 BPM, đọc lời theo phách trước khi thêm nhạc. Để guitar đánh thưa ở đoạn rap và dày hơn ở điệp khúc hát."),
    ("music_tutor", ("vong hop am", "vong hoa am", "vong c g am f"),
     "Vòng I V vi IV, ở giọng C là C G Am F, rất phổ biến nhưng không phải bài nào cũng dùng. Hãy nghe nốt bass đổi ở đâu để đoán hợp âm gốc, sau đó thử I IV V và ii V I."),
    ("music_tutor", ("bao lau thi", "hoc dan", "luyen dan", "choi dan", "dem duoc", "day so", "len day"),
     "Dây guitar chuẩn từ dày đến mỏng là E A D G B E. Nếu tập đều 15 đến 20 phút mỗi ngày, nhiều người đệm được một bài ba hợp âm sau vài tuần, nhưng tốc độ khác nhau ở mỗi người. Chọn một bài chậm và ghi lại mỗi tuần để so sánh."),
    ("student_companion", ("nhut nhat", "khong quen ai", "gioi thieu ban than", "lam quen", "hoa nhap"),
     "Bạn có thể bắt đầu với một người cùng sở thích. Hãy giới thiệu tên, dòng nhạc bạn thích và hỏi xem có phần việc nhỏ nào mình có thể làm cùng không."),
    ("student_companion", ("lam phien", "quay roi", "bat nat", "bi xuc pham"),
     "Ưu tiên an toàn của bạn. Dừng tương tác nếu cần, giữ bằng chứng riêng và dùng chức năng báo cáo tin nhắn. Chỉ chia sẻ với người có trách nhiệm xử lý."),
    ("student_companion", ("gop y", "chia viec", "qua tai", "phan chia cong viec"),
     "Chọn một tình huống cụ thể, nói rõ ảnh hưởng và đề xuất một thay đổi có thể thử. Nếu cần giữ kín danh tính, hãy xác minh ai đọc được phản hồi trước khi gửi."),
    ("student_companion", ("lich hoc", "ket qua hoc", "bai tap nhom", "quan ly thoi gian", "can bang", "duy tri", "de nan"),
     "Ghi các hạn học tập cố định trước, chọn một buổi tập ngắn phù hợp và báo sớm cho nhóm nếu cần điều chỉnh. Sau một tuần hãy xem lịch có vừa sức không."),
    ("music_tutor", ("nhac cu cu", "dan cu", "mua dan", "chon dan", "ngan sach"),
     "Chốt ngân sách cả phụ kiện. Hãy thử độ thoải mái, độ ổn định khi lên dây và nhờ người có kinh nghiệm kiểm tra trước khi mua."),
    ("music_tutor", ("danh dan va hat", "vua dan vua hat", "dem hat", "hat voi dan"),
     "Tập riêng nhịp đệm và giai điệu ở tốc độ chậm. Đọc lời trên một hợp âm, sau đó ghép từng câu và đánh dấu phách đổi hợp âm."),
    ("music_tutor", ("ro chu", "nuot chu", "phat am", "hat nhanh"),
     "Đọc lời chậm theo phách, đánh dấu phụ âm cuối rồi hát trên một nốt thoải mái. Tăng tốc khi lời đã rõ và hàm vẫn thả lỏng."),
    ("music_tutor", ("giong tram", "giong minh", "giong em", "chon bai", "quang hat", "giong rung", "gong co", "not cao"),
     "Thử một câu ở quãng nói thoải mái, hạ tông nếu phải gồng và dừng nếu có cảm giác đau. Chọn bài theo quãng hát dễ chịu của bạn."),
    ("music_tutor", ("song ca", "chia phan", "chia cau", "ghep giong"),
     "Mỗi người hát thử cả hai phần. Chia câu theo quãng giọng thoải mái và chốt chỗ lấy hơi, câu hát chung trước khi ghép nhạc."),
    ("music_tutor", ("tong duyet", "rap band", "ghep band", "tap band", "tap nhom", "tap chung"),
     "Chốt phiên bản bài, tông, tempo và người ra hiệu. Chạy thử phần mở đầu, chuyển đoạn rồi kết bài trước khi ghép trọn tiết mục."),
    ("music_tutor", ("nhip", "phach", "dem nhip", "metronome"),
     "Đếm phách đều ở tốc độ chậm. Với nhịp 4/4, mỗi ô có bốn phách đen. Vỗ tay theo máy đếm rồi thử chơi một ô nhịp và lặp lại."),
    ("music_tutor", ("bass", "guitar", "piano", "ukulele", "keyboard", "cajon"),
     "Chọn một đoạn ngắn, tập chậm với máy đếm và nghe lại từng nốt. Khi chơi trong nhóm, hãy nghe phần trống và bass để giữ nhịp cùng nhau."),
    ("music_tutor", ("vocal", "giong hat", "micro", "mic", "hat", "am luong"),
     "Thử một câu ngắn ở âm lượng thoải mái, nghe lại và chỉ thay đổi một yếu tố mỗi lần. Khi dùng micro, nhờ kỹ thuật viên kiểm tra mức nghe trước khi tăng lực hát."),
)


_GLOSSARY = {
    "syncopation": "Đảo phách: nhấn vào phách yếu hoặc giữa hai phách thay vì phách mạnh, tạo cảm giác lửng và thúc nhịp.",
    "arpeggio": "Hợp âm rải: đánh lần lượt từng nốt của hợp âm thay vì đánh cùng lúc.",
    "clipping": "Tín hiệu thu quá lớn nên bị cắt đỉnh, nghe rè. Hạ gain để mức cao nhất còn cách 0 dB khoảng 6 dB rồi thu lại, vì phần đã méo không phục hồi được.",
    "legato": "Chơi liền tiếng, nốt sau nối ngay nốt trước.",
    "staccato": "Chơi ngắt tiếng, mỗi nốt ngắn và tách rời.",
    "riff": "Câu nhạc ngắn lặp lại, thường làm điểm nhận ra của bài.",
    "bridge": "Đoạn chuyển, khác vần nhịp hoặc hòa âm với phần còn lại, thường đứng trước điệp khúc cuối.",
    "verse": "Phiên khúc, phần kể chuyện của bài, thường đổi lời mỗi lần xuất hiện.",
    "chorus": "Điệp khúc, phần được lặp lại và dễ nhớ nhất.",
    "reverb": "Tiếng vang mô phỏng không gian. Dùng ít khi hát lời nhanh để không bị nhòe chữ.",
    "delay": "Tiếng lặp lại sau một khoảng ngắn, thường chỉnh theo tempo của bài.",
    "compressor": "Bộ nén làm giảm chênh lệch giữa đoạn to và đoạn nhỏ.",
    "sustain": "Độ ngân của nốt. Trên piano, pedal sustain giữ tiếng sau khi nhả phím.",
    "vibrato": "Độ rung nhẹ của cao độ. Tập giữ nốt thẳng ổn định trước khi thêm rung.",
    "falsetto": "Giọng giả thanh, nhẹ và cao hơn giọng thật. Dừng lại nếu thấy đau.",
    "ad lib": "Phần thêm ngẫu hứng, thường ở cuối điệp khúc.",
    "jam": "Chơi ngẫu hứng cùng nhau trên một vòng hợp âm đã thống nhất.",
    "bpm": "Số phách mỗi phút, đo tốc độ của bài.",
}
_NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_FLATS = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
_CHORD_KINDS = {
    "": ("trưởng", (0, 4, 7)), "m": ("thứ", (0, 3, 7)), "7": ("bảy", (0, 4, 7, 10)),
    "m7": ("thứ bảy", (0, 3, 7, 10)), "maj7": ("trưởng bảy", (0, 4, 7, 11)),
    "sus4": ("treo bốn", (0, 5, 7)), "sus2": ("treo hai", (0, 2, 7)), "dim": ("giảm", (0, 3, 6)),
}
_CHORD = re.compile(r"\b([A-Ga-g][#b]?)(maj7|m7|sus[24]|dim|m|7)?(?![\w#])")


def _chords_in(question: str) -> list[tuple[str, str]]:
    """Tên hợp âm viết sau chữ "hợp âm". Chữ thường chỉ nhận ở vị trí này để không nhầm "em", "a"."""
    match = re.search(r"(?:[Hh]ợp âm|[Hh]op am|[Cc]hord)\s+((?:[A-Ga-g][#b]?(?:maj7|m7|sus[24]|dim|m|7)?(?![\w#])[\s,\-]*)+)", question)
    found = []
    for root, kind in _CHORD.findall(match[1]) if match else ():
        root = root[0].upper() + root[1:]
        found.append((_FLATS.get(root, root), kind))
    return found[:4]


def _chord_answer(question: str) -> dict | None:
    from django.urls import reverse

    from .music_coach.engine import CHORDS

    chords = _chords_in(question)
    if not chords:
        return None
    lines, coached = [], []
    for root, kind in chords:
        label, steps = _CHORD_KINDS[kind]
        name = root + kind
        notes = " ".join(_NOTES[(_NOTES.index(root) + step) % 12] for step in steps)
        line = f"• {name} ({root} {label}) gồm các nốt {notes}."
        if shape := CHORDS.get(name):
            frets = ", ".join(f"dây {6 - i} {'không đánh' if fret < 0 else 'buông' if not fret else f'ngăn {fret}'}"
                              for i, fret in enumerate(shape))
            line += f" Thế bấm mở: {frets}."
            coached.append(name)
        lines.append(line)
    if len(chords) > 1:
        lines.append("Đổi qua lại hai hợp âm một, mỗi hợp âm bốn phách ở 50 đến 60 BPM. Tăng tốc khi đổi được tám lần liền không vấp.")
    else:
        lines.append("Bấm chậm, gảy từng dây để tìm dây bị tịt, nhả tay rồi bấm lại 10 lần. Sau đó ghép với một hợp âm quen ở 50 BPM.")
    links = [{"label": "Luyện trong Music Coach", "url": reverse("aiassist:music_coach")}] if coached else []
    return {"intent": "music_tutor", "source": "rules", "text": "\n".join(lines), "links": links,
            "sources": [{"title": "Cấu tạo và thế bấm hợp âm", "category": "Kiến thức âm nhạc"}],
            "meta": {"classification": "PUBLIC"}}


def _glossary_answer(norm: str) -> dict | None:
    for term, meaning in _GLOSSARY.items():
        if re.search(rf"\b{term}\b", norm) and re.search(r"\b(?:la gi|nghia|la sao|bi|dang|nhu the nao)\b", norm):
            return {"intent": "music_tutor", "source": "rules", "text": f"{term.capitalize()}: {meaning}", "links": [],
                    "sources": [{"title": "Từ điển thuật ngữ", "category": "Kiến thức âm nhạc"}],
                    "meta": {"classification": "PUBLIC"}}
    return None


def answer_music_or_companion(question: str, user=None) -> dict | None:
    """
    Answer music knowledge, personalized tutor plan, or student companion queries.
    Returns None if no topic matches so caller can fall through to Hybrid RAG / LLM.
    """
    norm = prepare_query(question)
    if not norm:
        return None

    # A standalone preposition or part of a longer word must not imply an instrument.
    words = f" {norm} "
    if re.search(r"\btrống\b", question.casefold()) and not re.search(r"\b(?:chỗ|phòng|còn) trống\b", question.casefold()):
        words += "danh trong "
    if re.search(r"\b(?:nhịp|tông|quãng)\b", question.casefold()):
        words += "nhac ly "
    safety = ("dau hong", "khan giong", "khan tieng", "rat hong", "mat giong", "ep giong",
              "chap dien", "su co dien", "mui khet")
    for cue in safety:
        if f" {cue} " in words:
            key = "chap dien" if cue == "mui khet" else cue
            topic = next(t for t in _MUSIC_TOPICS if key in t["keys"])
            return {"intent": "music_tutor", "source": "rules", "text": topic["answer"],
                    "links": [], "meta": {"classification": "PUBLIC"}}

    # 1. Personalized 7-day / 30-day learning plan request
    if any(k in norm for k in ("lo trinh 7 ngay", "lo trinh 30 ngay", "lo trinh hoc", "ke hoach luyen tap", "goi y bai tap")):
        days = 30 if "30" in norm else 7
        return build_adaptive_plan_response(question, user=user, days=days)

    # 2. Personal practice progress summary
    if any(k in norm for k in ("tien do hoc nhac", "nhat ky luyen tap", "ho so hoc nhac")):
        return get_music_progress_response(user)

    specific = _chord_answer(question) or _glossary_answer(norm)
    if specific:
        return specific

    # 3. Student companion (check before general music so emotional/study-life issues get empathy)
    for cues, reply in _STUDENT_COMPANION_CASES:
        if any(c in norm for c in cues):
            return {
                "intent": "student_companion",
                "source": "rules",
                "text": reply,
                "links": [],
                "meta": {"classification": "PUBLIC"},
            }

    # Prefer specific techniques over the instrument name when both occur.
    for cues, title, advice in _PRACTICE_GUIDES:
        if any(f" {cue} " in words for cue in cues):
            return {
                "intent": "music_tutor",
                "source": "rules",
                "text": advice,
                "links": [],
                "sources": [{"title": title, "category": "Bài tập âm nhạc"}],
                "meta": {"classification": "PUBLIC"},
            }

    # 4. Structured music knowledge topics
    for topic in _MUSIC_TOPICS:
        if any(f" {k} " in words for k in topic["keys"]):
            return {
                "intent": "music_tutor",
                "source": "rules",
                "text": topic["answer"],
                "links": [],
                "sources": [{"title": topic["title"], "category": "Kiến thức âm nhạc"}],
                "meta": {"classification": "PUBLIC"},
            }

    for intent, cues, advice in _GUIDANCE:
        if any(f" {cue} " in words for cue in cues):
            return {"intent": intent, "source": "rules", "text": advice, "links": [],
                    "meta": {"classification": "PUBLIC"}}
    return None


def build_adaptive_plan_response(question: str, user=None, days: int = 7) -> dict:
    """
    Build a realistic 7-day or 30-day music practice plan tailored to user's
    MusicLearningProfile (if logged in & personalization_enabled) or parsed from question.
    """
    norm = prepare_query(question)
    instrument = "Guitar"
    if any(k in norm for k in ("thanh nhac", "hat", "vocal")):
        instrument = "Thanh nhạc"
    elif "piano" in norm or "keyboard" in norm:
        instrument = "Piano / Keyboard"
    elif "ukulele" in norm:
        instrument = "Ukulele"
    elif "cajon" in norm or "trong" in norm:
        instrument = "Trống / Cajon"

    minutes = 15
    m = re.search(r"\b(\d{1,3})\s*(?:phut|p)\b", norm)
    if m:
        minutes = max(10, min(int(m.group(1)), 120))

    level_label = "Mới bắt đầu"
    goal = "Đệm hát cơ bản"
    known_skills: list[str] = []

    if user and getattr(user, "is_authenticated", False):
        from .models import MusicLearningProfile
        from organization.models import UserSkill

        prof = MusicLearningProfile.objects.filter(user=user).first()
        if prof and prof.personalization_enabled:
            instrument = prof.instrument or instrument
            level_label = prof.get_level_display()
            goal = prof.goal or goal
            minutes = prof.daily_minutes or minutes
        known_skills = list(
            UserSkill.objects.filter(user=user)
            .select_related("skill")
            .values_list("skill__name", flat=True)[:5]
        )

    skill_note = f" (kỹ năng đã có: {', '.join(known_skills)})" if known_skills else ""

    if days == 30:
        plan_text = (
            f"Lộ trình {days} ngày ({minutes} phút/ngày) cho {instrument} · {level_label}{skill_note}:\n"
            f"• Tuần 1: Tư thế chuẩn, làm quen nhạc cụ/hơi thở, giữ nhịp 60 BPM.\n"
            f"• Tuần 2: 3 đến 4 hợp âm/kỹ thuật nền tảng và chuyển nhịp chậm đều.\n"
            f"• Tuần 3: Ghép 1 bài hát hoàn chỉnh theo mục tiêu '{goal}' (tốc độ 75 đến 85%).\n"
            f"• Tuần 4: Hoàn thiện tốc độ chuẩn, tự thu âm kiểm tra lỗi và tập ghép cùng bạn/CLB.\n"
            f"Nếu tuần nào bận thi, giảm xuống 10 phút/ngày để giữ cảm giác tay/giọng mà không bị áp lực."
        )
    else:
        plan_text = (
            f"Lộ trình 7 ngày ({minutes} phút/ngày) cho {instrument} · {level_label}{skill_note}:\n"
            f"• Ngày 1 đến 2: Khởi động 5 phút + làm quen tư thế/lên dây/luyện hơi ({minutes - 5} phút).\n"
            f"• Ngày 3 đến 4: Tập 2 đến 3 hợp âm hoặc bài tập cao độ cơ bản với metronome chậm.\n"
            f"• Ngày 5 đến 6: Chuyển hợp âm / ghép câu ngắn cho mục tiêu '{goal}'.\n"
            f"• Ngày 7: Ghép một đoạn bài hát ngắn (30 đến 60 giây) và ghi lại nhật ký luyện tập.\n"
            f"Lưu ý: không bắt đầu bằng kỹ thuật khó (như chặn hợp âm liên tục hoặc gằn giọng) khi mới làm quen."
        )

    return {
        "intent": "music_tutor",
        "source": "rules",
        "text": plan_text,
        "links": [],
        "meta": {"classification": "INTERNAL" if (user and getattr(user, "is_authenticated", False)) else "PUBLIC"},
    }


def get_music_progress_response(user) -> dict:
    """Report real practice logs, enrollments, and verified skills (never fabricate progress %)."""
    if not user or not getattr(user, "is_authenticated", False):
        return {
            "intent": "music_tutor",
            "source": "rules",
            "text": "Bạn cần đăng nhập để xem hồ sơ học nhạc và nhật ký luyện tập cá nhân nhé.",
            "links": [],
            "meta": {"classification": "PUBLIC"},
        }

    from .models import MusicLearningProfile, MusicPracticeLog
    from organization.models import UserSkill

    prof = MusicLearningProfile.objects.filter(user=user).first()
    skills = list(
        UserSkill.objects.filter(user=user)
        .select_related("skill")
        .values_list("skill__name", "proficiency", "verification_status")[:6]
    )
    if not prof:
        skill_str = ", ".join(f"{name} ({prof_lv})" for name, prof_lv, _ in skills) if skills else "chưa ghi nhận"
        return {
            "intent": "music_tutor",
            "source": "rules",
            "text": (
                f"Bạn chưa thiết lập hồ sơ Gia sư Âm nhạc cá nhân. Kỹ năng CLB hiện có: {skill_str}. "
                f"Bạn có thể hỏi mình 'Lập lộ trình 7 ngày học guitar 15 phút mỗi ngày' để bắt đầu nhé!"
            ),
            "links": [],
            "meta": {"classification": "PRIVATE_PII"},
        }

    logs = list(MusicPracticeLog.objects.filter(profile=prof)[:10])
    total_mins = sum(l.duration_minutes for l in logs)
    completed = sum(1 for l in logs if l.completed_exercise)
    lines = [
        f"Hồ sơ học nhạc: {prof.instrument} ({prof.get_level_display()}) · Mục tiêu: {prof.goal or 'Chưa đặt'}.",
        f"Cá nhân hóa AI: {'Đang bật' if prof.personalization_enabled else 'Đang tắt'}.",
        f"Nhật ký gần đây: {len(logs)} buổi ({total_mins} phút, hoàn thành {completed} bài tập).",
    ]
    if prof.mentor_notes:
        lines.append(f"Nhận xét mentor: {prof.mentor_notes[:180]}")
    if skills:
        lines.append("Kỹ năng trên hệ thống CLB: " + ", ".join(f"{n} ({lv})" for n, lv, _ in skills))

    return {
        "intent": "music_tutor",
        "source": "rules",
        "text": "\n".join(lines),
        "links": [],
        "meta": {"classification": "PRIVATE_PII"},
    }
