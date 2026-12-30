"""Music Coach trực tiếp: công tắc, cam kết không gửi hình đi, và phần tính toán chạy trong trình duyệt."""
import json
import random
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .engine import ALTERNATIVES, CHORDS, assess
from .geometry import Fretboard
from .views import LIVE_FILES

CORE = Path(settings.BASE_DIR) / "static" / "js" / "coach_core.js"
JUDGE = """
import {Fretboard, FingerMemory, Steady, cellCentre, explain, frettingHand, judge, learnOffset} from %s;
import fs from "node:fs";
const input = JSON.parse(fs.readFileSync(0, "utf8")), out = {};
out.project = input.boards.map(({corners, points}) => { const b = new Fretboard(corners); return points.map(p => b.project(p)); });
out.back = input.boards.map(({corners, points}) => { const b = new Fretboard(corners); return points.map(p => b.place(b.project(p))); });
out.refused = input.bad.map(corners => { try { new Fretboard(corners); return false; } catch (e) { return e instanceof RangeError; } });
const names = ["trỏ", "giữa", "áp út", "út"];
out.verdicts = input.cases.map(({shapes, tips, steady}) => {
  const r = judge(shapes, tips.map((at, i) => ({name: names[i], at, steady: steady !== false})));
  return {status: r.status, lines: explain(r), wrong: r.wrong.map(f => [f.name, f.cell.string, f.cell.fret, f.want.string, f.want.fret])};
});
// Bù lệch: mọi ngón cùng lệch gần một dây do góc camera.
const C = input.cases[0].shapes, shifted = [[2, 1], [4, 2], [5, 3]].map(([string, fret], i) => {
  const [u, v] = cellCentre({string, fret}); return {name: names[i], at: [u, v + .17], steady: true}; });
out.before = judge(C, shifted).status;
out.offset = learnOffset(C, shifted);
out.after = judge(C, shifted.map(f => ({...f, at: [f.at[0], f.at[1] - out.offset]}))).status;
out.noOffset = learnOffset(C, shifted.slice(0, 2));
// Bộ nhớ ngón: cần vài lần đo, bỏ khi tay đi mất; tay gảy ở xa không được chọn.
const board = new Fretboard([[.6, .4], [.6, .6], [.3, .6], [.3, .4]]), hand = (x, y) => Array.from({length: 21}, () => [x, y]);
const near = hand(.5, .5), far = hand(.05, .9), memory = new FingerMemory();
out.picked = [frettingHand([far, near], board) === near, frettingHand([far], board)];
out.counts = [0, 40, 80].map(t => { memory.add(near, board, t); return memory.fingers().length; });
memory.add(null, board, 900); out.counts.push(memory.fingers().length);
const slow = new FingerMemory(); [0, 220, 440, 660].forEach(t => slow.add(near, board, t)); out.slow = slow.fingers().length;
const steady = new Steady(300); out.steady = [[0, "a"], [100, "a"], [200, "b"], [350, "a"], [500, "a"], [660, "a"], [700, "a"]].map(([t, k]) => steady.update(k, t));
console.log(JSON.stringify(out));
"""
TRACK = """
import {BoardTracker, Fretboard, move, toGray} from %s;
let seed = 11; const random = () => (seed = seed * 16807 %% 2147483647) / 2147483647;
const W = 480, H = 270, corners = [[.62, .40], [.60, .62], [.30, .66], [.32, .42]], board = new Fretboard(corners);
const blobs = Array.from({length: 60}, () => [random() * W, random() * H, 6 + random() * 20, random() * 90 - 45]);
const wires = [-.6, -.3, 0, .371, .721, 1, 1.29, 1.56, 1.82];
const base = Float32Array.from({length: W * H * 4}, (_, i) => {
  // Vẽ sẵn ở độ phân giải gấp đôi để lấy mẫu khi dời hình.
  const x = (i %% (W * 2)) / 2, y = Math.floor(i / (W * 2)) / 2, [u, v] = board.project([x / W, y / H]);
  let value = 110;
  for (const [bx, by, r, k] of blobs) { const d = ((x - bx) ** 2 + (y - by) ** 2) / r / r; if (d < 6) value += k * Math.exp(-d); }
  if (u > -.8 && u < 2.4 && v > -.12 && v < 1.12) {
    value = 45 + (value - 110) * .3;
    if (wires.some(f => Math.abs(u - f) < .014)) value = 190;
    for (let k = 0; k < 6; k++) if (Math.abs(v * 5 - k) < .1) value = 150;
  }
  return value;
});
function frame([a, b, c, d], cover) {
  const size = a * a + b * b, rgba = new Uint8ClampedArray(W * H * 4);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const px = Math.round(((x - c) * a + (y - d) * b) / size * 2), py = Math.round((-(x - c) * b + (y - d) * a) / size * 2), i = 4 * (y * W + x);
    let value = px < 0 || py < 0 || px >= W * 2 || py >= H * 2 ? 110 : base[py * W * 2 + px];
    if (cover && Math.hypot(x - cover[0] * W, y - cover[1] * H) < 32) value = 200;
    rgba[i] = rgba[i + 1] = rgba[i + 2] = value + (random() - .5) * 14;
  }
  return toGray(rgba, W, H);
}
const at = (turn, zoom, tx, ty) => { const a = zoom * Math.cos(turn), b = zoom * Math.sin(turn); return [a, b, 220 + tx - a * 220 + b * 140, 140 + ty - b * 220 - a * 140]; };
const hand = ([x, y]) => [[x, y], ...Array.from({length: 12}, (_, i) => [x + 22 / W * Math.cos(i / 2), y + 22 / H * Math.sin(i / 2)])];
const error = (found, m) => Math.max(...found.map((p, i) => { const q = move(m, [corners[i][0] * W, corners[i][1] * H]); return Math.hypot(p[0] * W - q[0], p[1] * H - q[1]); }));
const tracker = new BoardTracker(frame(at(0, 1, 0, 0)), corners), out = {smooth: 0, jumps: [], lost: null};
for (let i = 1; i <= 12; i++) {
  const m = at(.1 * Math.sin(i / 5), 1 + .06 * Math.sin(i / 7), 26 * Math.sin(i / 6), 14 * Math.sin(i / 5)), cover = [.45, .55];
  const found = tracker.update(frame(m, cover), hand(cover));
  out.smooth = Math.max(out.smooth, found && tracker.sure ? error(found, m) : 999);
}
// Đàn nhảy xa, trong đó có bước lệch đúng một dây: không được khóa nhầm sang dây hoặc ngăn bên cạnh.
for (const jump of [[.12, 1.08, -60, 40], [0, 1, 20, 14], [0, 1, 0, 1], [.05, 1, -40, 0]]) {
  const m = at(...jump), image = frame(m); let found = null, tries = 0;
  do found = tracker.update(image); while (++tries < 14 && !(found && tracker.sure));
  out.jumps.push(found && tracker.sure ? error(found, m) : 999);
}
const strange = toGray(Uint8ClampedArray.from({length: W * H * 4}, () => random() * 255), W, H);
for (let i = 0; i < 9; i++) out.lost = tracker.update(strange);
console.log(JSON.stringify(out));
"""


