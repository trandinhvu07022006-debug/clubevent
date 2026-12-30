"""Form cho M1 - Đăng ký Email/SĐT + OTP, Đăng nhập Đa định danh, Hồ sơ & Quyền riêng tư."""
from __future__ import annotations

import re
import secrets

from django import forms
from django.conf import settings
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    UserCreationForm,
)
from django.contrib.auth.validators import UnicodeUsernameValidator

from core.images import shrink_image

from .models import (
    AccountStatus,
    Affiliation,
    OtpChannel,
    Role,
    User,
    UserProfile,
    canonical_email,
    is_valid_phone_number,
    normalize_phone_number,
)
from .services import find_user_by_login_identifier
from .sms import sms_available

CTRL = {"class": "form-control"}
SEL = {"class": "form-select"}
CHK = {"class": "form-check-input"}

AVATAR_MAX_BYTES = 2 * 1024 * 1024
_USERNAME_VALIDATOR = UnicodeUsernameValidator()


def _generate_unique_username(email: str = "", phone: str = "") -> str:
    """Tự động sinh username sạch và không trùng khi người dùng chỉ nhập Email hoặc SĐT."""
    goc = ""
    if email and "@" in email:
        goc = re.sub(r"[^a-z0-9_]", "", email.split("@", 1)[0].lower())[:20]
    if len(goc) < 3 and phone:
        chuan_hoa = normalize_phone_number(phone) or ""
        chu_so = "".join(ch for ch in chuan_hoa if ch.isdigit())
        if len(chu_so) >= 6:
            goc = f"kmg_{chu_so[-6:]}"
    if len(goc) < 3:
        goc = "kmg_member"

    ung_vien = goc
    for _ in range(25):
        if not User.objects.filter(username__iexact=ung_vien).exists():
            return ung_vien
        ung_vien = f"{goc}_{secrets.randbelow(9000) + 1000}"
    return f"{goc}_{secrets.token_hex(3)}"


class AffiliationMixin:
    """
    Quy tắc chung cho form đăng ký và hồ sơ:
      - Sinh viên Học viện: BẮT BUỘC MSSV (để BTC đối chiếu, để ứng tuyển).
      - Sinh viên trường khác / không phải sinh viên: MSSV bỏ trống được,
        "Trường / đơn vị" không bắt buộc. Họ vẫn đặt vé xem show bình thường.
    MSSV để trống lưu NULL (không phải ""), vì cột unique chỉ cho 1 chuỗi rỗng.
    """

    def clean_mssv(self):
        mssv = (self.cleaned_data.get("mssv") or "").strip().upper()
        if not mssv:
            return None
        da_chiem = User.objects.filter(mssv__iexact=mssv)
        if self.instance.pk:
            da_chiem = da_chiem.exclude(pk=self.instance.pk)
        if da_chiem.exists():
            raise forms.ValidationError("MSSV này đã được đăng ký.")
        return mssv

    def clean(self):
        du_lieu = super().clean()
        if du_lieu.get("affiliation") == Affiliation.KMA:
            if not du_lieu.get("mssv") and "mssv" not in self.errors:
                self.add_error("mssv", "Sinh viên Học viện vui lòng nhập MSSV.")
        else:
            du_lieu["mssv"] = None
        du_lieu["school"] = (du_lieu.get("school") or "").strip()
        return du_lieu


def validate_demo_email(email):
    """Chặn địa chỉ thật khi chạy bản trình diễn: chỉ nhận ten@example.invalid hoặc email đã được duyệt trước.
    Ở chế độ email công khai thì chuyển sang bộ kiểm tra địa chỉ của phần gửi thư công khai.
    """
    if getattr(settings, "KMG_EMAIL_MODE", "") == "public":
        from deployment.access_c.public_mail import validate_address
        return validate_address(email)
    if not getattr(settings, "KMG_DEMO_EMAIL_ONLY", False):
        return
    dia_chi = email.strip().casefold()
    if re.fullmatch(r"[a-z0-9._+-]{1,64}@example\.invalid", dia_chi):
        return
    da_duyet = getattr(settings, "KMG_APPROVED_RECIPIENTS", ())
    if dia_chi not in da_duyet:
        goi_y = " hoặc email đã được duyệt" if da_duyet else ""
        raise forms.ValidationError(f"Vui lòng dùng địa chỉ dạng ten@example.invalid{goi_y}.")


