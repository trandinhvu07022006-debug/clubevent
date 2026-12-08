"""Research pages inside the existing AI Studio permission boundary."""

import base64
import csv
import io
import json
from functools import wraps
from time import perf_counter_ns

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, RequestDataTooBig
from django.core.paginator import Paginator
from django.core.validators import URLValidator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import AuditLog
from core.security import is_rate_limited
from core.storage import private_vault_storage
from music_coach_data import review_suggestions
from music_coach_data import studio as data
from music_coach_data.models import (
    Dataset,
    DatasetSample,
    DatasetSubject,
    EvaluationRun,
    ModelVersion,
    Voicing,
)
from music_coach_data.research_db import require_research_database

from ...views import _has_studio_access, _studio_required, music_research_enabled
from ..detector import MAX_BYTES, DetectorUnavailable, decode_jpeg, detect
from ..engine import CHORDS, VERSION
from .pipeline import (
    compare,
    describe_hands,
    detection_reason,
    detector_tips,
    project_fingertips,
)

DEBUG_VERSION = 1


def research_only(view):
    @wraps(view)
    def enabled(request, *args, **kwargs):
        if not music_research_enabled():
            raise Http404
        return view(request, *args, **kwargs)
    return never_cache(_studio_required(enabled))


@research_only
@require_GET
def debug(request):
    return render(request, "aiassist/research/debug.html", {"chords": CHORDS})


def _strict_json(raw):
    def reject(name):
        raise ValueError(f"Giá trị số không hữu hạn: {name}.")
    return json.loads(raw, parse_constant=reject)


