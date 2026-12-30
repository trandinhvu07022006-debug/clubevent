"""Phòng luyện đàn: trang, nhật ký tập và độ chính xác của bộ lên dây."""
import json
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Role, User

from .models import MusicPracticeLog
from .music_coach.engine import CHORDS
from .practice_room import FINGERING

CORE = Path(settings.BASE_DIR) / "static" / "js" / "tuner_core.js"
SCRIPT = """
import {STRINGS, detectPitch, reading, beatSeconds} from %s;
const out = {strings: [], noise: 0, beat: [beatSeconds(120), beatSeconds(5), beatSeconds(999)]};
let seed = 7;
const random = () => (seed = (seed * 16807) %% 2147483647) / 2147483647 - .5;
for (const rate of [44100, 48000]) for (const item of STRINGS) for (const offset of [-40, -12, 0, 12, 40]) {
  const hz = item.hz * 2 ** (offset / 1200);
  // Dây gảy: năm bồi âm, âm cơ bản yếu hơn bồi âm hai, tắt dần, có nhiễu nền.
  const wave = Float32Array.from({length: 4096}, (_, i) => {
    const t = i / rate;
    return .12 * Math.exp(-2 * t) * [.6, 1, .5, .3, .2].reduce((sum, amp, k) =>
      sum + amp * Math.sin(2 * Math.PI * hz * (k + 1) * t + k), 0) + .004 * random();
  });
  const pitch = detectPitch(wave, rate);
  const result = pitch && reading(pitch.hz);
  out.strings.push({string: item.string, offset, found: result && result.target.string,
                    error: result ? result.cents - offset : null, state: result && result.state});
}
for (let round = 0; round < 40; round++) {
  if (detectPitch(Float32Array.from({length: 4096}, () => .2 * random()), 48000)) out.noise++;
}
out.silence = detectPitch(new Float32Array(4096), 48000);
console.log(JSON.stringify(out));
"""


@skipUnless(shutil.which("node"), "Cần Node để chạy phần tính cao độ")
class TunerAccuracyTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        done = subprocess.run(["node", "--input-type=module", "-e", SCRIPT % json.dumps(CORE.as_uri())],
                              capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
        if done.returncode:
            raise AssertionError(done.stderr)
        cls.data = json.loads(done.stdout)

    def test_every_open_string_is_named_within_two_cents(self):
        self.assertEqual(len(self.data["strings"]), 60)
        for row in self.data["strings"]:
            with self.subTest(**row):
                self.assertEqual(row["found"], row["string"])
                self.assertLess(abs(row["error"]), 2)

    def test_direction_matches_the_offset(self):
        for row in self.data["strings"]:
            self.assertEqual(row["state"], "ok" if not row["offset"] else "low" if row["offset"] < 0 else "high")

    def test_silence_and_noise_name_no_note(self):
        self.assertIsNone(self.data["silence"])
        self.assertEqual(self.data["noise"], 0)

    def test_tempo_limits(self):
        self.assertEqual(self.data["beat"], [0.5, 2, 0.25])


class PracticeRoomTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("tap", password="x", role=Role.GUEST)
        cls.other = User.objects.create_user("khac", password="x", role=Role.GUEST)
        cls.url = reverse("aiassist:practice_room")

    def test_visitors_get_the_tools_but_not_a_log(self):
        page = self.client.get(self.url)
        self.assertContains(page, "Lên dây guitar")
        self.assertContains(page, f"{reverse('accounts:login')}?next={self.url}")
        self.assertNotIn("form", page.context)
        saved = self.client.post(self.url, {"focus_topic": "Đổi C sang G", "duration_minutes": 20, "self_rating": 3})
        self.assertRedirects(saved, f"{reverse('accounts:login')}?next={self.url}", fetch_redirect_response=False)
        self.assertEqual(self.client.post(reverse("aiassist:practice_log_delete", args=[1])).status_code, 302)
        self.assertFalse(MusicPracticeLog.objects.exists())

    def test_page_shows_eight_chords(self):
        self.client.force_login(self.user)
        page = self.client.get(self.url)
        self.assertEqual(len(page.context["chords"]), 8)
        self.assertContains(page, "Hợp âm Am: dây 6 không đánh, dây 5 buông, dây 4 ngăn 2")

    def test_log_and_summary_are_private_and_real(self):
        self.client.force_login(self.user)
        self.client.post(self.url, {"focus_topic": "Đổi C sang G", "duration_minutes": 20, "self_rating": 3})
        self.assertEqual(self.client.post(self.url, {"focus_topic": "", "duration_minutes": 999, "self_rating": 3}).status_code, 200)
        log = MusicPracticeLog.objects.get()
        yesterday = MusicPracticeLog.objects.create(profile=log.profile, focus_topic="Nhịp 3/4", duration_minutes=10)
        MusicPracticeLog.objects.filter(pk=yesterday.pk).update(practiced_at=timezone.localdate() - timedelta(days=1))
        self.assertEqual(self.client.get(self.url).context["summary"], {
            "week_minutes": 30, "streak": 2, "sessions": 2, "chords": ["C", "G"], "next_chord": "D"})
        self.client.force_login(self.other)
        page = self.client.get(self.url)
        self.assertNotContains(page, "Đổi C sang G")
        self.assertEqual(page.context["summary"]["sessions"], 0)
        self.assertEqual(self.client.post(reverse("aiassist:practice_log_delete", args=[log.pk])).status_code, 404)
        self.client.force_login(self.user)
        self.client.post(reverse("aiassist:practice_log_delete", args=[log.pk]))
        self.assertFalse(MusicPracticeLog.objects.filter(pk=log.pk).exists())

    def test_fingers_cover_exactly_the_pressed_strings(self):
        for name, shape in CHORDS.items():
            fingers, _ = FINGERING[name]
            self.assertEqual([f > 0 for f in shape], [f != "0" for f in fingers], name)
            used = [f for f in fingers if f != "0"]
            self.assertEqual(len(used), len(set(used)), name)