class RegisterForm(AffiliationMixin, UserCreationForm):
    """
    F1.1 - Đăng ký tài khoản qua Email HOẶC Số điện thoại (SĐT):
    - Bắt buộc có ít nhất 1 trong 2: `email` hoặc `phone`.
    - `username` và `mssv` là tuỳ chọn (nếu để trống `username` hệ thống tự tạo; nếu nhập `mssv` vẫn kiểm tra chống trùng).
    - Sau khi đăng ký xong (kể cả sau khi xác minh OTP), tài khoản mặc định là Khách (`GUEST`).
    """

    OTP_CHANNEL_CHOICES = (
        ("AUTO", "Tự động theo Email / SĐT đã nhập"),
        (OtpChannel.EMAIL, "Nhận mã OTP qua Email"),
        (OtpChannel.SMS, "Nhận mã OTP qua Tin nhắn SMS (SĐT)"),
    )

    affiliation = forms.ChoiceField(
        label="Bạn là",
        choices=Affiliation.choices,
        required=False,
        widget=forms.RadioSelect,
    )
    full_name = forms.CharField(
        label="Họ và tên",
        max_length=120,
        widget=forms.TextInput(attrs={**CTRL, "placeholder": "Ví dụ: Nguyễn Minh Khôi", "autocomplete": "name"}),
    )
    email = forms.EmailField(
        label="Email",
        required=False,
        widget=forms.EmailInput(
            attrs={**CTRL, "placeholder": "tenban@example.com", "autocomplete": "email"}
        ),
    )
    phone = forms.CharField(
        label="Số điện thoại",
        max_length=20,
        required=False,
        widget=forms.TextInput(
            attrs={**CTRL, "placeholder": "0901234567", "autocomplete": "tel"}
        ),
    )
    otp_channel = forms.ChoiceField(
        label="Phương thức xác minh OTP",
        choices=OTP_CHANNEL_CHOICES,
        required=False,
        initial="AUTO",
        widget=forms.Select(attrs=SEL),
    )
    username = forms.CharField(
        label="Tên đăng nhập",
        max_length=150,
        required=False,
        validators=[_USERNAME_VALIDATOR],
        help_text="Bỏ trống thì đăng nhập bằng email.",
        widget=forms.TextInput(
            attrs={**CTRL, "placeholder": "Bỏ trống hệ thống sẽ tự tạo"}
        ),
    )
    mssv = forms.CharField(
        label="MSSV",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={**CTRL, "placeholder": "Ví dụ: AT210099"}),
    )
    school = forms.CharField(
        label="Trường / đơn vị",
        max_length=120,
        required=False,
        help_text="Không bắt buộc.",
        widget=forms.TextInput(attrs={**CTRL, "placeholder": "Vd: Đại học Bách khoa Hà Nội"}),
    )

    class Meta:
        model = User
        fields = ("affiliation", "full_name", "email", "phone", "otp_channel", "username", "mssv", "school")

    def __init__(self, *args, **kwargs):
        """Chuẩn bị biểu mẫu: bỏ kênh SMS khi chưa có nhà cung cấp và sinh mã chống gửi trùng cho lần đăng ký này."""
        super().__init__(*args, **kwargs)
        if getattr(settings, "KMG_EMAIL_MODE", "") == "public":
            from django.core import signing
            import secrets
            self.registration_nonce = signing.dumps(secrets.token_hex(16), salt="register68")
        self.fields["username"].widget.attrs.pop("autofocus", None)
        self.fields["password1"].help_text = "Ít nhất 8 ký tự, không chỉ gồm số và không trùng thông tin của bạn."
        self.fields["password2"].help_text = ""
        if not sms_available():
            self.fields.pop("otp_channel")
            self.fields["email"].required = True
        if getattr(settings, "KMG_DEMO_EMAIL_ONLY", False):
            self.fields.pop("phone")
            self.fields.pop("otp_channel", None)
            self.fields["email"].required = True
            self.fields["email"].widget.attrs["placeholder"] = "Email của bạn" if getattr(settings, "KMG_EMAIL_MODE", "") == "public" else "ten@example.invalid"
            if self.is_bound:
                self.fields["email"].widget.attrs["autofocus"] = True
            self.fields["username"].help_text = "Có thể bỏ trống và đăng nhập bằng email."
        for ten in ("password1", "password2"):
            self.fields[ten].widget.attrs.update(CTRL)

    # Chỉ hỏi họ tên, email và mật khẩu. Thông tin khác do nghiệp vụ cần đến mới phải bổ sung.
    EXTRA = ("affiliation", "mssv", "school", "phone", "otp_channel", "username")

    @property
    def main_fields(self):
        return [self[ten] for ten in self.fields if ten not in self.EXTRA]

    @property
    def extra_fields(self):
        return [self[ten] for ten in self.EXTRA if ten in self.fields and ten != "affiliation"]

    @property
    def extra_open(self):
        return any(ten in self.errors for ten in self.EXTRA) if self.is_bound else False

    def clean_username(self):
        tho = (self.cleaned_data.get("username") or "").strip()
        if not tho:
            return ""
        if User.objects.filter(username__iexact=tho).exists():
            raise forms.ValidationError("Không thể dùng thông tin này. Hãy kiểm tra lại hoặc dùng chức năng khôi phục tài khoản.")
        return tho

    def clean_email(self):
        """Chuẩn hóa email và từ chối địa chỉ đã có người dùng.
        Lời báo lỗi cố ý nói chung chung để không lộ ra email nào đã đăng ký.
        """
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if not email:
            return ""
        validate_demo_email(email)
        if (
            User.objects.filter(normalized_email=email).exists()
            or User.objects.filter(email__iexact=email).exists()
        ):
            raise forms.ValidationError("Không thể dùng thông tin này. Hãy kiểm tra lại hoặc dùng chức năng khôi phục tài khoản.")
        dang_chuan = canonical_email(email)
        if User.objects.filter(email_canonical=dang_chuan).exists():
            raise forms.ValidationError(
                "Không thể dùng thông tin này. Hãy kiểm tra lại hoặc dùng chức năng khôi phục tài khoản."
            )
        return email

    def clean_phone(self):
        so_dien_thoai_tho = (self.cleaned_data.get("phone") or "").strip()
        if not so_dien_thoai_tho:
            return ""
        if not is_valid_phone_number(so_dien_thoai_tho):
            raise forms.ValidationError(
                "Số điện thoại không hợp lệ (ví dụ hợp lệ: 0901234567 hoặc +84901234567)."
            )
        chuan_hoa = normalize_phone_number(so_dien_thoai_tho)
        if chuan_hoa and User.objects.filter(normalized_phone=chuan_hoa).exists():
            raise forms.ValidationError("Không thể dùng thông tin này. Hãy kiểm tra lại hoặc dùng chức năng khôi phục tài khoản.")
        return chuan_hoa or so_dien_thoai_tho

    def clean(self):
        """Kiểm tra chéo: phải có email hoặc số điện thoại, kênh nhận OTP phải khớp với thông tin đã nhập, phiên biểu mẫu còn hạn."""
        du_lieu_hop_le = super().clean()
        email = du_lieu_hop_le.get("email") or ""
        so_dien_thoai = du_lieu_hop_le.get("phone") or ""
        if hasattr(self, "registration_nonce"):
            from django.core import signing
            from django.core.cache import cache
            try:
                khoa = signing.loads(self.data.get("registration_nonce", ""), salt="register68", max_age=1800)
                con_dung_duoc = not self.data.get("contact_website") and cache.add("registration68:" + khoa, 1, 1801)
            except Exception:
                con_dung_duoc = False
            if not con_dung_duoc:
                raise forms.ValidationError("Phiên đăng ký đã hết hạn hoặc biểu mẫu đã gửi. Hãy kiểm tra lại và thử lại.")
        lua_chon_kenh = (du_lieu_hop_le.get("otp_channel") or "AUTO").upper()

        # Chỉ báo lỗi thiếu cả Email & SĐT nếu không phải do bản thân trường email/phone đang sai định dạng
        if not email and not so_dien_thoai and "email" not in self.errors and "phone" not in self.errors:
            raise forms.ValidationError(
                "Vui lòng nhập ít nhất Email hoặc Số điện thoại (SĐT) để đăng ký và nhận mã xác minh OTP."
            )

        if lua_chon_kenh == OtpChannel.EMAIL and not email and "email" not in self.errors:
            self.add_error(
                "otp_channel",
                "Bạn chọn nhận OTP qua Email nhưng chưa nhập địa chỉ Email.",
            )
        elif lua_chon_kenh == OtpChannel.SMS and not so_dien_thoai and "phone" not in self.errors:
            self.add_error(
                "otp_channel",
                "Bạn chọn nhận OTP qua SMS nhưng chưa nhập Số điện thoại.",
            )

        if lua_chon_kenh == OtpChannel.SMS and so_dien_thoai:
            du_lieu_hop_le["resolved_otp_channel"] = OtpChannel.SMS
        elif lua_chon_kenh == OtpChannel.EMAIL and email:
            du_lieu_hop_le["resolved_otp_channel"] = OtpChannel.EMAIL
        elif email:
            du_lieu_hop_le["resolved_otp_channel"] = OtpChannel.EMAIL
        else:
            du_lieu_hop_le["resolved_otp_channel"] = OtpChannel.SMS

        if not du_lieu_hop_le.get("username"):
            da_sinh_ra = _generate_unique_username(email=email, phone=so_dien_thoai)
            du_lieu_hop_le["username"] = da_sinh_ra
            self.instance.username = da_sinh_ra

        return du_lieu_hop_le

    def save(self, commit=True):
        """Lưu tài khoản mới với vai Khách và trạng thái chưa xác minh.
        Muốn thành Thành viên phải qua đợt tuyển, không tự đăng ký được.
        """
        nguoi_dung = super().save(commit=False)
        nguoi_dung.username = self.cleaned_data["username"]
        nguoi_dung.full_name = self.cleaned_data["full_name"].strip()
        nguoi_dung.display_name = nguoi_dung.full_name
        nguoi_dung.affiliation = self.cleaned_data.get("affiliation") or Affiliation.PUBLIC
        nguoi_dung.mssv = self.cleaned_data.get("mssv") or None
        nguoi_dung.school = self.cleaned_data.get("school") or ""
        nguoi_dung.email = self.cleaned_data.get("email") or ""
        nguoi_dung.phone = self.cleaned_data.get("phone") or ""
        # Tự đăng ký online chỉ là KHÁCH (đặt vé được). Lên Thành viên phải qua đợt tuyển
        nguoi_dung.role = Role.GUEST
        nguoi_dung.account_status = AccountStatus.UNVERIFIED
        if commit:
            nguoi_dung.save()
        return nguoi_dung


