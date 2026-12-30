"""Chuyển nhãn của phòng thử ngoại tuyến sang lược đồ dữ liệu Music Coach sẵn có."""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from aiassist.music_coach.research.annotations import validate_sample, validate_splits, verified_media
from aiassist.music_coach.research.experiment import REGRESSION
from music_coach_data.models import Dataset, DatasetSample, DatasetSubject, Voicing
from music_coach_data.research import ALLOWED_SPLITS, reviewed_manifest
from music_coach_data.research_db import require_research_database


class Command(BaseCommand):
    help = "Validate or append a Dataset Lab sample, or export approved labels for offline evaluation."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=("import", "export"))
        parser.add_argument("--dataset", required=True)
        parser.add_argument("--dataset-version", required=True)
        parser.add_argument("--file", required=True, type=Path)
        parser.add_argument("--private-media", required=True, type=Path)
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--reviewed", action="store_true")

    def handle(self, *args, **options):
        if str(getattr(settings, "KMG_ENV", "")).lower() in ("prod", "production"):
            raise CommandError("Use a research database and private media root.")
        protected = {sample["sha256"] for sample in json.loads(REGRESSION.read_bytes())}
        try:
            if options["action"] == "import":
                self._import(options, protected)
            else:
                if options["apply"] or options["reviewed"]:
                    raise ValueError("--apply and --reviewed are import options.")
                self._export(options, protected)
        except (OSError, ValueError, TypeError, KeyError, Dataset.DoesNotExist, DatasetSubject.DoesNotExist) as exc:
            raise CommandError(str(exc)) from exc

    def _import(self, options, protected):
        if options["apply"]:
            require_research_database()
        sample = json.loads(options["file"].read_bytes())
        annotation = validate_sample(sample, reviewed=options["reviewed"])
        if sample["sha256"] in protected:
            raise ValueError("The protected exploratory set cannot be imported into the pilot.")
        verified_media(options["private_media"], sample)
        if not options["reviewed"] and annotation.get("review") is not None:
            raise ValueError("Use --reviewed for independently countersigned labels.")
        with transaction.atomic():
            dataset = Dataset.objects.select_for_update().get(code=options["dataset"], version=options["dataset_version"])
            if dataset.owner_id is not None:
                raise ValueError("Use the AI Studio upload and review workflow for managed datasets.")
            subject = DatasetSubject.objects.get(dataset=dataset, subject_code=sample["subject_code"])
            if dataset.status != "approved" or not dataset.license_note.strip():
                raise ValueError("Dataset rights must be approved before import.")
            if subject.split != sample["split"] or subject.consent_status != "granted" or not subject.consent_ref.strip():
                raise ValueError("Use the registered participant split and a valid consent reference.")
            if not Voicing.objects.filter(
                chord__instrument__code="guitar-acoustic", chord__symbol=annotation["target_chord"],
                code=annotation["voicing_code"]
            ).exists():
                raise ValueError("The target chord/voicing is missing from the catalog.")
            rows = DatasetSample.objects.filter(subject__dataset=dataset)
            if rows.filter(sha256=sample["sha256"]).exists() or rows.filter(sample_key=sample["sample_key"]).exists():
                raise ValueError("Sample ID or image already present. Existing data is immutable in this tool.")
            if rows.filter(annotation__session_id=annotation["session_id"]).exclude(subject__split=subject.split).exists():
                raise ValueError("A recording session cannot cross dataset splits.")
            if options["apply"]:
                DatasetSample.objects.create(
                    subject=subject, sample_key=sample["sample_key"], media_ref=sample["media_ref"],
                    sha256=sample["sha256"], annotation=annotation,
                    review_status="approved" if options["reviewed"] else "draft",
                )
        self.stdout.write("Inserted one sample." if options["apply"] else "Sample valid. Database unchanged.")

    def _export(self, options, protected):
        dataset = Dataset.objects.get(code=options["dataset"], version=options["dataset_version"])
        if dataset.owner_id is not None:
            raise ValueError("Use the AI Studio export for managed datasets.")
        if dataset.status != "approved" or not dataset.license_note.strip():
            raise ValueError("Dataset rights must be approved before export.")
        samples = [
            {"schema_version": 1, **row}
            for split in sorted(ALLOWED_SPLITS)
            for row in reviewed_manifest(dataset, split)
        ]
        if not samples:
            raise ValueError("There are no independently reviewed samples to export.")
        validate_splits(samples, protected)
        for sample in samples:
            verified_media(options["private_media"], sample)
        output = {
            "schema_version": 1, "dataset": dataset.code, "version": dataset.version,
            "rights_reviewed": True, "samples": samples,
        }
        with options["file"].open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(output, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        self.stdout.write(f"Exported {len(samples)} reviewed samples as metadata.")
