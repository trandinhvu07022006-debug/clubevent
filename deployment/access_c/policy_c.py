"""Extra demo publication boundaries. Django decorators and object checks stay in force."""
import re
from contextvars import ContextVar
from django.http import HttpResponse,JsonResponse
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.core.cache import cache
from django.contrib.auth import logout
from django.utils.deprecation import MiddlewareMixin
from events.models import Event
from django.urls import resolve,Resolver404
from django.conf import settings
guest=ContextVar('guest',default=False)
query=Event.objects.get_queryset
def public_query():
    q=query()
    return q.filter(pk__in=(1,4,5,6,7),visibility='PUBLIC').exclude(status='DRAFT') if guest.get() else q
Event.objects.get_queryset=public_query
PUBLIC={'/','/demo/','/gioi-thieu/','/sukien/','/lich/','/tuyen-thanh-vien/','/taikhoan/dangnhap/','/taikhoan/dangky/','/taikhoan/dangxuat/','/taikhoan/quenmatkhau/','/taikhoan/quenmatkhau/dagui/','/manifest.webmanifest','/sw.js'}
VERIFY={'/taikhoan/xacminh/','/taikhoan/xacminh-otp/','/taikhoan/xacminh-otp/gui-lai/','/taikhoan/xacminh/sua-email/'}
BLOCK=('/admin/','/dev/','/health/','/media/','/troly/huan-luyen/','/troly/music-coach/phan-tich/','/ve/thanhtoan/webhook/','/api/v1/auth/register/','/api/v1/auth/otp/','/taikhoan/xacminh-email','/api/v1/analytics/export/','/api/v1/finance/export/')
class Policy(MiddlewareMixin):
    def process_request(self,r):
        p=r.path_info
        if p.startswith(BLOCK) or '/debug/' in p:return HttpResponse(status=404)
        try:resolve(p)
        except Resolver404:return HttpResponse(status=404)
        u=r.user
        if u.is_authenticated and (not u.is_active or u.is_locked or u.is_superuser):
            logout(r)
            return HttpResponse(status=403)
        signed=u.is_authenticated
        verified=signed and u.is_otp_verified
        if not verified and p not in PUBLIC and not re.fullmatch(r'/sukien/[14567]/',p) and not p.startswith('/taikhoan/datlai/'):
            if p.startswith('/api/'):return JsonResponse({'detail':'Authentication required'},status=403 if signed else 401)
            if not signed:return redirect_to_login(r.get_full_path())
            if p not in VERIFY:return redirect("accounts:verify_otp")
        r.kmg_filter=guest.set(not verified)
        if r.method not in ('GET','HEAD','OPTIONS'):
            # Only synthetic addresses may reach the isolated mail provider.
            if p in {'/taikhoan/dangky/','/taikhoan/quenmatkhau/','/taikhoan/xacminh/sua-email/'}:
                addr=r.POST.get('email','').strip().lower()
                synthetic = re.fullmatch(r"[a-z0-9._+-]{1,64}@example\.invalid", addr)
                if (not synthetic and addr not in settings.KMG_APPROVED_RECIPIENTS) or r.POST.get("phone", "").strip():
                    return HttpResponse("Vui lòng dùng địa chỉ email thử nghiệm đã được cho phép và bỏ trống số điện thoại.",status=400,content_type='text/plain; charset=utf-8')
            if p.startswith('/taikhoan/') or p.startswith('/api/v1/auth/'):
                from django.utils.timezone import now
                key='account-write-budget:'+str(int(now().timestamp())//60)
                cache.add(key,0,timeout=70)
                if cache.incr(key)>120:return HttpResponse(status=429,headers={"Retry-After":"60"})
    def process_response(self,r,response):
        if hasattr(r,'kmg_filter'):guest.reset(r.kmg_filter)
        return response

