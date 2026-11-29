# KMG Soft Icons 1.0

Bộ biểu tượng SVG nội bộ đồng bộ với tinh thần nhẹ nhàng, nghệ thuật và thân thiện của **CLB Guitar KMG**.

## 1. Thông số kỹ thuật
- Khung chuẩn: `viewBox="0 0 24 24"`.
- Độ dày nét (`stroke-width`): `1.65px` ở kích thước mặc định (`1.45px` với `xl`, `1.7px` với `sm`).
- Đầu nét & góc nối: `stroke-linecap="round"`, `stroke-linejoin="round"`.
- Màu sắc: `stroke="currentColor"`, `fill="none"` -> tự động thích ứng Light / Dark Mode và trạng thái `.active` trong sidebar/button.
- Nguồn chuẩn duy nhất (Single Source of Truth): `core/icons.py` (`KMG_SOFT_ICONS`) + template tag `{% kmg_icon "tên" %}` (`events/templatetags/ui.py`) + partial `templates/components/icon.html`.

## 2. Cách sử dụng trong Django Template
```django
{% load ui %}
{% kmg_icon "guitar" "md" "me-1" %}
```
Hoặc dùng qua component:
```django
{% include "components/icon.html" with name="sparkles" size="sm" css_class="me-1" %}
```

## 3. Lộ trình chuyển đổi (`D-02` — Đã phê duyệt 2026-11-29)
- **Single Source of Truth:** 47 biểu tượng SVG nét mềm trong `core/icons.py` (`KMG_SOFT_ICONS`) được đồng bộ xuất ra `static/icons/kmg/<key>.svg` và hỗ trợ ánh xạ tương thích ngược `BI_TO_KMG_ICON`.
- **Trang đối chiếu:** `/dev/design-system/` hiển thị toàn bộ 47 biểu tượng ở cả 2 chế độ Sáng/Tối.
- **Triển khai toàn hệ thống:** Sau khi Chủ dự án phê duyệt `D-02` (2026-11-29), đã chuyển đổi các thanh điều hướng (`base.html`, `public_nav.html`), widget chat (`floating_chat.html`), `empty_state.html` và 401 biểu tượng tĩnh trên 71 template sang `{% kmg_icon %}` mà không thay đổi bất kỳ selector JS nào.
