"""The KMG Nhịp illustrated icons and their interaction contracts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NhipIcon:
    label: str
    accent: str
    trigger: str
    duration: int
    cue: str
    art: str


NHIP_ICONS = {
    "calendar": NhipIcon("Lịch tập", "#FF897D", "hover", 420, "select",
        '<rect x="6" y="9" width="36" height="33" rx="7" fill="#fff6db"/>'
        '<path d="M6 19v-3q0-7 7-7h22q7 0 7 7v3Z"/><path d="M15 5v8M33 5v8"/>'
        '<g data-part="note"><path d="M26 32V22l7 2" fill="none"/><ellipse cx="22" cy="33" rx="5" ry="4"/></g>'),
    "ticket": NhipIcon("Sự kiện và vé", "#FFCB5C", "hover", 420, "select",
        '<g transform="rotate(-17 24 24)"><path d="M4 11h40v9a5 5 0 0 0 0 10v8H4v-8a5 5 0 0 0 0-10Z"/>'
        '<path d="M32 12v25" stroke-dasharray="3 4"/><g data-part="star">'
        '<path fill="#fff" d="m18 16 3 6 6 1-5 4 1 6-5-3-6 3 1-6-4-4 6-1Z"/></g></g>'),
    "check": NhipIcon("Công việc", "#65DFB5", "hover", 420, "select",
        '<rect x="8" y="7" width="32" height="37" rx="7"/><rect fill="#fff" x="13" y="12" width="22" height="26" rx="3"/>'
        '<rect x="17" y="4" width="14" height="10" rx="4" fill="#ffd76b"/>'
        '<path data-part="tick" pathLength="20" d="m17 25 5 5 10-11" fill="none" stroke="#148968" stroke-width="4"/>'),
    "music": NhipIcon("Music Coach", "#C0A1FF", "hover", 420, "select",
        '<path fill="none" stroke-width="6" d="M7 29v-6a17 17 0 0 1 34 0v6"/>'
        '<path fill="none" stroke="#efe4ff" d="M7 23a17 17 0 0 1 34 0"/>'
        '<rect data-part="pad" x="4" y="22" width="12" height="19" rx="5"/>'
        '<rect data-part="pad" x="32" y="22" width="12" height="19" rx="5"/><path d="M24 23v12" stroke-width="3"/>'),
    "spark": NhipIcon("Trợ lý KMG", "#83D8FF", "hover", 420, "panel_open",
        '<path d="M24 14V7"/><circle cx="24" cy="6" r="4" fill="#ffd65e"/>'
        '<rect x="4" y="13" width="40" height="28" rx="12"/><rect x="10" y="19" width="28" height="16" rx="8" fill="#26315b"/>'
        '<g data-part="eyes" stroke="#fff"><path d="M18 25v4M30 25v4" stroke-width="4"/></g>'),
    "grid": NhipIcon("Không gian CLB", "#FF98BC", "hover", 420, "select",
        '<rect x="4" y="10" width="40" height="29" rx="6"/><rect x="9" y="15" width="30" height="18" rx="3" fill="#fff3dd"/>'
        '<g data-part="reel"><circle cx="17" cy="24" r="5"/><path d="m14 24 6 0"/></g>'
        '<g data-part="reel"><circle cx="31" cy="24" r="5"/><path d="m28 24 6 0"/></g>'
        '<path d="M14 38h20l-4-6H18Z" fill="#ffc76c"/>'),
    "home": NhipIcon("Tổng quan", "#83D8FF", "hover", 240, "select",
        '<path d="M10 20h28v20H10z" fill="#fff6db"/><path d="M20 40V28h8v12" fill="#ffd76b"/>'
        '<path data-part="roof" d="M5 22 24 7l19 15-5 4-14-11-14 11Z"/>'),
    "users": NhipIcon("Cộng đồng", "#65DFB5", "hover", 300, "select",
        '<path d="M24 37v-4a9 9 0 0 1 18 0v4Z" fill="#83d8ff"/><path d="M6 40v-5a10 10 0 0 1 20 0v5Z"/>'
        '<g data-part="left"><circle cx="16" cy="16" r="7" fill="#fff6db"/><path d="M11 14q6 1 9-3" fill="none"/></g>'
        '<g data-part="right"><circle cx="33" cy="16" r="7" fill="#fff6db"/><path d="M29 11q3 4 9 4" fill="none"/></g>'),
    "folder": NhipIcon("Kho tài liệu", "#FFCB5C", "hover", 280, "panel_open",
        '<path d="M5 13h14l4 5h20v21H5Z"/><path data-part="page" d="M12 11h21l5 5v18H12Z" fill="#fff6db"/>'
        '<path data-part="cover" d="M7 25h37l-4 15H8l-3-11Z" fill="#ffac72"/>'),
    "settings": NhipIcon("Quản lý tổ chức", "#C0A1FF", "hover", 260, "panel_open",
        '<path data-part="gear" d="m20 5 8 0 1 5 4 2 5-2 4 7-4 3v5l4 3-4 7-5-2-4 2-1 6h-8l-1-6-4-2-5 2-4-7 4-3v-5l-4-3 4-7 5 2 4-2Z"/>'
        '<circle cx="24" cy="23" r="7" fill="#fff6db"/>'),
    "sliders": NhipIcon("Tùy chỉnh", "#83D8FF", "hover", 220, "panel_open",
        '<rect x="5" y="9" width="38" height="30" rx="8" fill="#fff6db"/><path d="M11 18h26m-26 12h26"/>'
        '<rect data-part="upper" x="15" y="13" width="8" height="10" rx="3"/><rect data-part="lower" x="27" y="25" width="8" height="10" rx="3"/>'),
    "sun": NhipIcon("Sáng và tối", "#FFCB5C", "theme", 240, "select",
        '<g data-part="sun"><circle cx="24" cy="24" r="10"/>'
        '<path data-part="rays" d="M24 4v5m0 30v5M4 24h5m30 0h5M10 10l4 4m20 20 4 4m0-28-4 4M14 34l-4 4" fill="none"/></g>'
        '<path data-part="moon" d="M29 7c-12-1-21 8-21 19s9 17 19 15c8-1 14-7 15-15-5 4-13 4-18-2-4-5-2-12 5-17Z" fill="#c0a1ff"/>'),
    "volume": NhipIcon("Âm thanh", "#65DFB5", "volume", 200, "toggle_on",
        '<path d="M6 18h8l10-8v28l-10-8H6Z"/>'
        '<path data-part="wave-one" d="M29 18q8 6 0 12" fill="none"/><path data-part="wave-two" d="M34 13q13 11 0 22" fill="none"/>'
        '<path data-part="mute" d="m6 7 35 34" fill="none" stroke="#ff897d" stroke-width="3.5"/>'),
    "bell": NhipIcon("Thông báo", "#FFCB5C", "result", 380, "notification",
        '<g data-part="bell"><path d="M22 8V5h4v3M10 33l4-7v-8a10 10 0 0 1 20 0v8l4 7Z"/>'
        '<path d="M20 34q0 9 8 0" fill="#fff6db"/><circle cx="35" cy="12" r="4" fill="#ff897d"/></g>'),
    "chat": NhipIcon("Tin nhắn và bình luận", "#83D8FF", "open", 300, "panel_open",
        '<path d="M7 15q0-7 8-7h18q8 0 8 8v11q0 8-8 8H20l-10 6 2-7q-5-2-5-8Z"/>'
        '<g fill="#fff6db"><circle data-part="dot" cx="15" cy="22" r="2"/><circle data-part="dot" cx="24" cy="22" r="2"/>'
        '<circle data-part="dot" cx="33" cy="22" r="2"/></g>'),
    "heart": NhipIcon("Thích", "#FF897D", "result", 320, "reaction",
        '<path data-part="heart" d="M24 38 9 25C-1 16 12 5 24 16 36 5 49 16 39 25Z" fill="#fff6db"/>'
        '<path data-part="rays" d="M4 13 1 10m22-1V4m19 8 4-3m-6 25 4 4M8 34l-4 4" fill="none" stroke="#b54766"/>'),
    "image": NhipIcon("Ảnh", "#65DFB5", "pick", 240, "panel_open",
        '<rect x="6" y="8" width="36" height="32" rx="6" fill="#fff6db"/>'
        '<circle data-part="sunrise" cx="31" cy="20" r="5" fill="#ffd76b"/>'
        '<path d="m7 34 12-12 6 6 5-4 11 10v3H7Z"/>'),
    "send": NhipIcon("Gửi", "#83D8FF", "result", 260, "message_sent",
        '<g data-part="plane"><path d="m5 11 38 12-38 14 7-13Z"/><path d="M12 24h27m-25 0 5 8" fill="none"/>'
        '<path d="m12 24 7 8-2-8z" fill="#fff6db"/></g>'),
    "menu": NhipIcon("Trình đơn", "#C0A1FF", "open", 200, "panel_open",
        '<path data-part="top" d="M9 13h30"/><path data-part="middle" d="M9 24h30"/><path data-part="bottom" d="M9 35h30"/>'),
    "x": NhipIcon("Đóng", "#FF897D", "press", 100, "",
        '<path data-part="cross" d="m11 11 26 26m0-26L11 37" fill="none"/>'),
    "record": NhipIcon("Thử giai điệu Nhịp", "#FFDA70", "press", 490, "beat",
        '<g transform="translate(0 4.8) scale(.2181818)" stroke="#202b49">'
        '<ellipse cx="109" cy="159" rx="76" ry="9" fill="#151d48" stroke="none"/>'
        '<g stroke="#fff1cb" fill="none" stroke-width="2"><path d="M8 56q17 0 17-17 0 17 17 17-17 0-17 17 0-17-17-17M179 112q14 0 14-14 0 14 14 14-14 0-14 14 0-14-14-14"/></g>'
        '<g data-part="disc"><circle cx="110" cy="89" r="68" stroke="#fff4da" stroke-width="5" fill="#161c40"/>'
        '<g fill="none" stroke="#48538a" stroke-width="2"><circle cx="110" cy="89" r="42"/><circle cx="110" cy="89" r="48"/><circle cx="110" cy="89" r="54"/><circle cx="110" cy="89" r="60"/></g>'
        '<path d="M53 64Q65 37 94 29L106 88Z M166 116Q153 142 127 149L110 89Z" fill="#c4bdff55" stroke="none"/></g>'
        '<circle cx="110" cy="89" r="37" fill="#ffda70" stroke="none"/>'
        '<g stroke="#25284a" stroke-width="5" fill="none"><path d="M97 79v6m26-6v6m-21 10q8 11 16 0"/></g>'
        '<path d="M43 95C33 -4 187 -4 177 95" fill="none" stroke="#12193a" stroke-width="18"/>'
        '<path d="M43 95C33 -4 187 -4 177 95" fill="none" stroke="#83e6d7" stroke-width="10"/>'
        '<g data-part="cups" fill="#ff877d" stroke="#181c41" stroke-width="4">'
        '<rect x="30" y="71" width="28" height="50" rx="12"/><rect x="162" y="71" width="28" height="50" rx="12"/></g>'
        '<g fill="#ffdc78" stroke="none"><path d="M15 121v-18l13-4v17h-3v-10l-7 2v13a4 3 0 1 1-3 0Zm12-3a4 3 0 1 0 3 3 4 3 0 0 0-3-3ZM188 36V23l10 3v4l-7-3v9a4 3 0 1 1-3 0Z"/></g></g>'),
    "search": NhipIcon("Tìm kiếm", "#83D8FF", "focus", 200, "",
        '<circle cx="19" cy="19" r="12"/><circle cx="19" cy="19" r="8" fill="#fff6db"/>'
        '<path d="m29 29 10 10" fill="none" stroke-width="5"/><path data-part="shine" d="m14 19 5-5" stroke="#4c64bb"/>'),
    "profile": NhipIcon("Hồ sơ", "#FF98BC", "open", 220, "panel_open",
        '<circle cx="24" cy="24" r="19" fill="#fff6db"/><circle cx="24" cy="18" r="7"/>'
        '<path d="M12 36q0-11 12-11t12 11" fill="#83d8ff"/>'
        '<path data-part="ring" pathLength="20" d="M24 5a19 19 0 0 1 19 19" fill="none" stroke="#a35a91"/>'),
    "qr": NhipIcon("Vé của tôi", "#C0A1FF", "open", 300, "panel_open",
        '<g data-part="ticket"><path d="M7 8h34v12a4 4 0 1 0 0 8v11H7V28a4 4 0 1 0 0-8Z" fill="#fff6db"/>'
        '<path d="M29 11v25" stroke-dasharray="2 3"/><path d="M12 15h6v6h-6zm8 0h6v6h-6zm-8 9h6v6h-6zm8 0h6v6h-6z"/></g>'),
    "attendance": NhipIcon("Điểm danh", "#65DFB5", "result", 360, "checkin_success",
        '<rect x="7" y="32" width="34" height="9" rx="3" fill="#fff6db"/><g data-part="stamp">'
        '<path d="M12 29q0-5 7-7l-2-9a7 7 0 0 1 14 0l-2 9q7 2 7 7v4H12Z"/>'
        '<path d="m20 27 3 3 6-6" fill="none" stroke="#148968"/></g>'),
    "award": NhipIcon("Vinh danh", "#FFCB5C", "result", 620, "recognition",
        '<path d="M13 5h9l6 15H17Zm13 0h9l-4 15H20Z" fill="#c0a1ff"/>'
        '<g data-part="medal"><circle cx="24" cy="31" r="12"/><path d="m24 24 2 5 6 1-4 3 1 5-5-3-5 3 1-5-4-3 6-1Z" fill="#fff6db"/></g>'
        '<path data-part="stars" d="M7 15v4m-2-2h4m31 0v4m-2-2h4M5 29v4m-2-2h4m36 0v4m-2-2h4M9 39v4m-2-2h4m28 0v4m-2-2h4" fill="none"/>'),
    "training": NhipIcon("Đào tạo", "#83D8FF", "open", 260, "panel_open",
        '<path d="M6 10q11-4 18 0 7-4 18 0v28q-11-3-18 1-7-4-18-1Z" fill="#fff6db"/>'
        '<path d="M24 10v29m-12-18h6m-6 6h6m11-3h7" fill="none"/>'
        '<path data-part="corner" d="M34 30h8l-8 8Z"/>'),
    "stage": NhipIcon("Chương trình", "#FF897D", "hover", 320, "select",
        '<path data-part="beam-left" d="m13 14 16 24H5Z" fill="#ffdf76"/><path data-part="beam-right" d="m35 14 8 24H19Z" fill="#ffdf76" fill-opacity=".65"/>'
        '<path d="M6 7h14v8H6zm22 0h14v8H28Z"/><path d="M5 40h38" fill="none"/>'),
    "mic": NhipIcon("Casting", "#FF98BC", "press", 280, "select",
        '<g data-part="mic"><rect x="17" y="6" width="14" height="23" rx="7"/>'
        '<path d="M12 22v2a12 12 0 0 0 24 0v-2M24 36v6m-6 0h12M18 15h12m-12 5h12" fill="none"/></g>'),
    "security": NhipIcon("Bảo mật", "#65DFB5", "result", 240, "success",
        '<path d="M24 5 41 11v12q0 12-17 20Q7 35 7 23V11Z"/>'
        '<rect x="16" y="21" width="16" height="12" rx="3" fill="#fff6db"/>'
        '<path data-part="latch" d="M19 21v-4a5 5 0 0 1 10 0v4" fill="none"/><path d="M24 26v3" fill="none"/>'),
    "error": NhipIcon("Lỗi", "#FF897D", "result", 180, "error",
        '<path d="M21 8a3 3 0 0 1 6 0l16 29a3 3 0 0 1-3 4H8a3 3 0 0 1-3-4Z"/>'
        '<path data-part="warning" d="M24 17v10m0 6v1" fill="none" stroke-width="3.5"/>'),
    "loading": NhipIcon("Đang xử lý", "#C0A1FF", "wait", 700, "",
        '<rect x="5" y="8" width="38" height="32" rx="8" fill="#fff6db"/>'
        '<rect data-part="bar" x="11" y="23" width="6" height="10" rx="2"/>'
        '<rect data-part="bar" x="21" y="15" width="6" height="18" rx="2"/>'
        '<rect data-part="bar" x="31" y="20" width="6" height="13" rx="2"/>'),
}


NHIP_ALIASES = {
    "close": "x",
    "clipboard-list": "check",
    "folder-lock": "folder",
    "headphones": "music",
    "message": "chat",
    "sparkles": "spark",
    "user": "profile",
    "shield": "security",
    "alert": "error",
    "moon": "sun",
}
