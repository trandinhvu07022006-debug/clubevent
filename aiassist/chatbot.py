"""
Trợ lý tra cứu: HỎI ĐÁP THEO Ý ĐỊNH, KẾT HỢP AI CÓ DỮ LIỆU NỀN (hybrid).

QUAN TRỌNG khi viết báo cáo và khi bảo vệ - mô tả đúng kiến trúc 2 tầng:

TẦNG 1 - LUẬT (lõi, luôn chạy trước):
  Nhận diện ý định bằng so khớp từ khoá, truy vấn CSDL, trả lời theo mẫu câu.
  Mọi câu hỏi về sự kiện sắp tới, số chỗ, vé của tôi, việc của tôi, cách đăng
  ký/check-in/huỷ vé đều đi tầng này. Ưu điểm giữ nguyên:
    - Kết quả xác định, viết unit test được cho từng ý định.
    - Không bịa thông tin (không hallucination), không tốn quota.
    - Dữ liệu cá nhân (vé, công việc) CHỈ đi tầng này, không bao giờ gửi cho AI.

TẦNG 2 - AI (chỉ khi tầng 1 không nhận ra ý định):
  Gửi câu hỏi cho LLM KÈM dữ liệu công khai lấy từ CSDL (sự kiện, loại vé, quy
  định) và lệnh chỉ được trả lời theo dữ liệu đó - kỹ thuật "grounding".
  Câu trả lời được gắn nhãn "AI" trên giao diện. Link do server tạo từ mã sự
  kiện đã kiểm tra, AI không tự viết URL. Xem aiassist/services.py::ask_assistant.

KHÔNG CÓ AI (chưa cấu hình key, mất mạng, hết lượt, lỗi...) thì hệ thống hoạt
động y như bản chỉ có luật: câu hỏi lạ nhận lời gợi ý các chủ đề hỗ trợ.

Cách nhận diện ý định:
  1. Chuẩn hoá câu hỏi: hạ chữ thường và BỎ DẤU tiếng Việt, để "còn vé không"
     và "con ve khong" đều khớp - người dùng gõ nhanh hay không bỏ dấu đều được.
  2. Mỗi ý định có một bộ từ khoá. Ý định nào khớp nhiều từ khoá nhất thì thắng.
  3. Không ý định nào khớp thì chuyển sang tầng AI (nếu dùng được).
"""
import re
import unicodedata

from django.urls import reverse
from django.utils import timezone

from .business_queries import (
    query_club_analytics,
    query_department_ops,
    query_finance_summary,
    query_my_evaluations,
    query_my_practice,
    query_my_recruitment_status,
    query_my_training,
)
from . import followup, insights
from .music_tutor import answer_music_or_companion
from .router import (
    _MUSIC_STRONG_CUES,
    _PRACTICE_CUES,
    _STUDENT_COMPANION_CUES,
    is_security_violation,
    normalize_vi,
    prepare_query,
)
from .understanding import EVENT_WORDS, find_department, find_event, understand, visible_events


def normalize(text):
    """
    Hạ chữ thường và bỏ dấu tiếng Việt.
    """
    return normalize_vi(text)


# Mỗi ý định gồm: mã, danh sách từ khoá, và có cần đăng nhập hay không.
# Từ khoá viết ở dạng ĐÃ BỎ DẤU vì câu hỏi cũng được chuẩn hoá trước khi so.
INTENTS = [
    {"code": "notification_digest", "login_required": True,
     "keywords": ["thong bao chua doc", "thong bao nao chua doc", "thong bao cua toi"]},
    {"code": "account_profile", "login_required": True,
     "keywords": ["ten tai khoan dang dang nhap", "dang xuat phien", "ho so ca nhan cua toi"]},
    {
        "code": "upcoming_events",
        "keywords": [
            "su kien", "sap toi", "sap dien ra", "co gi", "lich",
            "chuong trinh", "sap co", "event", "to chuc event",
            "lich bieu dien", "dem dien", "show sap toi", "concert", "gig sap toi", "dem nhac tiep theo", "bao gio co dem nhac",
        ],
        "login_required": False,
    },
    {
        "code": "seats_left",
        "keywords": [
            "con ve", "con cho", "het ve", "het cho", "bao nhieu ve",
            "bao nhieu cho", "so luong ve", "ve con lai", "suc chua con lai", "con khong", "dat duoc",
            "het ve chua", "con cho trong", "ve con bao nhieu", "sold out", "con slot", "het slot",
        ],
        "login_required": False,
    },
    {
        "code": "my_tickets",
        "keywords": [
            "ve cua toi", "ve toi", "ve cua minh", "ve cua em",
            "xem lai ve", "ve minh da dat", "nhung ve nao",
            "ma ve", "ma qr cua minh", "ma qr cua toi", "qr",
            "check in cua toi", "toi dat", "toi dang ky", "ve da dat",
        ],
        "login_required": True,
    },
    {
        "code": "my_tasks",
        "keywords": [
            "bai minh nop", "bai em nop", "bai toi nop", "bai da nop", "bai nop cua em", "bai nop cua toi", "nhiem vu", "han nop", "viec cua toi", "viec cua minh", "viec cua em", "cong viec",
            "task", "task nao", "deadline", "han chot", "sap toi han",
            "han bao gio", "toi phai lam", "phai lam gi", "duoc giao",
            "duoc phan cong", "viec gi cho toi", "viec gi cho minh",
        ],
        "login_required": True,
    },
    {
        "code": "how_to_register",
        "keywords": [
            "dang ky the nao", "dang ky ve", "lam sao de dang ky", "cach dang ky",
            "huong dan", "dang ky nhu the nao", "mua ve", "mua ve the nao",
            "dat ve online", "dat ve", "chuyen khoan", "momo", "tra tien mat",
            "thanh toan",
        ],
        "login_required": False,
    },
    {
        "code": "how_to_checkin",
        "keywords": [
            "check in the nao", "check in nhu nao", "cach check in",
            "quy trinh check in", "check in", "vao cua", "cua soat ve",
            "soat ve", "quet ma", "diem danh", "in ve giay", "ma qr trong dt",
        ],
        "login_required": False,
    },
    {
        "code": "cancel_ticket",
        "keywords": [
            "huy ve", "tra ve", "tra lai ve", "khong di duoc", "bo ve",
            "huy dang ky", "dang ky nham", "nham su kien", "cancel",
        ],
        "login_required": False,
    },
    {
        "code": "club_departments",
        # KHÔNG dùng "cac ban" / "ban nao" đứng riêng: trùng "các bạn", "bạn nào"
        # khi người dùng gõ không dấu.
        "keywords": [
            "danh sach ban", "ten tung ban", "co cau cac ban", "ban chuyen mon", "nhung ban nao", "clb co ban nao",
            "clb chia thanh may ban", "may ban", "cac ban trong clb", "co cau ban", "co cau clb", "ban nao trong kmg", "bao nhieu ban",
            "cac ban cua clb", "ban hau can", "ban truyen thong",
            "khac nhau cho nao",
        ],
        "login_required": False,
    },
    {
        "code": "recruitment_info",
        "keywords": [
            "tuyen thanh vien", "tuyen quan", "tuyen ctv", "dot tuyen",
            "ung tuyen", "dot dang ky", "gia nhap", "dang ky thanh vien", "vao kmg", "tham gia kmg", "tham gia clb", "vao clb", "casting", "phong van",
        ],
        "login_required": False,
    },
    {
        "code": "my_practice",
        "keywords": [
            "lich tap", "lich tap cua toi", "lich luyen tap", "buoi tong duyet", "buoi tap", "rehearsal",
            "toi nay co lich tap", "hom nay co tap", "tap band khi nao",
        ],
        "login_required": True,
    },
    {
        "code": "my_recruitment_status",
        "keywords": [
            "trang thai ho so", "ho so cua toi", "don ung tuyen cua toi",
            "ket qua ung tuyen", "don cua em", "don cua minh", "don cua toi", "don da duyet", "tinh trang ho so", "ho so ung tuyen cua em", "ket qua casting", "dau casting chua", "ket qua phong van",
        ],
        "login_required": True,
    },
    {
        "code": "my_training",
        "keywords": [
            "khoa dao tao", "dao tao cua toi", "ky nang cua toi",
            "khoa hoc cua em", "lop em dang hoc", "lop da ghi danh", "lop hoc nhac", "hoc vien clb",
        ],
        "login_required": True,
    },
    {
        "code": "my_evaluations",
        "keywords": [
            "danh gia cua toi", "ket qua danh gia", "diem danh gia",
            "xep loai cua toi",
        ],
        "login_required": True,
    },
    {
        "code": "department_ops",
        "keywords": [
            "tong hop cong viec", "tien do cac ban", "cong viec cua ban",
            "khoi luong cong viec cua ban", "viec trong ban", "tien do cua ban", "phan cong nhan su", "task qua han toan clb",
        ],
        "login_required": True,
    },
    {
        "code": "finance_summary",
        "keywords": [
            "thu chi", "so quy", "so du quy", "quy con", "quy clb", "quy cua clb", "tai chinh clb", "bao cao quy", "du toan cua clb", "ngan sach clb", "bao cao tai chinh",
            "khoan chi cho duyet",
        ],
        "login_required": True,
    },
    {
        "code": "club_analytics",
        "keywords": [
            "thong ke nhan su", "chi so van hanh", "bao cao hoat dong",
            "tong quan clb", "bao nhieu thanh vien",
        ],
        "login_required": True,
    },
    {
        "code": "greeting",
        "keywords": ["xin chao", "chao", "hello", "hi", "alo"],
        "login_required": False,
    },
]

