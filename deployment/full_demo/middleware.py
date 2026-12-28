from django.http import HttpResponse
from django.template.loader import render_to_string
from .environment import private, verify

RESTRICTED = ("/admin/", "/dev/", "/media/", "/health/", "/troly/huan-luyen/",
              "/troly/music-coach/phan-tich/", "/ve/thanhtoan/webhook/")


def guard(get_response):
    active = private()

    def handle(request):
        request.get_host()
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            try:
                if private() != active:
                    raise RuntimeError("Release changed")
                verify(active)
            except Exception:
                return HttpResponse("Tạm dừng ghi dữ liệu demo.", status=503, headers={"Cache-Control":"no-store"})
        if request.path.startswith(RESTRICTED):
            response = HttpResponse(render_to_string("full_demo/restricted.html"), status=403)
        elif request.method not in {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}:
            response = HttpResponse(status=405)
        elif request.content_type.startswith("multipart/") and (request.method != "POST" or request.FILES):
            response = HttpResponse("Tải tệp đang chờ nghiệm thu an toàn.", status=403)
        else:
            response = get_response(request)
        if not request.path.startswith("/static/"):
            response["Cache-Control"] = "private, no-store"
            response["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
                "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                "font-src 'self' data:; base-uri 'self'; form-action 'self'; object-src 'none'; frame-ancestors 'none'"
            )
        return response
    return handle
