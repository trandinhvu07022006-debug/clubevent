"""Chọn một mục Kho tri thức đủ khớp để trả lời thẳng, không cần mô hình ngôn ngữ.

Tìm kiếm trả về danh sách gần đúng; còn ở đây chỉ nhận mục phủ phần lớn từ mang nghĩa của câu
hỏi. Không đủ khớp thì trả về None để câu hỏi đi tiếp, thay vì đưa một bài na ná.
"""
from __future__ import annotations

import re

from .router import prepare_query

_FILLER = frozenset("""
    nhu nen dang dau lai nua gio bat phai thu them viec nhau giua hon neu ma vi tai theo tren chua vua khi luc
    duoi ben kieu cach xu ly sua lam sao bang the co khong duoc qua rat nhat van da se con bi het
    hoi dap giai thich xin cho hay va hoac nha nhe oi ad shop admin bao lan dau tien
""".split())
MIN_QUERY_COVERAGE = 0.7
MIN_TITLE_COVERAGE = 0.45


def _content_words(text: str) -> set[str]:
    from .services import RETRIEVAL_STOPWORDS

    return {w for w in re.findall(r"\w+", text)
            if (len(w) > 1 or w.isdigit()) and w not in RETRIEVAL_STOPWORDS and w not in _FILLER}


def match_score(query: str, title: str, keywords: str) -> float:
    """Chấm mức khớp giữa câu hỏi và một mục tri thức.
    Trả về 0 khi trùng quá ít, để thà nói không biết còn hơn trả lời lạc đề.
    """
    asked = _content_words(query)
    if not asked:
        return 0.0
    phrases = [p for p in (prepare_query(k) for k in keywords.split(",")) if p]
    named = _content_words(prepare_query(title))
    known = named | _content_words(" ".join(phrases))
    hits = asked & known
    # Một cụm khoá từ hai chữ trở lên nằm trọn trong câu là dấu hiệu mạnh như trùng tiêu đề.
    phrase_words = set()
    for phrase in phrases:
        if len(phrase.split()) >= 2 and re.search(rf"\b{re.escape(phrase)}\b", query):
            phrase_words |= _content_words(phrase)
    in_query = len(hits) / len(asked)
    in_title = max(len(asked & named) / len(named) if named else 0, min(len(phrase_words) / 2, 1))
    if len(hits) < 2 or in_query < MIN_QUERY_COVERAGE or in_title < MIN_TITLE_COVERAGE:
        return 0.0
    # Cùng điểm thì mục trùng nhiều chữ hơn với tiêu đề, kể cả từ ngắn như "vé", đứng trước.
    shared = set(query.split()) & set(prepare_query(title).split())
    return round(in_query + in_title + len(phrase_words) * 0.1 + len(shared) * 0.01, 4)


def best_match(question: str, items):
    query = re.sub(r"\b(?:khac nhau|hoat dong (?:the nao|ra sao)|dung de lam gi)\b", " ", prepare_query(question))
    scored = sorted(((match_score(query, i.title, i.keywords), -i.priority, i.pk, i) for i in items), reverse=True)
    if not scored or not scored[0][0]:
        return None
    if len(scored) > 1 and scored[1][0] == scored[0][0] and scored[1][3].title != scored[0][3].title:
        return None
    return scored[0][3]
