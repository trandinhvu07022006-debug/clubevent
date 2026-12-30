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
    event = get_object_or_404(Event, pk=event_id)
    allowed, reason = can_submit_feedback(request.user, event)

    if not allowed:
        messages.error(request, reason)
        return redirect("events:detail", pk=event_id)

    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            submit_feedback(request.user, event,
                            int(form.cleaned_data["rating"]),
                            form.cleaned_data["content"])
            messages.success(request, "Cảm ơn bạn đã gửi đánh giá!")
            return redirect("events:detail", pk=event_id)
        except FeedbackError as e:
            messages.error(request, str(e))

    return render(request, "feedback/form.html", {"form": form, "event": event})


@event_duty_required(EventDuty.MANAGER, "event_id")
def feedback_list(request, event_id):
    """F6.2 + F6.3 - Xem phản hồi và thống kê của một sự kiện."""
    event = get_object_or_404(Event, pk=event_id)
    stat = event_statistics(event)

    # Dữ liệu biểu đồ, truyền qua |json_script trong template
    type_chart = {
        "labels": [row["ticket_type__name"] for row in stat["by_type"]],
        "values": [row["count"] for row in stat["by_type"]],
    }
    return render(request, "feedback/list.html", {
        "event": event,
        "feedbacks": Feedback.objects.filter(event=event).select_related("user"),
        "stat": stat,
        "type_chart": type_chart,
        "rating_dist": {"counts": stat["rating_distribution"]},
        "summary": digest_feedback(event) if "tong-hop" in request.GET else getattr(event, "ai_summary", None),
    })


@require_POST
@event_duty_required(EventDuty.MANAGER, "event_id")
def ai_summarize(request, event_id):
    """
    Tích hợp AI - tóm tắt phản hồi.

    Kết quả lưu vào DB nên chỉ cần gọi API 1 lần, mở lại trang không gọi nữa.
    """
    from core.security import is_rate_limited
    event = get_object_or_404(Event, pk=event_id)
    if is_rate_limited(request, scope="kmg_ai_lead", limit=20, window_seconds=300):
        messages.warning(request, "Bạn gọi AI quá nhanh, vui lòng chờ ít phút.")
        return redirect("feedback:list", event_id=event_id)
    summary, error = summarize_feedback(event)

    if summary:
        messages.success(request,
                         f"AI đã tóm tắt {summary.feedback_count} phản hồi.")
    else:
        # Không có AI thì tổng hợp theo số sao và chủ đề; bản này tính lại mỗi lần mở, không lưu như kết quả của AI.
        messages.info(request, error)
        return redirect(reverse("feedback:list", args=[event_id]) + "?tong-hop=1")
    return redirect("feedback:list", event_id=event_id)