def node(script, data=None):
    done = subprocess.run(["node", "--input-type=module", "-e", script % json.dumps(CORE.as_uri())], input=json.dumps(data),
                          capture_output=True, text=True, encoding="utf-8", timeout=90, check=False)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def centre(string, fret):
    edges = [(1 - 2 ** (-n / 12)) / (1 - 2 ** (-3 / 12)) for n in range(4)]
    return [(edges[fret - 1] + edges[fret]) / 2, (6 - string) / 5]


@skipUnless(shutil.which("node"), "Cần Node để chạy phần tính toán của trình duyệt")
class LiveCoreTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        rng = random.Random(8)
        cls.boards = [{"corners": [[x + rng.uniform(-.05, .05), y + rng.uniform(-.05, .05)] for x, y in
                                   ((.7, .35), (.68, .6), (.25, .65), (.3, .3))],
                       "points": [[rng.random(), rng.random()] for _ in range(12)]} for _ in range(12)]
        cls.cases = []

        def case(chord, *tips, steady=True):
            cls.cases.append({"shapes": [list(CHORDS[chord]), *map(list, ALTERNATIVES.get(chord, []))],
                              "tips": list(tips), "steady": steady})
            return len(cls.cases) - 1

        good = [centre(2, 1), centre(4, 2), centre(5, 3)]
        cls.right = case("C", *good)
        cls.wrong = case("C", centre(3, 1), *good[1:])
        cls.short = case("C", *good[:2])
        cls.none = case("C")
        cls.spare = case("C", *good, centre(3, 3))
        cls.alternative = case("G", centre(5, 2), centre(6, 3), centre(2, 3), centre(1, 3))
        cls.sliding = case("C", centre(3, 1), *good[1:], steady=False)
        # Ngón đặt sát thanh phím và lệch nửa khoảng dây: chưa đủ chắc để nói là sai.
        cls.doubt = case("C", [centre(2, 1)[0], centre(2, 1)[1] - .1], good[1], [.99, centre(5, 3)[1]])
        cls.curled = case("C", [.2, 1.6], [.4, 1.7], [.6, 1.5])
        cls.data = node(JUDGE, {"boards": cls.boards, "cases": cls.cases, "bad": [
            [[.5, .5], [.5, .51], [.51, .51], [.51, .5]], [[.1, .1], [.9, .9], [.9, .1], [.1, .9]]]})

    def verdict(self, index):
        return self.data["verdicts"][index]

    def test_browser_geometry_equals_the_server(self):
        for board, found, back in zip(self.boards, self.data["project"], self.data["back"], strict=True):
            server = Fretboard(board["corners"])
            for point, there, again in zip(board["points"], found, back, strict=True):
                for a, b in zip(server.project(point), there, strict=True):
                    self.assertAlmostEqual(a, b, places=6)
                for a, b in zip(point, again, strict=True):
                    self.assertAlmostEqual(a, b, places=6)
        self.assertEqual(self.data["refused"], [True, True])

    def test_right_and_wrong_shapes_agree_with_the_server(self):
        corners = [[.1, .1], [.1, .8], [.9, .8], [.9, .1]]
        expected = {"match": "position_match", "wrong": "position_difference", "missing": "insufficient_evidence"}
        for index in (self.right, self.wrong, self.short):
            tips = [[.1 + .8 * u, .1 + .7 * v] for u, v in self.cases[index]["tips"]]
            self.assertEqual(assess("C", corners, tips=tips)["status"], expected[self.verdict(index)["status"]])

    def test_a_wrong_finger_is_named_with_where_to_move(self):
        answer = self.verdict(self.wrong)
        self.assertEqual((answer["status"], answer["wrong"]), ("wrong", [["trỏ", 3, 1, 2, 1]]))
        self.assertEqual(answer["lines"], ["Ngón trỏ đang ở dây 3, ngăn 1. Chuyển sang dây 2, ngăn 1."])

    def test_doubtful_fingers_are_never_called_wrong(self):
        self.assertEqual(self.verdict(self.right)["status"], "match")
        self.assertEqual(self.verdict(self.alternative)["status"], "match")
        self.assertEqual(self.verdict(self.doubt)["status"], "match")
        self.assertEqual(self.verdict(self.short)["lines"], ["Chưa thấy ngón ở dây 5, ngăn 3."])
        self.assertEqual(self.verdict(self.none)["status"], "no_hand")
        for index in (self.sliding, self.curled):
            self.assertEqual((self.verdict(index)["status"], self.verdict(index)["wrong"]), ("missing", []))
        spare = self.verdict(self.spare)
        self.assertEqual(spare["status"], "match")
        self.assertIn("Ngón út đang nằm trên dây 3, ngăn 3", spare["lines"][1])

    def test_camera_angle_is_learned_only_from_a_full_shape(self):
        self.assertNotEqual(self.data["before"], "match")
        self.assertAlmostEqual(self.data["offset"], .17, places=6)
        self.assertEqual(self.data["after"], "match")
        self.assertIsNone(self.data["noOffset"])

    def test_memory_and_wording_do_not_flicker(self):
        self.assertEqual(self.data["picked"], [True, None])
        self.assertEqual((self.data["counts"], self.data["slow"]), ([0, 0, 4, 0], 4))
        self.assertEqual(self.data["steady"], [False, False, False, False, False, True, False])

    def test_tracker_follows_the_neck_and_admits_losing_it(self):
        found = node(TRACK)
        self.assertLess(found["smooth"], 1)
        for error in found["jumps"]:
            self.assertLess(error, 1.5)
        self.assertIsNone(found["lost"])


