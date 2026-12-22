"""
Các filter dùng chung cho giao diện.

Đặt trong app events nhưng dùng được ở mọi template, chỉ cần {% load ui %}.
"""
import re
from urllib.parse import quote

from django import template
from django.utils.html import escape, format_html, format_html_join
from django.utils.safestring import mark_safe

from core import once
from core.icons import resolve_icon_key
from core.nhip_icons import MASCOT, NHIP_ALIASES, NHIP_ICONS

register = template.Library()

_ICON_SIZES = {"sm", "md", "lg", "xl"}


# Business-rule references identify internal checks in logs and API responses.
_RULE_REFERENCE = re.compile(
    r" \(`?(?:INV|SEC|CM|CF|INT|PA|BE|ERR|MIG|DB)-[0-9]{2}`?\)"
)


@register.filter
def user_notice(value):
    """Format a system notice for display while preserving the business reason."""
    return _RULE_REFERENCE.sub("", str(value)).replace("Hard Read-Only", "chỉ đọc")


def _ink_gradient(color):
    return format_html(
        '<linearGradient id="nh-ink-{}" x1="8%" y1="0%" x2="70%" y2="100%">'
        '<stop offset="0" stop-color="color-mix(in srgb, {} 82%, white)"/>'
        '<stop offset=".34" stop-color="{}"/><stop offset=".71" stop-color="{}"/>'
        '<stop offset="1" stop-color="color-mix(in srgb, {} 83%, #344467)"/>'
        '</linearGradient>', color[1:], color, color, color, color,
    )


@register.simple_tag
def nhip_ink_palette():
    colors = sorted({icon.dark for icon in NHIP_ICONS.values()})
    gradients = format_html_join("", "{}", ((_ink_gradient(color),) for color in colors))
    return format_html(
        '<svg width="0" height="0" aria-hidden="true" focusable="false" '
        'style="position:absolute;pointer-events:none"><defs>{}</defs></svg>', gradients,
    )


@register.simple_tag
def nhip_icon(name: str, size: str = "md", css_class: str = "", label: str = ""):
    mascot = name == "mascot"
    spec = NHIP_ICONS["record" if mascot else name]
    size = size if size in _ICON_SIZES or size == "quick" else "md"
    attrs = format_html('role="img" aria-label="{}"', escape(label)) if label else mark_safe('aria-hidden="true"')
    return format_html(
        '<svg class="kmg-icon kmg-icon-{} nhip-icon {}" viewBox="0 0 48 48" '
        'data-nhip-icon="{}" data-nhip-trigger="{}" data-nhip-duration="{}" data-nhip-cue="{}" '
        'style="--nh-light:{};--nh-dark:{};--nh-ink:url(#nh-ink-{}) {}" stroke="#202b49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" {}>{}</svg>',
        size, escape(css_class), name, spec.trigger, spec.duration, spec.cue, spec.accent, spec.dark, spec.dark[1:], spec.dark, attrs, mark_safe(MASCOT if mascot else spec.art),
    )


@register.simple_tag
def kmg_icon(name: str, size: str = "md", css_class: str = "", label: str = ""):
    """Resolve legacy template names and category identifiers from the database."""
    key = str(name or "").removeprefix("bi-")
    key = NHIP_ALIASES.get(key, key)
    if key not in NHIP_ICONS:
        legacy = resolve_icon_key(name)
        key = NHIP_ALIASES.get(legacy, legacy)
    return nhip_icon(key if key in NHIP_ICONS else "info", size, css_class, label)


@register.simple_tag
def nhip_background(name, theme):
    """Use the same drawings in admin controls implemented as CSS backgrounds."""
    icon = NHIP_ICONS[name]
    color = icon.dark if theme == "dark" else icon.accent
    fill = f"url(#nh-ink-{color[1:]}) {color}" if theme == "dark" else color
    body = icon.art.replace("var(--nh-paint)", fill)
    if theme == "dark":
        body = f"<defs>{_ink_gradient(color)}</defs>{body}"
    size = 'width="32" height="32" ' if name == "cursor" or name.startswith("cursor-") else ""
    svg = f'<svg {size}xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">{body}</svg>'
    return "data:image/svg+xml," + quote(svg, safe="")


@register.simple_tag
def once_token():
    """Ô ẩn chứa mã dùng-một-lần, chống gửi trùng form (xem core/once.py)."""
    return format_html('<input type="hidden" name="{}" value="{}">',
                       once.FIELD, once.new_token())


# Ảnh bìa mặc định - TÊN PHẢI KHỚP FILE CÓ THẬT trong static/img/.
# Trước đây filter trả về số 1..4 và template ghép thành "cover-1.jpg"…
# nhưng trong static/img/ không hề có file nào tên như vậy, nên mọi sự kiện
# chưa upload ảnh đều hiện ảnh vỡ.
DEFAULT_COVERS = (
    "img/scene-sunset.jpg",
    "img/scene-dawn.jpg",
    "img/scene-2.jpg",
    "img/scene-3.jpg",
    "img/scene-4.jpg",
)


@register.filter
def default_cover(event):
    """
    Chọn ảnh bìa mặc định cho sự kiện chưa upload ảnh.

    Trả về ĐƯỜNG DẪN ĐẦY ĐỦ trong static (vd "img/scene-2.jpg") để template
    gọi thẳng {% static path %}. Không ghép chuỗi kiểu {% static 'img/' %} +
    tên file: khi deploy (ManifestStaticFilesStorage) 'img/' không có trong
    manifest nên sẽ ném ValueError làm sập trang.

    Chia lấy dư theo id để mỗi sự kiện có một ảnh cố định, không đổi mỗi
    lần tải trang. Ảnh nằm trong static/ nên không bị mất khi deploy lại.
    """
    return DEFAULT_COVERS[(event.pk or 0) % len(DEFAULT_COVERS)]


@register.filter
def initials(user):
    """Lấy 2 chữ cái đầu của họ tên, dùng làm avatar khi chưa có ảnh."""
    name = (getattr(user, "full_name", "") or getattr(user, "username", "")).strip()
    if not name:
        return "?"
    parts = name.split()
    if len(parts) == 1:
        return parts[0][:2].upper()
    # Tiếng Việt viết họ trước tên sau, nên lấy chữ đầu của TÊN cho dễ nhận
    return (parts[-1][:1] + parts[0][:1]).upper()


@register.filter
def vnd(value):
    """
    Định dạng tiền Việt: 1400000 -> 1.400.000

    Python format dùng dấu phẩy nên phải đổi sang dấu chấm cho đúng kiểu VN.
    """
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return value


@register.filter
def khoang(value, now=None):
    """
    Khoảng cách từ bây giờ tới `value` (hoặc ngược lại) bằng tiếng Việt, gọn:
    "5 phút", "3 giờ", "2 ngày", "1 tuần 6 ngày".

    Filter timesince/timeuntil có sẵn của Django dịch tiếng Việt chưa trọn
    ("1 week, 6 days"), nên tự viết.
    """
    from django.utils import timezone
    if not value:
        return ""
    seconds = abs(int((value - (now or timezone.now())).total_seconds()))
    minutes, hours, days = seconds // 60, seconds // 3600, seconds // 86400
    if days >= 7:
        weeks, rest = divmod(days, 7)
        return f"{weeks} tuần" + (f" {rest} ngày" if rest else "")
    if days:
        rest = hours - days * 24
        return f"{days} ngày" + (f" {rest} giờ" if rest and days < 3 else "")
    if hours:
        return f"{hours} giờ"
    if minutes:
        return f"{minutes} phút"
    return "vài giây"
