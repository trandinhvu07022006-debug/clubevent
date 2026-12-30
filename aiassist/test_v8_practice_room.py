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
import {STRINGS, TUNINGS, buildStrings, cleanSettings, detectPitch, nearestString, noteHz, noteName, reading, sameTuning, shiftNote,
  beatSeconds} from %s;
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
// Mọi dây của mọi kiểu dây, ở ba chuẩn La khác nhau.
out.tunings = [];
for (const a4 of [432, 440, 445]) for (const tuning of TUNINGS) for (const item of buildStrings(tuning.notes, a4)) {
  const wave = Float32Array.from({length: 4096}, (_, i) => .12 * [.6, 1, .5, .3].reduce((sum, amp, k) =>
    sum + amp * Math.sin(2 * Math.PI * item.hz * (k + 1) * i / 48000 + k), 0) + .004 * random());
  const pitch = detectPitch(wave, 48000), result = pitch && reading(pitch.hz, nearestString(pitch.hz, buildStrings(tuning.notes, a4)));
  out.tunings.push({id: tuning.id, a4, string: item.string, found: result && result.target.string, cents: result && result.cents});
}
out.names = Object.fromEntries(TUNINGS.map(item => [item.id, buildStrings(item.notes).map(s => s.name).join(" ")]));
out.dropD = {wrongIfStandard: reading(noteHz(38), STRINGS[0]).cents, step: shiftNote(40, -1), edges: [shiftNote(36, -1), shiftNote(76, 1)]};
out.same = [sameTuning([38, 45, 50, 55, 59, 64])?.id, sameTuning([40, 45, 50, 55, 59, 63])];
out.clean = [null, {notes: "x"}, {notes: [40, 45, 50, 55, 59]}, {notes: [1, 45, 50, 55, 59, 64], a4: 442}, {notes: [38, 45, 50, 55, 59, 64], a4: 9999},
  {notes: [67, 60, 64, 69], a4: 432}].map(cleanSettings);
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

    def test_every_tuning_and_reference_pitch_is_heard(self):
        self.assertEqual(len(self.data["tunings"]), 3 * (7 * 6 + 4))
        for row in self.data["tunings"]:
            with self.subTest(**row):
                self.assertEqual(row["found"], row["string"])
                self.assertLess(abs(row["cents"]), 2)

    def test_tunings_have_the_right_notes(self):
        self.assertEqual(self.data["names"], {
            "chuan": "E2 A2 D3 G3 B3 E4", "drop-d": "D2 A2 D3 G3 B3 E4", "nua-cung": "D#2 G#2 C#3 F#3 A#3 D#4",
            "mot-cung": "D2 G2 C3 F3 A3 D4", "dadgad": "D2 A2 D3 G3 A3 D4", "open-g": "D2 G2 D3 G3 B3 D4",
            "open-d": "D2 A2 D3 F#3 A3 D4", "ukulele": "G4 C4 E4 A4"})
        # Cùng một nốt Rê: đúng với Drop D nhưng thấp một cung so với dây chuẩn.
        self.assertAlmostEqual(self.data["dropD"]["wrongIfStandard"], -200, places=6)
        self.assertEqual((self.data["dropD"]["step"], self.data["dropD"]["edges"]), (39, [36, 76]))
        self.assertEqual(self.data["same"], ["drop-d", None])

    def test_saved_settings_are_checked_before_use(self):
        standard = [40, 45, 50, 55, 59, 64]
        self.assertEqual(self.data["clean"], [
            {"notes": standard, "a4": 440}, {"notes": standard, "a4": 440}, {"notes": standard, "a4": 440},
            {"notes": standard, "a4": 442}, {"notes": [38, 45, 50, 55, 59, 64], "a4": 440}, {"notes": [67, 60, 64, 69], "a4": 432}])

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
