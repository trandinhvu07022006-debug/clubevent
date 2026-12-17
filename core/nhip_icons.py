"""The KMG Nhịp illustrated icons and their interaction contracts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NhipIcon:
    label: str
    accent: str
    trigger: str
    duration: int
    cue: str
    dark: str
    art: str


# Large interactive illustration from the reference banner.
MASCOT = '<g transform="translate(0 4.8) scale(.2181818)" stroke="#202b49"><ellipse cx="109" cy="159" rx="76" ry="9" fill="#151d48" stroke="none"/><g stroke="#fff1cb" fill="none" stroke-width="2"><path d="M8 56q17 0 17-17 0 17 17 17-17 0-17 17 0-17-17-17M179 112q14 0 14-14 0 14 14 14-14 0-14 14 0-14-14-14"/></g><g data-part="disc"><circle cx="110" cy="89" r="68" stroke="#fff4da" stroke-width="5" fill="#161c40"/><g fill="none" stroke="#48538a" stroke-width="2"><circle cx="110" cy="89" r="42"/><circle cx="110" cy="89" r="48"/><circle cx="110" cy="89" r="54"/><circle cx="110" cy="89" r="60"/></g><path d="M53 64Q65 37 94 29L106 88Z M166 116Q153 142 127 149L110 89Z" fill="#c4bdff55" stroke="none"/></g><circle cx="110" cy="89" r="37" fill="#ffda70" stroke="none"/><g stroke="#25284a" stroke-width="5" fill="none"><path d="M97 79v6m26-6v6m-21 10q8 11 16 0"/></g><path d="M43 95C33 -4 187 -4 177 95" fill="none" stroke="#12193a" stroke-width="18"/><path d="M43 95C33 -4 187 -4 177 95" fill="none" stroke="#83e6d7" stroke-width="10"/><g data-part="cups" fill="#ff877d" stroke="#181c41" stroke-width="4"><rect x="30" y="71" width="28" height="50" rx="12"/><rect x="162" y="71" width="28" height="50" rx="12"/></g><g fill="#ffdc78" stroke="none"><path d="M15 121v-18l13-4v17h-3v-10l-7 2v13a4 3 0 1 1-3 0Zm12-3a4 3 0 1 0 3 3 4 3 0 0 0-3-3ZM188 36V23l10 3v4l-7-3v9a4 3 0 1 1-3 0Z"/></g></g>'

NHIP_ICONS = {
    "calendar": NhipIcon("Lịch tập", "#FF897D", "hover", 420, "select", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="6" y="9" width="36" height="33" rx="7" fill="#fff6db" />'
        '<path d="M6 19v-3q0-7 7-7h22q7 0 7 7v3Z" />'
        '<path d="M15 5v8M33 5v8" />'
        '<g data-part="note">'
        '<path d="M26 32V22l7 2" fill="none" />'
        '<ellipse cx="22" cy="33" rx="5" ry="4" /></g></g>'
    ),
    "ticket": NhipIcon("Sự kiện và vé", "#FFCB5C", "hover", 420, "select", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<g transform="rotate(-17 24 24)">'
        '<path d="M4 11h40v9a5 5 0 0 0 0 10v8H4v-8a5 5 0 0 0 0-10Z" />'
        '<path d="M32 12v25" stroke-dasharray="3 4" />'
        '<g data-part="star">'
        '<path fill="#fff" d="m18 16 3 6 6 1-5 4 1 6-5-3-6 3 1-6-4-4 6-1Z" /></g></g></g>'
    ),
    "check": NhipIcon("Công việc", "#65DFB5", "hover", 420, "select", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="8" y="7" width="32" height="37" rx="7" />'
        '<rect fill="#fff" x="13" y="12" width="22" height="26" rx="3" />'
        '<rect x="17" y="4" width="14" height="10" rx="4" fill="#ffd76b" />'
        '<g data-part="tick">'
        '<path d="m17 25 5 5 10-11" fill="none" stroke="#148968" stroke-width="4" /></g></g>'
    ),
    "music": NhipIcon("Music Coach", "#C0A1FF", "hover", 420, "select", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path fill="none" stroke-width="6" d="M7 29v-6a17 17 0 0 1 34 0v6" />'
        '<path fill="none" stroke="#efe4ff" d="M7 23a17 17 0 0 1 34 0" />'
        '<g>'
        '<rect x="4" y="22" width="12" height="19" rx="5" data-part="pad" />'
        '<rect x="32" y="22" width="12" height="19" rx="5" data-part="pad" /></g>'
        '<path d="M24 23v12" stroke-width="3" /></g>'
    ),
    "spark": NhipIcon("Trợ lý KMG", "#83D8FF", "hover", 420, "panel_open", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M24 14V7" />'
        '<circle cx="24" cy="6" r="4" fill="#ffd65e" />'
        '<rect x="4" y="13" width="40" height="28" rx="12" />'
        '<rect x="10" y="19" width="28" height="16" rx="8" fill="#26315b" />'
        '<g stroke="#fff" data-part="eyes">'
        '<path d="M18 25v4M30 25v4" stroke-width="4" /></g></g>'
    ),
    "grid": NhipIcon("Không gian CLB", "#FF98BC", "hover", 420, "select", "#F5ABC8",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="10" width="40" height="29" rx="6" />'
        '<rect x="9" y="15" width="30" height="18" rx="3" fill="#fff3dd" />'
        '<g>'
        '<circle cx="17" cy="24" r="5" data-part="reel" />'
        '<circle cx="31" cy="24" r="5" data-part="reel" /></g>'
        '<path d="M14 38h20l-4-6H18Z" fill="#ffc76c" /></g>'
    ),
    "home": NhipIcon("Tổng quan", "#83D8FF", "hover", 240, "select", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 22 24 5 44 22H39V42H9V22Z" fill="var(--nh-paint)" data-part="roof" />'
        '<rect x="19" y="27" width="10" height="15" rx="2" fill="#fff4d6" /></g>'
    ),
    "users": NhipIcon("Cộng đồng", "#65DFB5", "hover", 300, "select", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="33" cy="16" r="8" fill="#fff4d6" data-part="left" />'
        '<path d="M22 40V34Q22 23 33 23T45 34V40Z" fill="#fff4d6" />'
        '<circle cx="17" cy="14" r="9" fill="var(--nh-paint)" data-part="right" />'
        '<path d="M3 41V35Q3 23 17 23T31 35V41Z" fill="var(--nh-paint)" /></g>'
    ),
    "folder": NhipIcon("Kho tài liệu", "#FFCB5C", "hover", 280, "panel_open", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 38V9H19L24 14H43V38Z" fill="var(--nh-paint)" />'
        '<rect x="8" y="17" width="30" height="18" rx="2" fill="#fff4d6" data-part="page" />'
        '<path d="M4 40 9 22H45L40 40Z" fill="var(--nh-paint)" data-part="cover" /></g>'
    ),
    "settings": NhipIcon("Quản lý tổ chức", "#C0A1FF", "hover", 260, "panel_open", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M19 4H29L31 10 38 9 44 18 39 24 44 30 38 39 31 38 29 44H19L17 38 10 39 4 30 9 24 4 18 10 9 17 10Z" fill="var(--nh-paint)" data-part="gear" />'
        '<circle cx="24" cy="24" r="8" fill="#fff4d6" /></g>'
    ),
    "sliders": NhipIcon("Tùy chỉnh", "#83D8FF", "hover", 220, "panel_open", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="11" width="40" height="6" rx="4" fill="var(--nh-paint)" />'
        '<rect x="4" y="31" width="40" height="6" rx="4" fill="var(--nh-paint)" />'
        '<circle cx="16" cy="14" r="7" fill="#fff4d6" data-part="upper" />'
        '<circle cx="32" cy="34" r="7" fill="#fff4d6" data-part="lower" /></g>'
    ),
    "sun": NhipIcon("Sáng và tối", "#FFCB5C", "theme", 240, "select", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="12" fill="var(--nh-paint)" data-part="sun" />'
        '<g data-part="rays">'
        '<path d="M24 3V7M24 41V45M3 24H7M41 24H45M9 9L12 12M36 36L39 39M9 39L12 36M36 12L39 9" fill="none" /></g></g>'
    ),
    "volume": NhipIcon("Âm thanh", "#65DFB5", "volume", 200, "toggle_on", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 17H13L25 7V41L13 31H4Z" fill="var(--nh-paint)" />'
        '<path d="M31 16Q38 24 31 32" fill="none" data-part="wave-one" />'
        '<path d="M36 10Q49 24 36 38" fill="none" data-part="wave-two" />'
        '<path data-part="mute" d="M30 18L42 30M42 18L30 30" fill="none" stroke="#ff897d" /></g>'
    ),
    "bell": NhipIcon("Thông báo", "#FFCB5C", "result", 380, "notification", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)" data-part="bell">'
        '<circle cx="24" cy="39" r="5" fill="#fff4d6" />'
        '<path d="M5 36Q11 30 11 21Q11 7 24 7T37 21Q37 30 43 36Z" fill="var(--nh-paint)" />'
        '<circle cx="35" cy="11" r="7" fill="#FF897D" /></g>'
    ),
    "chat": NhipIcon("Tin nhắn và bình luận", "#83D8FF", "open", 300, "panel_open", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M5 17Q5 7 15 7H33Q43 7 43 17V26Q43 36 33 36H22L12 43V36Q5 35 5 26Z" fill="var(--nh-paint)" />'
        '<circle cx="15" cy="22" r="2" fill="#202B49" data-part="dot" />'
        '<circle cx="24" cy="22" r="2" fill="#202B49" data-part="dot" />'
        '<circle cx="33" cy="22" r="2" fill="#202B49" data-part="dot" /></g>'
    ),
    "heart": NhipIcon("Thích", "#FF897D", "result", 320, "reaction", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M24 42C-18 13 16 -3 24 14C32 -3 66 13 24 42Z" fill="var(--nh-paint)" data-part="heart" />'
        '<path data-part="rays" d="M4 13 1 10m22-1V4m19 8 4-3m-6 25 4 4M8 34l-4 4" fill="none" stroke="#b54766" /></g>'
    ),
    "image": NhipIcon("Ảnh", "#65DFB5", "pick", 240, "panel_open", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="6" width="40" height="36" rx="7" fill="var(--nh-paint)" />'
        '<circle cx="16" cy="17" r="5" fill="#fff4d6" data-part="sunrise" />'
        '<path d="M6 36 17 26 23 31 33 20 43 33V37L39 41H9Z" fill="#fff4d6" /></g>'
    ),
    "send": NhipIcon("Gửi", "#83D8FF", "result", 260, "message_sent", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)" data-part="plane">'
        '<path d="M4 19 44 5 32 43 21 30 14 37 15 25Z" fill="var(--nh-paint)" />'
        '<g>'
        '<path d="M15 25 44 5 21 30" fill="none" /></g></g>'
    ),
    "menu": NhipIcon("Trình đơn", "#C0A1FF", "open", 200, "panel_open", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="5" y="8" width="38" height="6" rx="4" fill="var(--nh-paint)" data-part="top" />'
        '<rect x="5" y="21" width="38" height="6" rx="4" fill="var(--nh-paint)" data-part="middle" />'
        '<rect x="5" y="34" width="38" height="6" rx="4" fill="var(--nh-paint)" data-part="bottom" /></g>'
    ),
    "x": NhipIcon("Đóng", "#FF897D", "press", 100, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M7 14 14 7 24 17 34 7 41 14 31 24 41 34 34 41 24 31 14 41 7 34 17 24Z" fill="var(--nh-paint)" data-part="cross" /></g>'
    ),
    "record": NhipIcon("Linh vật Nhịp", "#FFDA70", "press", 490, "beat", "#F9D985",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" data-part="cups" />'
        '<circle cx="24" cy="24" r="16" fill="#202B49" data-part="disc" />'
        '<circle cx="24" cy="24" r="10" fill="var(--nh-paint)" />'
        '<g>'
        '<path d="M20 21V23M28 21V23M21 26Q24 30 27 26" fill="none" /></g>'
        '<path d="M12 24Q12 15 21 12" stroke="#fff4d6" fill="none" data-part="groove" /></g>'
    ),
    "search": NhipIcon("Tìm kiếm", "#83D8FF", "focus", 200, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M27 31 32 26 44 39 39 44Z" fill="var(--nh-paint)" />'
        '<circle cx="19" cy="19" r="15" fill="var(--nh-paint)" />'
        '<circle cx="19" cy="19" r="9" fill="#fff4d6" />'
        '<g data-part="shine">'
        '<path d="M14 18Q14 14 18 14" fill="none" /></g></g>'
    ),
    "profile": NhipIcon("Hồ sơ", "#FF98BC", "open", 220, "panel_open", "#F5ABC8",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" data-part="ring" />'
        '<circle cx="24" cy="18" r="8" fill="#fff4d6" />'
        '<path d="M10 39Q12 27 24 27T38 39Q24 51 10 39Z" fill="#fff4d6" /></g>'
    ),
    "qr": NhipIcon("Vé của tôi", "#C0A1FF", "open", 300, "panel_open", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)" data-part="ticket">'
        '<rect x="4" y="4" width="40" height="40" rx="6" fill="var(--nh-paint)" />'
        '<rect x="11" y="11" width="10" height="10" rx="1" fill="#fff4d6" />'
        '<rect x="27" y="11" width="10" height="10" rx="1" fill="#fff4d6" />'
        '<rect x="11" y="27" width="10" height="10" rx="1" fill="#fff4d6" />'
        '<g>'
        '<path d="M27 27H33V33H38M27 37H30" fill="none" /></g></g>'
    ),
    "attendance": NhipIcon("Điểm danh", "#65DFB5", "result", 360, "checkin_success", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="35" width="40" height="8" rx="4" fill="var(--nh-paint)" />'
        '<path d="M8 30V25L18 21Q8 4 24 4T30 21L40 25V30Z" fill="var(--nh-paint)" data-part="stamp" /></g>'
    ),
    "award": NhipIcon("Vinh danh", "#FFCB5C", "result", 620, "recognition", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M6 4H18L24 16 30 4H42L32 25H16Z" fill="var(--nh-paint)" />'
        '<circle cx="24" cy="29" r="15" fill="#fff4d6" data-part="medal" />'
        '<path d="M24 18 27 25 35 26 29 31 31 39 24 35 17 39 19 31 13 26 21 25Z" fill="var(--nh-paint)" data-part="star" />'
        '<path data-part="stars" d="M7 15v4m-2-2h4m31 0v4m-2-2h4M5 29v4m-2-2h4m36 0v4m-2-2h4M9 39v4m-2-2h4m28 0v4m-2-2h4" fill="none" /></g>'
    ),
    "training": NhipIcon("Đào tạo", "#83D8FF", "open", 260, "panel_open", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 8Q16 5 24 12Q32 5 44 8V39Q32 36 24 42Q16 36 4 39Z" fill="var(--nh-paint)" />'
        '<g data-part="corner">'
        '<path d="M24 12V42M10 17L18 19M10 24L18 26M30 19L38 17M30 26L38 24" fill="none" /></g></g>'
    ),
    "stage": NhipIcon("Chương trình", "#FF897D", "hover", 320, "select", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="3" y="5" width="42" height="7" rx="4" fill="var(--nh-paint)" />'
        '<path d="M10 12 5 24 19 29 23 15ZM38 12 43 24 29 29 25 15Z" fill="var(--nh-paint)" />'
        '<path d="M12 31 9 39M19 33 18 43" fill="none" data-part="beam-left" />'
        '<path d="M36 31 39 39M29 33 30 43" fill="none" data-part="beam-right" /></g>'
    ),
    "mic": NhipIcon("Casting", "#FF98BC", "press", 280, "select", "#F5ABC8",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)" data-part="mic">'
        '<rect x="15" y="4" width="18" height="27" rx="9" fill="var(--nh-paint)" />'
        '<g>'
        '<path d="M9 22A15 15 0 0 0 39 22M24 37V44M16 44H32M15 14H21M15 20H21" fill="none" /></g></g>'
    ),
    "security": NhipIcon("Bảo mật", "#65DFB5", "result", 240, "success", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M24 3 42 10Q44 35 24 45Q4 35 6 10Z" fill="var(--nh-paint)" />'
        '<rect x="16" y="21" width="16" height="12" rx="2" fill="#fff4d6" />'
        '<g data-part="latch">'
        '<path d="M19 21V17A5 5 0 0 1 29 17V21M24 26V28" fill="none" /></g></g>'
    ),
    "error": NhipIcon("Lỗi", "#FF897D", "result", 180, "error", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M21 7Q24 2 27 7L45 39Q46 42 41 42H7Q2 42 3 39Z" fill="var(--nh-paint)" />'
        '<g data-part="warning">'
        '<path d="M24 17V28M24 34V35" fill="none" /></g></g>'
    ),
    "loading": NhipIcon("Đang xử lý", "#C0A1FF", "wait", 700, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="5" y="16" width="8" height="18" rx="4" fill="var(--nh-paint)" data-part="bar" />'
        '<rect x="20" y="5" width="8" height="38" rx="4" fill="var(--nh-paint)" data-part="bar" />'
        '<rect x="35" y="12" width="8" height="24" rx="4" fill="var(--nh-paint)" data-part="bar" /></g>'
    ),
    "sidebar": NhipIcon("Bật hoặc tắt thanh bên", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="7" width="40" height="34" rx="7" fill="var(--nh-paint)" />'
        '<rect x="9" y="12" width="9" height="24" rx="3" fill="#fff4d6" data-part="pane" />'
        '<g data-part="divider">'
        '<path d="M23 8V40" fill="none" /></g></g>'
    ),
    "edit": NhipIcon("Chỉnh sửa", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M6 42 9 30 34 5 43 14 18 39Z" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M9 30 18 39M29 10 38 19" fill="none" /></g></g>'
    ),
    "delete": NhipIcon("Xóa", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M10 13H38L35 43H13Z" fill="var(--nh-paint)" />'
        '<rect x="6" y="8" width="36" height="6" rx="4" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M18 8V4H30V8M19 21V35M29 21V35" fill="none" /></g></g>'
    ),
    "save": NhipIcon("Lưu", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M5 5H34L43 14V43H5Z" fill="var(--nh-paint)" />'
        '<rect x="13" y="5" width="20" height="13" rx="2" fill="#fff4d6" />'
        '<rect x="12" y="26" width="24" height="17" rx="2" fill="#fff4d6" />'
        '<g data-part="detail">'
        '<path d="M26 9V14" fill="none" /></g></g>'
    ),
    "copy": NhipIcon("Sao chép", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="6" y="5" width="27" height="31" rx="4" fill="var(--nh-paint)" />'
        '<rect x="15" y="13" width="27" height="31" rx="5" fill="#fff4d6" />'
        '<g data-part="detail">'
        '<path d="M21 23H36M21 30H31" fill="none" /></g></g>'
    ),
    "pin": NhipIcon("Ghim", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M16 5H32V10L30 12V21L37 27V30H11V27L18 21V12L16 10Z" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M24 30V44" fill="none" /></g></g>'
    ),
    "bookmark": NhipIcon("Đánh dấu", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M10 5H38V44L24 34 10 44Z" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M18 17H30" fill="none" /></g></g>'
    ),
    "filter": NhipIcon("Bộ lọc", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 7H44L29 24V37L19 43V24Z" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M13 13H35" fill="none" /></g></g>'
    ),
    "share": NhipIcon("Chia sẻ", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M12 24 35 10M12 24 35 38" fill="none" />'
        '<circle cx="11" cy="24" r="7" fill="var(--nh-paint)" />'
        '<circle cx="35" cy="10" r="7" fill="var(--nh-paint)" />'
        '<circle cx="35" cy="38" r="7" fill="var(--nh-paint)" data-part="detail" /></g>'
    ),
    "attach": NhipIcon("Đính kèm", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M13 40Q2 30 12 20L26 6Q39 -2 43 13Q44 18 38 24L23 39Q18 44 13 40Z" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M15 31 31 15Q37 12 34 18L23 29Q18 34 16 28L31 12" fill="none" /></g></g>'
    ),
    "finance": NhipIcon("Tài chính", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="10" width="40" height="31" rx="7" fill="var(--nh-paint)" />'
        '<rect x="26" y="20" width="19" height="12" rx="4" fill="#fff4d6" />'
        '<circle cx="32" cy="26" r="2" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M10 10 32 4 35 10" fill="none" /></g></g>'
    ),
    "board": NhipIcon("Bảng công việc", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="6" width="11" height="36" rx="3" fill="var(--nh-paint)" />'
        '<rect x="19" y="6" width="11" height="24" rx="3" fill="var(--nh-paint)" />'
        '<rect x="34" y="6" width="11" height="31" rx="3" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M8 13H11M23 13H26M38 13H41" fill="none" /></g></g>'
    ),
    "chart": NhipIcon("Thống kê", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="6" y="26" width="9" height="16" rx="4" fill="var(--nh-paint)" />'
        '<rect x="20" y="18" width="9" height="24" rx="4" fill="var(--nh-paint)" />'
        '<rect x="34" y="6" width="9" height="36" rx="4" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M4 43H45" fill="none" /></g></g>'
    ),
    "database": NhipIcon("Kho tri thức AI", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="6" y="5" width="36" height="38" rx="9" fill="var(--nh-paint)" />'
        '<rect x="6" y="5" width="36" height="11" rx="7" fill="#fff4d6" />'
        '<g data-part="detail">'
        '<path d="M6 23Q24 33 42 23M6 32Q24 42 42 32" fill="none" /></g></g>'
    ),
    "camera": NhipIcon("Thị giác máy tính", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 14H13L17 8H31L35 14H44V41H4Z" fill="var(--nh-paint)" />'
        '<circle cx="24" cy="27" r="10" fill="#fff4d6" />'
        '<circle cx="24" cy="27" r="5" fill="var(--nh-paint)" data-part="detail" /></g>'
    ),
    "key": NhipIcon("Phân quyền", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="16" cy="16" r="12" fill="var(--nh-paint)" />'
        '<path d="M20 26 26 20 44 38 38 44 33 39 30 42 26 38 29 35Z" fill="var(--nh-paint)" />'
        '<circle cx="14" cy="14" r="4" fill="#fff4d6" data-part="detail" /></g>'
    ),
    "mail": NhipIcon("Thư mời", "#FF98BC", "press", 220, "", "#F5ABC8",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="9" width="40" height="30" rx="5" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M5 12 24 27 43 12M6 37 17 23M42 37 31 23" fill="none" /></g></g>'
    ),
    "playlist": NhipIcon("Danh sách phát", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="5" width="40" height="38" rx="6" fill="var(--nh-paint)" />'
        '<circle cx="28" cy="33" r="5" fill="#fff4d6" />'
        '<g data-part="detail">'
        '<path d="M33 33V17L39 19M10 14H23M10 21H20M10 28H17" fill="none" /></g></g>'
    ),
    "moon": NhipIcon("Chế độ tối", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M35 37A19 19 0 1 1 19 5Q11 32 42 29Z" fill="var(--nh-paint)" />'
        '<path d="M33 5 36 12 43 15 36 18 33 25 30 18 23 15 30 12Z" fill="#fff4d6" data-part="detail" /></g>'
    ),
    "add": NhipIcon("Tạo mới", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M14 24H34M24 14V34" fill="none" /></g></g>'
    ),
    "remove": NhipIcon("Gỡ khỏi danh sách", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M14 24H34" fill="none" /></g></g>'
    ),
    "more": NhipIcon("Tùy chọn khác", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M14 24H15M23 24H24M32 24H33" fill="none" /></g></g>'
    ),
    "approve": NhipIcon("Phê duyệt", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M13 24 21 32 35 16" fill="none" /></g></g>'
    ),
    "reject": NhipIcon("Từ chối", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M16 16 32 32M32 16 16 32" fill="none" /></g></g>'
    ),
    "play": NhipIcon("Phát", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M19 13 35 24 19 35Z" fill="none" /></g></g>'
    ),
    "pause": NhipIcon("Tạm dừng", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M19 15V33M29 15V33" fill="none" /></g></g>'
    ),
    "stop": NhipIcon("Dừng", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M16 16H32V32H16Z" fill="none" /></g></g>'
    ),
    "next": NhipIcon("Bài tiếp theo", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M15 15 29 24 15 33Z M33 14V34" fill="none" /></g></g>'
    ),
    "previous": NhipIcon("Bài trước", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M33 15 19 24 33 33Z M15 14V34" fill="none" /></g></g>'
    ),
    "mute": NhipIcon("Tắt tiếng", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M11 21H16L23 15V33L16 27H11ZM29 21 36 28M36 21 29 28" fill="none" /></g></g>'
    ),
    "clock": NhipIcon("Thời hạn", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M24 12V24L33 29" fill="none" /></g></g>'
    ),
    "history": NhipIcon("Lịch sử", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M13 22A11 11 0 1 1 15 31M12 15V23H19M24 18V24L29 27" fill="none" /></g></g>'
    ),
    "refresh": NhipIcon("Làm mới", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M14 21A11 11 0 1 1 16 32M13 14V22H21" fill="none" /></g></g>'
    ),
    "undo": NhipIcon("Hoàn tác", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M12 21H26Q35 21 35 33M20 13 12 21 20 29" fill="none" /></g></g>'
    ),
    "redo": NhipIcon("Làm lại", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M36 21H22Q13 21 13 33M28 13 36 21 28 29" fill="none" /></g></g>'
    ),
    "info": NhipIcon("Thông tin", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M24 21V34M21 34H27M24 14V15" fill="none" /></g></g>'
    ),
    "help": NhipIcon("Trợ giúp", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M17 19A7 7 0 1 1 26 25L24 27V29M24 35V36" fill="none" /></g></g>'
    ),
    "upload": NhipIcon("Tải lên", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M24 30V12M16 20 24 12 32 20M13 31V36H35V31" fill="none" /></g></g>'
    ),
    "download": NhipIcon("Tải về", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M24 12V30M16 22 24 30 32 22M13 31V36H35V31" fill="none" /></g></g>'
    ),
    "login": NhipIcon("Đăng nhập", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M10 24H29M22 17 29 24 22 31M26 12H35V36H26" fill="none" /></g></g>'
    ),
    "logout": NhipIcon("Đăng xuất", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M19 12H12V36H19M19 24H37M30 17 37 24 30 31" fill="none" /></g></g>'
    ),
    "expand": NhipIcon("Toàn màn hình", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M13 21V13H21M27 13H35V21M35 27V35H27M21 35H13V27" fill="none" /></g></g>'
    ),
    "collapse": NhipIcon("Thoát toàn màn hình", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M13 20H20V13M28 13V20H35M35 28H28V35M20 35V28H13" fill="none" /></g></g>'
    ),
    "invite": NhipIcon("Mời thành viên", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M12 32Q18 23 25 32M18 22A4 4 0 1 1 18.1 22M27 23H37M32 18V28" fill="none" /></g></g>'
    ),
    "sort": NhipIcon("Sắp xếp", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M16 32V15L11 20M16 15 21 20M32 15V32L27 27M32 32 37 27" fill="none" /></g></g>'
    ),
    "drag": NhipIcon("Kéo thả", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M18 15H19M29 15H30M18 24H19M29 24H30M18 33H19M29 33H30" fill="none" /></g></g>'
    ),
    "pdf": NhipIcon("Xuất báo cáo", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M15 12H27L34 19V36H15ZM26 12V20H34M20 26H29M20 31H26" fill="none" /></g></g>'
    ),
    "scan": NhipIcon("Quét mã", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M12 20V13H19M29 13H36V20M12 28V35H19M29 35H36V28M11 24H37" fill="none" /></g></g>'
    ),
    "note": NhipIcon("Ghi chú", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M13 13H35V27L27 35H13ZM27 35V27H35M18 19H29" fill="none" /></g></g>'
    ),
    "lock": NhipIcon("Khóa", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M15 22H33V35H15ZM19 22V17A5 5 0 0 1 29 17V22M24 27V30" fill="none" /></g></g>'
    ),
    "unlock": NhipIcon("Mở khóa", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M15 22H33V35H15ZM19 22V17A5 5 0 0 1 29 17M24 27V30" fill="none" /></g></g>'
    ),
    "eye": NhipIcon("Xem", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M9 24Q24 5 39 24Q24 43 9 24ZM24 28A4 4 0 1 1 24.1 28" fill="none" /></g></g>'
    ),
    "hide": NhipIcon("Ẩn", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M9 24Q24 5 39 24Q24 43 9 24ZM13 12 35 36" fill="none" /></g></g>'
    ),
    "member": NhipIcon("Thành viên", "#FF98BC", "press", 220, "", "#F5ABC8",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M17 20A7 7 0 1 1 31 20Q24 28 17 20ZM13 35Q24 20 35 35" fill="none" /></g></g>'
    ),
    "payment": NhipIcon("Thanh toán", "#65DFB5", "press", 220, "", "#83DCC0",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M10 15H38V33H10ZM10 21H38M15 28H21" fill="none" /></g></g>'
    ),
    "refund": NhipIcon("Hoàn tiền", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M12 19H28Q37 19 35 29Q34 34 24 34M19 12 12 19 19 26" fill="none" /></g></g>'
    ),
    "location": NhipIcon("Địa điểm", "#FF897D", "press", 220, "", "#FF9D94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M24 37Q5 16 24 11Q43 16 24 37ZM24 23A3 3 0 1 1 24.1 23" fill="none" /></g></g>'
    ),
    "tempo": NhipIcon("Máy đếm nhịp", "#FF98BC", "press", 220, "", "#F5ABC8",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M14 35 21 12H27L34 35ZM24 30 35 15M19 29H30" fill="none" /></g></g>'
    ),
    "tune": NhipIcon("Lên dây", "#C0A1FF", "press", 220, "", "#C8B4FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="21" fill="var(--nh-paint)" />'
        '<g data-part="detail">'
        '<path d="M12 28Q24 5 36 28M24 31 29 19M19 35H29" fill="none" /></g></g>'
    ),
    "compass": NhipIcon("Khám phá", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="20" />'
        '<path d="M35 12 27 28 13 36 20 20Z" fill="#fff4d6" data-part="detail" /></g>'
    ),
    "guitar": NhipIcon("Đàn guitar", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M8 24Q4 27 6 35T19 43Q26 42 27 35L34 30 29 19 18 16Q13 16 8 24Z" />'
        '<path d="M20 25 39 4 44 9 24 29Z" fill="#fff4d6" />'
        '<circle cx="19" cy="29" r="5" data-part="detail" /></g>'
    ),
    "palette": NhipIcon("Bảng màu", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M24 4C49 5 49 34 32 30Q22 29 26 39C28 47 4 44 4 25Q4 6 24 4Z" />'
        '<circle cx="14" cy="21" r="4" fill="#fff4d6" />'
        '<circle cx="25" cy="13" r="4" fill="#ff897d" />'
        '<circle cx="35" cy="20" r="3" data-part="detail" /></g>'
    ),
    "star": NhipIcon("Dấu sao", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M24 3 31 16 46 19 35 30 37 45 24 38 10 45 13 30 2 19 17 16Z" />'
        '<path d="M22 19 24 15" fill="none" data-part="detail" /></g>'
    ),
    "printer": NhipIcon("In", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M13 5H35V20H13Z" fill="#fff4d6" />'
        '<rect x="4" y="15" width="40" height="22" rx="6" />'
        '<path d="M12 26H36V44H12Z" fill="#fff4d6" />'
        '<path d="M17 32H31M17 38H27M34 20H37" data-part="detail" /></g>'
    ),
    "globe": NhipIcon("Trang web", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="20" />'
        '<path d="M4 24H44M24 4Q6 24 24 44Q42 24 24 4Z" fill="none" data-part="detail" /></g>'
    ),
    "megaphone": NhipIcon("Thông báo chung", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M11 24 16 42H24L20 22Z" fill="#fff4d6" />'
        '<path d="M5 15H17L38 5V37L17 28H5Z" />'
        '<path d="M17 16V27M43 17V25" data-part="detail" /></g>'
    ),
    "file": NhipIcon("Tài liệu", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M9 4H29L40 15V44H9Z" />'
        '<path d="M29 4V15H40" fill="#fff4d6" />'
        '<path d="M16 23H32M16 30H32M16 37H24" data-part="detail" /></g>'
    ),
    "circle": NhipIcon("Chưa bắt đầu", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<circle cx="24" cy="24" r="19" />'
        '<circle cx="24" cy="24" r="12" fill="#fff4d6" data-part="detail" /></g>'
    ),
    "external": NhipIcon("Mở liên kết", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M6 10H23V26H38V42H6Z" />'
        '<path d="M19 29 42 6M27 6H42V21" fill="none" stroke-width="4" data-part="detail" /></g>'
    ),
    "bank": NhipIcon("Ngân hàng", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M3 16 24 4 45 16ZM5 38H43V44H5Z" />'
        '<path d="M9 18V36H15V18ZM21 18V36H27V18ZM33 18V36H39V18Z" fill="#fff4d6" data-part="detail" /></g>'
    ),
    "rocket": NhipIcon("Bắt đầu", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M9 32 4 43 16 38 14 32Z" fill="#ff897d" />'
        '<path d="M10 25Q20 3 43 5Q45 27 22 38Z" />'
        '<circle cx="30" cy="18" r="5" fill="#fff4d6" data-part="detail" /></g>'
    ),
    "gift": NhipIcon("Quà tặng", "#FFCB5C", "press", 220, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="6" y="16" width="36" height="27" rx="4" />'
        '<path d="M5 15H43V23H5ZM21 16H27V43H21Z" fill="#fff4d6" />'
        '<path d="M24 15Q5 14 12 6Q20 1 24 15Q28 1 36 6Q43 14 24 15Z" data-part="detail" /></g>'
    ),
    "camera-off": NhipIcon("Tắt camera", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<rect x="4" y="11" width="29" height="26" rx="6" />'
        '<path d="M33 19 44 13V35L33 29Z" fill="#fff4d6" />'
        '<path d="M6 4 42 44" stroke-width="4" data-part="detail" /></g>'
    ),
    "arrow-left": NhipIcon("Quay lại", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 24 23 6V17H44V31H23V42Z" data-part="detail" /></g>'
    ),
    "arrow-right": NhipIcon("Đi tiếp", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M44 24 25 6V17H4V31H25V42Z" data-part="detail" /></g>'
    ),
    "chevron-right": NhipIcon("Mở chi tiết", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M12 9 21 3 40 24 21 45 12 39 26 24Z" data-part="detail" /></g>'
    ),
    "chevron-left": NhipIcon("Trang trước", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M36 9 27 3 8 24 27 45 36 39 22 24Z" data-part="detail" /></g>'
    ),
    "layers": NhipIcon("Không gian", "#83D8FF", "press", 220, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" fill="var(--nh-paint)">'
        '<path d="M4 31 24 21 44 31 24 43Z" />'
        '<path d="M4 23 24 13 44 23 24 35Z" fill="#fff4d6" />'
        '<path d="M4 15 24 4 44 15 24 27Z" data-part="detail" /></g>'
    ),
    "ticket-transfer": NhipIcon("Chuyển vé", "#FFCB5C", "press", 260, "", "#F6CD79",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5 13h30v7a4 4 0 0 0 0 8v7H5v-7a4 4 0 0 0 0-8z" fill="var(--nh-paint)"/>'
        '<path d="M14 16v4m0 4v3m0 4v1" fill="none"/>'
        '<path data-part="arrow" d="M22 22h12v-5l11 9-11 9v-5H22z" fill="#FFFAE7"/>'
        '</g>'
    ),
    "otp-code": NhipIcon("Xác nhận mã OTP", "#A5DFC1", "press", 260, "", "#AFE9CD",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="4" y="11" width="40" height="26" rx="7" fill="var(--nh-paint)"/>'
        '<path d="M11 21v6m6-6v6m6-6v6" fill="none"/>'
        '<circle cx="35" cy="31" r="10" fill="#FFF4CD"/>'
        '<path data-part="tick" d="m30 31 3 3 6-7" fill="none"/>'
        '</g>'
    ),
    "sms": NhipIcon("Nhận mã qua SMS", "#83D8FF", "press", 260, "", "#8ED6FF",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="6" y="4" width="25" height="40" rx="5" fill="var(--nh-paint)"/>'
        '<path d="M15 9h7m-6 30h5"/>'
        '<g data-part="bubble">'
        '<path d="M19 14h23v17H29l-7 5v-5h-3z" fill="#FFF4CD"/>'
        '<path d="M24 20h12m-12 5h8"/>'
        '</g>'
        '</g>'
    ),
    "read-all": NhipIcon("Đánh dấu tất cả đã đọc", "#A5DFC1", "press", 260, "", "#AFE9CD",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5 12h33v24H5z" fill="var(--nh-paint)"/>'
        '<path d="m6 13 15 12 16-12" fill="none"/>'
        '<path data-part="ticks" d="m18 34 5 5 12-13m-6 11 3 3 12-13" stroke="#203B46" fill="none"/>'
        '</g>'
    ),
    "cursor-link": NhipIcon("Con trỏ mở liên kết", "#94DCC5", "press", 220, "", "#A8E8D1",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linejoin="round" stroke-linecap="round">'
        '<path d="M14 26V7q0-6 6-4 2 1 2 4v12q4-4 7 0 5-3 8 2 6-1 7 5l-1 9-7 9H21l-6-7L6 25q-2-5 3-6 2 0 5 4z" fill="var(--nh-paint)"/>'
        '<path d="M22 19v7m7-7v8m8-6v7" fill="none"/>'
        '<path data-part="cuff" d="M20 39h17l-2 5H22z" fill="#FFE6AA"/>'
        '</g>'
    ),
    "cursor-type": NhipIcon("Con trỏ nhập chữ", "#82C9F2", "press", 220, "", "#AADDFB",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linejoin="round" stroke-linecap="round">'
        '<path d="M12 4q8-2 12 4 4-6 12-4v5q-8 0-9 5v20q1 5 9 5v5q-8 2-12-4-4 6-12 4v-5q8 0 9-5V14q-1-5-9-5z" fill="var(--nh-paint)"/>'
        '<path data-part="line" d="M18 24h12" fill="none"/>'
        '</g>'
    ),
    "cursor-grab": NhipIcon("Con trỏ kéo thẻ", "#FFC16B", "press", 220, "", "#FFD29A",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linejoin="round" stroke-linecap="round">'
        '<path d="m9 25-2-9q-1-5 4-5 3 0 4 4l1 4-1-11q0-4 4-4 4 0 4 5v9l1-12q1-4 5-3 3 1 3 5l-1 12 2-9q1-4 5-3 3 2 2 6l-2 13q6-9 9-5 2 2-1 7L36 42H20q-7-4-11-17z" fill="var(--nh-paint)"/>'
        '<g data-part="seam"><path d="M18 32q6-4 13 0" fill="none"/><path d="M19 38h18l-2 6H21z" fill="#FFF0C6"/></g>'
        '</g>'
    ),
    "cursor": NhipIcon("Con trỏ Nhịp", "#FFCB5C", "press", 260, "", "#FFDD94",
        '<g stroke="#202B49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="m5 4 32 19-14 3-8 15z" fill="var(--nh-paint)"/>'
        '<path d="m10 10 12 12" fill="none"/>'
        '<g data-part="chime" fill="#FF998E">'
        '<path d="M32 5v7m6-5 3-3m-3 10h6" fill="none"/>'
        '</g>'
        '</g>'
    ),
}


NHIP_ALIASES = {
    "calendar2-check": "calendar",
    "cash-coin": "finance",
    "chat-dots-fill": "chat",
    "chat-heart": "chat",
    "door-open": "login",
    "flag-fill": "pin",
    "hourglass-top": "clock",
    "lightbulb": "help",
    "list-task": "check",
    "music-note-beamed": "note",
    "person-check": "member",
    "person-plus": "invite",
    "shield-check": "security",
    "shield-lock-fill": "security",
    "stars": "star",
    "tree": "layers",
    "x-circle": "reject",
    "cpu": "database",
    "check2-circle": "approve",
    "activity": "loading",
    "alarm": "clock",
    "alert": "error",
    "arrow-clockwise": "refresh",
    "arrow-left-right": "history",
    "arrow-repeat": "refresh",
    "arrow-right-circle": "external",
    "arrow-up": "upload",
    "award-fill": "award",
    "bar-chart-fill": "chart",
    "bar-chart-line": "chart",
    "box-arrow-up-right": "external",
    "broadcast": "megaphone",
    "building": "users",
    "bullseye": "star",
    "calendar-heart": "calendar",
    "calendar-week": "calendar",
    "calendar-x": "calendar",
    "calendar2-event": "calendar",
    "calendar2-heart-fill": "calendar",
    "camera-reels": "camera",
    "card-text": "file",
    "cash-stack": "finance",
    "chat-heart-fill": "chat",
    "chat-left-text": "chat",
    "chat-plus": "chat",
    "chat-quote": "chat",
    "chat-square-heart": "chat",
    "chat-square-lock": "lock",
    "check-circle": "approve",
    "check-circle-fill": "approve",
    "check-square-fill": "approve",
    "check2": "approve",
    "check2-all": "approve",
    "clipboard": "check",
    "clipboard-check": "check",
    "clipboard-data": "chart",
    "clipboard-list": "check",
    "clipboard2-check": "check",
    "clipboard2-pulse": "chart",
    "clock-history": "history",
    "close": "x",
    "cloud-upload": "upload",
    "collection": "board",
    "collection-play": "playlist",
    "compass-fill": "compass",
    "credit-card": "payment",
    "cup-hot": "info",
    "diagram-3": "users",
    "disc-fill": "record",
    "emoji-frown": "error",
    "envelope": "mail",
    "envelope-check": "mail",
    "envelope-paper": "mail",
    "envelope-paper-heart": "mail",
    "exclamation-circle": "error",
    "exclamation-octagon": "error",
    "exclamation-triangle-fill": "error",
    "eye-fill": "eye",
    "eye-slash": "hide",
    "facebook": "globe",
    "file-earmark-lock": "lock",
    "file-earmark-person": "profile",
    "file-earmark-plus": "add",
    "file-earmark-ruled": "file",
    "file-lock2": "lock",
    "file-text": "file",
    "fire": "star",
    "flag": "pin",
    "folder-lock": "folder",
    "folder2-open": "folder",
    "funnel": "filter",
    "gear": "settings",
    "globe-asia-australia": "globe",
    "hand-index": "chat",
    "hand-thumbs-up": "approve",
    "hdd-rack-fill": "database",
    "headphones": "music",
    "hourglass-bottom": "clock",
    "hourglass-split": "clock",
    "inbox": "mail",
    "inbox-fill": "mail",
    "incognito": "security",
    "info-circle-fill": "info",
    "journal-bookmark-fill": "bookmark",
    "journal-check": "check",
    "key-fill": "key",
    "lightbulb-fill": "help",
    "magic": "spark",
    "map-pin": "location",
    "megaphone-fill": "megaphone",
    "message": "chat",
    "mortarboard": "training",
    "music-note-list": "playlist",
    "paperclip": "attach",
    "patch-check": "approve",
    "pencil-square": "edit",
    "people": "users",
    "people-fill": "users",
    "person-check-fill": "member",
    "person-exclamation": "error",
    "person-fill": "profile",
    "person-lines-fill": "profile",
    "person-lock": "security",
    "person-up": "invite",
    "person-vcard": "profile",
    "person-vcard-fill": "profile",
    "person-video3": "camera",
    "person-workspace": "users",
    "phone-vibrate": "tempo",
    "pie-chart": "chart",
    "play-circle-fill": "play",
    "play-fill": "play",
    "plus": "add",
    "receipt": "payment",
    "repeat": "refresh",
    "robot": "spark",
    "rocket-takeoff": "rocket",
    "send-check": "send",
    "send-plus": "send",
    "shield": "security",
    "shield-lock": "security",
    "shield-x": "security",
    "slash-circle": "reject",
    "sliders2-vertical": "sliders",
    "sparkles": "spark",
    "stamp": "scan",
    "tags": "note",
    "terminal": "training",
    "ticket-perforated": "ticket",
    "trash": "delete",
    "trophy": "award",
    "trophy-fill": "award",
    "unlock-fill": "unlock",
    "user": "profile",
    "vinyl-fill": "record",
    "wallet": "finance",
    "wallet2": "finance",
    "x-lg": "x",
    "x-octagon-fill": "error",
}
