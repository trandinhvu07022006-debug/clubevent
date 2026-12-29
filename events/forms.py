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
        for name, default in (("max_tickets_per_user", settings.MAX_TICKETS_PER_USER_PER_EVENT),
                              ("payment_hold_minutes", settings.PAYMENT_HOLD_MINUTES)):
            self.fields[name].widget.attrs["placeholder"] = f"Mặc định {default}"

    def clean_cover(self):
        cover = self.cleaned_data.get("cover")
        if cover and getattr(cover, "size", 0) > 5 * 1024 * 1024:
            raise forms.ValidationError("Ảnh bìa tối đa 5 MB.")
        return shrink_image(cover, 1600)

    def clean(self):
        """Ràng buộc: hạn đăng ký phải trước giờ diễn ra."""
        data = super().clean()
        starts_at, deadline = data.get("starts_at"), data.get("register_deadline")
        if starts_at and deadline and deadline > starts_at:
            self.add_error("register_deadline",
                           "Hạn đăng ký phải trước thời gian diễn ra sự kiện.")
        # Sức chứa không được nhỏ hơn tổng số vé các loại đã mở
        capacity = data.get("capacity")
        if capacity and self.instance.pk:
            total_quota = sum(t.quota for t in self.instance.ticket_types.all())
            if capacity < total_quota:
                self.add_error("capacity",
                               f"Các loại vé đang chiếm {total_quota} chỗ, sức chứa "
                               f"không được nhỏ hơn số này.")
        # B4 - giờ kết thúc phải sau giờ bắt đầu
        ends_at = data.get("ends_at")
        if starts_at and ends_at and ends_at <= starts_at:
            self.add_error("ends_at", "Giờ kết thúc phải sau giờ bắt đầu.")
        # Chỉ kiểm tra khi tạo mới, để còn sửa được sự kiện cũ
        if starts_at and not self.instance.pk and starts_at < timezone.now():
            self.add_error("starts_at", "Thời gian diễn ra phải ở tương lai.")
        return data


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
        quota = self.cleaned_data["quota"]
        event = self.event or getattr(self.instance, "event", None)
        if event:
            others = event.ticket_types.exclude(pk=self.instance.pk or 0)
            used = sum(t.quota for t in others)
            if used + quota > event.capacity:
                raise forms.ValidationError(
                    f"Vượt sức chứa sự kiện ({event.capacity}). "
                    f"Các loại vé khác đã chiếm {used}, còn lại {event.capacity - used}."
                )
        return quota
