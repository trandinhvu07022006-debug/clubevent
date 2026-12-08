"""Keep detector suggestions separate from the human annotation workflow."""

from hashlib import file_digest
from uuid import uuid4

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from PIL import Image

from aiassist.music_coach.research.suggestions import suggest_labels
from core.storage import private_vault_storage

from . import studio
from .research_db import require_research_database


def _eligible(dataset, sample):
    if dataset.status != "approved" or sample.subject.split == "test":
        raise ValueError("Đề xuất chỉ dành cho dữ liệu nghiên cứu ngoài tập test.")
    if sample.review_status not in ("draft", "annotated", "rejected"):
        raise ValueError("Chỉ tạo hoặc duyệt đề xuất trong bản nháp.")


def generate(dataset, sample, actor, version, *, nut=None, towards=None):
    require_research_database()
    if dataset.owner_id != actor.pk:
        raise ValueError("Chỉ chủ bộ dữ liệu mới được tạo đề xuất.")
    _eligible(dataset, sample)
    studio._version(sample, version)
    with private_vault_storage.open(studio.media_key(dataset, sample), "rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != sample.sha256:
            raise ValueError("Ảnh riêng không khớp checksum lưu trữ.")
        stream.seek(0)
        with Image.open(stream) as image:
            suggestion = suggest_labels(image, settings.MUSIC_COACH_MODEL_PATH, nut=nut, towards=towards,
                                         roi=sample.annotation.get("source_roi"))
    if not suggestion["fingertips"] and not suggestion["board"]["corners"]:
        return suggestion
    with transaction.atomic():
        dataset = studio.lock_dataset(dataset)
        current = studio._locked_sample(dataset, sample.pk)
        _eligible(dataset, current)
        studio._version(current, version)
        if (dataset.owner_id != actor.pk or sample.sha256 != current.sha256
                or current.annotation.get("suggestion") != sample.annotation.get("suggestion")):
            raise ValueError("Ảnh hoặc đề xuất vừa thay đổi. Tải lại trước khi thử tiếp.")
        suggestion.update(id=uuid4().hex, created_at=timezone.now().isoformat())
        current.annotation["suggestion"] = suggestion
        current.save(update_fields=["annotation"])
        studio.audit(dataset, actor, "suggest", sample=sample.pk, version=version)
    return suggestion


@transaction.atomic
def review(dataset, sample_pk, actor, version, suggestion_id, accepted):
    require_research_database()
    dataset = studio.lock_dataset(dataset)
    if dataset.reviewer_id != actor.pk or dataset.owner_id == actor.pk:
        raise ValueError("Chỉ người duyệt độc lập được chỉ định mới được duyệt đề xuất.")
    sample = studio._locked_sample(dataset, sample_pk)
    _eligible(dataset, sample)
    studio._version(sample, version)
    proposal = sample.annotation.get("suggestion", {})
    if proposal.get("id") != suggestion_id or proposal.get("status") != "pending_review":
        raise ValueError("Đề xuất đã thay đổi hoặc không còn chờ duyệt.")
    proposal.update(status="reviewed_for_draft" if accepted else "rejected",
                    reviewed_at=timezone.now().isoformat(), reviewer_id=actor.pk)
    sample.save(update_fields=["annotation"])
    studio.audit(dataset, actor, "review_suggestion", sample=sample_pk, version=version, accepted=accepted)
