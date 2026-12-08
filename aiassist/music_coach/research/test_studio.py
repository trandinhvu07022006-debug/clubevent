from base64 import b64encode
from datetime import timedelta
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import AuditLog
from music_coach_data import studio as service
from music_coach_data.management.commands.run_music_coach_research import Command
from music_coach_data.models import Chord, Dataset, DatasetSample, DatasetSubject, EvaluationRun, Instrument, ModelVersion, Voicing

from ..detector import DetectorUnavailable
from ..engine import assess
from .experiment import summary
from .tests import BOARD


def image(color="red", format="PNG"):
    buffer = BytesIO()
    Image.new("RGB", (128, 96), color).save(buffer, format=format)
    return buffer.getvalue()


class SplitAndMetricsTests(SimpleTestCase):
    def test_grouped_split_is_stable_and_merges_connected_sessions(self):
        groups = {"p1": {"s1", "s2"}, "p2": {"s2", "s3"}, "p3": {"s3"}, "p4": {"s4"}, "p5": {"s5"}}
        result = service.grouped_splits(groups, 42)
        self.assertEqual(result, service.grouped_splits(dict(reversed(list(groups.items()))), 42))
        self.assertEqual(result["p1"], result["p2"])
        self.assertEqual(result["p2"], result["p3"])
        self.assertEqual(set(result.values()), {"train", "validation", "test"})
        with self.assertRaises(ValueError):
            service.grouped_splits({"p1": {"s1"}, "p2": {"s1"}}, 42)

    def test_selective_accuracy_and_false_rates_have_distinct_denominators(self):
        rows = []
        for label, status in [("incorrect", "position_difference"), ("incorrect", "insufficient_evidence"),
                              ("correct", "position_difference"), ("correct", "position_match")]:
            rows.append({"annotation": {"fingers": {}, "verdict": label, "contact_labels_complete": False},
                         "variants": {"A": {"status": status, "reason": "test", "geometry_ms": 1, "cells_by_tip": {}}}})
        metrics = summary(rows, "A", reviewed=True)
        self.assertEqual(metrics["coverage"], .75)
        self.assertEqual(metrics["selective_accuracy"], .666667)
        self.assertEqual(metrics["false_positive_rate"], .5)
        self.assertEqual(metrics["false_negative_rate"], .5)
        self.assertIsNone(metrics["string_accuracy"])


