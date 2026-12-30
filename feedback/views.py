"""View cho M6 - Phản hồi & thống kê."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from aiassist.services import summarize_feedback
from events.access import event_duty_required
from events.models import Event, EventDuty

from .forms import FeedbackForm
from .models import Feedback
from .services import (FeedbackError, can_submit_feedback, digest_feedback,
                       event_statistics, submit_feedback)


@login_required
def send_feedback(request, event_id):
    """F6.1 - Người đã check-in gửi đánh giá."""
    su_kien = get_object_or_404(Event, pk=event_id)
    duoc_phep, ly_do = can_submit_feedback(request.user, su_kien)

    if not duoc_phep:
        messages.error(request, ly_do)
        return redirect("events:detail", pk=event_id)

    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            submit_feedback(request.user, su_kien,
                            int(form.cleaned_data["rating"]),
                            form.cleaned_data["content"])
            messages.success(request, "Cảm ơn bạn đã gửi đánh giá!")
            return redirect("events:detail", pk=event_id)
        except FeedbackError as e:
            messages.error(request, str(e))

    return render(request, "feedback/form.html", {"form": form, "event": su_kien})


@event_duty_required(EventDuty.MANAGER, "event_id")
def feedback_list(request, event_id):
    """F6.2 + F6.3 - Xem phản hồi và thống kê của một sự kiện."""
    su_kien = get_object_or_404(Event, pk=event_id)
    thong_ke_don = event_statistics(su_kien)

    # Dữ liệu biểu đồ, truyền qua |json_script trong template
    bieu_do_loai = {
        "labels": [dong_du_lieu["ticket_type__name"] for dong_du_lieu in thong_ke_don["by_type"]],
        "values": [dong_du_lieu["count"] for dong_du_lieu in thong_ke_don["by_type"]],
    }
    return render(request, "feedback/list.html", {
        "event": su_kien,
        "feedbacks": Feedback.objects.filter(event=su_kien).select_related("user"),
        "stat": thong_ke_don,
        "type_chart": bieu_do_loai,
        "rating_dist": {"counts": thong_ke_don["rating_distribution"]},
        "summary": digest_feedback(su_kien) if "tong-hop" in request.GET else getattr(su_kien, "ai_summary", None),
    })


@require_POST
@event_duty_required(EventDuty.MANAGER, "event_id")
def ai_summarize(request, event_id):
    """
    Tích hợp AI - tóm tắt phản hồi.

    Kết quả lưu vào DB nên chỉ cần gọi API 1 lần, mở lại trang không gọi nữa.
    """
    from core.security import is_rate_limited
    su_kien = get_object_or_404(Event, pk=event_id)
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        messages.warning(request, "Bạn gọi AI quá nhanh, vui lòng chờ ít phút.")
        return redirect("feedback:list", event_id=event_id)
    tom_tat, thong_bao_loi = summarize_feedback(su_kien)

    if tom_tat:
        messages.success(request,
                         f"AI đã tóm tắt {tom_tat.feedback_count} phản hồi.")
    else:
        # Không có AI thì tổng hợp theo số sao và chủ đề; bản này tính lại mỗi lần mở, không lưu như kết quả của AI.
        messages.info(request, thong_bao_loi)
        return redirect(reverse("feedback:list", args=[event_id]) + "?tong-hop=1")
    return redirect("feedback:list", event_id=event_id)
