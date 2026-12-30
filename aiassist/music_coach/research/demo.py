"""Các trang trình diễn học thuật trong Research Lab trên máy."""

import json
from hashlib import sha256
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from ..engine import CHORDS
from .experiment import REGRESSION
from .studio import research_only
from .synthetic_demo import audio_sample

EXAMPLES = {
    "13": "Hợp âm C · quan sát mốc tay và ô ứng viên",
    "05": "Hợp âm Dm · minh họa ngưỡng loại đầu ngón",
    "04": "Hợp âm D · minh họa thiếu phát hiện tay",
}
MAX_EXAMPLE_BYTES = 1_500_000


def demo_images():
    if not settings.MUSIC_COACH_DEMO_PHOTOS:
        return []
    source = {row["id"]: row for row in json.loads(REGRESSION.read_bytes())}
    return [
        {**source[key], "label": label, "endpoint": reverse("aiassist:research_demo_photo", args=[key])}
        for key, label in EXAMPLES.items()
    ]


@research_only
@require_GET
def dashboard(request):
    evidence = settings.BASE_DIR / "docs" / "music-coach-research" / "EXPERIMENT_RESULTS.json"
    regression = json.loads(evidence.read_bytes())["exploratory_regression"]
    return render(request, "aiassist/research/demo.html", {"regression": regression})


@research_only
@require_GET
def audio(request):
    return render(request, "aiassist/research/audio_demo.html",
                  {"synthetic_sample": audio_sample(request.GET.get("fixture"))})


@research_only
@require_GET
def debug(request):
    return render(request, "aiassist/research/debug.html", {"chords": CHORDS, "demo_images": demo_images()})


@research_only
@require_GET
def photo(request, photo_id):
    sample = next((item for item in demo_images() if item["id"] == photo_id), None)
    if sample is None:
        raise Http404
    try:
        root = Path(settings.MUSIC_COACH_DEMO_PHOTOS).resolve(strict=True)
        path = (root / (photo_id + ".jpg")).resolve(strict=True)
        if path.parent != root or not path.is_file():
            raise Http404
        with path.open("rb") as file:
            image = file.read(MAX_EXAMPLE_BYTES + 1)
    except (OSError, ValueError):
        raise Http404 from None
    if len(image) > MAX_EXAMPLE_BYTES or sha256(image).hexdigest() != sample["sha256"]:
        raise Http404
    response = HttpResponse(image, content_type="image/jpeg")
    response["X-Content-Type-Options"] = "nosniff"
    return response
