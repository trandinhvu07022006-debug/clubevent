"""Ghép câu hỏi nối tiếp với câu hỏi liền trước: "Còn tháng trước?", "Mấy giờ bắt đầu?", "Thế Ban Kỹ thuật?".

Chỉ dùng câu hỏi cũ, không dùng câu trả lời cũ. Câu đã ghép đi lại toàn bộ bước tra dữ liệu và
kiểm tra quyền của chính người hỏi, nên không mang theo số liệu hay quyền từ lượt trước.
"""
from __future__ import annotations

import re

from .router import prepare_query
from .understanding import _COUNT, EVENT_WORDS, _department_names, find_department, find_event, visible_events

_TIME = (
    r"(?:(?:sang|trua|chieu|toi|dem) (?:nay|mai|qua)|hom (?:nay|qua|kia)|ngay (?:mai|kia|\d{1,2} \d{1,2}(?: \d{4})?)|mai|"
    rf"cuoi tuan(?: (?:nay|sau|toi))?|{_COUNT} (?:ngay|tuan) (?:toi|nua|sap toi|tiep theo|qua|gan day)|"
    r"(?:tuan|thang|hoc ky|ky|nam) (?:nay|sau|toi|truoc|vua roi|qua|roi)|thu (?:hai|ba|tu|nam|sau|bay|[2-7])|chu nhat)")
_LEAD = re.compile(r"^(?:(?:the|vay|va|con(?! (?:\w+ )?(?:ve|cho|slot)\b)|thi|a|u|uh|ok|roi|nhung|neu la|cho hoi) )+")
_TAIL = re.compile(r"(?: (?:thi sao|thi the nao|the nao|ra sao|nhu the nao|sao|thi|nhi|nhe|a|ha|vay|the|_nguoi_|ad|em voi))+$")
_AGAIN = re.compile(
    r"(?:(?:ke|liet ke|noi)(?: ra| ro)?(?: chi tiet| cu the)?(?: hon)?(?: di| xem)?|(?:xem )?(?:chi tiet|cu the)(?: hon)?(?: la gi)?|"
    r"(?:do |cu the )?la (?:nhung )?(?:viec|cai|su kien|phieu|don|bai|ai|gi|khoan)(?: nao| gi)?|gom (?:nhung )?gi|"
    r"nhung (?:viec|ai|su kien|phieu|don|bai|khoan)(?: nao| gi)?)")
_CHORD = re.compile(r"\b([A-G][#b]?(?:maj7|m7|sus[24]|dim|m|7)?)(?![\w#])")
_POINTER = re.compile(rf"\b(?:{EVENT_WORDS}|buoi tap|buoi|viec|cai|don|ve) (?:do|nay|ay|kia|vua roi)\b")
# Điều người dùng hỏi thêm về cùng một thứ vừa nhắc tới.
_DETAIL = re.compile(
    r"\b(?:may gio|bao gio|khi nao|luc nao|hom nao|ngay nao|bat dau|ket thuc|o dau|cho nao|dia diem|phong nao|gia (?:ve|bao nhieu)|"
    r"bao nhieu tien|may tien|mien phi|(?:con|het) (?:ve|cho|slot)|ban (?:duoc|dc|het)|bao nhieu ve|ai (?:phu trach|dan|day)|lai hay lo|lai lo)\b")
_OWN_SUBJECT = re.compile(r"\b(?:tap|viec|nhiem vu|don|quy|phieu|khoa|lop|otp|mat khau|cua (?:toi|em|minh)|check in|dang nhap)\b")
# Từ còn lại không mang chủ đề riêng: "vé bao nhiêu tiền" vẫn là hỏi về sự kiện vừa nhắc.
_FILLER = frozenset(
    "ve su kien la co khong thi duoc dc roi chua vay the con den het tu dien ra to chuc minh em toi a nhi nhe o luc vao "
    "bao nhieu may do nay ay buoi show dem nhac dang da gio ngay nguoi cho moi loai re nhat dat bat dau ket thuc xong hoc tap".split())
_EVENT_REF = rf"{EVENT_WORDS}(?: (?:vua roi|vua qua|vua xong|gan nhat|gan day|hom truoc|truoc|sap toi|sap dien ra|tiep theo|ke tiep|toi|nay))?"
_SUBJECTS = (
    (re.compile(r"\b(?:buoi tap|lich tap|tap (?:guitar|dan|nhac|band)|tong duyet|(?:co|minh|em|toi) tap)\b"), "buổi tập tiếp theo của tôi"),
    (re.compile(r"\b(?:khoa hoc|khoa dao tao|lop)\b"), "khóa học của tôi"),
    (re.compile(r"\b(?:tuyen thanh vien|dot tuyen|tuyen)\b"), "đợt tuyển thành viên"),
)


