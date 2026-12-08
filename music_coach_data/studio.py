"""Private storage, review and export for datasets managed through AI Studio."""

import json
import random
import re
from collections import defaultdict
from datetime import timedelta
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from PIL import Image, UnidentifiedImageError

from accounts.models import AuditLog
from aiassist.music_coach.research.annotations import (
    SPLITS,
    validate_sample,
    validate_splits,
    verified_media,
)
from aiassist.music_coach.research.experiment import REGRESSION
from core.storage import private_vault_storage

from .models import Dataset, DatasetSample, DatasetSubject, EvaluationRun, Voicing
from .research import reviewed_manifest, safe_media_ref
from .research_db import require_research_database

PREFIX = "music-coach-research"
MAX_FILES = 8
MAX_BYTES = 6 * 1024 * 1024
MAX_BATCH = 24 * 1024 * 1024
FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}
CONDITIONS = {"normal": "Bình thường", "low_light": "Thiếu sáng", "angled": "Góc xiên", "occluded": "Che khuất", "other": "Khác"}
ERRORS = {"wrong_string": "Sai dây", "wrong_fret": "Sai ngăn", "missing": "Thiếu vị trí",
          "extra": "Thừa vị trí", "occluded": "Che khuất", "insufficient_evidence": "Thiếu bằng chứng"}
STATUSES = {"draft": "Bản nháp", "annotated": "Đã gán nhãn", "pending_review": "Chờ duyệt",
            "approved": "Đã duyệt", "rejected": "Từ chối"}
LABEL_FIELDS = ("target_chord", "voicing_code", "actual_voicing", "hand_count", "visibility", "verdict",
                "corners", "wire_ends", "fingers", "contact_labels_complete", "strings", "errors")


def audit(dataset, actor, action, **metadata):
    AuditLog.write(actor, "music_research." + action, f"dataset:{dataset.pk}", metadata=metadata)


def lock_dataset(dataset):
    return Dataset.objects.select_for_update().get(pk=dataset.pk)


def _test_recorded(dataset):
    return EvaluationRun.objects.filter(dataset=dataset, split="test").exclude(status="invalidated").exists()


def _wipe_split(dataset):
    if dataset.research_config.pop("split", None) is not None:
        dataset.save(update_fields=["research_config"])
        DatasetSubject.objects.filter(dataset=dataset).update(split="unassigned")


def cutoff(dataset):
    return timezone.now() - timedelta(days=dataset.research_config.get("retention_days", 90))


def active_samples(dataset):
    return DatasetSample.objects.filter(subject__dataset=dataset, subject__consent_status="granted",
                                        created_at__gte=cutoff(dataset))


def media_key(dataset, sample):
    key = safe_media_ref(sample.media_ref)
    if not key.startswith(f"{PREFIX}/{dataset.pk}/"):
        raise ValueError("Ảnh không nằm trong kho của bộ dữ liệu này.")
    return key


def _protected_digests():
    return {row["sha256"] for row in json.loads(REGRESSION.read_bytes())}


def validate_upload(file):
    if not 0 < file.size <= MAX_BYTES:
        raise ValueError("Ảnh phải nhỏ hơn hoặc bằng 6 MiB.")
    try:
        with Image.open(file) as image:
            width, height = image.size
            if image.format not in FORMATS or getattr(image, "is_animated", False):
                raise ValueError("Chỉ chấp nhận ảnh JPEG, PNG hoặc WebP tĩnh.")
            extension, mime = FORMATS[image.format]
            if file.content_type != mime:
                raise ValueError("Kiểu MIME không khớp nội dung ảnh.")
            if min(width, height) < 64 or width * height > 6_000_000:
                raise ValueError("Ảnh cần cạnh tối thiểu 64 px và tối đa 6 megapixel.")
            image.verify()
        file.seek(0)
        with Image.open(file) as image:
            image.load()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("Ảnh lỗi hoặc không đọc được.") from exc
    file.seek(0)
    raw = file.read(MAX_BYTES + 1)
    if len(raw) != file.size:
        raise ValueError("Kích thước ảnh không nhất quán.")
    return raw, extension, {"width": width, "height": height, "mime": mime, "bytes": len(raw)}