class LoginForm(AuthenticationForm):
    """F1.2 - Đăng nhập bằng Email, Số điện thoại (SĐT) hoặc Tên đăng nhập. Chặn tài khoản bị khoá."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Email / Số điện thoại / Tên đăng nhập hoặc mật khẩu không chính xác.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email, Số điện thoại hoặc Tên đăng nhập"
        self.fields["username"].widget.attrs.update(
            {**CTRL, "placeholder": "Nhập Email, SĐT hoặc Tên đăng nhập"}
        )
        self.fields["password"].widget.attrs.update(CTRL)

    def clean(self):
        dinh_danh = (self.cleaned_data.get("username") or "").strip()
        if dinh_danh:
            nguoi_khop = find_user_by_login_identifier(dinh_danh)
            if nguoi_khop is not None:
                self.cleaned_data["username"] = nguoi_khop.username
        return super().clean()

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_locked or user.account_status == AccountStatus.LOCKED:
            raise forms.ValidationError(
                "Tài khoản của bạn đã bị khoá. Liên hệ Admin để được mở."
            )


class OTPVerifyForm(forms.Form):
    """Form nhập mã OTP 6 chữ số xác minh qua SMS hoặc Email."""

    code = forms.CharField(
        label="Mã xác minh OTP (6 chữ số)",
        max_length=12,
        widget=forms.TextInput(
            attrs={
                "class": "form-control form-control-lg text-center fw-bold",
                "style": "letter-spacing: 0.35em; font-size: 1.35rem;",
                "inputmode": "numeric",
                "autocomplete": "one-time-code",
                "placeholder": "000000",
                "autofocus": "autofocus",
            }
        ),
    )
    channel = forms.ChoiceField(
        choices=OtpChannel.choices,
        required=False,
        widget=forms.HiddenInput(),
    )

    def clean_code(self):
        tho = self.cleaned_data.get("code") or ""
        chu_so = tho.strip().replace(" ", "")
        if len(chu_so) != 6 or not chu_so.isascii() or not chu_so.isdecimal():
            raise forms.ValidationError("Vui lòng nhập đúng mã OTP gồm 6 chữ số.")
        return chu_so


class ProfileForm(AffiliationMixin, forms.ModelForm):
    """F1.3 - Cập nhật hồ sơ. Đổi đối tượng / bổ sung MSSV về sau cũng được."""

    class Meta:
        model = User
        fields = ("full_name", "display_name", "affiliation", "mssv", "school", "phone", "avatar")
        help_texts = {
            "mssv": "Bắt buộc với sinh viên Học viện.",
            "school": "Không bắt buộc.",
            "phone": "Không bắt buộc.",
        }
        widgets = {
            "full_name": forms.TextInput(attrs=CTRL),
            "display_name": forms.TextInput(attrs=CTRL),
            "affiliation": forms.Select(attrs={"class": "form-select"}),
            "mssv": forms.TextInput(attrs=CTRL),
            "school": forms.TextInput(attrs=CTRL),
            "phone": forms.TextInput(attrs={**CTRL, "type": "tel"}),
            "avatar": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
        }

    def clean_phone(self):
        """Chuẩn hóa số điện thoại rồi kiểm tra định dạng và trùng với tài khoản khác."""
        so_dien_thoai_tho = (self.cleaned_data.get("phone") or "").strip()
        if not so_dien_thoai_tho:
            return ""
        if not is_valid_phone_number(so_dien_thoai_tho):
            raise forms.ValidationError(
                "Số điện thoại không hợp lệ (ví dụ: 0901234567 hoặc +84901234567)."
            )
        chuan_hoa = normalize_phone_number(so_dien_thoai_tho)
        qs = User.objects.filter(normalized_phone=chuan_hoa)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if chuan_hoa and qs.exists():
            raise forms.ValidationError("Số điện thoại này đã thuộc về một tài khoản khác.")
        return so_dien_thoai_tho

    def clean_avatar(self):
        anh_dai_dien = self.cleaned_data.get("avatar")
        if anh_dai_dien and getattr(anh_dai_dien, "size", 0) > AVATAR_MAX_BYTES:
            raise forms.ValidationError("Ảnh đại diện tối đa 2 MB.")
        return shrink_image(anh_dai_dien, 400)

    def save(self, commit=True):
        """Lưu hồ sơ; đổi số điện thoại thì phải xác minh lại số mới."""
        so_cu_chuan_hoa = (
            User.objects.filter(pk=self.instance.pk)
            .values_list("normalized_phone", flat=True)
            .first()
            if self.instance and self.instance.pk
            else None
        )
        nguoi_dung = super().save(commit=False)
        so_moi_chuan_hoa = normalize_phone_number(nguoi_dung.phone)
        if so_cu_chuan_hoa != so_moi_chuan_hoa:
            nguoi_dung.phone_verified_at = None
        if commit:
            nguoi_dung.save()
        return nguoi_dung


class ExtendedProfileForm(forms.ModelForm):
    """Hồ sơ nghệ thuật & kiểm soát quyền riêng tư PII trong CLB."""

    class Meta:
        model = UserProfile
        fields = (
            "stage_name",
            "faculty",
            "cohort",
            "date_of_birth",
            "social_url",
            "bio",
            "privacy_show_email",
            "privacy_show_phone",
            "privacy_show_dob",
        )
        widgets = {
            "stage_name": forms.TextInput(attrs=CTRL),
            "faculty": forms.TextInput(attrs=CTRL),
            "cohort": forms.TextInput(attrs=CTRL),
            "date_of_birth": forms.DateInput(
                attrs={**CTRL, "type": "date"}, format="%Y-%m-%d"
            ),
            "social_url": forms.URLInput(attrs=CTRL),
            "bio": forms.Textarea(attrs={**CTRL, "rows": 3}),
            "privacy_show_email": forms.CheckboxInput(attrs=CHK),
            "privacy_show_phone": forms.CheckboxInput(attrs=CHK),
            "privacy_show_dob": forms.CheckboxInput(attrs=CHK),
        }


class RoleForm(forms.ModelForm):
    """F1.4 - Admin gán role BTC sự kiện / quyền Admin Server."""

    class Meta:
        model = User
        fields = ("role",)
        widgets = {"role": forms.Select(attrs={"class": "form-select"})}


class AppPasswordResetForm(PasswordResetForm):
    """Biểu mẫu quên mật khẩu, gửi thư qua đúng chế độ email mà hệ thống đang cấu hình."""
    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email,
                  html_email_template_name=None):
        if getattr(settings, "KMG_EMAIL_MODE", "") != "public":
            return super().send_mail(subject_template_name, email_template_name, context, from_email,
                                     to_email, html_email_template_name)
        from deployment.access_c.public_mail import send_account
        try:
            send_account(context["user"], reset=context["token"])
        except Exception:
            # Trả lời giống nhau cho tài khoản không có, bị giới hạn hay không dùng được, để không lộ tài khoản nào tồn tại.
            import logging
            logging.getLogger(__name__).warning("Account recovery mail unavailable")

    def clean_email(self):
        email = self.cleaned_data["email"]
        validate_demo_email(email)
        return email

    def get_users(self, email):
        return (
            u
            for u in super().get_users(email)
            if not u.is_locked and u.account_status != AccountStatus.LOCKED
        )