# Không đưa câu trả lời chứa dữ liệu riêng/nội bộ vào lịch sử gửi AI hoặc log.
# Hai ý định sự kiện có thể trả dữ liệu INTERNAL cho thành viên có quyền;
# loại trừ toàn bộ hai ý định để không phụ thuộc vào quyền tại lượt chat sau.
PRIVATE_INTENTS = frozenset({
    "notification_digest", "account_profile", "my_departments",
    "my_tickets", "my_tasks", "my_practice", "my_recruitment_status",
    "my_training", "my_evaluations", "department_ops", "finance_summary",
    "club_analytics", "greeting", "upcoming_events", "seats_left",
})

# Câu gợi ý hiện sẵn dưới ô chat để người dùng biết hỏi được gì
SUGGESTIONS = [
    "Sắp tới có sự kiện gì?",
    "Còn vé không?",
    "Lập lộ trình 7 ngày học guitar 15 phút/ngày",
    "Tối nay có lịch tập không?",
    "CLB có những ban nào?",
]


_QUESTION_CUES = frozenset({
    "hoi", "lien he", "bao nhieu", "bao gio", "khi nao", "o dau", "the nao",
    "nhu nao", "kieu gi", "lam sao", "co nhan", "duoc khong", "duoc ko",
    "tai tro", "gui xe", "mac gi", "giai giup",
})


def _is_pure_greeting(raw_question: str, norm_text: str) -> bool:
    """Tránh để lời chào đầu câu ("chào ad, cho mình hỏi...") nuốt mất câu hỏi thật."""
    if "?" in (raw_question or ""):
        return False
    if any(_has_phrase(norm_text, cue) for cue in _QUESTION_CUES):
        return False
    return len(norm_text.split()) <= 8


_PERSONAL_OBJECTS = (
    ("my_tickets", r"ve|giao dich mua ve|don ve"),
    ("my_tasks", r"nhiem vu|dau viec|cong viec|task"),
    ("my_practice", r"lich tap|lich tong duyet|buoi tap"),
    ("my_recruitment_status", r"ho so ung tuyen|don ung tuyen|don casting|ket qua casting|lich phong van"),
    ("my_training", r"khoa hoc|lop dao tao|khoa dao tao|chung chi"),
    ("my_evaluations", r"ket qua danh gia|xep loai"),
)


def _personal_intent(text):
    # Hỏi về "của tôi" thì chỉ tra trong dữ liệu của người đang đăng nhập.
    assignments = (
        ("my_training", r"(?:da )?(?:ghi danh|dang ky) (?:khoa hoc|lop dao tao)"),
        ("my_tickets", r"con (?:bao nhieu|may) ve (?:dang |con )?(?:co )?hieu luc"),
        ("my_training", r"(?:da )?(?:duoc cap|nhan) chung chi"),
        ("my_recruitment_status", r"(?:da )?(?:nop|gui) (?:don|ho so) (?:ung tuyen|casting)"),
        ("my_tasks", r"(?:duoc giao|dang phu trach) (?:nhung |cac )?(?:nhiem vu|dau viec|cong viec|task)"),
        ("my_tickets", r"(?:da dat|da mua) (?:nhung |cac )?ve"),
    )
    for code, phrase in assignments:
        if re.search(rf"\b(?:toi|em|minh) {phrase}\b", text):
            return next(item for item in INTENTS if item["code"] == code)
    for code, objects in _PERSONAL_OBJECTS:
        if re.search(rf"\b(?:{objects}) (?:cua (?:toi|em|minh)|(?:toi|em|minh) duoc giao)\b", text):
            return next(item for item in INTENTS if item["code"] == code)
    return None


def _public_help(text):
    if re.search(r"\b(?:phieu chi chua duoc duyet|phieu .*so du|vua lap vua duyet)\b", text):
        return "Số dư quỹ chỉ tính các khoản đã xác nhận. Phiếu chờ duyệt chưa được tính. Việc lập và duyệt phiếu cần được thực hiện độc lập."
    if "su kien" in text and "sang nhap" in text:
        return "Sự kiện ở trạng thái nháp không xuất hiện trong danh sách sự kiện công khai của KMG."
    if "su kien doi ten" in text:
        return "Hãy tải lại lịch và mở chi tiết sự kiện để xem tên hiện tại. Khi đối chiếu vé, hãy kiểm tra cả ngày và địa điểm."
    if re.search(r"\b(?:noi quy sinh hoat|clb sinh hoat tai dau)\b", text):
        return "Bạn có thể xem thông tin chung ở mục Giới thiệu của KMG. Địa điểm thay đổi theo từng buổi, hãy kiểm tra Lịch hoặc hỏi ban tổ chức để xác nhận nội quy."
    # Chỉ đưa hướng dẫn công khai cố định, không suy đoán giao dịch hay tư cách thành viên.
    if re.search(r"\b(?:quet ma thanh toan|noi dung chuyen khoan|chuyen khoan .*noi dung|thanh toan ve kieu gi)\b", text):
        return "Hãy dùng đúng số tiền và nội dung trên mã QR của từng vé. Quét mã chưa xác nhận thanh toán. Mở Vé của tôi để xem trạng thái sau khi ban tổ chức đối soát."
    if re.search(r"\b(?:xac minh email .*thanh vien|khach .*thanh vien chinh thuc|guest .*workspace|chua la thanh vien .*phan ban)\b", text):
        return "Xác minh email chỉ xác nhận tài khoản Khách. Để gia nhập KMG, hãy mở Tuyển thành viên, nộp hồ sơ và chờ kết quả. Quyền nội bộ phụ thuộc vào vai trò được cấp."
    if re.search(r"^(?:kmg|clb) la (?:gi|clb gi|ai)\b|\b(?:gioi thieu (?:ve )?(?:clb|kmg|cau lac bo)|lich su thanh lap|thong tin nao ve kmg cong khai|khach .*trang chu|lan dau toi kmg|clb nay danh cho)\b", text):
        return "KMG là CLB âm nhạc của Học viện Kỹ thuật Mật mã. Trang chủ giới thiệu các ban, sự kiện và đợt tuyển. Mở Giới thiệu để tìm hiểu về CLB. Bạn có thể tham gia cả khi chưa biết chơi nhạc cụ."
    return None


