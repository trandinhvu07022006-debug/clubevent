"""
Middleware bảo vệ phiên đăng nhập & trạng thái tài khoản (M1 / INV-06).

1. Tài khoản bị khoá (`is_locked` / `AccountStatus.LOCKED`) -> đăng xuất ngay ở request kế tiếp.
2. Phiên thiết bị bị thu hồi từ xa (`UserSession.revoked_at IS NOT NULL`) -> đăng xuất ngay.
3. Thành viên CLB bị tạm khoá (`ClubMembership.status == SUSPENDED`) -> chặn truy cập
   Không gian nội bộ `/workspace/` và API nội bộ, điều hướng về Cổng hạn chế.
"""
from django.contrib import messages
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect

from .models import AccountStatus, UserSession


class LockedUserMiddleware:
    """Kiểm tra trạng thái khoá, thu hồi phiên thiết bị và phạm vi tạm khoá CLB."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        """Chặn ở mọi yêu cầu theo thứ tự: tài khoản bị khóa, phiên đã bị thu hồi từ xa, thành viên đang bị đình chỉ.
        Nhờ kiểm tra lại mỗi lần, việc khóa có hiệu lực ngay cả với người đang đăng nhập.
        Trang web được chuyển hướng, còn API nhận JSON kèm mã lỗi.
        """
        nguoi_dung = getattr(request, "user", None)
        if nguoi_dung is not None and nguoi_dung.is_authenticated:
            la_api = request.path.startswith("/api/v1/")

            # 1. Khoá tài khoản cấp hệ thống
            if nguoi_dung.is_locked or nguoi_dung.account_status == AccountStatus.LOCKED:
                logout(request)
                if la_api:
                    return JsonResponse(
                        {
                            "ok": False,
                            "error": {
                                "code": "ACCOUNT_LOCKED",
                                "message": "Tài khoản của bạn đã bị khoá.",
                                "details": {},
                            },
                        },
                        status=403,
                    )
                messages.error(
                    request,
                    "Tài khoản của bạn đã bị khoá. Liên hệ Admin để được mở.",
                )
                return redirect("accounts:login")

            # 2. Phiên thiết bị đã bị thu hồi từ xa
            khoa_phien = getattr(request.session, "session_key", None)
            if khoa_phien and UserSession.objects.filter(
                user=nguoi_dung,
                session_key=khoa_phien,
                revoked_at__isnull=False,
            ).exists():
                logout(request)
                if la_api:
                    return JsonResponse(
                        {
                            "ok": False,
                            "error": {
                                "code": "SESSION_REVOKED",
                                "message": "Phiên đăng nhập trên thiết bị này đã bị thu hồi.",
                                "details": {},
                            },
                        },
                        status=401,
                    )
                messages.warning(
                    request,
                    "Phiên đăng nhập trên thiết bị này đã được đăng xuất từ xa.",
                )
                return redirect("accounts:login")

            # 3. Thành viên CLB đang bị tạm khoá (SUSPENDED): chặn vào không gian làm việc nội bộ
            if nguoi_dung.club_status == "SUSPENDED":
                if request.path.startswith("/workspace/"):
                    messages.warning(
                        request,
                        f"Tư cách thành viên của bạn đang ở trạng thái {nguoi_dung.club_membership_record.state_label.lower()}. "
                        "Bạn chỉ có thể xem thông báo trạng thái và gửi phản hồi.",
                    )
                    return redirect("accounts:membership_status")
                if la_api and not request.path.startswith(
                    (
                        "/api/v1/auth/me/",
                        "/api/v1/auth/sessions/",
                        "/api/v1/auth/otp/",
                        "/api/v1/appeals/",
                        "/api/v1/finance/my-contributions/",
                        "/api/v1/evaluations/my/",
                    )
                ):
                    return JsonResponse(
                        {
                            "ok": False,
                            "error": {
                                "code": "MEMBERSHIP_SUSPENDED",
                                "message": "Tư cách thành viên CLB đang tạm khoá.",
                                "details": {},
                            },
                        },
                        status=403,
                    )

        return self.get_response(request)
