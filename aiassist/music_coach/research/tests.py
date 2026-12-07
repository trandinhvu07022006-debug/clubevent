from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command, CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from music_coach_data.models import Chord, Dataset, DatasetSample, DatasetSubject, Instrument, Voicing

from ..engine import assess
from .annotations import validate_sample, validate_splits
from .experiment import detector_summary, run_variant, summary
from .lab import LabHandler
from .pipeline import compare, describe_hands, project_fingertips

BOARD = [[.1, .2], [.1, .8], [.9, .8], [.9, .2]]
WIRES = {"1": [[.46, .2], [.46, .8]], "2": [[.65, .2], [.65, .8]]}


def sample():
    return {
        "schema_version": 1, "sample_key": "candidate-01", "subject_code": "p-01", "split": "test",
        "media_ref": "images/frame.jpg", "sha256": "a" * 64,
        "annotation": {
            "session_id": "s-01", "hand_count": "one", "visibility": "visible", "target_chord": "C",
            "voicing_code": "baseline-open", "verdict": "incorrect",
            "contact_labels_complete": True, "corners": BOARD, "wire_ends": WIRES,
            "fingers": {
                "8": {"visibility": "visible", "tip": [.4, .68],
                      "contact": {"state": "pressed", "xy": [.4, .68], "string": 2, "fret": 1}},
                **{key: {"visibility": "visible", "tip": None, "contact": {"state": "released"}}
                   for key in ("12", "16", "20")},
            },
            "review": {"source": "independent_manual", "reviewer_id": "expert-01", "date": "2026-12-07"},
        },
    }


class ResearchPipelineTests(SimpleTestCase):
    def test_measured_wires_change_mapping_and_grid(self):
        baseline = project_fingertips(BOARD, {"8": [.4, .68]})
        improved = project_fingertips(BOARD, {"8": [.4, .68]}, "C", WIRES)
        self.assertEqual(baseline["traces"][0]["cell"], (2, 2))
        self.assertEqual(improved["traces"][0]["cell"], (2, 1))
        self.assertAlmostEqual(improved["grid"]["fret_wires"][1]["points"][0][0], .46)
        self.assertEqual(len(improved["traces"][0]["string_distances"]), 6)
        self.assertEqual(improved["traces"][1]["reason"], "missing_tip")

    def test_crossed_wires_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "must not cross"):
            project_fingertips(BOARD, {}, "C", {"1": [[.7, .2], [.7, .8]], "2": [[.3, .2], [.3, .8]]})

    def test_method_a_matches_existing_status_and_cells(self):
        hand = [[.5, .5] for _ in range(21)]
        hand[8], hand[12], hand[16], hand[20] = [.25, .68], [.52, .44], [.8, .32], [.99, .2]
        annotation = {"target_chord": "C", "corners": BOARD}
        old = assess("C", BOARD, [hand])
        trace = run_variant("A", annotation, [hand])
        self.assertEqual(old["status"], trace["status"])
        self.assertEqual({(c["string"], c["fret"]) for c in old["candidates"]}, set(trace["cells_by_tip"].values()))
        self.assertEqual(describe_hands([hand])[0]["bbox"], [.25, .2, .99, .68])
        self.assertEqual(compare("C", [], "no_hand")["reason"], "no_hand")

    def test_ground_truth_method_runs_without_detector(self):
        result = run_variant("B", sample()["annotation"], [])
        self.assertEqual(result["cells_by_tip"], {"8": (2, 2)})
        self.assertEqual(result["status"], "position_difference")

    def test_exact_contact_match_is_independent_of_chord_verdict(self):
        annotation = sample()["annotation"]
        outcome = {"status": "insufficient_evidence", "reason": "missing_cells",
                   "cells_by_tip": {"8": (2, 1)}, "calibration": "four_corners", "geometry_ms": 1}
        stats = summary([{"annotation": annotation, "variants": {"A": outcome}}], "A", reviewed=True)
        self.assertEqual(stats["exact_match"], 1)
        self.assertEqual(stats["recall"], 0)

    def test_detector_metrics_are_unavailable_without_review(self):
        detector = detector_summary([{"one_complete_hand": False, "detect_ms": 5}], reviewed=False)
        self.assertNotIn("mean_tip_error_px", detector)
        self.assertEqual(detector["inference_with_initialization_latency"]["p95_ms"], 5)

    def test_geometry_stage_runs_without_an_image_or_model(self):
        result = LabHandler._inspect(None, {"stage": "project", "method": "A", "corners": BOARD, "tips": {}})
        self.assertEqual(len(result["traces"]), 4)


class DatasetValidationTests(SimpleTestCase):
    def test_review_and_media_are_required(self):
        entry = sample()
        entry["annotation"]["review"]["source"] = "model_prediction"
        with self.assertRaisesRegex(ValueError, "manual review"):
            validate_sample(entry)
        entry["media_ref"] = "frames/../private.jpg"
        with self.assertRaisesRegex(ValueError, "relative"):
            validate_sample(entry, reviewed=False)

    def test_group_overlap_and_protected_regression_hash(self):
        original = sample()
        second = deepcopy(original)
        second.update(sample_key="candidate-02", split="train", sha256="b" * 64)
        with self.assertRaisesRegex(ValueError, "participant"):
            validate_splits([original, second])
        second["subject_code"] = "p-02"
        with self.assertRaisesRegex(ValueError, "session"):
            validate_splits([original, second])
        with self.assertRaisesRegex(ValueError, "regression"):
            validate_splits([original], [original["sha256"]])


@override_settings(KMG_ENV="test")
class DatasetCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        dataset = Dataset.objects.create(code="research-pilot", version="1", title="Test pilot",
                                         modality="image", license_note="Test fixture", status="approved")
        DatasetSubject.objects.create(dataset=dataset, subject_code="p-01", split="test",
                                      consent_status="granted", consent_ref="test-consent")
        guitar = Instrument.objects.create(code="guitar-acoustic")
        chord = Chord.objects.create(instrument=guitar, symbol="C")
        Voicing.objects.create(chord=chord, code="baseline-open")

    def test_reviewed_import_is_append_only_and_export_uses_existing_schema(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            entry = sample()
            media = root / entry["media_ref"]
            media.parent.mkdir()
            media.write_bytes(b"test bytes for SHA-256 validation")
            entry["sha256"] = sha256(media.read_bytes()).hexdigest()
            label = root / "sample.json"
            label.write_text(json.dumps(entry), encoding="utf-8")
            options = {"dataset": "research-pilot", "dataset_version": "1", "private_media": root, "file": label}
            call_command("music_coach_research_dataset", "import", reviewed=True, **options)
            self.assertFalse(DatasetSample.objects.exists())
            call_command("music_coach_research_dataset", "import", reviewed=True, apply=True, **options)
            self.assertEqual(DatasetSample.objects.get().review_status, "approved")
            with self.assertRaisesRegex(CommandError, "already present"):
                call_command("music_coach_research_dataset", "import", reviewed=True, apply=True, **options)
            options["file"] = root / "manifest.json"
            call_command("music_coach_research_dataset", "export", **options)
            exported = json.loads(options["file"].read_bytes())
            self.assertEqual(exported["samples"], [entry])

    @override_settings(KMG_ENV="prod")
    def test_production_import_is_blocked_before_opening_files(self):
        with self.assertRaisesRegex(CommandError, "research database"):
            call_command("music_coach_research_dataset", "import", dataset="research-pilot", dataset_version="1",
                         file=Path("nonexistent.json"), private_media=Path("."), apply=True)