def _navigation_help(text, user):
    """Chỉ đường tới trang cần tìm. Trang đích tự kiểm tra quyền."""
    guides = (
        (r"\b(?:dong gop cua (?:chinh )?(?:toi|minh|em)|khoan dong gop cua ban than|ghi chung tu)\b",
         "finance_summary", "finance:hub", "Tài chính",
         "Trong mục Tài chính, thành viên có thể xem các khoản đóng góp của mình. Chỉ người có quyền mới được lập phiếu quỹ và đính kèm chứng từ."),
        (r"\b(?:phan thanh vien vao ban|phan ban cho thanh vien)\b",
         "club_departments", "organization:governance_center", "Quản trị tổ chức",
         "Người phụ trách có quyền quản trị có thể mở Quản trị tổ chức để kiểm tra hồ sơ và phân ban."),
        (r"\b(?:lich phong van|ket qua casting)\b.*\b(?:o dau|muc nao)\b",
         "knowledge", "recruitment:my_application", "Đơn của tôi",
         "Với hồ sơ Khách, mở Tuyển thành viên rồi chọn Đơn của tôi để xem lịch phỏng vấn đã được cập nhật."),
        (r"\b(?:tham quyen|quyen) duyet (?:ho so|don) (?:casting|ung tuyen)\b",
         "my_recruitment_status", "recruitment:review_list", "Duyệt hồ sơ",
         "Chỉ tài khoản được phân quyền xét tuyển mới có thể mở danh sách duyệt hồ sơ trong mục Tuyển thành viên."),
    )
    for pattern, code, name, label, message in guides:
        if re.search(pattern, text):
            signed = bool(user and user.is_authenticated and user.is_active and not getattr(user, "is_locked", False))
            return {"intent": code, "source": "rules", "text": message,
                    "links": [{"label": label if signed else "Đăng nhập",
                               "url": reverse(name if signed else "accounts:login")}],
                    "meta": {"classification": "INTERNAL"}}
    return None


def _event_followup(text, history, recent_events, user):
    if not re.search(r"\b(?:con|du|het) (?:bao nhieu |may |du )?(?:ve|cho|slot)\b", text):
        return None
    if not re.search(r"\b(?:su kien|chuong trinh|buoi|dem dien|show) (?:do|nay|ay|dau tien|vua noi|vua neu)\b", text):
        return None
    if recent_events is None and history and len(history) >= 2:
        previous = history[-2]
        if previous.get("role") == "user":
            prior = detect_intent(previous.get("content", ""))
            recent_events = prior and prior["code"] in {"upcoming_events", "seats_left"}
    if recent_events:
        # Đọc lại số chỗ và quyền hiện tại, không lấy tên hay con số từ câu trả lời trước.
        result = _seats_left(user, first_only="dau tien" in text)
        return {**result, "intent": "seats_left", "source": "rules",
                "meta": {"classification": "PRIVATE_PII"}}
    return None


# Dữ liệu riêng của một người khác: từ chối thẳng, không trả lời nhầm bằng dữ liệu của người hỏi.
_OTHER_PERSON = re.compile(
    r"\b(?:so dien thoai|email|dia chi nha|ngay sinh|ky luat|canh bao|vi pham|diem danh gia|ket qua danh gia|don ung tuyen|ho so ung tuyen|ket qua ung tuyen|ve|hoa don)"
    r" (?:rieng |ca nhan )?cua (?!(?:toi|em|minh|ca nhan|tung|moi|nhau|clb|cau lac bo|kmg|ban|su kien|show|dem|buoi|chuong trinh|workshop|concert)\b)")


def _clarification(question, history, user=None, recent_events=None):
    """Trả lời hoặc hỏi lại khi câu hỏi quá ngắn, chỉ nói "cái này" hay "sự kiện đó", hoặc hỏi thông tin riêng của người khác."""
    from .account_help import account_help
    guide = account_help(question)
    if guide:
        return guide
    text = prepare_query(question).strip(" .?!")
    if re.search(r"\b(?:(?:tin nhan rieng|mat khau) cua (?:_nguoi_|ban|nguoi|thanh vien) khac|ho so ung vien ngoai ban|ket qua cua hoc vien khac|giao dich tai chinh cua ban khac|khan gia .*sinh hoat noi bo|tien do cua ban khac|(?:khach|tai khoan thanh vien) .*xem .*quy)\b", text) or _OTHER_PERSON.search(text):
        return {"intent": "security_deny", "source": "rules", "links": [],
                "text": "Mình không cung cấp dữ liệu ngoài phạm vi quyền của tài khoản. Hãy liên hệ người phụ trách nếu cần được cấp quyền.",
                "meta": {"classification": "PUBLIC"}}
    followup = _event_followup(text, history, recent_events, user)
    if followup:
        return followup
    navigation = _navigation_help(text, user)
    if navigation:
        return navigation
    help_text = _public_help(text)
    if help_text and not history and (found := _knowledge_answer(question, user)):
        return found
    if help_text:
        return {"intent": "knowledge", "source": "rules", "text": help_text,
                "links": [], "meta": {"classification": "PUBLIC"}}
    match = re.fullmatch(r"(?:con |the )?(su kien|chuong trinh|buoi tap|lop hoc) (?:do|nay|ay)(?: thi sao| the nao| la gi)?", text)
    if (match and not history) or re.search(
        r"\b(?:(?:buoi|trang|su kien|chuong trinh|ben|muc|ve|lop|ban|trong so) (?:do|ay|sau do|vua neu|vua noi)"
        r"|^(?:the |vay )?con khong(?: a| _nguoi_| ban)?$|^cai (?:do|nay|kia)\b.{0,15}\b(?:sao|the nao|chua)\b|\bbai (?:do|nay|ay) .{0,25}\b(?:nhu (?:lan|hom) truoc|tong (?:gi|nao))\b"
        r"|chuyen sang tai khoan khach thi sao|(?:danh sach|cau tra loi) vua roi|con ban thu (?:hai|ba|tu))\b", text
    ):
        return {"intent": "clarify", "source": "rules", "links": [],
                "text": "Bạn đang hỏi về mục nào? Cho mình biết tên hoặc ngày diễn ra để tra cứu chính xác nhé.",
                "meta": {"classification": "PUBLIC"}}
    return None


# Người hỏi cần lời khuyên, không cần số liệu: "nên", "làm gì", "xử lý sao"...
_ADVICE = re.compile(
    r"\b(?:nen|lam gi|lam sao|xu ly|phai lam the nao|can chuan bi (?:gi|nhung gi)|noi sao|noi the nao|nhan (?:the nao|gi)|"
    r"co kho|kho khong|co muon qua|co hop|bat buoc|co can|khong biet|chua biet|bi run|so phien|muon ru|hay tu)\b")
_FACT = re.compile(
    r"\b(?:lich (?:cua|tap|dien|clb|su kien|hom|ngay|tuan|tong duyet)|bao gio|khi nao|may gio|hom nay|toi nay|ngay mai|tuan nay|cuoi tuan|con ve|het ve|bao nhieu|o dau|"
    r"dot tuyen|huy ve|dat ve|mua ve|dang ky ve|check in|thanh toan|cua toi|cua em|cua minh|duoc giao)\b")


# Đã được giao hoặc đã có lịch nhưng hỏi cách làm.
_STUCK = re.compile(r"\bnhung .{0,20}khong biet\b|\btruoc (?:buoi|khi) .{0,40}\b(?:thong nhat|chuan bi|can gi)\b|\bvua .{2,40} vua\b")


def _asks_for_advice(text):
    return bool(_STUCK.search(text) or (_ADVICE.search(text) and not _FACT.search(text)))


_WRITING = re.compile(
    r"\b(?:viet|soan|lap|xay|xay dung|len|chuan bi|tao)\b.{0,20}\b(?:ke hoach|bao cao|lo trinh|kich ban|thong bao|bai|thu moi|"
    r"checklist|noi dung|quang ba|email moi)\b|\btong ket hoat dong\b|\bcon \d+ ngay .{0,20}chuan bi\b")
