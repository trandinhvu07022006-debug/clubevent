"""Phòng luyện đàn: lên dây và đếm nhịp chạy trên trình duyệt, máy chủ chỉ lưu nhật ký tập."""
import re
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .models import MusicLearningProfile, MusicPracticeLog
from .music_coach.engine import CHORDS
from .music_coach.views import enabled as camera_enabled, live_enabled

STRING_X = [14 + 14 * i for i in range(6)]
# Ngón gợi ý theo thứ tự dây 6 đến dây 1: 1 trỏ, 2 giữa, 3 áp út, 4 út. Kèm lỗi người mới hay gặp.
FINGERING = {
    "C": ("032010", "Ngón trỏ chạm dây 1 làm dây tịt. Dựng đốt ngón cuối."),
    "D": ("000132", "Đánh nhầm xuống dây 5 và 6. Bắt đầu quạt từ dây 4."),
    "E": ("023100", "Ngón trỏ đặt xa phím nên dây 3 rè. Đặt sát phím ngăn 1."),
    "G": ("210003", "Ngón giữa chạm dây 5. Hạ cổ tay để ngón cong hơn."),
    "A": ("001230", "Ba ngón chen một ngăn. Đặt ngón áp út sát phím, dây 1 để buông."),
    "Am": ("002310", "Dễ nhầm với E vì cùng dáng tay. Cả ba ngón dịch xuống một dây."),
    "Dm": ("000231", "Ngón trỏ bấm dây 1 bị yếu. Ấn bằng đầu ngón, sát phím ngăn 1."),
    "Em": ("023000", "Bấm mạnh quá làm cao độ lệch. Chỉ cần vừa đủ để dây kêu rõ."),
}


def chord_diagrams():
    rows = []
    for name, shape in CHORDS.items():
        fingers, mistake = FINGERING[name]
        rows.append({"name": name, "mistake": mistake, "marks": [
            {"x": x, "y": 13 if fret <= 0 else 14 + 18 * fret, "finger": finger,
             "sign": "×" if fret < 0 else "○" if not fret else ""}
            for x, fret, finger in zip(STRING_X, shape, fingers, strict=True)],
            "text": ", ".join(f"dây {6 - i} {'không đánh' if f < 0 else 'buông' if not f else f'ngăn {f}'}"
                              for i, f in enumerate(shape))})
    return rows


class PracticeLogForm(forms.ModelForm):
    duration_minutes = forms.IntegerField(label="Số phút", min_value=1, max_value=240, initial=15)
    self_rating = forms.TypedChoiceField(label="Tự thấy", coerce=int, initial=3, choices=[
        (1, "Rất khó"), (2, "Khó"), (3, "Vừa sức"), (4, "Khá trơn"), (5, "Trơn tru")])

    class Meta:
        model = MusicPracticeLog
        fields = ("focus_topic", "duration_minutes", "self_rating")
        labels = {"focus_topic": "Đã tập gì"}


def practice_summary(logs):
    """Số liệu tính từ nhật ký do người dùng ghi, không suy đoán trình độ."""
    today = timezone.localdate()
    days = set(logs.filter(practiced_at__gt=today - timedelta(days=366)).values_list("practiced_at", flat=True))
    streak, day = 0, today if today in days else today - timedelta(days=1)
    while day in days:
        streak, day = streak + 1, day - timedelta(days=1)
    week = logs.filter(practiced_at__gt=today - timedelta(days=7)).aggregate(m=Sum("duration_minutes", default=0))["m"]
    topics = " ".join(logs.values_list("focus_topic", flat=True))
    chords = [name for name in CHORDS if re.search(rf"\b{name}\b(?!#)", topics)]
    return {"week_minutes": week, "streak": streak, "sessions": logs.count(), "chords": chords,
            "next_chord": next((name for name in CHORDS if name not in chords), "")}


@require_http_methods(["GET", "POST"])
def practice_room(request):
    """Công cụ luyện tập chạy trong trình duyệt nên ai cũng dùng được; nhật ký cần đăng nhập."""
    if not request.user.is_authenticated:
        if request.method == "POST":
            return redirect_to_login(request.path)
        return render(request, "aiassist/practice_room.html", {"chords": chord_diagrams(), "strings_x": STRING_X})
    form = PracticeLogForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        profile, _ = MusicLearningProfile.objects.get_or_create(user=request.user)
        form.instance.profile = profile
        form.save()
        messages.success(request, "Đã ghi buổi tập.")
        return redirect("aiassist:practice_room")
    logs = MusicPracticeLog.objects.filter(profile__user=request.user)
    return render(request, "aiassist/practice_room.html", {
        "chords": chord_diagrams(), "strings_x": STRING_X, "form": form, "logs": logs[:5],
        "summary": practice_summary(logs), "camera_enabled": camera_enabled(), "live_enabled": live_enabled(),
    })


@login_required
@require_POST
def practice_log_delete(request, pk):
    get_object_or_404(MusicPracticeLog, pk=pk, profile__user=request.user).delete()
    messages.success(request, "Đã xóa buổi tập khỏi nhật ký.")
    return redirect("aiassist:practice_room")