def upload(dataset, actor, files, *, subject_code, session_id, consent_ref, conditions, source_rois=None):
    require_research_database()
    if not 0 < len(files) <= MAX_FILES or sum(file.size for file in files) > MAX_BATCH:
        raise ValueError("Chọn tối đa 8 ảnh và 24 MiB mỗi lượt.")
    protected = _protected_digests()
    batch = {}
    for file in files:
        raw, extension, info = validate_upload(file)
        digest = sha256(raw).hexdigest()
        if digest in protected:
            raise ValueError("Ảnh thuộc tập hồi quy giữ riêng.")
        if digest in batch:
            raise ValueError("Có ảnh trùng trong lượt tải lên.")
        batch[digest] = (raw, extension, info)

    written = []
    try:
        with transaction.atomic():
            dataset = lock_dataset(dataset)
            if dataset.owner_id != actor.pk or dataset.status != "approved" or _test_recorded(dataset):
                raise ValueError("Cần bộ dữ liệu có quyền đã xác nhận và chưa chạy tập test.")
            subject, _ = DatasetSubject.objects.get_or_create(
                dataset=dataset, subject_code=subject_code,
                defaults={"split": "unassigned", "consent_ref": consent_ref, "consent_status": "granted"},
            )
            if subject.consent_ref != consent_ref or subject.consent_status != "granted":
                raise ValueError("Tham chiếu đồng ý không khớp hồ sơ đã đăng ký.")
            if DatasetSample.objects.filter(subject__dataset=dataset, sha256__in=batch).exists():
                raise ValueError("Có ảnh đã tồn tại trong bộ dữ liệu.")
            _wipe_split(dataset)
            for digest, (raw, extension, photo) in batch.items():
                sample_key = uuid4().hex
                key = private_vault_storage.save(f"{PREFIX}/{dataset.pk}/{sample_key}.{extension}", ContentFile(raw))
                written.append(key)
                metadata = {"session_id": session_id, "conditions": conditions, "photo": photo, "label_version": 0}
                if source_rois and digest in source_rois:
                    metadata["source_roi"] = source_rois[digest]
                DatasetSample.objects.create(
                    subject=subject, sample_key=sample_key, media_ref=key, sha256=digest,
                    annotation=metadata,
                )
            audit(dataset, actor, "upload", count=len(written))
    except Exception:
        for key in written:
            private_vault_storage.delete(key)
        raise
    return len(written)


def record(sample, split=None):
    return {"schema_version": 1, "sample_key": sample.sample_key, "subject_code": sample.subject.subject_code,
            "split": split or sample.subject.split, "media_ref": sample.media_ref, "sha256": sample.sha256,
            "annotation": sample.annotation}


def _locked_sample(dataset, pk):
    return active_samples(dataset).select_related("subject").get(pk=pk)


def _version(sample, requested):
    if sample.annotation.get("label_version") != requested:
        raise ValueError("Nhãn đã thay đổi. Tải lại ảnh để tiếp tục.")


def _ensure_unfrozen(dataset, sample):
    if sample.subject.split == "test" and _test_recorded(dataset):
        raise ValueError("Nhãn test đã được đóng băng trong phiên bản này.")