def inspect_cv(payload):
    if not isinstance(payload, dict) or type(payload.get("schema_version")) is not int or payload["schema_version"] != DEBUG_VERSION:
        raise ValueError("Phiên bản API không hợp lệ.")
    stage = payload.get("stage", "analyze")
    if stage not in ("analyze", "detect", "project", "compare"):
        raise ValueError("Công đoạn không hợp lệ.")
    method = payload.get("method", "A")
    if method not in ("A", "C"):
        raise ValueError("Phương án hình học không hợp lệ.")
    response = {"schema_version": DEBUG_VERSION, "method": method, "geometry_version": VERSION if method == "A" else "measured-1",
                "model_version": settings.MUSIC_COACH_RESEARCH_MODEL_VERSION,
                "timing_ms": {}}
    timing = response["timing_ms"]

    def timed(name, operation, *args):
        start = perf_counter_ns()
        result = operation(*args)
        timing[name] = round((perf_counter_ns() - start) / 1_000_000, 3)
        return result

    detector_reason = None
    if stage in ("analyze", "detect"):
        image = payload.get("image")
        if not isinstance(image, str) or len(image) > ((MAX_BYTES + 2) // 3) * 4:
            raise ValueError("Kích thước JPEG không hợp lệ.")
        frame = timed("image_input", lambda: decode_jpeg(base64.b64decode(image, validate=True)))
        hands = timed("hand_detection", detect, frame, settings.MUSIC_COACH_MODEL_PATH)
        try:
            described = describe_hands(hands)
            detector_reason = detection_reason(hands)
        except ValueError:
            described, detector_reason = [], "incomplete_landmarks"
        response.update(hands=described, image_size=frame.size, hand_count=len(hands),
                        valid_landmarks=sum(len(hand["landmarks"]) for hand in described),
                        detector_reason=detector_reason)
        if stage == "detect":
            return response
        tips = {} if detector_reason else detector_tips(hands)
    else:
        tips = payload.get("tips", {})

    if stage in ("project", "analyze"):
        mapping = project_fingertips(payload.get("corners"), tips, method, payload.get("wire_ends"), timings=timing)
        response.update(mapping)
        if stage == "project":
            return response
        cells = [trace["cell"] for trace in mapping["traces"] if trace["cell"] is not None]
    else:
        cells = payload.get("cells")
    response["verdict"] = timed("chord_evaluation", compare, payload.get("chord"), cells, detector_reason)
    return response


@research_only
@require_POST
@csrf_protect
def debug_api(request):
    if request.content_type != "application/json":
        return JsonResponse({"error": "Cần nội dung JSON."}, status=415)
    if is_rate_limited(request, scope="music_research_debug", limit=24, window_seconds=60):
        return JsonResponse({"error": "Đã đến giới hạn thử nghiệm. Hãy thử lại sau."}, status=429)
    try:
        length = int(request.META.get("CONTENT_LENGTH") or 0)
        if length <= 0 or length > 1_350_000 or len(request.body) > 1_350_000:
            return JsonResponse({"error": "Yêu cầu quá lớn hoặc thiếu nội dung."}, status=413)
        response = inspect_cv(_strict_json(request.body))
        return JsonResponse(response, json_dumps_params={"allow_nan": False})
    except RequestDataTooBig:
        return JsonResponse({"error": "Ảnh quá lớn."}, status=413)
    except DetectorUnavailable:
        return JsonResponse({"error": "Checkpoint hoặc runtime MediaPipe chưa sẵn sàng."}, status=503)
    except (ValueError, TypeError, RecursionError, UnicodeError) as exc:
        return JsonResponse({"error": str(exc)[:250]}, status=400)


class DatasetForm(forms.Form):
    code = forms.RegexField(r"^[a-zA-Z0-9_-]+$", max_length=64, label="Mã bộ dữ liệu")
    version = forms.RegexField(r"^[a-zA-Z0-9_.-]+$", max_length=40, label="Phiên bản")
    title = forms.CharField(max_length=180, label="Tên hiển thị")
    source_url = forms.URLField(required=False, max_length=500, label="URL nguồn")
    license_note = forms.CharField(max_length=500, label="Giấy phép và phạm vi sử dụng")
    retention_days = forms.IntegerField(min_value=1, max_value=730, initial=90, label="Số ngày lưu ảnh")
    rights_confirmed = forms.BooleanField(label="Tôi đã xác minh quyền thu thập và lưu ảnh riêng")
    allow_evaluation = forms.BooleanField(required=False, label="Nguồn cho phép đánh giá")
    allow_training = forms.BooleanField(required=False, label="Nguồn cho phép huấn luyện")

    def clean_source_url(self):
        url = self.cleaned_data["source_url"]
        if url:
            URLValidator(schemes=["http", "https"])(url)
        return url


class UploadForm(forms.Form):
    subject_code = forms.RegexField(r"^[a-zA-Z0-9_-]+$", max_length=64, label="Mã người chơi giả danh")
    session_id = forms.RegexField(r"^[a-zA-Z0-9_-]+$", max_length=64, label="Mã phiên ghi hình")
    consent_ref = forms.RegexField(r"^[a-zA-Z0-9_-]+$", max_length=160, label="Mã hồ sơ đồng ý")
    conditions = forms.ChoiceField(choices=data.CONDITIONS.items(), label="Điều kiện chụp")
    consent = forms.BooleanField(label="Người chơi đã đồng ý với phạm vi sử dụng của bộ dữ liệu")


def _scoped(actor):
    return Dataset.objects.filter(owner__isnull=False).filter(Q(owner=actor) | Q(reviewer=actor))


def _dataset(actor, pk):
    return get_object_or_404(_scoped(actor), pk=pk)


def _owner(dataset, actor):
    if dataset.owner_id != actor.pk:
        raise PermissionDenied("Chủ bộ dữ liệu mới được thực hiện thao tác này.")


@research_only
@require_http_methods(["GET", "POST"])
@csrf_protect
def datasets(request):
    form = DatasetForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        values = form.cleaned_data
        try:
            require_research_database()
            with transaction.atomic():
                dataset = Dataset.objects.create(
                    **{key: values[key] for key in ("code", "version", "title", "source_url", "license_note")},
                    modality="image", status="approved", owner=request.user,
                    research_config={key: values[key] for key in ("retention_days", "allow_evaluation", "allow_training")},
                )
                data.audit(dataset, request.user, "create")
            return redirect("aiassist:research_dataset", dataset_id=dataset.pk)
        except IntegrityError:
            form.add_error(None, "Mã và phiên bản đã được sử dụng.")
        except ValueError as exc:
            form.add_error(None, str(exc))
    page = Paginator(_scoped(request.user).order_by("-pk"), 20).get_page(request.GET.get("page"))
    return render(request, "aiassist/research/datasets.html", {"form": form, "page": page})


def _assign_reviewer(dataset, actor, username):
    require_research_database()
    account = get_user_model()
    reviewer = account.objects.filter(**{account.USERNAME_FIELD: username}).first()
    if reviewer is None or reviewer.pk == actor.pk or not _has_studio_access(reviewer):
        raise ValueError("Chọn tài khoản AI Studio khác chủ bộ dữ liệu.")
    with transaction.atomic():
        dataset = data.lock_dataset(dataset)
        dataset.reviewer = reviewer
        dataset.save(update_fields=["reviewer"])
        data.audit(dataset, actor, "assign_reviewer")


@research_only
@require_http_methods(["GET", "POST"])
@csrf_protect
def dataset_detail(request, dataset_id):
    dataset = _dataset(request.user, dataset_id)
    is_owner = dataset.owner_id == request.user.pk
    form = UploadForm()
    if request.method == "POST":
        _owner(dataset, request.user)
        action = request.POST.get("action")
        try:
            if action == "upload":
                form = UploadForm(request.POST)
                if form.is_valid():
                    values = {k: v for k, v in form.cleaned_data.items() if k != "consent"}
                    count = data.upload(dataset, request.user, request.FILES.getlist("images"), **values)
                    messages.success(request, f"Đã lưu riêng {count} ảnh.")
                    return redirect("aiassist:research_dataset", dataset_id=dataset.pk)
            elif action == "reviewer":
                _assign_reviewer(dataset, request.user, request.POST.get("reviewer", "").strip())
                return redirect("aiassist:research_dataset", dataset_id=dataset.pk)
            elif action == "split":
                seed = int(request.POST.get("seed", ""))
                if not 0 <= seed <= 2**32 - 1:
                    raise ValueError("Seed phải từ 0 đến 2³²−1.")
                data.create_split(dataset, request.user, seed)
                return redirect("aiassist:research_dataset", dataset_id=dataset.pk)
            elif action == "withdraw":
                if request.POST.get("confirm") != "yes":
                    raise ValueError("Cần xác nhận xóa dữ liệu và kết quả phụ thuộc.")
                data.withdraw(dataset, request.user, int(request.POST.get("subject", "")))
                return redirect("aiassist:research_dataset", dataset_id=dataset.pk)
            else:
                raise ValueError("Thao tác không hợp lệ.")
        except (ValueError, DatasetSubject.DoesNotExist) as exc:
            messages.error(request, str(exc))
    query = data.active_samples(dataset).select_related("subject").order_by("-pk")
    for param, field in (("chord", "annotation__target_chord"), ("player", "subject__subject_code"),
                         ("session", "annotation__session_id"), ("conditions", "annotation__conditions")):
        value = request.GET.get(param, "")[:64]
        if value:
            query = query.filter(**{field: value})
    issue = request.GET.get("error")
    if issue in data.ERRORS:
        query = query.filter(**{f"annotation__errors__{issue}": True})
    review_status = request.GET.get("review")
    if review_status in data.STATUSES:
        query = query.filter(review_status=review_status)
    if request.GET.get("suggestion") == "pending_review":
        query = query.filter(annotation__suggestion__status="pending_review")
    return render(request, "aiassist/research/dataset.html", {
        "dataset": dataset, "form": form, "is_owner": is_owner,
        "page": Paginator(query, 25).get_page(request.GET.get("page")),
        "conditions": data.CONDITIONS, "issues": data.ERRORS, "chords": CHORDS,
        "statuses": data.STATUSES, "subjects": dataset.datasetsubject_set.order_by("subject_code") if is_owner else (),
        "now_cutoff": data.cutoff(dataset), "filters": request.GET,
    })


@research_only
@require_GET
def photo(request, dataset_id, sample_id):
    dataset = _dataset(request.user, dataset_id)
    sample = get_object_or_404(data.active_samples(dataset), pk=sample_id)
    try:
        key = data.media_key(dataset, sample)
        asset = private_vault_storage.open(key, "rb")
    except (FileNotFoundError, ValueError):
        raise Http404 from None
    response = FileResponse(asset, content_type=sample.annotation["photo"]["mime"])
    response["X-Content-Type-Options"] = "nosniff"
    return response


@research_only
@require_POST
@csrf_protect
def suggest(request, dataset_id, sample_id):
    dataset = _dataset(request.user, dataset_id)
    _owner(dataset, request.user)
    sample = get_object_or_404(data.active_samples(dataset).select_related("subject"), pk=sample_id)
    if request.content_type != "application/json":
        return JsonResponse({"error": "Cần nội dung JSON."}, status=415)
    if is_rate_limited(request, scope="music_research_suggest", limit=12, window_seconds=60):
        return JsonResponse({"error": "Đã đến giới hạn đề xuất, thử lại sau."}, status=429)
    try:
        if not 0 < int(request.META.get("CONTENT_LENGTH") or 0) <= 4_096 or len(request.body) > 4_096:
            return JsonResponse({"error": "Yêu cầu quá lớn hoặc thiếu nội dung."}, status=413)
        payload = _strict_json(request.body)
        if not isinstance(payload, dict) or type(payload.get("version")) is not int:
            raise ValueError("Thiếu phiên bản nhãn.")
        result = review_suggestions.generate(dataset, sample, request.user, payload["version"],
                                             nut=payload.get("nut"), towards=payload.get("towards"))
        return JsonResponse(result, json_dumps_params={"allow_nan": False})
    except RequestDataTooBig:
        return JsonResponse({"error": "Yêu cầu quá lớn."}, status=413)
    except (ValueError, TypeError, RecursionError, OSError, DatasetSample.DoesNotExist) as exc:
        detail = str(exc)[:250] if isinstance(exc, (ValueError, TypeError)) else "Không thể đọc ảnh hoặc đề xuất."
        return JsonResponse({"error": detail}, status=400)


@research_only
@require_http_methods(["GET", "POST"])
@csrf_protect
def annotation(request, dataset_id, sample_id):
    dataset = _dataset(request.user, dataset_id)
    sample = get_object_or_404(data.active_samples(dataset).select_related("subject"), pk=sample_id)
    is_owner = dataset.owner_id == request.user.pk
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            version = int(request.POST.get("version", ""))
            if action == "save":
                _owner(dataset, request.user)
                payload = request.POST.get("label", "")
                if len(payload) > 24_000:
                    raise ValueError("Nhãn quá lớn.")
                data.save_label(dataset, sample.pk, request.user, version, _strict_json(payload))
            elif action in ("accept_suggestion", "reject_suggestion"):
                if action == "accept_suggestion" and request.POST.get("checked_visual") != "yes":
                    raise ValueError("Cần kiểm tra đề xuất trên ảnh trước khi cho dùng trong bản nháp.")
                review_suggestions.review(dataset, sample.pk, request.user, version, request.POST.get("suggestion_id"),
                                          accepted=action == "accept_suggestion")
            else:
                if action == "approve" and request.POST.get("independent") != "yes":
                    raise ValueError("Cần xác nhận đã đối chiếu nhãn độc lập.")
                data.transition(dataset, sample.pk, request.user, version, action)
            return redirect("aiassist:research_annotation", dataset_id=dataset.pk, sample_id=sample.pk)
        except (ValueError, TypeError, RecursionError, DatasetSample.DoesNotExist) as exc:
            messages.error(request, str(exc)[:250])
    voicings = list(Voicing.objects.filter(chord__instrument__code="guitar-acoustic",
                                           chord__symbol__in=CHORDS)
                    .order_by("chord__symbol", "code").values("chord__symbol", "code"))
    suggestion = sample.annotation.get("suggestion", {})
    editable = is_owner and sample.review_status in ("draft", "annotated", "rejected")
    return render(request, "aiassist/research/annotation.html", {
        "sample": sample, "dataset": dataset, "is_owner": is_owner,
        "editable": editable,
        "can_suggest": editable and sample.subject.split != "test",
        "may_review_suggestion": dataset.reviewer_id == request.user.pk and suggestion.get("status") == "pending_review"
                                 and sample.subject.split != "test",
        "may_review": dataset.reviewer_id == request.user.pk and sample.review_status == "pending_review",
        "state_label": data.STATUSES[sample.review_status], "issues": data.ERRORS, "chords": CHORDS,
        "voicings": voicings, "fingers": ((8, "Trỏ"), (12, "Giữa"), (16, "Áp út"), (20, "Út")),
        "strings": range(6, 0, -1),
    })


def _download(body, mime, name):
    response = HttpResponse(body, content_type=mime)
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    response["X-Content-Type-Options"] = "nosniff"
    return response


@research_only
@require_GET
def dataset_export(request, dataset_id, format):
    dataset = _dataset(request.user, dataset_id)
    _owner(dataset, request.user)
    if format not in ("json", "jsonl", "csv"):
        raise Http404
    try:
        manifest = data.export(dataset)
    except (ValueError, OSError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain; charset=utf-8")
    if format == "json":
        body, mime = json.dumps(manifest, ensure_ascii=False, indent=2), "application/json"
    elif format == "jsonl":
        source = {k: manifest[k] for k in ("dataset", "version", "source", "license")}
        body = "".join(json.dumps({**row, **source}, ensure_ascii=False) + "\n" for row in manifest["samples"])
        mime = "application/x-ndjson"
    else:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(("sample_key", "split", "sha256", "media_ref", "target_chord", "version", "source"))
        for row in manifest["samples"]:
            version = dataset.version
            if version.startswith(("-", "+", "=", "@")):
                version = "'" + version
            writer.writerow((row["sample_key"], row["split"], row["sha256"], row["media_ref"],
                             row["annotation"]["target_chord"], version, dataset.source_url))
        body, mime = buffer.getvalue(), "text/csv; charset=utf-8"
    return _download(body, mime, f"dataset-{dataset_id}.{format}")


class RegistryForm(forms.Form):
    code = forms.RegexField(r"^[a-zA-Z0-9_-]+$", max_length=64, label="Mã mô hình")
    version = forms.RegexField(r"^[a-zA-Z0-9_.-]+$", max_length=40, label="Phiên bản")
    sha256 = forms.RegexField(r"^[0-9a-f]{64}$", label="SHA-256 của checkpoint")
    adapter = forms.ChoiceField(choices=(("mediapipe", "MediaPipe Hand Landmarker"), ("external", "Adapter nghiên cứu khác")),
                               label="Adapter")


@research_only
@require_http_methods(["GET", "POST"])
@csrf_protect
def experiments(request):
    form = RegistryForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        values = form.cleaned_data
        try:
            require_research_database()
            with transaction.atomic():
                model = ModelVersion.objects.create(
                    code=values["code"], version=values["version"], sha256=values["sha256"],
                    modality="position", status="planned", config={"adapter": values["adapter"]},
                )
                AuditLog.write(request.user, "music_research.register", f"model:{model.pk}")
            return redirect("aiassist:research_experiments")
        except IntegrityError:
            form.add_error(None, "Mã và phiên bản mô hình đã tồn tại.")
        except ValueError as exc:
            form.add_error(None, str(exc))
    runs = EvaluationRun.objects.filter(dataset__in=_scoped(request.user)).select_related("model_version", "dataset")
    selected = list(runs.filter(pk__in=[p for p in request.GET.getlist("compare")[:2] if p.isascii() and p.isdigit() and len(p) <= 12]))
    return render(request, "aiassist/research/experiments.html", {
        "form": form, "runs": runs.order_by("-pk")[:30], "selected": selected,
        "models": ModelVersion.objects.order_by("-pk")[:50],
    })


@research_only
@require_GET
def run_export(request, run_id, format):
    run = get_object_or_404(EvaluationRun.objects.filter(dataset__in=_scoped(request.user)), pk=run_id,
                           status="completed")
    report = {"experiment_id": run.code, "protocol": run.protocol, "metrics": run.metrics}
    if format == "json":
        return _download(json.dumps(report, ensure_ascii=False, indent=2), "application/json", f"run-{run_id}.json")
    if format == "md":
        body = f"# {run.code}\n\n```json\n{json.dumps(report, ensure_ascii=False, indent=2)}\n```\n"
        return _download(body, "text/markdown; charset=utf-8", f"run-{run_id}.md")
    raise Http404