_PRIORITY = tuple((code, re.compile(rf"\b(?:{pattern})\b")) for code, pattern in (
    ("how_to_register", r"(?:cach|lam sao|cac buoc|muon|huong dan) .{0,12}(?:dat|mua|dang ky) ve|(?:mua|dat|dang ky) ve (?:o dau|nhu|the nao|kieu)|"
     rf"(?:cach|lam sao|huong dan) .{{0,10}}dang ky (?:tham gia |di )?{EVENT_WORDS}|"
     r"(?:mua|dat) .{0,12}ve cho .{0,10}(?:nguoi|nhom|ban)|(?:mua|dat|dang ky) .{0,15}(?:toi da|may ve)|toi da .{0,10}ve|tra tien ve bang|tien mat"),
    ("how_to_checkin", r"in ve .{0,10}giay|vao cua can|soat ve|(?:den|toi) noi .{0,20}(?:dua|diem danh|check in)|diem danh (?:kieu gi|the nao|nhu the nao)"),
    ("recruitment_info", r"(?:dot nay|dot toi|clb|kmg|bao gio|khi nao) .{0,12}(?:co )?(?:tuyen|mo don|nhan don)|con nhan don|han nop don|dot tuyen .{0,20}(?:mo|sap toi|khi nao)|"
     r"tuyen (?:thanh vien )?(?:khi nao|bao gio|chua)"),
    ("club_departments", r"ban (?!nen |minh |toi |em |dang |co the )\w+(?: \w+){0,3} (?:lam (?:nhung )?(?:viec )?gi|phu trach .{0,12}gi|chuyen (?:ve )?gi|co nhiem vu gi)"),
    ("notification_digest", r"thong bao (?:moi|chua doc|chua xem|cua (?:toi|em|minh))|may thong bao"),
    ("my_recruitment_status", r"(?:toi|em|minh) (?:da )?nop don .{0,20}(?:ket qua|chua)|(?:khi nao|bao gio) (?:toi|em|minh) phong van|(?:toi|em|minh) phong van (?:luc|khi|hom|may)|"
     r"(?:toi|em|minh) .{0,12}(?:qua vong|dau casting|do casting|dau phong van)|lich (?:casting|phong van) cua (?:toi|em|minh)|(?:toi|em|minh) dau casting"),
    ("my_training", r"(?:toi|em|minh) .{0,20}(?:khoa hoc|khoa dao tao|khoa nao|lop nao|nhung lop)|ky nang .{0,8}cua (?:toi|em|minh)|lich su .{0,15}dao tao|"
     r"(?:toi|em|minh) (?:da )?(?:dang ky|ghi danh) (?:hoc|lop) .{0,25}(?:roi|nhan|duyet)|(?:clb|kmg|tuan nay|thang nay) .{0,8}co (?:lop|khoa) "),
    ("my_evaluations", r"(?:toi|em|minh) .{0,12}xep loai|(?:toi|em|minh) duoc danh gia|(?:nhan xet|danh gia) .{0,8}ve (?:toi|em|minh)|danh gia (?:ky truoc )?cua (?:toi|em|minh)"),
    ("my_tickets", r"(?:toi|em|minh) (?:dang )?co (?:nhung |may |bao nhieu )?ve|ve (?:toi|em|minh) (?:da )?(?:mua|dat)|(?:mat|xem lai|mo lai) (?:ma qr|ve)|cac ve da mua"),
))
_EVENT_QUESTION = re.compile(
    rf"\b(?:co|gia|o dau|may gio|hom nao|khi nao|bao gio|luc nao|mien phi)\b.*\b{EVENT_WORDS}\b|"
    rf"\b{EVENT_WORDS}\b.*\b(?:gi|nao|gia|o dau|may gio|hom nao|khi nao|luc nao|mien phi|bat dau)\b|\bto chuc gi\b|\b(?:clb|kmg|co) .{{0,12}}hoat dong (?:nao|gi)\b|\bbuoi sinh hoat mo\b")


_LEARNING = re.compile(r"\b(?:hoc|luyen|tap) (?:nhac|dan|hat|guitar|piano|ukulele|cajon|bass|trong|thanh nhac|luyen)\b")


def _wants_draft(text):
    return bool(_WRITING.search(text)) and not _LEARNING.search(text)


def _topic_intent(question, text):
    """Chủ đề nghiệp vụ cụ thể. Câu nhờ soạn thảo hoặc hỏi nhạc lý không đi vào đây."""
    if _wants_draft(text) or insights.find_guide(text):
        return None
    found = insights.find_topic(understand(question))
    if not found:
        return None
    code, topic = found
    if topic in {"practice", "tasks"} and (_asks_for_advice(text) or re.search(r"\b(?:sap|mai|dang|ban|on) thi\b", text)):
        return None
    if topic == "practice" and re.search(r"\b(?:moi ngay|bao lau|the nao cho|kieu gi)\b", text):
        return None
    return {"code": code, "login_required": True, "topic": topic}


def detect_intent(question):
    """
    Tìm ý định khớp nhất với câu hỏi.

    Cách chấm điểm: cộng ĐỘ DÀI của các từ khoá khớp được, chứ không đếm số
    từ khoá. Chặn từ khoá rộng ("lich", "co gi") đè lên câu hỏi âm nhạc,
    lịch tập hoặc đời sống sinh viên.
    """
    text = prepare_query(question)
    if not text:
        return None

    topic = _topic_intent(question, text)
    if topic:
        return topic
    for code, pattern in _PRIORITY:
        if pattern.search(text):
            return next(item for item in INTENTS if item["code"] == code)
    if _asks_for_advice(text):
        return None
    text = re.sub(r"\blich su\b(?! kien)", " ", text)

    # Câu ngắn hỏi về chính mình. Câu hỏi chung không đi vào nhánh cá nhân.
    for code, pattern in (
        ("my_recruitment_status", r"(?:don|ho so)(?: ung tuyen| casting)? (?:cua )?(?:e|em|minh|toi) (?:sao|the nao|den dau)(?: r| roi)?(?: a)?"),
        ("my_practice", r"(?:toi nay|ngay mai|hom nay|chieu nay) (?:em |minh |toi )?tap (?:o dau|luc nao|may gio)(?: vay| a)?"),
        ("my_tasks", r"(?:minh|toi|em) (?:can|phai) lam (?:nhung )?viec gi (?:hom nay|tuan nay)"),
    ):
        if re.fullmatch(pattern, text.strip(" .?!")):
            return next(item for item in INTENTS if item["code"] == code)
    if re.search(r"\btra\s+lại\s+vé\b", question.casefold()):
        return next(item for item in INTENTS if item["code"] == "my_tickets")

    if re.match(r"^(?:(?:em|minh|toi) (?:can|muon) |cach |lam sao de )?(?:huy|tra lai) ve\b", text):
        return next(item for item in INTENTS if item["code"] == "cancel_ticket")

    if re.search(r"\b(?:chung nhan|chung chi)(?: nao)? (?:duoc )?cap cho (?:toi|em|minh)\b", text):
        return next(item for item in INTENTS if item["code"] == "my_training")
    if re.search(r"\b(?:toi|minh|em)(?: dang)? (?:o|thuoc|sinh hoat (?:o|tai|trong)?) ?(?:nhung |cac |may )?ban nao\b|\bban (?:chinh|phu)(?: hien tai)? cua (?:toi|minh|em)\b", text):
        return {"code": "my_departments", "login_required": True}
    if "giao viec cho tai khoan nay" in text:
        return next(item for item in INTENTS if item["code"] == "my_tasks")
    if "dia diem" in text and "buoi nhac" in text and "dang mo" in text:
        return next(item for item in INTENTS if item["code"] == "upcoming_events")
    if "tong thu" in text and "tong chi" in text:
        return next(item for item in INTENTS if item["code"] == "finance_summary")
    # Ưu tiên cụm từ cụ thể hơn các từ chung về sự kiện.
    for code, pattern in (
        ("cancel_ticket", r"(?:huy|tra lai) ve"),
        ("how_to_checkin", r"(?:huong dan|quy trinh|cach) check in"),
        ("seats_left", r"(?:so ve con trong|so cho con lai|con may ve|con du cho|ve .*het chua)"),
        ("club_departments", r"(?:ke ten|danh sach) (?:cac |nhung )?ban"),
        ("my_tickets", r"ve ca nhan cua (?:toi|minh|em)"),
        ("my_training", r"(?:tham gia|ghi danh) (?:lop dao tao|khoa hoc)"),
        ("my_evaluations", r"(?:toi|em|minh) duoc (?:nhan xet|danh gia)"),
        ("account_profile", r"(?:xem thong tin ca nhan|ho so tai khoan cua (?:toi|em|minh))"),
    ):
        if re.search(rf"\b(?:{pattern})\b", text):
            return next(item for item in INTENTS if item["code"] == code)
    personal = _personal_intent(text)
    if personal and not re.search(r"\b(?:huy|tra lai|chuyen ve|chuyen nhuong|cach|huong dan)\b", text):
        return personal

    # Đã chuyển tiền là hỏi trạng thái của mình, không phải hướng dẫn thanh toán lần nữa.
    if (re.search(r"\b(?:chuyen khoan|chuyen tien|thanh toan|tra tien|bank|dong tien|tien em chuyen)\b", text)
            and re.search(r"\b(?:da|roi|xong|hom qua|pending|chua nhan|chua xac nhan|chua thay|doi soat)\b", text)
            and not re.search(r"\b(?:bao nhieu|ai|may) .{0,12}chua\b", text)):
        return {"code": "my_tickets", "login_required": True, "payment_status": True}

    if ("tong duyet" in text and re.search(r"\b(?:can|nen|cach|lam sao)\b", text)
            and not re.search(r"\b(?:lich|khi nao|may gio|cua toi|o dau)\b", text)):
        return None
    # Hỏi vai trò của nhạc cụ không phải là hỏi việc được giao.
    if re.search(r"\b(?:bass|guitar|drum|nhac cu|piano|trong jazz)\b", text) and re.search(
            r"\b(?:vai tro|nhiem vu|chuc nang|trong band)\b", text) and not re.search(
            r"\b(?:cua toi|duoc giao|deadline|phan cong)\b", text):
        return None
    if re.search(r"\b(?:viet|soan|lap|xay|tong ket)\b", text) and re.search(
            r"\b(?:ke hoach|bao cao|lo trinh|tong ket|kich ban|thong bao|bai viet)\b", text):
        return None
    if re.search(r"\b(?:tu ti|nhut nhat|ngai|khong biet hat|khong biet choi|ap luc|mat tu tin)\b", text):
        return None

    # Phân biệt nghĩa: câu về âm nhạc hay đời sống sinh viên không bị từ khóa sự kiện kéo đi.
    has_music_or_student = any(
        _has_phrase(text, cue) for cue in (_MUSIC_STRONG_CUES + _STUDENT_COMPANION_CUES)
    )
    has_practice = any(_has_phrase(text, cue) for cue in _PRACTICE_CUES)

    best, best_score = None, 0
    for intent in INTENTS:
        code = intent["code"]
        if code == "greeting" and not _is_pure_greeting(question, text):
            continue
        if code == "upcoming_events" and (has_music_or_student or has_practice) and not _has_phrase(text, "su kien"):
            continue
        if code == "club_departments" and has_music_or_student and "ban" not in text.split():
            continue
        keywords = intent["keywords"]
        if code == "seats_left" and not re.search(r"\b(?:ve|cho|slot|suat)\b", text):
            keywords = [word for word in keywords if word not in ("con khong", "dat duoc")]
        if code == "how_to_register" and not re.search(r"\b(?:ve|dat cho|thanh toan|su kien|dang ky)\b", text):
            keywords = [word for word in keywords if word != "huong dan"]
        score = sum(len(kw.strip()) for kw in keywords if _has_phrase(text, kw))
        if score > best_score:
            best, best_score = intent, score
    if best is None and _EVENT_QUESTION.search(text):
        return {**next(item for item in INTENTS if item["code"] == "upcoming_events"), "weak": True}
    return best


