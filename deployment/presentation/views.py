from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.utils.html import format_html, format_html_join

PAGES = {
    "/workspace/cong-viec/":"Công việc", "/thongbao/":"Thông báo", "/taikhoan/trang-thai/":"Trạng thái thành viên",
    "/tong-quan/":"Tổng quan", "/workspace/":"Workspace", "/sukien/":"Sự kiện",
    "/ve/cua-toi/":"Vé của tôi", "/workspace/tai-chinh/":"Tài chính",
    "/workspace/tin-nhan/":"Tin nhắn", "/workspace/dao-tao/":"Đào tạo",
    "/tuyen-thanh-vien/":"Casting", "/workspace/giam-sat/":"Giám sát",
    "/demo/knowledge/":"Tra cứu kho tri thức", "/workspace/quan-tri/":"Quản trị câu lạc bộ",
}
LOGIN="/taikhoan/dangnhap/"
LOGOUT="/taikhoan/dangxuat/"

def scope(get_response):
    def handle(request):
        path=request.path_info
        request.get_host()
        if path=="/":
            return redirect("/demo/")
        if path not in {*PAGES,LOGIN,LOGOUT,"/demo/","/demo/status/"} and not path.startswith("/static/"):
            return HttpResponse("Ngoài phạm vi trình diễn. Quay lại /demo/.",status=403)
        if request.method not in ("GET","HEAD") and not (request.method=="POST" and path in (LOGIN,LOGOUT)):
            return HttpResponse(status=405)
        if request.method == "POST" and request.content_type != "application/x-www-form-urlencoded":
            return HttpResponse(status=415)
        response=get_response(request)
        response["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; object-src 'none'"
        if not path.startswith("/static/"):
            response["Cache-Control"]="private, no-store"
        return response
    return handle

def status(request):
    return JsonResponse({"version":"V7.3.5.1","mode":"synthetic"})

def page(title,body):
    return HttpResponse(format_html('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{}</title><body style="max-width:48rem;margin:2rem auto;padding:0 1rem;font:18px/1.65 system-ui"><header>KMG WEB · DEMO · Dữ liệu tổng hợp</header><h1>{}</h1>{}</body></html>',title,title,body))

def index(request):
    links=format_html_join("",'<li><a href="{}">{}</a></li>',PAGES.items())
    return page("Bản trình diễn",format_html('<p>Tài khoản: {}. Các số liệu vé và tài chính là dữ liệu mẫu. Bản trình diễn chỉ đọc.</p><a href="{}?next=/demo/">Đăng nhập theo vai trò</a><ul>{}</ul>',request.user.get_username() or "Khách",LOGIN,links))

@login_required
def knowledge(request):
    from aiassist.services import retrieve_knowledge_with_sources
    q=request.GET.get("q","")[:200].strip()
    text,sources=retrieve_knowledge_with_sources(q,limit=3,user=request.user) if q else ("",[])
    return page("Tra cứu tri thức KMG",format_html('<form><label>Từ khóa <input name="q" maxlength="200" value="{}"></label><button>Tra cứu</button></form><p>Kết quả truy xuất từ kho tri thức demo theo quyền hiện tại. Không gọi mô hình sinh câu trả lời.</p><section style="white-space:pre-wrap">{}</section><a href="/demo/">Trang trình diễn</a>',q,text or ("Không có kết quả phù hợp." if q else "")))
