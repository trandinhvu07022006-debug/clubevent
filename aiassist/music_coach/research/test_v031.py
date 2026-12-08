import json
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image, ImageDraw

from music_coach_data import review_suggestions, studio
from music_coach_data.models import (
    Chord,
    Dataset,
    DatasetSample,
    DatasetSubject,
    Instrument,
    Voicing,
)

from .experiment import summary
from .suggestions import _fretting_hand, suggest_fretboard
from .test_studio import image
from .tests import BOARD


class ProposalAndMetricsTests(SimpleTestCase):
    def test_wire_proposal_and_abstention(self):
        fixture = Image.new("RGB", (400, 250), "black")
        nut = [[.1, .2], [.1, .7]]
        towards = [.9, .45]
        self.assertEqual(suggest_fretboard(fixture)["reason"], "need_nut_intersections")
        self.assertEqual(suggest_fretboard(fixture, nut, towards)["reason"], "too_few_wire_peaks")
        draw = ImageDraw.Draw(fixture)
        for x in (95, 145, 194, 240):
            draw.line([(x, 50), (x, 175)], fill="white", width=3)
        proposal = suggest_fretboard(fixture, nut, towards)
        self.assertEqual(proposal["reason"], "verify_wire_3_and_outer_strings")
        self.assertAlmostEqual(proposal["corners"][2][0], 194 / 400, delta=.02)

    def test_roi_selects_a_unique_hand_or_abstains(self):
        roi = [[.1, .2], [.1, .7], [.9, .7], [.9, .2]]
        near = {"landmarks": [[.2, .3]] * 21}
        far = {"landmarks": [[.2, .9]] * 21}
        self.assertEqual(_fretting_hand([far, near], roi, (400, 250)), (near, "roi_selected_fretting_hand"))
        self.assertEqual(_fretting_hand([near, near], roi, (400, 250)), (None, "ambiguous_fretting_hand"))
        self.assertEqual(_fretting_hand([far], roi, (400, 250)), (None, "no_hand_near_fretboard"))

    def test_unknown_and_abstentions_use_separate_denominators(self):
        def row(label, status):
            return {"annotation": {"fingers": {}, "verdict": label, "contact_labels_complete": False},
                    "variants": {"A": {"status": status, "reason": "fixture", "geometry_ms": 1, "cells_by_tip": {}}}}

        rows = [row("unknown", "position_difference"), row("unknown", "insufficient_evidence"),
                row("correct", "insufficient_evidence"), row("incorrect", "insufficient_evidence"),
                row("incorrect", "position_difference")]
        metrics = summary(rows, "A", reviewed=True)
        self.assertEqual(metrics["coverage"], .4)
        self.assertEqual(metrics["labeled_coverage"], .333333)
        self.assertEqual(metrics["known_verdict_count"], 3)
        self.assertEqual(metrics["unknown_verdict_count"], 2)
        self.assertEqual(metrics["selective_accuracy"], 1)
        self.assertEqual(metrics["false_negative_rate"], .5)
        self.assertEqual(metrics["abstained_by_label"], {"correct": 1, "incorrect": 1, "unknown": 1})
        self.assertEqual(metrics["selective_confusion"], {"tp": 1, "fp": 0, "fn": 0, "tn": 0})
        all_abstain = summary(rows[1:4], "A", reviewed=True)
        self.assertEqual(all_abstain["labeled_coverage"], 0)
        self.assertIsNone(all_abstain["selective_accuracy"])
        self.assertIsNone(summary(rows[:1], "A", reviewed=True)["labeled_coverage"])