def _event_subject(previous: str, user) -> str:
    event = find_event(previous, user)
    if event:
        return event.name
    return "sự kiện sắp tới" if re.search(rf"\b{EVENT_WORDS}\b", previous) else ""


def _event_nickname(core: str, user):
    """Tên gọi tắt chỉ gồm các từ trong tên sự kiện: "Acoustic Night", "workshop fingerstyle"."""
    words = set(core.split())
    if len(words) < 2:
        return None
    return next((e for e in visible_events(user).order_by("-starts_at")[:200] if words <= set(prepare_query(e.name).split())), None)


def _other_event(core: str, previous: str, user) -> str:
    """"Còn đêm nhạc vừa rồi?" / "Còn Welcome Night?" sau một câu hỏi về sự kiện khác."""
    named = len(core.split()) <= 7 and (find_event(core, user, by_name=True) or _event_nickname(core, user))
    if not named and not re.fullmatch(_EVENT_REF, core):
        return ""
    pattern = _mentioned(previous, user)
    if not pattern:
        return ""
    return _swap(pattern, prepare_query(named.name) if named else core, previous)


def _mentioned(previous: str, user) -> str:
    """Biểu thức khớp đúng cụm chỉ sự kiện trong câu trước, kể cả khi tên được gọi tắt."""
    known = find_event(previous, user, by_name=True)
    if known:
        name = prepare_query(known.name).split()
        runs = [" ".join(name[a:b]) for a in range(len(name)) for b in range(a + 1, len(name) + 1)]
        run = next((r for r in sorted(runs, key=len, reverse=True) if re.search(rf"\b{re.escape(r)}\b", previous)), "")
        if len(run.split()) >= 2:
            return re.escape(run)
    return _EVENT_REF if re.search(rf"\b{_EVENT_REF}\b", previous) else ""


def _swap(pattern: str, new: str, previous: str, *, front=False) -> str:
    changed, count = re.subn(rf"\b{pattern}\b", new, previous, count=1)
    return changed if count else f"{new} {previous}" if front else f"{previous} {new}"


def _department_pattern() -> str:
    from organization.models import Department

    names = {n for d in Department.objects.filter(is_active=True, is_demo=False) for n in _department_names(d) if n}
    known = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return rf"(?:toan (?:clb|cau lac bo)|ca clb|ban (?:cua )?(?:toi|minh|em)|ban (?:{known or 'x'}))"


def resolve(question: str, previous: str, user=None) -> str:
    """Câu hỏi đầy đủ nếu đây là câu nối tiếp, còn không thì trả nguyên câu hỏi."""
    if not previous or not question or len(question) > 120:
        return question
    text, before = prepare_query(question), prepare_query(previous)
    core = _TAIL.sub("", _LEAD.sub("", text)).strip()
    if not core:
        return question
    if _AGAIN.fullmatch(core):
        return previous

    # Đổi thời gian, đổi Ban, hoặc đổi cả hai.
    rest, merged, changed = core, before, False
    if match := re.search(rf"\b{_TIME}\b", rest):
        merged, changed = _swap(_TIME, match[0], merged), True
        rest = " ".join((rest[:match.start()] + rest[match.end():]).split())
    named = rest if re.match(r"(?:ban|toan|ca) ", rest) else f"ban {rest}" if rest and text != core else ""
    if named and (find_department(named) or re.fullmatch(r"(?:toan|ca) (?:clb|cau lac bo)", named)):
        merged, changed, rest = _swap(_department_pattern(), named, merged), True, ""
    if changed and re.fullmatch(rf"(?:cua|trong|vao|o|cho|den|{EVENT_WORDS})?", rest):
        return merged
    if text != core and (other := _other_event(core, before, user)):
        return other

    if "hop am" in before and (chords := _CHORD.findall(question)) and len(text.split()) <= 6:
        return f"Hợp âm {' '.join(chords)} bấm thế nào?"

    if re.fullmatch(r"(?:(?:toi|em|minh) )?(?:muon |can )?(?:lam sao|lam the nao|cach|dang ky)(?: (?:de|nao|thi|phai|duoc))*(?: dang ky)?(?: (?:the nao|nhu the nao|o dau|sao))?", core) \
            and "dang ky" in core and _event_subject(before, user):
        return "Cách đăng ký vé sự kiện?"

    pointer = _POINTER.search(text)
    if len(text.split()) <= 9 and (pointer or _DETAIL.search(text)) and not _OWN_SUBJECT.search(_POINTER.sub("", text)):
        if not pointer and (re.search(rf"\b{EVENT_WORDS}\b", text) or set(_DETAIL.sub(" ", core).split()) - _FILLER):
            return question
        subject = next((name for pattern, name in _SUBJECTS if pattern.search(before)), "") or _event_subject(before, user)
        if subject:
            return f"{subject} {_POINTER.sub('', core).strip()}?"
    return question
