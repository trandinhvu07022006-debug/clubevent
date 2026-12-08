from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .test_studio import image


@override_settings(MUSIC_COACH_RESEARCH_ENABLED=True, KMG_ENV="test")
class AcademicDemoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.presenter = get_user_model().objects.create_superuser(username="demo-presenter", password=None)
        cls.guest = get_user_model().objects.create_user(username="demo-guest")

    def test_dashboard_and_audio_use_existing_ai_studio_access(self):
        dashboard = reverse("aiassist:research_demo")
        audio = reverse("aiassist:research_demo_audio")
        self.assertEqual(self.client.get(dashboard).status_code, 302)
        self.client.force_login(self.guest)
        self.assertEqual(self.client.get(audio).status_code, 403)
        self.client.force_login(self.presenter)
        self.assertContains(self.client.get(dashboard), "20 ảnh hồi quy thăm dò")
        self.assertContains(self.client.get(audio), "music_audio_demo.js")
        with self.settings(KMG_ENV="prod"):
            self.assertEqual(self.client.get(dashboard).status_code, 404)

    def test_example_is_opt_in_and_serves_only_checksum_verified_jpeg(self):
        endpoint = reverse("aiassist:research_demo_photo", args=["13"])
        self.client.force_login(self.presenter)
        with self.settings(MUSIC_COACH_DEMO_PHOTOS=""):
            self.assertEqual(self.client.get(endpoint).status_code, 404)
        with TemporaryDirectory() as directory, self.settings(MUSIC_COACH_DEMO_PHOTOS=directory):
            jpeg = image(format="JPEG")
            file = Path(directory) / "13.jpg"
            file.write_bytes(jpeg)
            entry = {"id": "13", "sha256": sha256(jpeg).hexdigest()}
            with patch("aiassist.music_coach.research.demo.demo_images", return_value=[entry]):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.content, jpeg)
                self.assertIn("no-store", response["Cache-Control"])
                self.assertEqual(self.client.get(reverse("aiassist:research_demo_photo", args=["03"])).status_code, 404)
                file.write_bytes(b"updated")
                self.assertEqual(self.client.get(endpoint).status_code, 404)