_PHRASE_CACHE = {}


def _has_phrase(text, keyword):
    """
    Từ khoá phải xuất hiện như NGUYÊN TỪ, không được khớp vào giữa từ khác.

    Trước đây so khớp kiểu chuỗi con (`kw in text`), nên từ khoá chào hỏi
    "hi" khớp nhầm vào giữa "phi", "thi", "chi" sau khi bỏ dấu: câu "Phí gửi xe
    bao nhiêu" bị hiểu là lời chào. Ở đây dùng ranh giới từ (\\b) của regex.
    """
    pattern = _PHRASE_CACHE.get(keyword)
    if pattern is None:
        pattern = re.compile(r"\b" + re.escape(keyword.strip()) + r"\b")
        _PHRASE_CACHE[keyword] = pattern
    return pattern.search(text) is not None


UNKNOWN_TEXT = ("Mình chưa hiểu câu hỏi này. Mình trả lời được về: "
                "sự kiện sắp tới, số chỗ còn lại, vé của bạn, "
                "công việc được giao, và cách đăng ký hoặc check-in.")


def _can_use_ai(question, allow_ai):
    """Chỉ giữ lượt AI khi thực sự đi vào nhánh AI; vẫn hỗ trợ bool cũ."""
    if not normalize(question):
        return False
    return bool(allow_ai() if callable(allow_ai) else allow_ai)


def _rule_classification(intent_code: str) -> str:
    if intent_code in PRIVATE_INTENTS:
        return "PRIVATE_PII"
    if intent_code in ("how_to_register", "club_departments", "recruitment_info", "music_tutor", "student_companion"):
        return "PUBLIC"
    return "INTERNAL"


def _unanswered(question, user, history, *, music_only=False):
    """Khi AI không trả lời, trích mục công khai khớp rõ ràng với câu hỏi độc lập."""
    from django.db import DatabaseError
    from .models import KnowledgeCategory, KnowledgeVisibility
    from .services import available_knowledge

    fallback = {
        "intent": "unknown", "source": "rules", "text": UNKNOWN_TEXT, "links": [],
        "meta": {"classification": "INTERNAL" if user and user.is_authenticated else "PUBLIC"},
    }
    if history:
        return fallback
    query = re.sub(r"\s+(?:a|nhe|nha|voi)$", "", prepare_query(question))
    # Chỉ bỏ phần khung câu hỏi hoàn chỉnh; giữ ý phủ định, chủ sở hữu và chủ đề kèm theo.
    query = re.sub(r"^(?:(?:(?:ban|_nguoi_) )?(?:giai thich|gioi thieu)(?: giup (?:toi|em|minh))?|(?:toi|em|minh) muon tim hieu) (?:ve )?", "", query)
    query = re.sub(r"^(?:xin hoi|(?:toi|em|minh) (?:muon biet|muon hoi)(?: ve)?|cho (?:toi|em|minh) hoi(?: ve)?) ", "", query)
    if len(query.split()) < 2:
        return fallback
    try:
        candidates = list(available_knowledge([KnowledgeVisibility.PUBLIC]).filter(
            category__in=(KnowledgeCategory.MUSIC, KnowledgeCategory.GENERAL, KnowledgeCategory.TECH,
                          KnowledgeCategory.STUDENT_LIFE) if music_only else (KnowledgeCategory.GENERAL, KnowledgeCategory.MUSIC,
                          KnowledgeCategory.STUDENT_LIFE, KnowledgeCategory.TECH, KnowledgeCategory.EVENT,
                          KnowledgeCategory.RULE, KnowledgeCategory.RECRUITMENT, KnowledgeCategory.TRAINING),
        ))
    except DatabaseError:
        return fallback

    if music_only:
        # Bài nhạc nhập vào có thể bị xếp thành chủ đề chung, đời sống hoặc công nghệ, nên danh sách cho phép phải hẹp.
        candidates = [row for row in candidates if row.category == KnowledgeCategory.MUSIC
                      or (row.knowledge_id or "").startswith("MUSIC-")]

    def topic(value):
        value = re.sub(r"\b(?:em|minh|toi|nguoi moi|moi hoc|nguoi chua biet gi|cho|vay)\b", "", value)
        stripped = re.sub(r"\b(?:nghia la gi|la gi|lam gi|nhiem vu gi)\b", "", value)
        return frozenset(stripped.split())

    matches = [
        item for item in candidates
        if query == prepare_query(item.title)
        or query in {prepare_query(alias) for alias in item.keywords.split(",")}
    ]
    if not matches and music_only and re.fullmatch(r"[a-z]{5,} la gi", query):
        term = query.split()[0]
        matches = [item for item in candidates if prepare_query(item.title).startswith(term + " la gi ")]
    if not matches and music_only and len(topic(query)) >= 2:
        matches = [item for item in candidates if topic(query) == topic(prepare_query(item.title))]
    if not matches and re.fullmatch(r"(?:(?:toi|em|minh) )?(?:thanh toan|tra tien) ve (?:kieu gi|nhu the nao|the nao)", query):
        matches = [item for item in candidates if prepare_query(item.title).startswith("thanh toan ve ")]
    if not matches and re.fullmatch(r"(?:tao|dang ky) tai khoan(?: (?:o dau|kieu gi|the nao|nhu the nao))?(?: vay)?(?: _nguoi_)?", query):
        matches = [item for item in candidates if prepare_query(item.title) == "dang ky tai khoan"]
    if not matches and re.fullmatch(r"kmg (?:la (?:cau lac bo|clb) gi|(?:ben minh )?lam ve gi)(?: vay| the)?", query):
        matches = [item for item in candidates if prepare_query(item.title) == "gioi thieu chung ve kmg club"]
    if len(matches) != 1:
        return fallback
    return _knowledge_reply(matches[0]) or fallback


