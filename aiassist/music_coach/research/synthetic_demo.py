"""Read-only synthetic fixtures and completed reports for the research dashboard."""

import re
from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .studio import research_only
from .synthetic_kit import (
    MAX_REPORT_BYTES,
    audio_cents_bins,
    load_kit,
    local_bytes,
    strict_json,
)

AUDIO_EXAMPLES = ("sine-220hz", "note-s6-f00", "edge-silence", "edge-corrupt", "chord-C")


def _kit():
    location = settings.MUSIC_COACH_SYNTHETIC_KIT
    if not location:
        return None
    try:
        return load_kit(location)
    except (OSError, ValueError, TypeError, RecursionError):
        return None


def _latest(kit):
    if not settings.MUSIC_COACH_SYNTHETIC_REPORTS:
        return None
    try:
        root = Path(settings.MUSIC_COACH_SYNTHETIC_REPORTS).resolve(strict=True)
        runs = sorted((p.name for p in root.iterdir() if re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{8}", p.name)),
                      reverse=True)
    except OSError:
        return None
    for run in runs:
        try:
            result = strict_json(local_bytes(root, f"{run}/result.json", MAX_REPORT_BYTES))
            if (result["schema_version"] != 1 or result["run_id"] != run
                    or result["dataset"]["manifest_sha256"] != kit.fingerprint):
                continue
            stages = result["geometry"]["methods"]
            if set(stages) != {"A", "B", "C"} or set(result["sql"]) != {"sqlite", "mysql"}:
                continue
            samples = result["geometry"]["samples"] + result["audio"]["samples"]
            if len(samples) > 388 or any(not isinstance(row, dict) for row in samples):
                continue
            result["failures"] = [row for row in samples if row.get("grade") == "FAIL"]
            result["cents_bins"] = audio_cents_bins(result["audio"]["samples"])
            return result
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            continue
    return None


def audio_sample(key):
    if key not in AUDIO_EXAMPLES or not (kit := _kit()):
        return None
    if any(row["sample_key"] == key for row in kit.audio):
        return {"key": key, "url": reverse("aiassist:research_synthetic_asset", args=["audio", key])}
    return None


@research_only
@require_GET
def dashboard(request):
    kit = _kit()
    if not kit:
        return render(request, "aiassist/research/synthetic_demo.html")
    default = next((row for row in kit.cv if row["sample_key"] == "cv-02-C-match"), kit.cv[0])
    selected = next((row for row in kit.cv if row["sample_key"] == request.GET.get("sample")), default)
    return render(request, "aiassist/research/synthetic_demo.html", {
        "kit": kit.metadata(), "cv_options": kit.cv, "selected": selected,
        "audio_examples": AUDIO_EXAMPLES, "report": _latest(kit),
    })


@research_only
@require_GET
def asset(request, group, sample_id):
    kit = _kit()
    if not kit or group not in ("cv", "audio"):
        raise Http404
    candidates = kit.cv if group == "cv" else kit.audio
    if group == "audio" and sample_id not in AUDIO_EXAMPLES:
        raise Http404
    row = next((item for item in candidates if item["sample_key"] == sample_id), None)
    if row is None:
        raise Http404
    try:
        data = kit.asset(row)
    except (OSError, ValueError):
        raise Http404 from None
    response = HttpResponse(data, content_type="image/png" if group == "cv" else "audio/wav")
    response["X-Content-Type-Options"] = "nosniff"
    return response