@override_settings(MUSIC_COACH_RESEARCH_ENABLED=True, KMG_ENV="test")
class ResearchWriteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        account = get_user_model().objects
        cls.owner = account.create_superuser(username="v031-owner", password=None)
        cls.reviewer = account.create_superuser(username="v031-reviewer", password=None)
        cls.dataset = Dataset.objects.create(code="v031-fixture", title="Test fixture", version="1", modality="image",
                                             status="approved", owner=cls.owner, reviewer=cls.reviewer,
                                             license_note="Unit-test fixture", research_config={"retention_days": 90})
        guitar = Instrument.objects.create(code="guitar-acoustic")
        Voicing.objects.create(chord=Chord.objects.create(instrument=guitar, symbol="C"), code="baseline-open")

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.enterContext(override_settings(PRIVATE_VAULT_ROOT=self.root / "vault"))

    def _upload(self):
        studio.upload(self.dataset, self.owner, [SimpleUploadedFile("fixture.png", image(), "image/png")],
                      subject_code="player-fixture", session_id="session-fixture", consent_ref="consent-fixture",
                      conditions="normal")
        return DatasetSample.objects.get(subject__dataset=self.dataset)

    def test_pending_proposal_requires_independent_review_and_manual_draft(self):
        sample = self._upload()
        endpoint = reverse("aiassist:research_suggest", args=[self.dataset.pk, sample.pk])
        proposal = {"status": "pending_review", "board": {"corners": None}, "fingertips": {"8": [.4, .4]}}
        self.client.force_login(self.reviewer)
        self.assertEqual(self.client.post(endpoint, {"version": 0}, content_type="application/json").status_code, 403)
        self.client.force_login(self.owner)
        with patch("music_coach_data.review_suggestions.suggest_labels", return_value=proposal):
            self.assertEqual(self.client.post(endpoint, {"version": 0}, content_type="application/json").status_code, 200)
        sample.refresh_from_db()
        self.assertEqual(sample.review_status, "draft")
        self.assertNotIn("fingers", sample.annotation)
        suggestion_id = sample.annotation["suggestion"]["id"]
        label = {"suggestion_id": suggestion_id, "target_chord": "C", "voicing_code": "baseline-open",
                 "hand_count": "one", "visibility": "visible", "verdict": "unknown", "corners": BOARD,
                 "contact_labels_complete": False, "strings": dict.fromkeys("123456", "unknown"),
                 "errors": {}, "fingers": {}}
        with self.assertRaises(ValueError):
            studio.save_label(self.dataset, sample.pk, self.owner, 0, label)
        with self.assertRaises(ValueError):
            review_suggestions.review(self.dataset, sample.pk, self.owner, 0, suggestion_id, True)
        review_suggestions.review(self.dataset, sample.pk, self.reviewer, 0, suggestion_id, True)
        sample.refresh_from_db()
        self.assertEqual(sample.review_status, "draft")
        studio.save_label(self.dataset, sample.pk, self.owner, 0, label)
        with self.assertRaises(ValueError):
            studio.save_label(self.dataset, sample.pk, self.owner, 0, label)
        studio.save_label(self.dataset, sample.pk, self.owner, 1, label)
        sample.refresh_from_db()
        self.assertEqual(sample.review_status, "annotated")
        self.assertEqual(sample.annotation["label_source"], "manual_with_reviewed_suggestion")
        self.assertEqual(sample.annotation["revisions"][0]["version"], 1)
        studio.transition(self.dataset, sample.pk, self.owner, 2, "submit")
        studio.transition(self.dataset, sample.pk, self.reviewer, 2, "approve")
        sample.subject.split = "train"
        sample.subject.save(update_fields=["split"])
        self.dataset.research_config.update(allow_evaluation=True, split={
            "method": "held_out_players_and_sessions", "seed": 42,
            "manifest": [{"sample_key": sample.sample_key, "sha256": sample.sha256, "split": "train"}],
        })
        self.dataset.save(update_fields=["research_config"])
        exported = studio.export(self.dataset)["samples"][0]["annotation"]
        self.assertNotIn("suggestion", exported)
        self.assertNotIn("revisions", exported)
        self.assertEqual(exported["label_source"], "manual_with_reviewed_suggestion")

    def test_holdout_refuses_proposals(self):
        sample = self._upload()
        sample.subject.split = "test"
        sample.subject.save(update_fields=["split"])
        with patch("music_coach_data.review_suggestions.suggest_labels") as detector:
            with self.assertRaises(ValueError):
                review_suggestions.generate(self.dataset, sample, self.owner, 0)
            detector.assert_not_called()

    @override_settings(MUSIC_COACH_RESEARCH_DB_NAME="", MUSIC_COACH_RESEARCH_TEST_ROOT=None,
                       MUSIC_COACH_RESEARCH_TEST_MYSQL_NAMES=())
    def test_write_fails_closed_without_verified_db(self):
        with self.assertRaises(ValueError):
            self._upload()
        self.assertFalse(DatasetSubject.objects.filter(dataset=self.dataset).exists())
        self.assertFalse((self.root / "vault").exists())

    def test_local_manifest_dry_run_apply_retry_and_rights(self):
        media = image()
        (self.root / "fixture.png").write_bytes(media)
        manifest = self.root / "manifest.json"
        roi = [[.1, .2], [.1, .7], [.9, .7], [.9, .2]]
        row = {"media_ref": "fixture.png", "sha256": sha256(media).hexdigest(), "subject_code": "test-one",
               "session_id": "session-one", "conditions": "normal", "consent_ref": "fixture-rights", "board_roi": roi,
               "consent_confirmed": True}
        args = ("intake_music_coach_images", "--dataset", self.dataset.code, "--dataset-version", "1",
                "--owner", self.owner.get_username(), "--manifest", str(manifest), "--media-root", str(self.root))
        manifest.write_text(json.dumps({"schema_version": 1, "samples": [row]}), encoding="utf-8")
        call_command(*args, stdout=StringIO())
        self.assertFalse(DatasetSample.objects.filter(subject__dataset=self.dataset).exists())
        call_command(*args, "--apply", stdout=StringIO())
        replay = StringIO()
        call_command(*args, "--apply", stdout=replay)
        self.assertIn("Imported 0 images as drafts.", replay.getvalue())
        self.assertEqual(DatasetSample.objects.get(subject__dataset=self.dataset).annotation["source_roi"], roi)
        row["consent_confirmed"] = False
        manifest.write_text(json.dumps({"schema_version": 1, "samples": [row]}), encoding="utf-8")
        with self.assertRaises(CommandError):
            call_command(*args, "--apply", stdout=StringIO())
