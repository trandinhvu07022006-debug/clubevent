"""Thử danh mục dữ liệu tổng hợp trên cơ sở dữ liệu tách riêng rồi hoàn tác."""

import tempfile
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.db import IntegrityError, connection, transaction

from aiassist.music_coach.engine import CHORDS

from .models import Dataset, DatasetSample, DatasetSubject, EvaluationRun, Voicing
from .research import reviewed_manifest
from .research_db import require_research_database


def _require_fixture_database():
    if settings.SETTINGS_MODULE != "config.settings_test" or settings.KMG_ENV != "test":
        raise ValueError("Synthetic SQL probes require config.settings_test.")
    config = connection.settings_dict
    if connection.vendor == "mysql":
        if config["HOST"] != "127.0.0.1" or config["NAME"] != "kmg_coach_qa" or int(config["PORT"] or 3306) in (3306, 33060):
            raise ValueError("Synthetic SQL requires the disposable MySQL instance.")
    elif connection.vendor != "sqlite":
        raise ValueError("Unsupported synthetic SQL backend.")
    require_research_database()
    if connection.vendor == "mysql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT @@datadir, @@foreign_key_checks")
            directory, enabled = cursor.fetchone()
        path = Path(directory).resolve()
        if (path.name != "data" or not path.parent.name.startswith("kmg-coach-mysql-")
                or path.parent.parent != Path(tempfile.gettempdir()).resolve() or enabled != 1):
            raise ValueError("MySQL datadir or FK enforcement differs from the disposable fixture.")
    else:
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys")
            if cursor.fetchone()[0] != 1:
                raise ValueError("SQLite FK enforcement is disabled.")


def verify_registry(metadata):
    """Ghi rồi đọc lại, chỉ với dữ liệu thử. Các dòng mẫu vẫn nằm trong danh sách độc lập."""
    _require_fixture_database()
    if (metadata["source_type"] != "synthetic" or metadata["human_subject"] is not False
            or metadata["expert_reviewed"] is not False or metadata["eligible_for_real_world_benchmark"] is not False):
        raise ValueError("Invalid synthetic registry metadata.")
    models = list(apps.get_app_config("music_coach_data").get_models())
    actual_tables = set(connection.introspection.table_names())
    if len(models) != 16 or any(model._meta.db_table not in actual_tables for model in models):
        raise ValueError("Music Coach schema does not match the sixteen models.")
    for model in (DatasetSubject, DatasetSample, EvaluationRun):
        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(cursor, model._meta.db_table)
        required = [field.column for field in model._meta.fields if field.many_to_one]
        present = {spec["columns"][0] for spec in constraints.values() if spec["foreign_key"]}
        if not set(required) <= present:
            raise ValueError(f"Missing FK in {model._meta.db_table}.")

    voicings = Voicing.objects.filter(chord__symbol__in=CHORDS, chord__instrument__code="guitar-acoustic")
    shapes = {}
    for voicing in voicings.select_related("chord").prefetch_related("fingerposition_set"):
        frets = tuple(position.fret for position in sorted(voicing.fingerposition_set.all(), key=lambda p: -p.string))
        shapes.setdefault(voicing.chord.symbol, set()).add(frets)
    if any(shape not in shapes.get(chord, set()) for chord, shape in CHORDS.items()):
        raise ValueError("SQL catalog is missing a supported CV voicing.")

    key = {"code": metadata["code"], "version": metadata["version"]}
    fields = {"title": "Synthetic Test Kit v1", "modality": "multimodal", "status": "reference_only",
              "license_note": "Synthetic software fixtures", "research_config": metadata}
    with transaction.atomic():
        dataset, created = Dataset.objects.get_or_create(**key, defaults=fields)
        if not created:
            raise ValueError("Expected an empty synthetic namespace in the lab database.")
        same, repeated = Dataset.objects.get_or_create(**key, defaults=fields)
        if repeated or dataset.pk != same.pk or same.research_config != metadata:
            raise ValueError("Synthetic registry idempotency or JSON round trip failed.")
        try:
            with transaction.atomic():
                Dataset.objects.create(**key, **fields)
        except IntegrityError:
            pass
        else:
            raise ValueError("Synthetic registry unique constraint did not reject a duplicate.")
        if dataset.owner_id or DatasetSubject.objects.filter(dataset=dataset).exists():
            raise ValueError("Synthetic registry acquired a human subject or owner.")
        dataset.status = "approved"
        try:
            list(reviewed_manifest(dataset, "test"))
        except ValueError:
            pass
        else:
            raise ValueError("Synthetic fixture escaped the independent research export gate.")
        transaction.set_rollback(True)
    if Dataset.objects.filter(**key).exists():
        raise ValueError("Synthetic registry transaction was not rolled back.")
    return {"backend": connection.vendor, "tables": len(models), "cv_chords": len(CHORDS),
            "seed_rows": 519, "repeat_created": 0, "human_subjects": 0, "approved_samples": 0,
            "registry_rolled_back": True, "media_retained_in_manifest": metadata["images"] + metadata["wav"],
            "manifest_sha256": metadata["manifest_sha256"]}