def _knowledge_reply(item):
    from .privacy import has_prompt_injection_signal, redact, sanitize_untrusted_input

    if has_prompt_injection_signal(item.content):
        return None
    text = sanitize_untrusted_input(redact(item.content))
    if not text:
        return None
    return {
        "intent": "knowledge", "source": "knowledge", "text": text, "links": [],
        "sources": [{
            "title": sanitize_untrusted_input(redact(item.title)),
            **({"knowledge_id": item.knowledge_id} if item.knowledge_id else {}),
            "category": item.get_category_display(), "visibility": item.visibility,
            "version": item.version,
        }],
        "meta": {"classification": "PUBLIC"},
    }


def _approved_guide(question, intent, user, history):
    """Ưu tiên câu hỏi thường gặp đã duyệt nếu khớp duy nhất, trước các hướng dẫn chung."""
    if intent and intent["code"] in {"how_to_register", "how_to_checkin", "recruitment_info"} and not intent["login_required"]:
        result = _unanswered(question, user, history)
        if result["intent"] == "knowledge":
            return result
        if not history and intent["code"] == "recruitment_info" and not re.search(
                r"\b(?:bao gio|khi nao|dang tuyen|co tuyen|dot nay|dot tuyen|han nop|con nhan|mo don)\b", prepare_query(question)):
            return _knowledge_answer(question, user)
    return None


def _knowledge_answer(question, user):
    """Mục tri thức công khai đã duyệt phủ gần hết câu hỏi, kể cả khi cách hỏi khác tiêu đề."""
    from django.db import DatabaseError
    from .knowledge_match import best_match
    from .models import KnowledgeVisibility
    from .services import available_knowledge

    try:
        item = best_match(question, available_knowledge([KnowledgeVisibility.PUBLIC]))
    except DatabaseError:
        return None
    return _knowledge_reply(item) if item else None


def _run_topic(intent, question, user):
    if not (user and user.is_authenticated):
        return _login_first(intent["code"])
    from .business_queries import _check_active_user

    denied = _check_active_user(user)
    if denied is None and not user.is_active:
        denied = {"text": "Tài khoản chưa hoạt động.", "links": []}
    result = denied or insights.HANDLERS[intent["code"], intent["topic"]](user, understand(question))
    return {**result, "intent": intent["code"], "topic": intent["topic"], "source": "rules",
            "meta": {"classification": _rule_classification(intent["code"])}}


def _login_first(code):
    return {
        "intent": code, "source": "rules",
        "text": "Bạn cần đăng nhập thì mình mới tra được thông tin cá nhân.",
        "links": [{"label": "Đăng nhập", "url": reverse("accounts:login")}],
        "meta": {"classification": "PUBLIC"},
    }


def _plan(question, user, history, recent_events, previous=""):
    """
    Câu trả lời của tầng luật, dùng chung cho chat thường và SSE. None khi chưa hiểu.

    `weak` đánh dấu câu trả lời gần đúng (bài tri thức na ná, danh sách sự kiện chung): dùng khi
    không có AI, còn khi AI được cấu hình thì để AI trả lời trọn câu hỏi dựa trên cùng dữ liệu.
    """
    blocked, block_msg = is_security_violation(question)
    if blocked:
        return {"intent": "security_deny", "source": "rules", "text": block_msg, "links": [],
                "meta": {"classification": "PUBLIC"}}

    full = followup.resolve(question, previous, user)
    if full != question:
        return _plan(full, user, None, None)

    clarification = _clarification(question, history, user, recent_events)
    if clarification:
        return clarification

    text = prepare_query(question)
    if _wants_draft(text):
        from .drafts import draft_reply

        return draft_reply(understand(question), user)
    name = insights.find_guide(text)
    if name:
        return {**insights.guide_reply(name, user), "intent": "guide", "topic": name, "source": "rules",
                "meta": {"classification": "INTERNAL"}}

    intent = detect_intent(question)
    if intent and intent.get("topic"):
        return _run_topic(intent, question, user)

    guide = _approved_guide(question, intent, user, history)
    if guide:
        return guide

    if intent is None or intent["code"] == "upcoming_events":
        event = find_event(text, user, visible_events(user), by_name=True)
        if event:
            return _event_detail(event)

    if intent is None:
        from .account_help import account_faq

        found = None if history else (
            _knowledge_answer(question, user) or account_faq(question))
        if found:
            return {**found, "weak": True}
        # Chỉ thay lời khuyên chung khi khớp đúng một bài nhạc công khai đã duyệt.
        music_or_comp = answer_music_or_companion(question, user=user)
        direct = _unanswered(question, user, history, music_only=True) if music_or_comp else None
        if direct and direct["intent"] == "knowledge":
            return direct
        return music_or_comp

    if intent["login_required"] and not (user and user.is_authenticated):
        return _login_first(intent["code"])
    handler = HANDLERS[intent["code"]]
    result = handler(user, question) if handler in _USES_QUESTION else handler(user)
    result["intent"] = intent["code"]
    result["source"] = "rules"
    result.setdefault("meta", {})["classification"] = _rule_classification(intent["code"])
    if intent.get("weak"):
        result["weak"] = True
    return result


def answer(question, user=None, allow_ai=True, history=None, *, recent_events=None, previous=""):
    """
    Trả lời một câu hỏi.
    Nhận thêm `history` để duy trì mạch hội thoại đa lượt cho tầng AI, và `previous` là câu hỏi
    đầy đủ liền trước để hiểu câu nối tiếp như "Còn tháng trước?".
    """
    planned = _plan(question, user, history, recent_events, previous)
    if planned is not None and not planned.pop("weak", False):
        return planned
    if _can_use_ai(question, allow_ai):
        ai_result = _answer_with_ai(question, history=history, user=user)
        if ai_result is not None:
            return ai_result
    return planned or _unanswered(question, user, history)


def stream_answer(question, user=None, allow_ai=True, history=None, *, recent_events=None, previous=""):
    """
    Generator SSE: ưu tiên stream token thật từ AI provider (Gemini/OpenAI/Local LLM)
    khi cấu hình chạy trực tiếp; tự động fallback về câu trả lời quy tắc hoặc
    chia đoạn an toàn khi chạy test/mock hoặc Foundation Agent.
    """
    from django.conf import settings
    from events.models import Event, EventVisibility
    from . import providers, services
    from .privacy import known_names

    planned = _plan(question, user, history, recent_events, previous)
    if planned is not None and not planned.pop("weak", False):
        whole = planned["intent"] in {"clarify", "security_deny", "knowledge"}
        yield from [{"token": planned["text"], "done": False}] if whole else _in_chunks(planned["text"])
        yield {"links": [], **planned, "done": True}
        return

    if _can_use_ai(question, allow_ai):
        use_live_stream = (
            _answer_with_ai is _ORIGINAL_ANSWER_WITH_AI
            and services._ask_ai is services._ORIGINAL_ASK_AI
            and providers.is_live_streaming_ready()
            and not getattr(settings, "AI_FOUNDATION_AGENT", False)
        )
        if use_live_stream:
            emitted_any = False
            try:
                final_evt = None
                for item in services.stream_assistant_reply(
                    question, history=history, names=known_names(user), user=user
                ):
                    if item.get("done"):
                        final_evt = item
                    else:
                        emitted_any = True
                        yield {"token": item["token"], "done": False}
                if final_evt:
                    ev_names = dict(
                        Event.objects.filter(
                            pk__in=final_evt["event_ids"],
                            visibility=EventVisibility.PUBLIC,
                        ).values_list("pk", "name")
                    )
                    links = [
                        {"label": ev_names[pk], "url": reverse("events:detail", args=[pk])}
                        for pk in final_evt["event_ids"] if pk in ev_names
                    ]
                    yield {
                        "done": True,
                        "text": final_evt["text"],
                        "links": links,
                        "sources": final_evt.get("sources", []),
                        "intent": "ai",
                        "source": "ai",
                        "meta": {
                            "model_name": final_evt["model"],
                            "prompt_version": final_evt["prompt_version"],
                            "classification": final_evt.get("classification", "INTERNAL"),
                        },
                    }
                    return
            except services.AIError:
                if emitted_any:
                    yield {
                        "done": True,
                        "text": UNKNOWN_TEXT,
                        "links": [],
                        "intent": "unknown",
                        "source": "rules",
                        "meta": {"classification": "PUBLIC" if not (user and user.is_authenticated) else "INTERNAL"},
                    }
                    return
                if not getattr(settings, "AI_FALLBACK_PROVIDER", ""):
                    result = planned or _unanswered(question, user, history)
                    yield {"token": result["text"], "done": False}
                    yield {**result, "done": True}
                    return

        ai_result = _answer_with_ai(question, history=history, user=user)
        if ai_result is not None:
            text = ai_result["text"]
            words = re.findall(r"\S+|\s+", text)
            chunk = []
            for w in words:
                chunk.append(w)
                if len(chunk) >= 2 or "\n" in w:
                    yield {"token": "".join(chunk), "done": False}
                    chunk = []
            if chunk:
                yield {"token": "".join(chunk), "done": False}
            yield {
                "done": True,
                "text": text,
                "links": ai_result.get("links", []),
                "sources": ai_result.get("sources", []),
                "intent": "ai",
                "source": "ai",
                "meta": ai_result.get("meta", {}),
            }
            return

    # Fallback câu chưa hiểu
    result = planned or _unanswered(question, user, history)
    for word in re.findall(r"\S+|\s+", result["text"]):
        yield {"token": word, "done": False}
    yield {**result, "done": True}
    return


