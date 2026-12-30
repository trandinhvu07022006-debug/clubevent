"""Chạy danh sách Dataset Lab đã duyệt, bên ngoài tiến trình phục vụ web."""

import json
import platform
import re
import subprocess
import sys
from hashlib import file_digest, sha256
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.utils import timezone

from aiassist.music_coach.research.annotations import SPLITS
from aiassist.music_coach.research.experiment import ROOT, evaluate
from music_coach_data.models import Dataset, EvaluationRun, ModelVersion
from music_coach_data.research_db import require_research_database
from music_coach_data.studio import active_samples, export, lock_dataset


def _digest(payload):
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _revision():
    paths = (
        ROOT / "aiassist/music_coach/research/experiment.py",
        ROOT / "aiassist/music_coach/research/pipeline.py",
        ROOT / "aiassist/music_coach/research/annotations.py",
        ROOT / "aiassist/music_coach/detector.py",
        ROOT / "aiassist/music_coach/engine.py",
        ROOT / "aiassist/music_coach/geometry.py",
        ROOT / "music_coach_data/studio.py",
        ROOT / "music_coach_data/research_db.py",
        Path(__file__),
    )
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--", *paths], cwd=ROOT))
    return {"git_commit": commit, "source_modified": dirty,
            "source_sha256": _digest({path.name: sha256(path.read_bytes()).hexdigest() for path in paths})}


class Command(BaseCommand):
    help = "Run A/B/C for an authorized research dataset version and record EvaluationRun."

    def add_arguments(self, parser):
        for flag in ("dataset", "dataset-version", "model-code", "model-version", "experiment-id"):
            parser.add_argument("--" + flag, required=True)
        parser.add_argument("--split", choices=SPLITS, default="validation")
        parser.add_argument("--checkpoint", type=Path, required=True)

    def handle(self, *args, **options):
        if settings.KMG_ENV in ("prod", "production"):
            raise CommandError("Use a research database.")
        if sys.version_info[:2] != (3, 12):
            raise CommandError("Use the CPython 3.12 CV runtime.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", options["experiment_id"]):
            raise CommandError("Invalid experiment ID.")
        try:
            self._run(options)
        except (OSError, ValueError, Dataset.DoesNotExist, ModelVersion.DoesNotExist, IntegrityError,
                subprocess.CalledProcessError) as exc:
            raise CommandError(str(exc)) from exc

    def _run(self, options):
        require_research_database()
        started = perf_counter()
        timestamp = timezone.now()
        run_id = options["experiment_id"]
        if EvaluationRun.objects.filter(code=run_id).exists():
            raise CommandError("Experiment ID already used.")
        dataset = Dataset.objects.get(code=options["dataset"], version=options["dataset_version"], owner__isnull=False)
        model = ModelVersion.objects.get(code=options["model_code"], version=options["model_version"])
        checkpoint = options["checkpoint"].resolve(strict=True)
        with checkpoint.open("rb") as stream:
            checkpoint_sha = file_digest(stream, "sha256").hexdigest()
        if checkpoint_sha != model.sha256 or model.config.get("adapter") != "mediapipe":
            raise CommandError("The checkpoint SHA-256 and MediaPipe adapter must match the registry.")
        manifest = export(dataset)
        checksum = _digest(manifest)
        split = options["split"]
        selected = [entry for entry in manifest["samples"] if entry["split"] == split]
        if not selected:
            raise CommandError("No independently reviewed images in this split.")
        revision = _revision()
        protocol = {
            **revision, "dataset": dataset.code, "dataset_version": dataset.version, "split": split,
            "manifest_sha256": checksum, "model": model.code, "model_version": model.version,
            "checkpoint_sha256": checkpoint_sha, "random_seed": manifest["split"]["seed"],
            "runtime": {"python": platform.python_version(), "mediapipe": version("mediapipe"),
                        "numpy": version("numpy"), "pillow": version("pillow")},
            "parameters": {"input_long_edge": 960, "jpeg_quality": 90, "max_hands": 2,
                           "hand_detection_threshold": .5, "hand_presence_threshold": .5, "variants": ["A", "B", "C"]},
            "started_at": timestamp.isoformat(),
        }
        result = evaluate(selected, checkpoint, Path(settings.PRIVATE_VAULT_ROOT), reviewed=True)
        protocol.update(duration_seconds=round(perf_counter() - started, 3), completed_at=timezone.now().isoformat())
        with transaction.atomic():
            dataset = lock_dataset(dataset)
            with checkpoint.open("rb") as stream:
                unchanged = file_digest(stream, "sha256").hexdigest() == checkpoint_sha
            if _digest(export(dataset)) != checksum or not unchanged:
                raise CommandError("Dataset or checkpoint changed during evaluation.")
            if _revision() != revision:
                raise CommandError("Execution source changed during evaluation.")
            if split == "test" and active_samples(dataset).filter(subject__split="test").exclude(
                review_status="approved"
            ).exists():
                raise CommandError("Resolve every pending test label before freezing the evaluation.")
            EvaluationRun.objects.create(code=run_id, dataset=dataset, model_version=model, split=split,
                                         protocol=protocol, metrics=result, status="completed")
        self.stdout.write(self.style.SUCCESS(f"Recorded {run_id} on {len(selected)} approved samples."))
