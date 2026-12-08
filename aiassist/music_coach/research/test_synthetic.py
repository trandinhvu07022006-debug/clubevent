import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from music_coach_data.models import Dataset, DatasetSubject
from music_coach_data.research import reviewed_manifest
from music_coach_data.synthetic_sql import verify_registry

from .synthetic_kit import Kit, _row, audio_cents_bins, sha, strict_json, validate_kit
from .synthetic_runner import METHODS, _geometry

TEST_ROW = {
    "sample_key": "cv-01-C-match", "case": "match", "target_chord": "C",
    "corners": [[.13, .28], [.13, .7], [.87, .7], [.87, .28]],
    "wire_ends": {"1": [[.39104383, .28], [.39104383, .7]], "2": [[.63743639, .28], [.63743639, .7]]},
    "tips": {"8": [.75371819, .364], "12": [.51424011, .448], "16": [.26052191, .616]},
    "expected_cells_by_tip": {"8": [5, 3], "12": [4, 2], "16": [2, 1]},
    "expected_status": "position_match",
}


class SyntheticValidationTests(SimpleTestCase):
    def test_geometry_requires_status_and_coordinates_for_all_methods(self):
        for method in METHODS:
            with self.subTest(method=method):
                self.assertEqual(_geometry(TEST_ROW, method)["grade"], "PASS")
                changed = {**TEST_ROW, "expected_status": "position_difference"}
                self.assertEqual(_geometry(changed, method)["grade"], "FAIL")

    def test_manifest_rejects_unsafe_refs_and_non_synthetic_provenance(self):
        good = {"sample_key": "cv-01-C-no_hand", "media_ref": "cv/cv-01-C-no_hand.png",
                "sha256": "0" * 64, "kind": "synthetic_geometry", "synthetic": True,
                "eligible_for_real_benchmark": False}
        self.assertEqual(_row(good, "cv"), good)
        for variant in ({"media_ref": "../external.png"}, {"eligible_for_real_benchmark": True}, {"synthetic": 1}):
            with self.assertRaises(ValueError):
                _row({**good, **variant}, "cv")
        for data in (b'{"file": 1, "file": 2}', b'{"value": NaN}'):
            with self.assertRaises(ValueError):
                strict_json(data)

    def test_missing_file_and_checksum_tampering_are_refused(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "cv").mkdir()
            row = {"sample_key": "cv-a", "media_ref": "cv/cv-a.png", "sha256": sha(b"valid")}
            kit = Kit(root, (row,), (), {})
            with self.assertRaisesRegex(ValueError, "Missing"):
                validate_kit(kit)
            (root / "cv/cv-a.png").write_bytes(b"changes")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                validate_kit(kit)

    def test_pitch_histogram_uses_signed_finite_errors(self):
        rows = [{"cents_error": value} for value in (None, -1, 2, -7, 11, -36)]
        self.assertEqual([row["count"] for row in audio_cents_bins(rows)], [1, 1, 1, 1, 1])


@override_settings(MUSIC_COACH_RESEARCH_ENABLED=True, KMG_ENV="test")
class SyntheticDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.researcher = get_user_model().objects.create_superuser(username="synthetic-reviewer")
        cls.visitor = get_user_model().objects.create_user(username="synthetic-visitor")

    def test_research_checks_access_and_disables_in_production(self):
        url = reverse("aiassist:research_synthetic")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.researcher)
        self.assertContains(self.client.get(url), "Dữ liệu mô phỏng và kiểm thử")
        with self.settings(KMG_ENV="prod"):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_only_matching_local_reports_and_verified_assets_are_visible(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "cv").mkdir()
            path = root / "cv/cv-01-C-match.png"
            path.write_bytes(b"test-only image bytes")
            row = {**TEST_ROW, "sha256": sha(path.read_bytes()), "media_ref": "cv/cv-01-C-match.png"}
            kit = Kit(root, (row,), (), {"cv": "a", "audio": "b"})
            run = "20260101T120000Z-0a0b0c0d"
            (root / run).mkdir()
            result = root / run / "result.json"
            stage = {"status": "PASS", "counts": {"PASS": 1, "FAIL": 0}, "latency": {"p95_ms": 1}}
            report = {"schema_version": 1, "run_id": run, "status": "PASS", "git": {"commit": "123"},
                      "dataset": kit.metadata(), "geometry": {"methods": dict.fromkeys(METHODS, stage), "samples": []},
                      "audio": {"samples": [], **stage},
                      "sql": {"sqlite": {"status": "PASS"}, "mysql": {"status": "NOT RUN"}}}
            self.client.force_login(self.researcher)
            with self.settings(MUSIC_COACH_SYNTHETIC_REPORTS=str(root)), patch(
                "aiassist.music_coach.research.synthetic_demo._kit", return_value=kit
            ):
                dashboard = reverse("aiassist:research_synthetic")
                result.write_text(json.dumps(report), encoding="utf-8")
                self.assertContains(self.client.get(dashboard), run)
                report["dataset"]["manifest_sha256"] = "stale"
                result.write_text(json.dumps(report), encoding="utf-8")
                self.assertNotContains(self.client.get(dashboard), run)
                asset = reverse("aiassist:research_synthetic_asset", args=["cv", row["sample_key"]])
                self.assertEqual(self.client.get(asset).content, path.read_bytes())
                path.write_bytes(b"tampered")
                self.assertEqual(self.client.get(asset).status_code, 404)
                unknown = reverse("aiassist:research_synthetic_asset", args=["audio", "unknown-file"])
                self.assertEqual(self.client.get(unknown).status_code, 404)


@override_settings(KMG_ENV="test", SETTINGS_MODULE="config.settings_test")
class SyntheticSQLTests(TestCase):
    def test_registry_round_trip_rolls_back_without_subjects(self):
        if connection.vendor != "sqlite":
            self.skipTest("The exact MySQL sandbox is exercised by check_databases.py.")
        call_command("seed_music_coach", apply=True, stdout=StringIO())
        kit = Kit(Path("unused"), (), (), {"cv": "a", "audio": "b"})
        evidence = verify_registry(kit.metadata())
        self.assertEqual(evidence["tables"], 16)
        self.assertTrue(evidence["registry_rolled_back"])
        self.assertFalse(Dataset.objects.filter(code=kit.metadata()["code"]).exists())
        self.assertFalse(DatasetSubject.objects.exists())

    def test_approved_marker_alone_cannot_export_synthetic_and_prod_never_connects(self):
        pending = Dataset(status="approved", research_config={"source_type": "synthetic"})
        with self.assertRaisesRegex(ValueError, "Synthetic"):
            list(reviewed_manifest(pending, "test"))
        with self.settings(KMG_ENV="prod"), patch("music_coach_data.synthetic_sql.require_research_database") as guard:
            with self.assertRaises(ValueError):
                verify_registry({})
            guard.assert_not_called()
