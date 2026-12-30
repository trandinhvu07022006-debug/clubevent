"""Form cho M2 - Sự kiện."""
from django import forms
from django.conf import settings
from django.utils import timezone

from accounts.selectors import club_members
from core.images import shrink_image

from .models import Event, EventStaff, TicketType

CTRL = {"class": "form-control"}
DT = {"class": "form-control", "type": "datetime-local"}


class EventForm(forms.ModelForm):
    """F2.1 - Tạo/sửa sự kiện."""

    class Meta:
        model = Event
        fields = ("name", "category", "description", "location", "starts_at",
                  "ends_at", "register_deadline", "capacity", "budget", "cover",
                  "max_tickets_per_user", "payment_hold_minutes", "require_id_check")
        widgets = {
            "name": forms.TextInput(attrs=CTRL),
            "category": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(attrs={**CTRL, "rows": 4}),
            "location": forms.TextInput(attrs=CTRL),
            "starts_at": forms.DateTimeInput(attrs=DT, format="%Y-%m-%dT%H:%M"),
            "ends_at": forms.DateTimeInput(attrs=DT, format="%Y-%m-%dT%H:%M"),
            "register_deadline": forms.DateTimeInput(attrs=DT, format="%Y-%m-%dT%H:%M"),
            "capacity": forms.NumberInput(attrs={**CTRL, "min": 1}),
            "budget": forms.NumberInput(attrs={**CTRL, "min": 0, "step": 10000}),
            "max_tickets_per_user": forms.NumberInput(attrs={**CTRL, "min": 1, "max": 20}),
            "payment_hold_minutes": forms.NumberInput(attrs={**CTRL, "min": 5, "max": 1440}),
            "cover": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "require_id_check": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, departments=(), **kwargs):
        """`departments`: các Ban người tạo được lập sự kiện; chỉ hỏi khi có từ hai Ban."""
        super().__init__(*args, **kwargs)
        if len(departments) > 1:
            self.fields["lead_department"] = forms.ModelChoiceField(
                label="Ban chủ trì", empty_label=None, widget=forms.Select(attrs={"class": "form-select"}),
                queryset=type(departments[0]).objects.filter(pk__in=[d.pk for d in departments]))
        for ten, mac_dinh in (("max_tickets_per_user", settings.MAX_TICKETS_PER_USER_PER_EVENT),
                              ("payment_hold_minutes", settings.PAYMENT_HOLD_MINUTES)):
            self.fields[ten].widget.attrs["placeholder"] = f"Mặc định {mac_dinh}"

    def clean_cover(self):
        anh_bia = self.cleaned_data.get("cover")
        if anh_bia and getattr(anh_bia, "size", 0) > 5 * 1024 * 1024:
            raise forms.ValidationError("Ảnh bìa tối đa 5 MB.")
        return shrink_image(anh_bia, 1600)

    def clean(self):
        """Ràng buộc: hạn đăng ký phải trước giờ diễn ra."""
        du_lieu = super().clean()
        bat_dau_luc, han_chot = du_lieu.get("starts_at"), du_lieu.get("register_deadline")
        if bat_dau_luc and han_chot and han_chot > bat_dau_luc:
            self.add_error("register_deadline",
                           "Hạn đăng ký phải trước thời gian diễn ra sự kiện.")
        # Sức chứa không được nhỏ hơn tổng số vé các loại đã mở
        suc_chua = du_lieu.get("capacity")
        if suc_chua and self.instance.pk:
            tong_so_cho = sum(t.quota for t in self.instance.ticket_types.all())
            if suc_chua < tong_so_cho:
                self.add_error("capacity",
                               f"Các loại vé đang chiếm {tong_so_cho} chỗ, sức chứa "
                               f"không được nhỏ hơn số này.")
        # B4 - giờ kết thúc phải sau giờ bắt đầu
        ket_thuc_luc = du_lieu.get("ends_at")
        if bat_dau_luc and ket_thuc_luc and ket_thuc_luc <= bat_dau_luc:
            self.add_error("ends_at", "Giờ kết thúc phải sau giờ bắt đầu.")
        # Chỉ kiểm tra khi tạo mới, để còn sửa được sự kiện cũ
        if bat_dau_luc and not self.instance.pk and bat_dau_luc < timezone.now():
            self.add_error("starts_at", "Thời gian diễn ra phải ở tương lai.")
        return du_lieu


class EventStaffForm(forms.ModelForm):
    """Phân công một thành viên vào một nhiệm vụ của sự kiện."""

    class Meta:
        model = EventStaff
        fields = ("user", "duty")
        widgets = {"user": forms.Select(attrs={"class": "form-select"}),
                   "duty": forms.Select(attrs={"class": "form-select"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = club_members().order_by("full_name", "username")
        self.fields["user"].label_from_instance = lambda u: u.full_name or u.username


class TicketTypeForm(forms.ModelForm):
    """F2.2 - Loại vé. Giá 0 là vé miễn phí."""

    class Meta:
        model = TicketType
        fields = ("name", "price", "quota")
        widgets = {
            "name": forms.TextInput(attrs=CTRL),
            "price": forms.NumberInput(attrs={**CTRL, "min": 0, "step": 1000}),
            "quota": forms.NumberInput(attrs={**CTRL, "min": 1}),
        }

    def __init__(self, *args, event=None, **kwargs):
        self.event = event
        super().__init__(*args, **kwargs)

    def clean_quota(self):
        """Tổng số vé các loại không được vượt sức chứa sự kiện."""
        han_muc = self.cleaned_data["quota"]
        su_kien = self.event or getattr(self.instance, "event", None)
        if su_kien:
            nguoi_khac = su_kien.ticket_types.exclude(pk=self.instance.pk or 0)
            da_dung = sum(t.quota for t in nguoi_khac)
            if da_dung + han_muc > su_kien.capacity:
                raise forms.ValidationError(
                    f"Vượt sức chứa sự kiện ({su_kien.capacity}). "
                    f"Các loại vé khác đã chiếm {da_dung}, còn lại {su_kien.capacity - da_dung}."
                )
        return han_muc
