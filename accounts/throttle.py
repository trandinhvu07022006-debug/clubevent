"""
Chống dò mật khẩu, dùng chung cho trang đăng nhập của web và /admin/login/.

Hai lớp giới hạn:
- Theo IP: chặn một máy thử liên tục. Lượt đăng nhập đúng được trả lại, vì cả lớp dùng chung Wi-Fi của trường
  cũng chỉ hiện ra một địa chỉ.
- Theo tài khoản (gộp mọi IP): chặn việc đổi IP để dò cùng một tài khoản.

Đánh đổi: người khác cố tình nhập sai có thể làm tài khoản bị khoá tạm. Khoá tự
mở khi các lượt thử cũ trôi ra khỏi cửa sổ thời gian.
"""
import unicodedata
from functools import wraps

from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.http import HttpResponse

from core.security import is_rate_limited, refund_rate_event, reset_global_rate_limit

from .models import User
from .services import find_user_by_login_identifier

IP_SCOPE = "auth_login"
IP_LIMIT = 20
IP_WINDOW = 300          # giây
ACCOUNT_SCOPE = "auth_account"
ACCOUNT_LIMIT = 10
ACCOUNT_WINDOW = 900     # giây


def _bucket_for_user(user):
    return f"user:{user.pk}"


def _bucket_for_name(raw):
    """Gộp username, email, SĐT của cùng một người vào một bộ đếm."""
    ten = (raw or "").replace("\x00", "").strip()
    # Chuẩn hoá như form đăng nhập của Django, nếu không ký tự "na ná" sẽ lách được
    if len(ten) <= 254:
        ten = unicodedata.normalize("NFKC", ten).strip()
    if not ten:
        return ""
    # Thử đúng phép so khớp mà bước xác thực dùng (theo collation của DB) trước,
    # sau đó mới tới email / SĐT
    nguoi_dung = (User.objects.filter(username=ten).first()
                  or find_user_by_login_identifier(ten))
    return _bucket_for_user(nguoi_dung) if nguoi_dung else f"name:{ten.casefold()}"


def login_blocked(request):
    """Ghi nhận một lượt thử đăng nhập; True nghĩa là phải từ chối lượt này."""
    # Kiểm tra IP trước: IP đã bị chặn thì không tiêu thêm hạn mức của tài khoản
    if is_rate_limited(request, IP_SCOPE, IP_LIMIT, IP_WINDOW):
        request.login_retry_after = IP_WINDOW
        return True
    request.login_counted = True
    nhom_dem = _bucket_for_name(request.POST.get("username", ""))
    request.login_retry_after = ACCOUNT_WINDOW
    return bool(nhom_dem) and is_rate_limited(
        request, ACCOUNT_SCOPE, ACCOUNT_LIMIT, ACCOUNT_WINDOW,
        identifier=nhom_dem, per_ip=False)


def blocked_response(request):
    so_giay = request.login_retry_after
    return HttpResponse(
        f"Quá nhiều yêu cầu đăng nhập. Vui lòng thử lại sau {so_giay // 60} phút.",
        status=429, headers={"Retry-After": str(so_giay), "Cache-Control": "no-store"})


def throttle_login(view):
    """Bọc một view đăng nhập có sẵn (ví dụ của Django Admin)."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.method == "POST" and login_blocked(request):
            return blocked_response(request)
        return view(request, *args, **kwargs)
    return wrapper


@receiver(user_logged_in)
def _reset_after_success(sender, request, user, **kwargs):
    # Đăng nhập đúng thì xoá bộ đếm, người gõ nhầm vài lần không bị phạt dồn
    reset_global_rate_limit(ACCOUNT_SCOPE, _bucket_for_user(user))
    if getattr(request, "login_counted", False):
        request.login_counted = False
        refund_rate_event(request, IP_SCOPE)