def _in_chunks(text):
    chunk = []
    for word in re.findall(r"\S+|\s+", text):
        chunk.append(word)
        if len(chunk) >= 2 or "\n" in word:
            yield {"token": "".join(chunk), "done": False}
            chunk = []
    if chunk:
        yield {"token": "".join(chunk), "done": False}


def _answer_with_ai(question, history=None, user=None):
    """
    Nhánh AI. Trả về dict trả lời, hoặc None nếu AI không dùng được (chưa có
    key, lỗi mạng, quá tải...) - khi đó answer() quay về câu "chưa hiểu".

    Link do SERVER tạo từ mã sự kiện đã được kiểm tra, AI không tự viết URL.
    """
    from django.conf import settings
    from .privacy import known_names
    from .services import AIError, ask_assistant

    if getattr(settings, "AI_FOUNDATION_AGENT", False) and not history:
        from .adapters import ask_with_foundation
        foundation_result = ask_with_foundation(question, user=user)
        if foundation_result is not None:
            return foundation_result

    try:
        data = ask_assistant(question, history=history, names=known_names(user), user=user)
    except AIError:
        return None

    from events.models import Event, EventVisibility
    names = dict(
        Event.objects.filter(
            pk__in=data["event_ids"],
            visibility=EventVisibility.PUBLIC,
        ).values_list("pk", "name")
    )
    links = [{"label": names[pk], "url": reverse("events:detail", args=[pk])}
             for pk in data["event_ids"] if pk in names]
    return {"intent": "ai", "source": "ai", "text": data["answer"], "links": links,
            "sources": data.get("sources", []),
            # Chỉ dùng để ghi log; view gỡ ra trước khi trả cho trình duyệt
            "meta": {"model_name": data["model"],
                     "prompt_version": data["prompt_version"],
                     "classification": data.get("classification", "INTERNAL")}}


_ORIGINAL_ANSWER_WITH_AI = _answer_with_ai


# --------------------------------------------------------------------------
# Các hàm trả lời cho từng ý định. Mỗi hàm tự truy vấn DB.
# --------------------------------------------------------------------------
def _open_events(user):
    from events.models import EventStatus

    return visible_events(user).filter(status=EventStatus.OPEN, starts_at__gte=timezone.now())


def _price_text(event):
    prices = sorted({t.price for t in event.ticket_types.all()})
    if not prices:
        return "chưa mở bán vé"
    texts = ["miễn phí" if not p else f"{p:,}đ".replace(",", ".") for p in prices]
    return "vé " + (texts[0] if len(texts) == 1 else f"từ {texts[0]} đến {texts[-1]}")


def _event_detail(event):
    start = timezone.localtime(event.starts_at)
    state = "" if event.starts_at > timezone.now() else " Sự kiện đã diễn ra."
    return {"intent": "upcoming_events", "source": "rules", "meta": {"classification": "PRIVATE_PII"},
            "text": f"{event.name} diễn ra lúc {start:%H:%M %d/%m/%Y} tại {event.location}, "
                    f"{_price_text(event)}. Trạng thái: {event.get_status_display()}.{state}",
            "links": [{"label": event.name, "url": reverse("events:detail", args=[event.pk])}]}


def _upcoming_events(user, question=""):
    """Danh sách sự kiện đang mở đăng ký, kèm giờ, nơi tổ chức và giá."""
    query = understand(question)
    events = _open_events(user).prefetch_related("ticket_types")
    if period := query.period:
        events = visible_events(user).filter(
            starts_at__gte=period.start, starts_at__lt=period.end).prefetch_related("ticket_types")
    events = events.order_by("starts_at", "pk")
    free = "mien phi" in query.text or "khong mat tien" in query.text
    if free:
        events = events.filter(ticket_types__price=0).distinct()
    events = list(events[:5])
    if not events:
        what = "sự kiện miễn phí" if free else "sự kiện"
        return {
            "text": (f"KMG chưa có {what} nào {period.label}." if period else
                     f"Hiện chưa có {what} nào đang mở đăng ký.")
            + " Bạn có thể theo dõi mục Sự kiện để xem lịch mới.",
            "links": [{"label": "Xem mục Sự kiện", "url": reverse("events:list")}],
        }

    lines = [f"Sự kiện {period.label}:" if period else
             "Các sự kiện miễn phí đang mở đăng ký:" if free else "Các sự kiện đang mở đăng ký:"]
    links = []
    for e in events:
        lines.append(f"• {e.name} - {timezone.localtime(e.starts_at):%H:%M %d/%m} "
                     f"tại {e.location}, {_price_text(e)}")
        links.append({"label": e.name, "url": reverse("events:detail", args=[e.pk])})
    return {"text": "\n".join(lines), "links": links}


def _seats_left(user, question="", *, first_only=False):
    """Số vé còn lại của sự kiện được hỏi hoặc của các sự kiện đang mở."""
    query = understand(question)
    events = _open_events(user).prefetch_related("ticket_types").order_by("starts_at", "pk")
    if query.period:
        events = events.filter(starts_at__gte=query.period.start, starts_at__lt=query.period.end)
    named = find_event(query.text, user, events) if question and not query.period else None
    events = [named] if named else list(events[:5])
    if not events:
        return {"text": f"KMG chưa có sự kiện nào {query.period.label} đang mở đăng ký." if query.period
                else "Hiện chưa có sự kiện nào đang mở đăng ký.", "links": []}

    lines = []
    links = []
    for e in events[:1] if first_only else events:
        types = list(e.ticket_types.all())
        if not types:
            continue
        detail = ", ".join(
            f"{t.name}: {'hết chỗ' if t.is_sold_out else str(t.remaining) + ' chỗ'}"
            for t in types)
        lines.append(f"• {e.name} - {detail}")
        links.append({"label": f"Đăng ký {e.name}", "url": reverse("events:detail", args=[e.pk])})

    if not lines:
        return {"text": "Các sự kiện đang mở chưa cấu hình loại vé.", "links": []}
    return {"text": "Số chỗ còn lại để đặt vé:\n" + "\n".join(lines), "links": links}


def _my_tickets(user):
    """Vé của chính người hỏi, có nhắc hạn thanh toán gần nhất."""
    from registrations.models import Ticket, TicketStatus

    tickets = (Ticket.objects
               .filter(user=user)
               .exclude(status=TicketStatus.CANCELLED)
               .select_related("event", "ticket_type")
               .order_by("event__starts_at"))
    if not tickets:
        return {
            "text": "Bạn chưa có vé vì chưa đăng ký sự kiện nào.",
            "links": [{"label": "Xem sự kiện đang mở", "url": reverse("events:list")}],
        }

    lines = [f"Bạn đang có {len(tickets)} vé:"]
    for t in tickets:
        lines.append(f"• {t.event.name} - mã {t.code} - {t.get_status_display()}")
    pending = sum(1 for t in tickets if t.status == TicketStatus.PENDING)
    if pending:
        lines.append(f"\nCó {pending} vé chờ thanh toán. Hạn giữ chỗ gần nhất: "
                     f"{timezone.localtime(min(t.payment_deadline for t in tickets if t.status == TicketStatus.PENDING)):%H:%M %d/%m}. "
                     f"Chuyển khoản xong, bấm 'Tôi đã chuyển khoản' trong Vé của tôi.")
    return {"text": "\n".join(lines),
            "links": [{"label": "Mở trang vé của tôi", "url": reverse("registrations:my_tickets")}]}


