"""Phần siết thêm khi bản trình diễn V8 mở ra Internet. Mọi kiểm tra quyền của ứng dụng vẫn giữ nguyên."""
from django.contrib import messages
from django.contrib.auth import logout
from django.http import HttpResponseNotFound
from django.shortcuts import redirect

# Trang quản trị Django, trang sức khoẻ hệ thống và webhook ngân hàng chỉ dùng trên máy chủ.
CLOSED = ("/admin/", "/health/", "/ve/thanhtoan/webhook/")
NOTICE = ('<div class="alert alert-info" role="note">Bản trình diễn trên Internet chưa gửi thư thật, nên mã xác minh '
          'không tới hộp thư của bạn. Hãy đăng nhập bằng tài khoản trình diễn do Câu lạc bộ cung cấp.</div>\n')
NOTICE_PAGES = ("accounts/register.html", "accounts/password_reset_form.html")


class OnlinePolicy:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info.startswith(CLOSED):
            return HttpResponseNotFound()
        if self.is_system_admin(request.user):
            return self.turn_away(request)
        response = self.get_response(request)
        # Kiểm tra lại sau khi xử lý: lượt đăng nhập vừa thành công cũng bị cắt ngay, không đợi tới yêu cầu sau.
        return self.turn_away(request) if self.is_system_admin(request.user) else response

    @staticmethod
    def is_system_admin(user):
        return user.is_authenticated and (user.is_superuser or user.is_staff)

    @staticmethod
    def turn_away(request):
        logout(request)
        messages.error(request, "Tài khoản quản trị hệ thống chỉ dùng được trên máy trình diễn.")
        return redirect("accounts:login")


def templates_with_notice(templates, folder):
    """Nói trước cho khách rằng thư không được gửi đi, thay vì để họ chờ một mã không bao giờ tới."""
    changed = {}
    for name in NOTICE_PAGES:
        source = (folder / name).read_text(encoding="utf-8")
        if "<form " not in source:
            raise RuntimeError(f"Không chèn được thông báo vào {name}")
        changed[name] = source.replace("<form ", NOTICE + "<form ", 1)
    engine = {**templates[0], "APP_DIRS": False}
    engine["OPTIONS"] = {**engine["OPTIONS"], "loaders": [("django.template.loaders.cached.Loader", [
        ("django.template.loaders.locmem.Loader", changed), "django.template.loaders.filesystem.Loader",
        "django.template.loaders.app_directories.Loader"])]}
    return [engine, *templates[1:]]
