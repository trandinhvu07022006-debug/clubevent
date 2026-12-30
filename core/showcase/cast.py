"""Phân vai cho bộ trình diễn: tên thật đọc từ tệp riêng, vai chưa có người giữ thì mang tên vai.

Tên thành viên không nằm trong mã nguồn. Bản chạy trên máy đọc chúng từ một tệp CSV đặt ngoài Git, có ba cột:
"Tài khoản", "Họ và tên", "Ban". Dòng bỏ trống cột "Tài khoản" là thành viên không có vai riêng.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

from . import data

COLUMNS = ("Tài khoản", "Họ và tên", "Ban")
ROLES = {row[0] for row in data.MEMBERS} | {data.ADVISOR[0]}
# Vai nhận tên thành viên thường khi lập tệp lần đầu. Người giữ chức, người bị nhắc nhở, bảo lưu hay đã rời CLB
# không có trong đây: gán các việc đó cho một bạn có thật là sai sự thật.
OPEN_ROLES = {
    "ban-chuyen-mon": ("tv01", "tv02", "tv03", "tv04", "tv11", "tv14", "tv15", "thanhvien", "tv08", "tv09", "tv12", "tv16"),
    "ban-truyen-thong-su-kien": ("tv05", "tv06", "tv10", "tv13"),
}


@dataclass
class Cast:
    """`names`: tài khoản và tên thật; `units`: tài khoản và Ban thật; `extra`: các thành viên còn lại (tên, Ban)."""
    names: dict[str, str] = field(default_factory=lambda: dict(data.LEADERS))
    units: dict[str, str] = field(default_factory=dict)
    extra: list[tuple[str, str]] = field(default_factory=list)

    def name(self, username: str) -> str:
        """Tên thật nếu có; nếu không thì tên vai, không bao giờ là một người hư cấu."""
        if username in self.names:
            return self.names[username]
        if username in data.ROLE_NAMES:
            return data.ROLE_NAMES[username]
        for prefix, label in (("khach", "Khách mời"), ("ungvien", "Ứng viên"), ("tv", "Thành viên")):
            if username.startswith(prefix):
                return f"{label} {username.removeprefix(prefix) or '01'}"
        raise KeyError(username)


def assign(roster: list[tuple[str, str]], slug) -> list[tuple[str, str, str]]:
    """Xếp danh sách (tên, Ban) của CLB vào các vai. Ban Chủ nhiệm đã có tên đầy đủ trong `data.LEADERS`."""
    rows = [(username, name, "") for username, name in data.LEADERS.items()]
    waiting = {unit: list(usernames) for unit, usernames in OPEN_ROLES.items()}
    leaders = [name.casefold().split() for name in data.LEADERS.values()]
    for name, unit in roster:
        words = name.casefold().split()
        if slug(unit) == "ban-chu-nhiem" and any(leader[-len(words):] == words for leader in leaders):
            continue
        free = waiting.get(slug(unit))
        rows.append((free.pop(0) if free else "", name, unit))
    return rows


def write(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as target:
        csv.writer(target).writerows([COLUMNS, *rows])


def read(path: Path) -> Cast:
    """Đọc tệp phân vai. Sai cột, sai tài khoản hoặc trùng tài khoản thì báo đúng dòng cần sửa."""
    cast = Cast()
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not set(COLUMNS) <= set(reader.fieldnames or ()):
            raise ValueError("Tệp tên cần ba cột: " + ", ".join(COLUMNS))
        seen = set()
        for number, row in enumerate(reader, 2):
            username, name, unit = (" ".join((row[column] or "").split()) for column in COLUMNS)
            if not name:
                continue
            if not username:
                cast.extra.append((name, unit))
                continue
            if username not in ROLES or username in seen:
                raise ValueError(f'Dòng {number}: tài khoản "{username}" không có trong bộ trình diễn hoặc bị lặp.')
            seen.add(username)
            cast.names[username] = name
            if unit:
                cast.units[username] = unit
    return cast
