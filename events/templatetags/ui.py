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
    ds_mau = sorted({bieu_tuong.dark for bieu_tuong in NHIP_ICONS.values()})
    ds_dai_mau = format_html_join("", "{}", ((_ink_gradient(mau),) for mau in ds_mau))
    return format_html(
        '<svg width="0" height="0" aria-hidden="true" focusable="false" '
        'style="position:absolute;pointer-events:none"><defs>{}</defs></svg>', ds_dai_mau,
    )


@register.simple_tag
def nhip_icon(name: str, size: str = "md", css_class: str = "", label: str = ""):
    linh_vat = name == "mascot"
    dac_ta = NHIP_ICONS["record" if linh_vat else name]
    size = size if size in _ICON_SIZES or size == "quick" else "md"
    thuoc_tinh = format_html('role="img" aria-label="{}"', escape(label)) if label else mark_safe('aria-hidden="true"')
    return format_html(
        '<svg class="kmg-icon kmg-icon-{} nhip-icon {}" viewBox="0 0 48 48" '
        'data-nhip-icon="{}" data-nhip-trigger="{}" data-nhip-duration="{}" data-nhip-cue="{}" '
        'style="--nh-light:{};--nh-dark:{};--nh-ink:url(#nh-ink-{}) {}" stroke="#202b49" stroke-width="2.35" stroke-linecap="round" stroke-linejoin="round" {}>{}</svg>',
        size, escape(css_class), name, dac_ta.trigger, dac_ta.duration, dac_ta.cue, dac_ta.accent, dac_ta.dark, dac_ta.dark[1:], dac_ta.dark, thuoc_tinh, mark_safe(MASCOT if linh_vat else dac_ta.art),
    )


@register.simple_tag
def kmg_icon(name: str, size: str = "md", css_class: str = "", label: str = ""):
    """Resolve legacy template names and category identifiers from the database."""
    khoa = str(name or "").removeprefix("bi-")
    khoa = NHIP_ALIASES.get(khoa, khoa)
    if khoa not in NHIP_ICONS:
        du_lieu_cu = resolve_icon_key(name)
        khoa = NHIP_ALIASES.get(du_lieu_cu, du_lieu_cu)
    return nhip_icon(khoa if khoa in NHIP_ICONS else "info", size, css_class, label)


@register.simple_tag
def nhip_background(name, theme):
    """Use the same drawings in admin controls implemented as CSS backgrounds."""
    bieu_tuong = NHIP_ICONS[name]
    mau = bieu_tuong.dark if theme == "dark" else bieu_tuong.accent
    mau_to = f"url(#nh-ink-{mau[1:]}) {mau}" if theme == "dark" else mau
    noi_dung_gui = bieu_tuong.art.replace("var(--nh-paint)", mau_to)
    if theme == "dark":
        noi_dung_gui = f"<defs>{_ink_gradient(mau)}</defs>{noi_dung_gui}"
    kich_thuoc = 'width="32" height="32" ' if name == "cursor" or name.startswith("cursor-") else ""
    svg = f'<svg {kich_thuoc}xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">{noi_dung_gui}</svg>'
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
    ten = (getattr(user, "full_name", "") or getattr(user, "username", "")).strip()
    if not ten:
        return "?"
    ds_phan = ten.split()
    if len(ds_phan) == 1:
        return ds_phan[0][:2].upper()
    # Tiếng Việt viết họ trước tên sau, nên lấy chữ đầu của TÊN cho dễ nhận
    return (ds_phan[-1][:1] + ds_phan[0][:1]).upper()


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
    so_giay = abs(int((value - (now or timezone.now())).total_seconds()))
    so_phut, so_gio, so_ngay = so_giay // 60, so_giay // 3600, so_giay // 86400
    if so_ngay >= 7:
        ds_tuan, phan_con_lai = divmod(so_ngay, 7)
        return f"{ds_tuan} tuần" + (f" {phan_con_lai} ngày" if phan_con_lai else "")
    if so_ngay:
        phan_con_lai = so_gio - so_ngay * 24
        return f"{so_ngay} ngày" + (f" {phan_con_lai} giờ" if phan_con_lai and so_ngay < 3 else "")
    if so_gio:
        return f"{so_gio} giờ"
    if so_phut:
        return f"{so_phut} phút"
    return "vài giây"
