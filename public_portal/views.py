"""Trang Liên hệ công khai, hộp thư liên hệ của người phụ trách và API gửi liên hệ."""
from __future__ import annotations

import hashlib
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.security import get_client_ip, is_rate_limited

from .forms import PublicContactForm
from .models import ContactStatus, ContactSubmission, ContactTopic
from .services import can_answer, receive, resolve


def _hash_ip(request) -> str:
    ip = get_client_ip(request)
    return hashlib.sha256(f"kmg-contact:{ip}".encode("utf-8")).hexdigest()[:32]


def old_home(request):
    """`/portal/` từng là trang chủ thứ hai. Đường dẫn cũ đưa về trang chủ duy nhất."""
    return redirect("pages:home")


def contact(request):
    form = PublicContactForm(request.POST or None)
    if request.method == "POST":
        if is_rate_limited(request, scope="public_contact", limit=5, window_seconds=600):
            form.add_error(None, "Bạn đã gửi nhiều lời nhắn liên tiếp. Vui lòng thử lại sau ít phút.")
            return render(request, "public_portal/contact.html", {"form": form}, status=429)
        if form.is_valid():
            receive(form, _hash_ip(request))
            messages.success(request, "Đã gửi lời nhắn tới CLB. Chúng mình sẽ trả lời qua email của bạn.")
            return redirect("public_portal:contact")
    return render(request, "public_portal/contact.html", {"form": form})


@login_required
def inbox(request):
    """Tin liên hệ cho người phụ trách truyền thông: tin chưa trả lời lên trước."""
    if not can_answer(request.user):
        raise PermissionDenied("Trang này dành cho người phụ trách truyền thông của CLB.")
    if request.method == "POST":
        tin_nhan = get_object_or_404(ContactSubmission, pk=request.POST.get("message") or 0)
        resolve(request.user, tin_nhan)
        messages.success(request, f"Đã ghi nhận trả lời cho {tin_nhan.full_name}.")
        return redirect("public_portal:inbox")
    ds_dong_du_lieu = ContactSubmission.objects.all()
    da_sap_xep = sorted(ds_dong_du_lieu[:500], key=lambda m: m.status == ContactStatus.RESOLVED)
    return render(request, "public_portal/inbox.html", {
        "page_obj": Paginator(da_sap_xep, 20).get_page(request.GET.get("page")),
        "waiting": ds_dong_du_lieu.exclude(status=ContactStatus.RESOLVED).count()})


@require_POST
def api_public_contact(request):
    """`POST /api/v1/public/contact/` — Gửi liên hệ công khai qua JSON API."""
    if is_rate_limited(
        request,
        scope="public_contact",
        limit=5,
        window_seconds=600,
    ):
        return JsonResponse(
            {
                "ok": False,
                "error": {
                    "code": "RATE_LIMITED",
                    "message": "Bạn gửi liên hệ quá nhanh. Vui lòng thử lại sau.",
                    "details": {},
                },
            },
            status=429,
        )
    try:
        du_lieu_gui = json.loads(request.body.decode("utf-8"))
        if not isinstance(du_lieu_gui, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return JsonResponse(
            {
                "ok": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Dữ liệu JSON không hợp lệ.",
                    "details": {},
                },
            },
            status=400,
        )

    if du_lieu_gui.get("website"):
        return JsonResponse(
            {
                "ok": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Yêu cầu không hợp lệ.",
                    "details": {},
                },
            },
            status=400,
        )

    form = PublicContactForm(
        data={
            "full_name": du_lieu_gui.get("full_name", ""),
            "email": du_lieu_gui.get("email", ""),
            "phone": du_lieu_gui.get("phone", ""),
            "topic": du_lieu_gui.get("topic", ContactTopic.GENERAL),
            "message": du_lieu_gui.get("message", ""),
            "website": "",
        }
    )
    if not form.is_valid():
        return JsonResponse(
            {
                "ok": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Vui lòng kiểm tra lại thông tin liên hệ.",
                    "details": form.errors,
                },
            },
            status=400,
        )
    bai_nop_moi = receive(form, _hash_ip(request))
    return JsonResponse(
        {
            "ok": True,
            "data": {"id": bai_nop_moi.id, "status": bai_nop_moi.status},
            "meta": {"timestamp": timezone.localtime().isoformat()},
        },
        status=201,
    )