@override_settings(MUSIC_COACH_RESEARCH_ENABLED=True, KMG_ENV="test")
class StudioResearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_superuser(username="lab-owner", password=None)
        cls.reviewer = users.create_superuser(username="lab-reviewer", password=None)
        cls.peer = users.create_superuser(username="lab-peer", password=None)
        cls.guest = users.create_user(username="lab-guest")
        cls.dataset = Dataset.objects.create(
            code="pilot-fixture", title="Bộ kiểm thử", version="1", modality="image", status="approved",
            owner=cls.owner, reviewer=cls.reviewer, source_url="https://example.org/synthetic-fixture",
            license_note="Synthetic fixture for tests",
            research_config={"allow_evaluation": True, "allow_training": False, "retention_days": 90},
        )
        guitar = Instrument.objects.create(code="guitar-acoustic")
        chord = Chord.objects.create(instrument=guitar, symbol="C")
        Voicing.objects.create(chord=chord, code="baseline-open")

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.enterContext(override_settings(PRIVATE_VAULT_ROOT=Path(directory.name)))
        self.client.force_login(self.owner)
        self.detail = reverse("aiassist:research_dataset", args=[self.dataset.pk])
        self.debug = reverse("aiassist:research_debug_api")

    def _post_debug(self, **payload):
        return self.client.post(self.debug, {"schema_version": 1, **payload}, content_type="application/json")

    def _upload(self, id="one", color="red", **kwargs):
        meta = {"action": "upload", "subject_code": id, "session_id": f"session-{id}",
                "consent_ref": f"permission-{id}", "consent": True, "conditions": "normal"}
        meta.update(kwargs)
        meta.setdefault("images", [SimpleUploadedFile("source.png", image(color), "image/png")])
        return self.client.post(self.detail, meta)

    def _annotation(self, sample, **values):
        path = reverse("aiassist:research_annotation", args=[self.dataset.pk, sample.pk])
        return self.client.post(path, values)

    @staticmethod
    def label(**values):
        label = {"target_chord": "C", "voicing_code": "baseline-open", "actual_voicing": "open-C",
                 "hand_count": "one", "visibility": "visible", "verdict": "correct",
                 "corners": BOARD, "wire_ends": None, "contact_labels_complete": False,
                 "strings": {s: "unknown" for s in "123456"}, "errors": {"occluded": True},
                 "fingers": {"8": {"visibility": "visible", "tip": [.35, .68], "contact": {"state": "pressed",
                                                                                         "xy": [.34, .68], "string": 2, "fret": 1}}}}
        label.update(values)
        return json.dumps(label)

    def _approve(self, sample):
        self.client.force_login(self.owner)
        self.assertEqual(self._annotation(sample, action="save", version=0, label=self.label()).status_code, 302)
        self.assertEqual(self._annotation(sample, action="submit", version=1).status_code, 302)
        self.client.force_login(self.reviewer)
        self.assertEqual(self._annotation(sample, action="approve", version=1, independent="yes").status_code, 302)
        self.client.force_login(self.owner)

    def test_navigation_uses_ai_studio_role_and_local_flag(self):
        url = reverse("aiassist:research_debug")
        overview = reverse("aiassist:research_demo")
        studio = reverse("aiassist:studio")
        self.assertContains(self.client.get(studio), overview)
        self.assertContains(self.client.get(overview), url)
        self.assertContains(self.client.get(url), "Phát hiện tay")
        self.client.force_login(self.guest)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.owner)
        with override_settings(KMG_ENV="prod"):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertNotContains(self.client.get(studio), overview)
        with override_settings(MUSIC_COACH_RESEARCH_ENABLED=False):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_csrf_required_for_debug_and_upload(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(self.debug, {"stage": "compare"}, content_type="application/json").status_code, 403)
        self.assertEqual(client.post(self.detail, {"action": "upload"}).status_code, 403)
        client.get(reverse("aiassist:research_debug"))
        csrf = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.debug, {"schema_version": 1, "stage": "compare", "chord": "C", "cells": []},
                                     content_type="application/json", HTTP_X_CSRFTOKEN=csrf).status_code, 200)

    def test_debug_baseline_matches_old_engine(self):
        hand = [[.5, .5] for _ in range(21)]
        hand[8], hand[12], hand[16], hand[20] = [.25, .68], [.52, .44], [.8, .32], [.99, .2]
        with patch("aiassist.music_coach.research.studio.detect", return_value=[hand]):
            response = self._post_debug(chord="C", corners=BOARD, image=b64encode(image(format="JPEG")).decode())
        payload = response.json()
        expected = assess("C", BOARD, [hand])
        self.assertEqual(payload["verdict"]["status"], expected["status"])
        self.assertEqual(payload["valid_landmarks"], 21)
        self.assertEqual({tuple(t["cell"]) for t in payload["traces"] if t["cell"]},
                         {(t["string"], t["fret"]) for t in expected["candidates"]})
        self.assertEqual(len(payload["timing_ms"]), 6)

    def test_debug_detection_failures_are_distinct(self):
        for hands, reason in (([], "no_hand"), ([[[.2, .3]] * 21] * 2, "multiple_hands"),
                              ([[[.2, .3]] * 20], "incomplete_landmarks")):
            with patch("aiassist.music_coach.research.studio.detect", return_value=hands):
                debug = self._post_debug(stage="detect", image=b64encode(image(format="JPEG")).decode())
            self.assertEqual(debug.json()["detector_reason"], reason)
        for error in [DetectorUnavailable("Checkpoint missing"), DetectorUnavailable("Runtime missing")]:
            with patch("aiassist.music_coach.research.studio.detect", side_effect=error):
                self.assertEqual(self._post_debug(stage="detect", image=b64encode(image(format="JPEG")).decode()).status_code, 503)

    def test_debug_uses_strict_geometry_validation(self):
        pockets = {"8": [-.2, .3], "12": [True, .3], "16": [10**400, .3], "20": [.98, .3]}
        response = self._post_debug(stage="project", corners=BOARD, tips=pockets)
        self.assertEqual([r["reason"] for r in response.json()["traces"]],
                         ["invalid_tip_or_projection"] * 3 + ["outside_fretboard"])
        for marker in (BOARD[::-1], [BOARD[i] for i in (0, 2, 1, 3)], [BOARD[0]] * 4):
            # Winding alone is valid for a genuinely mirrored photograph; crossed and collapsed quads are not.
            status = self._post_debug(stage="project", corners=marker, tips={}).status_code
            self.assertEqual(status, 200 if marker == BOARD[::-1] else 400)
        for constant in ("NaN", "Infinity", "-Infinity"):
            text = json.dumps({"schema_version": 1, "stage": "project", "corners": BOARD, "tips": {"8": ["MARK", .5]}})
            bad = self.client.post(self.debug, text.replace('"MARK"', constant), content_type="application/json")
            self.assertEqual(bad.status_code, 400)

    def test_dataset_creation_ui_rejects_missing_rights(self):
        path = reverse("aiassist:research_datasets")
        self.assertContains(self.client.get(path), "Tạo phiên bản")
        values = {"code": "new", "version": "2", "title": "Được cấp quyền", "license_note": "Fixture",
                  "source_url": "https://example.org/source", "retention_days": 30, "allow_evaluation": "on"}
        self.assertEqual(self.client.post(path, values).status_code, 200)
        self.assertFalse(Dataset.objects.filter(code="new").exists())
        self.assertEqual(self.client.post(path, {**values, "rights_confirmed": "on"}).status_code, 302)
        self.assertEqual(Dataset.objects.get(code="new").owner, self.owner)

    def test_batch_validation_and_duplicate_rejection(self):
        invalid = SimpleUploadedFile("fake.png", b"not an image", "image/png")
        bad_mime = SimpleUploadedFile("wrong.png", image(), "image/jpeg")
        valid = SimpleUploadedFile("good.png", image(), "image/png")
        for images in ([invalid, valid], [bad_mime], [SimpleUploadedFile("a.png", image(), "image/png")] * 9):
            self.assertEqual(self._upload(images=images).status_code, 200)
        self.assertFalse(DatasetSample.objects.exists())
        self.assertEqual(self._upload().status_code, 302)
        self.assertEqual(self._upload().status_code, 200)
        sample = DatasetSample.objects.get()
        self.assertEqual(sample.sha256, sha256(image()).hexdigest())
        self.assertEqual(sample.annotation["photo"]["width"], 128)

    def test_scope_checks_private_photo_and_reviewer(self):
        self.assertEqual(self._upload().status_code, 302)
        sample = DatasetSample.objects.get()
        url = reverse("aiassist:research_photo", args=[self.dataset.pk, sample.pk])
        self.client.force_login(self.peer)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.reviewer)
        response = self.client.get(url)
        self.assertEqual(b"".join(response.streaming_content), image())
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(self._upload(id="two", color="blue").status_code, 403)
        self.assertEqual(self.client.get(reverse("aiassist:research_export", args=[self.dataset.pk, "json"])).status_code, 403)

    def test_annotation_validation_revision_and_independent_review(self):
        self._upload()
        sample = DatasetSample.objects.get()
        url = reverse("aiassist:research_annotation", args=[self.dataset.pk, sample.pk])
        self.assertContains(self.client.get(url), "Lưu nhãn")
        self.assertEqual(self._annotation(sample, action="save", version=0, label=self.label(strings={})).status_code, 200)
        self.assertEqual(self._annotation(sample, action="save", version=0, label=self.label()).status_code, 302)
        self.assertEqual(self._annotation(sample, action="save", version=0, label=self.label()).status_code, 200)
        self.assertEqual(self._annotation(sample, action="submit", version=1).status_code, 302)
        self.assertEqual(self._annotation(sample, action="approve", version=1, independent="yes").status_code, 200)
        sample.refresh_from_db()
        self.assertEqual(sample.review_status, "pending_review")
        self.client.force_login(self.reviewer)
        self.assertEqual(self._annotation(sample, action="approve", version=1).status_code, 200)
        self.assertEqual(self._annotation(sample, action="reject", version=1).status_code, 302)
        self.client.force_login(self.owner)
        self.assertEqual(self._annotation(sample, action="save", version=1, label=self.label()).status_code, 302)
        self.assertEqual(self._annotation(sample, action="submit", version=2).status_code, 302)
        self.client.force_login(self.reviewer)
        self.assertEqual(self._annotation(sample, action="approve", version=2, independent="yes").status_code, 302)
        sample.refresh_from_db()
        self.assertEqual(sample.review_status, "approved")
        self.assertEqual([entry["version"] for entry in sample.annotation["review_log"]], [1, 2])
        self.assertTrue(AuditLog.objects.filter(action="music_research.approve", user=self.reviewer).exists())

    def test_split_exports_and_withdrawal(self):
        for color in ("red", "blue", "green"):
            self.assertEqual(self._upload(color, color).status_code, 302)
            self._approve(DatasetSample.objects.get(subject__subject_code=color))
        self.assertEqual(self.client.post(self.detail, {"action": "split", "seed": "23"}).status_code, 302)
        path = reverse("aiassist:research_export", args=[self.dataset.pk, "json"])
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        report = json.loads(response.content)
        self.assertEqual(report["split"]["seed"], 23)
        self.assertEqual({row["split"] for row in report["samples"]}, {"train", "validation", "test"})
        self.assertNotIn(b"permission-red", response.content)
        self.assertNotIn(b"reviewer-2", response.content)
        self.assertEqual(len(self.client.get(reverse("aiassist:research_export", args=[self.dataset.pk, "jsonl"])).content.splitlines()), 3)
        self.assertEqual(len(self.client.get(reverse("aiassist:research_export", args=[self.dataset.pk, "csv"])).content.splitlines()), 4)
        sample = DatasetSample.objects.get(subject__subject_code="red")
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(self.detail, {"action": "withdraw", "subject": sample.subject_id,
                                                           "confirm": "yes"}).status_code, 302)
        self.assertFalse((Path(service.private_vault_storage.location) / sample.media_ref).exists())
        self.assertEqual(self.client.get(path).status_code, 409)

    def test_expired_photo_not_served(self):
        self._upload()
        sample = DatasetSample.objects.get()
        DatasetSample.objects.filter(pk=sample.pk).update(created_at=timezone.now() - timedelta(days=91))
        url = reverse("aiassist:research_photo", args=[self.dataset.pk, sample.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_cli_registry_record_requires_matching_checksum(self):
        checkpoint = Path(service.private_vault_storage.location) / "fixture.task"
        checkpoint.write_bytes(b"fixture checkpoint")
        model = ModelVersion.objects.create(code="trial", version="1", modality="position",
                                            config={"adapter": "mediapipe"}, sha256=sha256(checkpoint.read_bytes()).hexdigest())
        options = {"dataset": self.dataset.code, "dataset_version": self.dataset.version, "model_code": model.code,
                   "model_version": model.version, "experiment_id": "fixture-run", "split": "test", "checkpoint": checkpoint}
        self._upload()
        self._approve(DatasetSample.objects.get())
        sample = DatasetSample.objects.get()
        sample.subject.split = "test"
        sample.subject.save(update_fields=["split"])
        settings = self.dataset.research_config
        settings["split"] = {"seed": 5, "method": "held_out_players_and_sessions",
                             "manifest": [{"sample_key": sample.sample_key, "sha256": sample.sha256, "split": "test"}]}
        self.dataset.research_config = settings
        self.dataset.save(update_fields=["research_config"])
        with patch("music_coach_data.management.commands.run_music_coach_research.version", return_value="fixture"), \
             patch("music_coach_data.management.commands.run_music_coach_research._revision", return_value={"git_commit": "fixture"}), \
             patch("music_coach_data.management.commands.run_music_coach_research.evaluate", return_value={"n": 1, "methods": {}}):
            Command()._run(options)
        run = EvaluationRun.objects.get()
        self.assertEqual(run.protocol["checkpoint_sha256"], model.sha256)
        self.assertEqual(run.protocol["random_seed"], 5)
        with self.assertRaisesRegex(ValueError, "đóng băng"):
            service.save_label(self.dataset, sample.pk, self.owner, 1, json.loads(self.label()))
        url = reverse("aiassist:research_run_export", args=[run.pk, "md"])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.peer)
        self.assertEqual(self.client.get(url).status_code, 404)
        checkpoint.write_bytes(b"other")
        with self.assertRaisesRegex(CommandError, "checkpoint SHA-256"):
            Command()._run({**options, "experiment_id": "fixture-run-2"})
