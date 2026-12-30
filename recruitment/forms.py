from django import forms

from organizing.models import Department

from .models import Application, ApplicationStatus, RecruitmentRound

CTRL = {"class": "form-control"}
DT = {"class": "form-control", "type": "datetime-local"}
DT_FMT = "%Y-%m-%dT%H:%M"


class ApplicationForm(forms.ModelForm):
    """Đơn ứng tuyển. Chỉ hiện các Ban đang nhận đơn trong đợt."""

    class Meta:
        model = Application
        fields = ("department", "second_department", "strengths", "level", "portfolio_url", "motivation")
        widgets = {
            "department": forms.RadioSelect,
            "second_department": forms.Select(attrs={"class": "form-select"}),
            "strengths": forms.TextInput(attrs=CTRL),
            "level": forms.Select(attrs={"class": "form-select"}),
            "portfolio_url": forms.URLInput(attrs={**CTRL, "placeholder": "https://"}),
            "motivation": forms.Textarea(attrs={**CTRL, "rows": 4, "maxlength": 1000}),
        }

    def __init__(self, *args, rnd: RecruitmentRound, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["department"].queryset = rnd.open_departments()
        self.fields["department"].required = True
        self.fields["department"].empty_label = None
        self.fields["second_department"].queryset = rnd.open_departments()
        self.fields["second_department"].empty_label = "Không có nguyện vọng 2"
        self.fields["second_department"].required = False

    def clean(self):
        du_lieu = super().clean()
        if du_lieu.get("department") and du_lieu.get("department") == du_lieu.get("second_department"):
            self.add_error("second_department", "Nguyện vọng 2 phải khác nguyện vọng 1.")
        return du_lieu


class SupplementForm(forms.ModelForm):
    """Ứng viên sửa lại phần được yêu cầu bổ sung."""

    class Meta:
        model = Application
        fields = ("strengths", "portfolio_url", "motivation")
        widgets = {k: ApplicationForm.Meta.widgets[k] for k in ("strengths", "portfolio_url", "motivation")}


class ReviewForm(forms.Form):
    """Ban chủ nhiệm / Trưởng ban chuyển trạng thái đơn."""

    status = forms.ChoiceField(label="Quyết định",
                               widget=forms.Select(attrs={"class": "form-select"}))
    departments = forms.ModelMultipleChoiceField(
        label="Nhận vào Ban", queryset=None, required=False, widget=forms.CheckboxSelectMultiple)
    special_reason = forms.CharField(
        label="Lý do đặc cách (nhận khi chưa có phiếu chấm)", max_length=200, required=False,
        widget=forms.TextInput(attrs=CTRL))
    interview_at = forms.DateTimeField(
        label="Lịch casting / phỏng vấn", required=False,
        input_formats=[DT_FMT], widget=forms.DateTimeInput(attrs=DT, format=DT_FMT))
    note = forms.CharField(label="Lời nhắn cho ứng viên", max_length=255, required=False,
                           widget=forms.TextInput(attrs={**CTRL, "placeholder":
                               "Vd: Mang theo đàn, casting tại phòng sinh hoạt CLB"}))

    def __init__(self, *args, app: Application, reviewer, **kwargs):
        """Chỉ cho chọn bước tiếp theo hợp lệ của đơn; ô lý do đặc cách và ô chọn Ban chỉ hiện khi cần dùng."""
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = app.next_statuses()
        da_chon = [d.pk for d in app.choices_made]
        if not app.interview_at or app.current_scores.exists():
            del self.fields["special_reason"]
        if len(da_chon) < 2 or not reviewer.manages_recruitment:
            del self.fields["departments"]
        else:
            self.fields["departments"].queryset = Department.objects.filter(pk__in=da_chon)
            self.fields["departments"].initial = da_chon[:1]
        if app.interview_at:
            self.fields["interview_at"].initial = app.interview_at

    def clean(self):
        du_lieu = super().clean()
        if (du_lieu.get("status") == ApplicationStatus.INTERVIEW
                and not du_lieu.get("interview_at")):
            self.add_error("interview_at", "Chọn lịch casting / phỏng vấn.")
        return du_lieu


class RoundForm(forms.ModelForm):
    """Biểu mẫu mở hoặc sửa đợt tuyển, có kiểm tra ngày mở và ngày đóng."""
    class Meta:
        model = RecruitmentRound
        fields = ("name", "opens_at", "closes_at", "departments", "description")
        widgets = {
            "name": forms.TextInput(attrs={**CTRL, "placeholder": "Ví dụ tuyển thành viên mới, học kỳ 1 năm 2026-2027"}),
            "opens_at": forms.DateTimeInput(attrs=DT, format=DT_FMT),
            "closes_at": forms.DateTimeInput(attrs=DT, format=DT_FMT),
            "departments": forms.CheckboxSelectMultiple,
            "description": forms.Textarea(attrs={**CTRL, "rows": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["departments"].queryset = Department.objects.active()

    def clean(self):
        du_lieu = super().clean()
        if du_lieu.get("opens_at") and du_lieu.get("closes_at") and \
                du_lieu["closes_at"] <= du_lieu["opens_at"]:
            self.add_error("closes_at", "Hạn nộp đơn phải sau thời điểm mở.")
        return du_lieu