@override_settings(MUSIC_COACH_ENABLED=True, MUSIC_COACH_LIVE_ENABLED=True)
class LivePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username="truc-tiep")
        cls.url = reverse("aiassist:music_coach_live")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_page_is_off_unless_both_switches_are_on(self):
        self.assertRedirects(self.client.get(self.url), f"{reverse('accounts:login')}?next={self.url}", fetch_redirect_response=False)
        self.client.force_login(self.user)
        for change in ({"MUSIC_COACH_LIVE_ENABLED": False}, {"MUSIC_COACH_ENABLED": False}):
            with override_settings(**change):
                self.assertEqual(self.client.get(self.url).status_code, 404)
        with override_settings(MUSIC_COACH_LIVE_ENABLED=False):
            for name in ("aiassist:music_coach", "aiassist:practice_room"):
                self.assertNotContains(self.client.get(reverse(name)), self.url)
        for name in ("aiassist:music_coach", "aiassist:practice_room"):
            self.assertContains(self.client.get(reverse(name)), self.url)

    def test_page_says_it_is_experimental_and_blocks_outside_connections(self):
        for name in LIVE_FILES.values():
            (self.folder / name).write_bytes(b"x")
        self.client.force_login(self.user)
        with override_settings(MUSIC_COACH_LIVE_ASSETS=str(self.folder)):
            page = self.client.get(self.url)
        self.assertContains(page, "Bản thử nghiệm, chưa đưa vào sử dụng thật.")
        self.assertContains(page, "js/music_coach_live.js")
        self.assertEqual(page["Content-Security-Policy"], "connect-src 'self'")
        self.assertEqual(page.context["live"]["shapes"]["G"], [[3, 2, 0, 0, 0, 3], [3, 2, 0, 0, 3, 3]])

    def test_missing_files_point_to_the_photo_page(self):
        (self.folder / LIVE_FILES["bundle"]).write_bytes(b"x")
        self.client.force_login(self.user)
        for value in ("", str(self.folder / "khong-co"), str(self.folder)):
            with override_settings(MUSIC_COACH_LIVE_ASSETS=value):
                page = self.client.get(self.url)
            self.assertContains(page, "chưa cài bộ nhận diện")
            self.assertNotContains(page, "js/music_coach_live.js")
