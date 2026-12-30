"""Chạy thử hoặc nhập danh sách ảnh nghiên cứu do chủ dữ liệu cung cấp, trong máy."""

import json
import re
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError

from aiassist.music_coach.geometry import point
from aiassist.music_coach.research.annotations import verified_media
from aiassist.views import _has_studio_access
from music_coach_data import studio
from music_coach_data.models import Dataset, DatasetSample, DatasetSubject
from music_coach_data.research import safe_media_ref
from music_coach_data.research_db import require_research_database

ALLOWED_SUFFIXES = {"." + suffix: mime for suffix, mime in studio.FORMATS.values()}
ALLOWED_SUFFIXES[".jpeg"] = ALLOWED_SUFFIXES[".jpg"]


def _identifier(value, length):
    return isinstance(value, str) and len(value) <= length and re.fullmatch(r"[a-zA-Z0-9_-]+", value)


def _file(root, item):
    safe_media_ref(item["media_ref"])
    path = verified_media(root, item)
    mime = ALLOWED_SUFFIXES.get(path.suffix.lower())
    if not mime or not 0 < path.stat().st_size <= studio.MAX_BYTES:
        raise ValueError("Ảnh phải là JPEG/PNG/WebP và không vượt 6 MiB.")
    with path.open("rb") as stream:
        raw = stream.read(studio.MAX_BYTES + 1)
    if len(raw) > studio.MAX_BYTES or sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError("Ảnh đã đổi trong khi chuẩn bị nhập.")
    return SimpleUploadedFile("intake" + path.suffix.lower(), raw, mime)


def load_manifest(path):
    if path.stat().st_size > 1_000_000:
        raise ValueError("Manifest vượt giới hạn 1 MB.")
    manifest = json.loads(path.read_bytes())
    if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        raise ValueError("Manifest cần schema_version 1.")
    rows = manifest.get("samples")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise ValueError("Manifest cần 1 đến 500 ảnh.")
    for item in rows:
        if not isinstance(item, dict) or item.get("consent_confirmed") is not True:
            raise ValueError("Mỗi ảnh phải có xác nhận quyền sử dụng.")
        for name, maximum in (("subject_code", 64), ("session_id", 64), ("consent_ref", 160)):
            if not _identifier(item.get(name), maximum):
                raise ValueError(f"Thiếu hoặc sai định danh đã xác minh: {name}.")
        if not isinstance(item.get("sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"]):
            raise ValueError("Cần checksum SHA-256 cho từng ảnh.")
        if item.get("conditions") not in tuple(studio.CONDITIONS):
            raise ValueError("Điều kiện chụp không hợp lệ.")
        roi = item.get("board_roi")
        if roi is not None:
            if not isinstance(roi, list) or not 3 <= len(roi) <= 32:
                raise ValueError("Polygon nguồn cần 3 đến 32 đỉnh chuẩn hóa.")
            item["board_roi"] = [list(point(xy)) for xy in roi]
    return rows


class Command(BaseCommand):
    help = "Preflight or import a local image manifest. --apply writes only to a verified research database."

    def add_arguments(self, parser):
        parser.add_argument("--dataset", required=True)
        parser.add_argument("--dataset-version", required=True)
        parser.add_argument("--owner", required=True)
        parser.add_argument("--manifest", required=True, type=Path)
        parser.add_argument("--media-root", required=True, type=Path)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        try:
            if options["apply"]:
                require_research_database()
            dataset = Dataset.objects.select_related("owner").get(
                code=options["dataset"], version=options["dataset_version"], status="approved", owner__isnull=False,
            )
            actor = dataset.owner
            if getattr(actor, get_user_model().USERNAME_FIELD) != options["owner"] or not _has_studio_access(actor):
                raise ValueError("Cần chỉ định đúng chủ bộ dữ liệu có quyền AI Studio.")
            rows = load_manifest(options["manifest"])
            pending, retained = self._preflight(dataset, rows, options["media_root"])
            self.stdout.write(f"Preflight: {len(rows)} verified, {retained} already present, "
                              f"{sum(len(items) for items in pending.values())} new.")
            if options["apply"]:
                self._apply(dataset, actor, pending, options["media_root"])
            else:
                self.stdout.write("Dry-run: database and storage unchanged.")
        except (KeyError, TypeError, Dataset.DoesNotExist, OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc

    @staticmethod
    def _preflight(dataset, rows, media_root):
        seen, protected = set(), studio._protected_digests()
        known = {row.sha256: row for row in DatasetSample.objects.filter(subject__dataset=dataset).select_related("subject")}
        consents = {row.subject_code: row.consent_ref if row.consent_status == "granted" else None
                    for row in DatasetSubject.objects.filter(dataset=dataset)}
        pending = defaultdict(list)
        retained = 0
        for row in rows:
            digest = row["sha256"]
            if digest in seen or digest in protected:
                raise ValueError("Checksum trùng trong manifest hoặc thuộc corpus hồi quy.")
            seen.add(digest)
            studio.validate_upload(_file(media_root, row))
            group = (row["subject_code"], row["session_id"], row["consent_ref"], row["conditions"])
            subject, _, consent, _ = group
            if consents.setdefault(subject, consent) != consent:
                raise ValueError("Các hồ sơ đồng ý của cùng người chơi không khớp.")
            if digest in known:
                sample = known[digest]
                if (sample.subject.subject_code, sample.annotation["session_id"], sample.subject.consent_ref,
                        sample.annotation["conditions"]) != group or sample.annotation.get("source_roi") != row.get("board_roi"):
                    raise ValueError("Checksum đã có với metadata khác. Giữ nguyên dữ liệu cũ.")
                retained += 1
            else:
                pending[group].append(row)
        if pending and studio._test_recorded(dataset):
            raise ValueError("Phiên bản đã ghi kết quả test. Sử dụng phiên bản mới.")
        return pending, retained

    def _apply(self, dataset, actor, groups, media_root):
        inserted = 0
        for (subject, session, consent, conditions), rows in groups.items():
            for offset in range(0, len(rows), 4):
                subset = rows[offset:offset + 4]
                inserted += studio.upload(
                    dataset, actor, [_file(media_root, row) for row in subset],
                    subject_code=subject, session_id=session, consent_ref=consent, conditions=conditions,
                    source_rois={row["sha256"]: row["board_roi"] for row in subset if "board_roi" in row},
                )
        self.stdout.write(f"Imported {inserted} images as drafts.")