@transaction.atomic
def save_label(dataset, pk, actor, version, posted):
    require_research_database()
    dataset = lock_dataset(dataset)
    if dataset.owner_id != actor.pk:
        raise ValueError("Chủ bộ dữ liệu mới được sửa nhãn.")
    sample = _locked_sample(dataset, pk)
    _ensure_unfrozen(dataset, sample)
    _version(sample, version)
    if sample.review_status not in ("draft", "annotated", "rejected"):
        raise ValueError("Nhãn đang chờ duyệt hoặc đã duyệt.")
    if not isinstance(posted, dict):
        raise TypeError("Cần nhãn JSON hợp lệ.")
    old = sample.annotation
    label = {key: posted.get(key) for key in LABEL_FIELDS}
    label.update({key: old[key] for key in ("session_id", "conditions", "photo", "source_roi", "suggestion") if key in old})
    revisions = list(old.get("revisions", []))
    if version:
        revisions.append({"version": version, "status": sample.review_status,
                          "label": {key: old.get(key) for key in LABEL_FIELDS},
                          "source": old.get("label_source", "manual"), "saved_at": old.get("label_saved_at")})
    source = old.get("label_source", "manual")
    applied = posted.get("suggestion_id")
    if applied:
        proposal = old.get("suggestion", {})
        if proposal.get("id") != applied or proposal.get("status") != "reviewed_for_draft":
            raise ValueError("Đề xuất chưa được người duyệt xác nhận cho bản nháp.")
        source = "manual_with_reviewed_suggestion"
    label.update(label_source=source, label_version=version + 1, label_saved_at=timezone.now().isoformat(),
                 review_log=old.get("review_log", []), revisions=revisions)
    states, issues = label["strings"], label["errors"]
    if not isinstance(states, dict) or set(states) != set("123456") or any(
        value not in ("open", "pressed", "muted", "unknown") for value in states.values()
    ):
        raise ValueError("Chọn trạng thái cho sáu dây.")
    if not isinstance(issues, dict) or set(issues) - ERRORS.keys() or not all(v is True for v in issues.values()):
        raise ValueError("Loại lỗi không hợp lệ.")
    if label["actual_voicing"] and (not isinstance(label["actual_voicing"], str)
                                   or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", label["actual_voicing"])):
        raise ValueError("Mã thế bấm quan sát không hợp lệ.")
    sample.annotation = label
    validate_sample(record(sample, "train"), reviewed=False)
    label["fingers"] = {
        key: {"visibility": finger["visibility"], "tip": finger.get("tip"),
              "contact": {k: finger["contact"].get(k) for k in ("state", "xy", "string", "fret")}}
        for key, finger in label["fingers"].items()
    }
    if not Voicing.objects.filter(chord__instrument__code="guitar-acoustic", chord__symbol=label["target_chord"],
                                  code=label["voicing_code"]).exists():
        raise ValueError("Hợp âm và thế bấm mục tiêu không có trong danh mục.")
    sample.review_status = "annotated"
    sample.save(update_fields=["annotation", "review_status"])
    audit(dataset, actor, "annotate", sample=sample.pk, version=version + 1)


@transaction.atomic
def transition(dataset, pk, actor, version, action):
    require_research_database()
    dataset = lock_dataset(dataset)
    sample = _locked_sample(dataset, pk)
    _ensure_unfrozen(dataset, sample)
    _version(sample, version)
    if action == "submit" and dataset.owner_id == actor.pk and sample.review_status == "annotated":
        if dataset.reviewer_id is None:
            raise ValueError("Chỉ định người duyệt độc lập trước khi gửi.")
        sample.review_status = "pending_review"
    elif (action in ("approve", "reject") and dataset.reviewer_id == actor.pk
          and dataset.owner_id != actor.pk and sample.review_status == "pending_review"):
        decision = {"source": "independent_manual", "reviewer_id": f"reviewer-{actor.pk}",
                    "date": timezone.localdate().isoformat(), "at": timezone.now().isoformat(),
                    "version": version, "decision": action}
        sample.annotation.setdefault("review_log", []).append(decision)
        if action == "approve":
            sample.annotation["review"] = decision
            validate_sample(record(sample, "train"))
        sample.review_status = "approved" if action == "approve" else "rejected"
    else:
        raise ValueError("Trạng thái hoặc quyền duyệt không hợp lệ.")
    sample.save(update_fields=["annotation", "review_status"])
    audit(dataset, actor, action, sample=sample.pk, version=version)


def grouped_splits(subject_sessions, seed):
    """Treat participants connected by shared recording sessions as one unit."""
    participants = {key: key for key in subject_sessions}

    def root(key):
        while key != participants[key]:
            key = participants[key]
        return key

    first = {}
    for subject, sessions in sorted(subject_sessions.items()):
        for session in sorted(sessions):
            other = first.setdefault(session, subject)
            participants[root(subject)] = root(other)
    groups = defaultdict(list)
    for subject in sorted(participants):
        groups[root(subject)].append(subject)
    groups = sorted(groups.values())
    random.Random(seed).shuffle(groups)
    total = len(groups)
    if total < 3:
        raise ValueError("Cần ít nhất ba nhóm người chơi/phiên độc lập để chia Train, Validation và Test.")
    held_out = max(1, total // 5)
    splits = [*[SPLITS[0]] * (total - 2 * held_out), *[SPLITS[1]] * held_out, *[SPLITS[2]] * held_out]
    return {subject: split for group, split in zip(groups, splits) for subject in group}


@transaction.atomic
def create_split(dataset, actor, seed):
    require_research_database()
    dataset = lock_dataset(dataset)
    if dataset.owner_id != actor.pk or _test_recorded(dataset):
        raise ValueError("Cần phiên bản mới để thay đổi split sau khi kiểm tra test.")
    active = list(active_samples(dataset).select_related("subject"))
    groups = defaultdict(set)
    for sample in active:
        groups[sample.subject.subject_code].add(sample.annotation["session_id"])
    assignments = grouped_splits(groups, seed)
    if any(assignments[row.subject.subject_code] == "test" and row.annotation.get("suggestion") for row in active):
        raise ValueError("Tập test phải độc lập với đề xuất mô hình. Chốt split trước khi yêu cầu đề xuất.")
    manifest = [{"sample_key": row.sample_key, "sha256": row.sha256,
                 "split": assignments[row.subject.subject_code]} for row in sorted(active, key=lambda r: r.sample_key)]
    for split in SPLITS:
        DatasetSubject.objects.filter(dataset=dataset, subject_code__in=[
            code for code, assigned in assignments.items() if assigned == split
        ]).update(split=split)
    dataset.research_config["split"] = {"seed": seed, "method": "held_out_players_and_sessions",
                                         "manifest": manifest}
    dataset.save(update_fields=["research_config"])
    audit(dataset, actor, "split", seed=seed, groups=len(assignments))


@transaction.atomic
def export(dataset):
    dataset = lock_dataset(dataset)
    split = dataset.research_config.get("split")
    if not split or not dataset.research_config.get("allow_evaluation"):
        raise ValueError("Cần chia tập và có đồng ý sử dụng cho đánh giá.")
    allowed = set(active_samples(dataset).filter(review_status="approved").values_list("sample_key", flat=True))
    manifest = {row["sample_key"]: (row["sha256"], row["split"]) for row in split["manifest"]}
    samples = []
    for name in SPLITS:
        for row in reviewed_manifest(dataset, name):
            if row["sample_key"] not in allowed:
                continue
            if manifest.get(row["sample_key"]) != (row["sha256"], name):
                raise ValueError("Ảnh hoặc split không khớp manifest đã chốt.")
            if name == "test" and row["annotation"].get("suggestion"):
                raise ValueError("Manifest test chứa mẫu từng hiển thị đề xuất mô hình.")
            row["annotation"] = {key: value for key, value in row["annotation"].items()
                                 if key in LABEL_FIELDS + ("session_id", "conditions", "label_source", "label_version", "review")}
            # Retain the review proof and drop the account-linked pseudonym from exports.
            row["annotation"]["review"] = {**row["annotation"]["review"], "reviewer_id": "independent-review"}
            row["schema_version"] = 1
            verified_media(Path(settings.PRIVATE_VAULT_ROOT), row)
            samples.append(row)
    if not samples:
        raise ValueError("Chưa có nhãn đã duyệt để xuất.")
    validate_splits(samples, _protected_digests())
    return {"schema_version": 1, "dataset": dataset.code, "version": dataset.version,
            "source": dataset.source_url, "license": dataset.license_note, "rights_reviewed": True,
            "usage": {"evaluation": True, "training": dataset.research_config.get("allow_training", False)},
            "split": {"method": split["method"], "seed": split["seed"]}, "samples": samples}


@transaction.atomic
def withdraw(dataset, actor, subject_id):
    require_research_database()
    dataset = lock_dataset(dataset)
    if dataset.owner_id != actor.pk:
        raise ValueError("Chủ bộ dữ liệu mới được xóa dữ liệu người tham gia.")
    subject = DatasetSubject.objects.get(pk=subject_id, dataset=dataset)
    keys = [media_key(dataset, sample) for sample in subject.datasetsample_set.all()]
    subject.delete()
    _wipe_split(dataset)
    EvaluationRun.objects.filter(dataset=dataset).update(status="invalidated", metrics={}, protocol={})
    audit(dataset, actor, "withdraw", removed=len(keys))
    for key in keys:
        transaction.on_commit(lambda k=key: private_vault_storage.delete(k), robust=True)