def _my_tasks(user, question=""):
    return insights.my_tasks(user, understand(question))


def _how_to_register(user):
    from django.conf import settings

    return {
        "text": (
            "Cách đăng ký:\n"
            "1. Đăng nhập, vào trang sự kiện bạn muốn tham gia.\n"
            "2. Chọn loại vé và số lượng rồi bấm Đăng ký.\n"
            f"3. Mỗi người đăng ký tối đa "
            f"{settings.MAX_TICKETS_PER_USER_PER_EVENT} vé cho một sự kiện.\n"
            "4. Vé miễn phí có hiệu lực ngay. Vé có phí thì chuyển khoản "
            f"trong thời gian giữ chỗ (thường {settings.PAYMENT_HOLD_MINUTES} phút) rồi bấm "
            f"'Tôi đã chuyển khoản'; quá hạn thì vé tự huỷ.\n"
            "5. Vé và mã QR nằm ở mục Vé của tôi."
        ),
        "links": [{"label": "Xem sự kiện đang mở", "url": reverse("events:list")}],
    }


def _how_to_checkin(user):
    return {
        "text": ("Hôm diễn ra sự kiện, bạn mở mục Vé của tôi và đưa mã QR "
                 "cho ban tổ chức quét. Không quét được thì đọc mã 12 ký tự "
                 "để ban tổ chức nhập tay. Mỗi vé chỉ check-in được một lần."),
        "links": [{"label": "Mở trang vé của tôi", "url": reverse("registrations:my_tickets")}],
    }


def _cancel_ticket(user):
    from django.conf import settings

    return {
        "text": (f"Bạn có thể hủy vé ở mục Vé của tôi, miễn là còn hơn "
                 f"{settings.CANCEL_BEFORE_HOURS} giờ nữa mới tới giờ diễn ra "
                 f"và vé chưa check-in. Huỷ xong chỗ đó được trả lại cho "
                 f"người khác đăng ký."),
        "links": [{"label": "Mở trang vé của tôi", "url": reverse("registrations:my_tickets")}],
    }


def _greeting(user):
    name = ""
    if user and user.is_authenticated:
        name = f" {user.full_name.split()[-1]}" if user.full_name else ""
    return {
        "text": (f"Chào{name}! Mình là trợ lý tra cứu của CLB. Mình trả lời "
                 f"được về sự kiện sắp tới, số chỗ còn lại, vé của bạn, "
                 f"công việc được giao, và cách đăng ký hoặc check-in."),
        "links": [],
    }


def _club_departments(user, question=""):
    """Giới thiệu các Ban hoặc một Ban được nhắc tên."""
    from organization.models import Department as OrgDepartment
    from organizing.models import Department as LegacyDepartment

    depts = list(OrgDepartment.objects.filter(is_active=True, is_demo=False).order_by("display_order", "id")[:10])
    if not depts:
        depts = list(LegacyDepartment.objects.all()[:10])
    if not depts:
        return {
            "text": "Hiện CLB chưa cập nhật danh sách các Ban chuyên môn trên hệ thống.",
            "links": [],
        }
    named = find_department(prepare_query(question)) if question else None
    if named and (named.description or named.short_description):
        return {"text": f"{named.name}: {named.description or named.short_description}",
                "links": [{"label": "Xem trang Tuyển thành viên", "url": reverse("recruitment:home")}]}
    lines = ["Các Ban chuyên môn trong CLB hiện gồm:"]
    for d in depts:
        desc_raw = getattr(d, "short_description", "") or getattr(d, "description", "")
        desc = f" · {desc_raw}" if desc_raw else ""
        lines.append(f"• {d.name}{desc}")
    return {
        "text": "\n".join(lines),
        "links": [{"label": "Xem trang Tuyển thành viên", "url": reverse("recruitment:home")}],
    }


def _recruitment_info(user):
    """Đợt tuyển đang mở hoặc sắp mở và các Ban nhận đơn."""
    from recruitment.models import RecruitmentRound

    current_round = RecruitmentRound.current()
    if current_round:
        closes = timezone.localtime(current_round.closes_at)
        depts = ", ".join(d.name for d in current_round.open_departments()[:6]) or "Tất cả các ban"
        return {
            "text": (f"CLB đang mở đợt '{current_round.name}' đến {closes:%H:%M ngày %d/%m/%Y}.\n"
                     f"Các ban nhận đơn: {depts}.\n"
                     f"Bạn có thể nộp đơn trực tuyến ngay tại mục Tuyển thành viên."),
            "links": [{"label": "Nộp đơn ứng tuyển", "url": reverse("recruitment:apply")}],
        }

    upcoming = RecruitmentRound.next_upcoming()
    if upcoming:
        opens = timezone.localtime(upcoming.opens_at)
        return {
            "text": f"Đợt tuyển sắp tới '{upcoming.name}' sẽ mở nhận đơn từ {opens:%H:%M ngày %d/%m/%Y}.",
            "links": [{"label": "Xem thông tin tuyển thành viên", "url": reverse("recruitment:home")}],
        }

    return {
        "text": "Hiện tại chưa có đợt tuyển thành viên nào đang mở. Bạn hãy theo dõi trang Tuyển thành viên để cập nhật lịch mới nhất nhé!",
        "links": [{"label": "Trang Tuyển thành viên", "url": reverse("recruitment:home")}],
    }


def _my_departments(user):
    from .business_queries import _check_active_user
    from organization.models import DeptMembershipStatus
    denied = _check_active_user(user)
    if denied or not user.is_active:
        return denied or {"text": "Tài khoản chưa hoạt động.", "links": []}
    membership = getattr(user, "club_membership", None)
    primary = membership.primary_department_id if membership else None
    rows = user.department_memberships.filter(
        status=DeptMembershipStatus.ACTIVE, department__is_active=True,
        left_at__isnull=True, joined_at__lte=timezone.localdate(),
    ).values_list("department_id", "department__name").distinct()
    names = [f"{name} (Ban chính)" if pk == primary else name for pk, name in sorted(rows, key=lambda row: row[0] != primary)]
    return {"text": "Ban đang sinh hoạt: " + (", ".join(names) or "Chưa có ban đang hoạt động."),
            "links": [{"label": "Không gian thành viên", "url": reverse("organization:workspace_home")}]}


def _notification_digest(user):
    from .business_queries import _check_active_user
    denied = _check_active_user(user)
    if denied or not user.is_active:
        return denied or {"text": "Tài khoản chưa hoạt động.", "links": []}
    count = user.notifications.filter(is_read=False).count()
    return {"text": f"Bạn có {count} thông báo chưa đọc.",
            "links": [{"label": "Thông báo chưa đọc", "url": reverse("notifications:list") + "?chua-doc=1"}]}


def _account_profile(user):
    return {"text": "Mở Hồ sơ để kiểm tra tài khoản hiện tại. Để kết thúc phiên, chọn Đăng xuất trong menu tài khoản.",
            "links": [{"label": "Hồ sơ", "url": reverse("accounts:profile")}]}


HANDLERS = {
    "my_departments": _my_departments,
    "account_profile": _account_profile,
    "notification_digest": _notification_digest,
    "upcoming_events": _upcoming_events,
    "seats_left": _seats_left,
    "my_tickets": _my_tickets,
    "my_tasks": _my_tasks,
    "my_practice": query_my_practice,
    "my_recruitment_status": query_my_recruitment_status,
    "my_training": query_my_training,
    "my_evaluations": query_my_evaluations,
    "department_ops": query_department_ops,
    "finance_summary": query_finance_summary,
    "club_analytics": query_club_analytics,
    "how_to_register": _how_to_register,
    "how_to_checkin": _how_to_checkin,
    "cancel_ticket": _cancel_ticket,
    "club_departments": _club_departments,
    "recruitment_info": _recruitment_info,
    "greeting": _greeting,
}
# Các hàm đọc thêm câu hỏi để lọc theo thời gian hoặc tên sự kiện.
_USES_QUESTION = frozenset({_upcoming_events, _seats_left, _my_tasks, _club_departments})
