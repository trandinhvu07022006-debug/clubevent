"""Các chốt an toàn của bộ vận hành bản trình diễn: không đụng máy chủ, tiến trình hay dữ liệu khác."""
import hashlib
import json
import os
import tempfile
import zipfile
from argparse import Namespace
from contextlib import nullcontext
from pathlib import Path
from unittest import TestCase
from unittest.mock import MagicMock, patch

from deployment.v800 import demo, online, runtime as rt

GOOD = {"marker": rt.MARKER, "schema": "kmg_v800_0123456789ab", "storage": "data-0123456789ab", "password": "x"}


class DemoGuardTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        for target, value in (("deployment.v800.demo.HOME", self.home), ("deployment.v800.runtime.HOME", self.home),
                              ("deployment.v800.runtime.RECIPIENT", self.home / "payment-recipient.json")):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        silence = patch("deployment.v800.demo.say")
        silence.start()
        self.addCleanup(silence.stop)
        rt.write("private.json", {n: n * 8 for n in ("root", "cache", "secret", "cert", "chat")})
        rt.write("runtime.json", GOOD)

    def test_profile_must_belong_to_this_demo(self):
        self.assertEqual(rt.active(), GOOD)
        for change in ({"marker": "PRODUCTION"}, {"schema": "clubevent"}, {"schema": "kmg_v800_0123456789ab; DROP"},
                       {"storage": "../media"}):
            rt.write("runtime.json", {**GOOD, **change})
            with self.assertRaises(RuntimeError):
                rt.active()

    def test_member_names_never_reach_the_public_copy(self):
        roster = self.home / "danh-sach.csv"
        roster.write_text("x", encoding="utf-8")
        with patch.multiple(demo, NAMES=self.home / "ten.csv", CLUB_ROSTER=roster):
            self.assertEqual(demo.showcase_names(), {"names_file": str(self.home / "ten.csv"), "roster": str(roster)})
            with patch.object(rt, "ONLINE", True):
                self.assertEqual(demo.showcase_names(), {"real_names": True})
            with patch.object(rt, "REHEARSAL", True):
                self.assertEqual(demo.showcase_names(), {})
            roster.unlink()
            self.assertEqual(demo.showcase_names(), {"real_names": True})

    def test_children_get_no_paid_service_and_no_bank_link(self):
        env = rt.environment(GOOD)
        self.assertEqual((env["AI_PROVIDER"], env["AI_API_KEY"], env["AI_ALLOW_EXTERNAL_PROVIDERS"]), ("mock", "", "0"))
        self.assertEqual((env["BANK_BIN"], env["SEPAY_API_KEY"], env["ALLOW_DEMO_SEED"]), ("", "", "0"))
        self.assertEqual((env["DB_HOST"], env["DB_USER"]), ("127.0.0.1", GOOD["schema"]))
        self.assertEqual(rt.environment(GOOD, admin=True)["DB_USER"], "root")

    def test_payment_code_uses_only_the_account_the_owner_confirmed(self):
        keys = ("BANK_BIN", "BANK_NAME", "BANK_ACCOUNT", "BANK_ACCOUNT_NAME")
        good = {"bank": "NH Mau", "bin": "970499", "account": "1234567890", "name": "NGUYEN VAN MAU", "owner_verified": True}
        empty = dict.fromkeys(keys, "")
        self.assertEqual(rt.recipient(), empty)
        for text in ("", "[]", "{", json.dumps({k: v for k, v in good.items() if k != "name"})):
            rt.RECIPIENT.write_text(text, encoding="utf-8")
            self.assertEqual(rt.recipient(), empty, text)
        for change in ({"owner_verified": False}, {"owner_verified": "true"}, {"bin": "97049"}, {"account": "12 34"}, {"name": " "}):
            rt.write("payment-recipient.json", {**good, **change})
            self.assertEqual(rt.recipient(), empty, change)
        rt.write("payment-recipient.json", good)
        self.assertEqual(tuple(rt.recipient().values()), ("970499", "NH Mau", "1234567890", "NGUYEN VAN MAU"))
        self.assertEqual({k: rt.environment(GOOD)[k] for k in keys}, rt.recipient())
        # Bản chạy kiểm thử tự động không bao giờ đọc tài khoản thật.
        with patch.object(rt, "REHEARSAL", True):
            self.assertEqual((rt.recipient()["BANK_BIN"], rt.recipient()["BANK_ACCOUNT"]), ("000000", "TEST000000"))

    def test_screenshots_hide_the_real_account(self):
        from deployment.v800.flow_audit import private

        page = MagicMock()
        self.assertEqual(private(page), [page.locator.return_value])
        page.locator.assert_called_once_with("img.pay-qr, .pay-recipient")
        with patch.object(rt, "REHEARSAL", True):
            self.assertEqual(private(page), [])

    def test_foreign_mysql_on_the_port_is_refused(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = (rt.MYSQL, "C:/ProgramData/MySQL/Data")
        connection = MagicMock()
        connection.cursor.return_value = nullcontext(cursor)
        with patch.dict("sys.modules", pymysql=MagicMock(connect=MagicMock(return_value=connection))):
            with self.assertRaisesRegex(SystemExit, "máy chủ khác"):
                demo.database()
        connection.close.assert_called_once()

    def test_only_a_process_with_our_command_line_is_stopped(self):
        rt.write("pids.json", {"web": 4321, "redis": 99})
        with patch("deployment.v800.demo.subprocess.run") as run:
            with patch("deployment.v800.demo.command_line", return_value="python manage.py runserver"):
                demo.stop_process("web", "deployment.v800.server")
            run.assert_not_called()
            rt.write("pids.json", {"web": 4321})
            with patch("deployment.v800.demo.command_line", return_value="python -B -m deployment.v800.server"):
                demo.stop_process("web", "deployment.v800.server")
            self.assertIn("4321", run.call_args.args[0])

    def test_start_refuses_a_port_used_by_another_program(self):
        with patch.multiple("deployment.v800.demo", start_services=MagicMock(), port_open=lambda port: True,
                            identity=lambda: None, spawn=MagicMock(), manage=MagicMock()):
            with self.assertRaisesRegex(SystemExit, "chương trình khác"):
                demo.start()
            demo.spawn.assert_not_called()

    def _backup(self, *names, **receipt):
        folder = self.home / "backups"
        folder.mkdir(exist_ok=True)
        archive = folder / "sao-luu.zip"
        with zipfile.ZipFile(archive, "w") as target:
            for name in names:
                target.writestr(name, "x")
        record = {"marker": rt.MARKER, "archive": archive.name, "tables": {},
                  "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), **receipt}
        (folder / "sao-luu.json").write_text(json.dumps(record), encoding="utf-8")

    def _restore(self):
        tools = {name: MagicMock() for name in ("backup", "stop_web", "start", "mysql_tool", "new_generation", "row_counts", "cache")}
        tools["new_generation"].return_value = {**GOOD, "storage": "data-ffffffffffff"}
        (self.home / "data-ffffffffffff").mkdir(exist_ok=True)
        with patch.multiple("deployment.v800.demo", **tools):
            demo.restore(Namespace(name="", confirm="RESTORE DEMO"))

    def test_changed_or_foreign_backup_is_not_restored(self):
        for wrong in ({"sha256": "0" * 64}, {"marker": "KMG_V737"}):
            self._backup("database.sql", **wrong)
            with self.assertRaisesRegex(SystemExit, "thay đổi hoặc hỏng"):
                self._restore()
            self.assertEqual(rt.read(), GOOD)

    def test_failed_restore_keeps_the_previous_data(self):
        self._backup("database.sql", "files/../../outside.txt")
        with self.assertRaisesRegex(SystemExit, "đường dẫn không hợp lệ"):
            self._restore()
        self.assertEqual(rt.read(), GOOD)
        self.assertFalse((self.home / "outside.txt").exists())
        self._backup("database.sql", tables={"accounts_user": 5})
        with self.assertRaisesRegex(SystemExit, "không khớp"):
            self._restore()
        self.assertEqual(rt.read(), GOOD)

    def test_reset_and_restore_need_the_typed_phrase(self):
        self._backup("database.sql")
        with patch("builtins.input", return_value="yes"), patch("deployment.v800.demo.backup") as backup:
            demo.reset(Namespace(confirm=""))
            demo.restore(Namespace(name="", confirm="RESET DEMO"))
        backup.assert_not_called()
        self.assertEqual(rt.read(), GOOD)

    def test_rollback_stops_v8_only_when_the_old_version_answers(self):
        with patch("deployment.v800.demo.stop") as stop, patch("os.startfile", create=True) as browser, \
                patch("urllib.request.urlopen", side_effect=OSError) as call:
            with self.assertRaises(demo.Stop):
                demo.rollback()
            stop.assert_not_called()
            browser.assert_not_called()
            # Cloudflare từ chối trình khách không tự xưng tên, kể cả khi trang vẫn sống.
            self.assertEqual(call.call_args.args[0].get_header("User-agent"), "KMG-check")
            call.side_effect = None
            call.return_value.__enter__.return_value.status = 200
            demo.rollback()
            stop.assert_called_once()
            browser.assert_called_once_with(demo.SAFE_DEMO)


class OnlineGuardTests(TestCase):
    """Phần chỉ có ở bản mở ra Internet."""

    def _call(self, **environ):
        from deployment.v800.server import behind_worker

        seen = {}

        def app(env, start_response):
            seen.update(env)
            start_response("200 OK", [])
            return [b"ok"]
        answer = MagicMock()
        behind_worker(app)({"HTTP_HOST": "x", "REMOTE_ADDR": "127.0.0.1", "wsgi.url_scheme": "http", **environ}, answer)
        return seen, answer

    def test_client_address_comes_only_from_the_worker(self):
        seen, answer = self._call(HTTP_X_KMG_CLIENT="203.0.113.9", HTTP_X_FORWARDED_FOR="10.0.0.1", HTTP_CF_RAY="1")
        self.assertEqual((seen["REMOTE_ADDR"], seen["HTTP_HOST"], seen["wsgi.url_scheme"]), ("203.0.113.9", rt.HOST, "https"))
        self.assertNotIn("HTTP_X_FORWARDED_FOR", seen)
        self.assertIn(("X-KMG-Application", "v800"), answer.call_args.args[1])
        seen, answer = self._call(HTTP_X_KMG_CLIENT="not-an-ip")
        self.assertEqual((seen, answer.call_args.args[0]), ({}, "400 Bad Request"))

    def test_online_profile_uses_https_and_its_own_name(self):
        with tempfile.TemporaryDirectory() as folder, patch.multiple(
                rt, HOME=Path(folder), ONLINE=True, RECIPIENT=Path(folder) / "payment-recipient.json"):
            rt.write("private.json", {n: n * 8 for n in ("root", "cache", "secret", "cert", "chat")})
            env = rt.environment(GOOD)
        self.assertEqual((env["USE_HTTPS"], env["ALLOWED_HOSTS"], env["SITE_URL"]), ("1", rt.HOST, f"https://{rt.HOST}"))
        self.assertEqual((env["BANK_BIN"], env["AI_ALLOW_EXTERNAL_PROVIDERS"], env["DEBUG"]), ("", "0", "0"))

    def test_server_pages_are_closed_and_system_admin_is_signed_out(self):
        from deployment.v800 import online_policy

        def visit(path="/", **flags):
            user = MagicMock(**{"is_authenticated": True, "is_superuser": False, "is_staff": False, **flags})
            view = MagicMock(return_value="page")
            with patch.multiple(online_policy, logout=MagicMock(), messages=MagicMock(), redirect=lambda name: name):
                result = online_policy.OnlinePolicy(view)(MagicMock(path_info=path, user=user))
                return result, view.called, online_policy.logout.called
        for path in online_policy.CLOSED:
            with self.assertRaises(online_policy.Http404):
                visit(path)
        self.assertEqual(visit(), ("page", True, False))
        self.assertEqual(visit(is_superuser=True), ("accounts:login", False, True))

    def test_visitors_are_told_that_no_mail_is_sent(self):
        from deployment.v800.online_policy import NOTICE, NOTICE_PAGES, templates_with_notice

        engine = templates_with_notice([{"APP_DIRS": True, "OPTIONS": {}}], rt.ROOT / "templates")[0]
        pages = engine["OPTIONS"]["loaders"][0][1][0][1]
        self.assertEqual(sorted(pages), sorted(NOTICE_PAGES))
        self.assertTrue(all(NOTICE in page for page in pages.values()))


class ClubGuardTests(TestCase):
    """Hồ sơ giữ danh sách thật không dùng chung gì với các bản trình diễn."""

    def test_every_profile_has_its_own_folder_and_ports(self):
        profiles = rt.PROFILES.values()
        self.assertEqual(len({profile[0] for profile in profiles}), len(profiles))
        ports = [port for profile in profiles for port in profile[1:4]]
        self.assertEqual(len(set(ports)), len(ports))

    def test_real_roster_is_never_reset_and_never_goes_to_a_demo(self):
        with patch.object(rt, "CLUB", True), patch("deployment.v800.demo.backup") as backup:
            with self.assertRaisesRegex(SystemExit, "không có lệnh đặt lại"):
                demo.reset(Namespace(confirm="RESET DEMO"))
            backup.assert_not_called()
        with patch("deployment.v800.demo.start_services") as services, self.assertRaisesRegex(SystemExit, "chỉ được nạp vào hồ sơ CLB"):
            demo.roster()
        services.assert_not_called()


class StorageTests(TestCase):
    """Chủ dự án yêu cầu mọi thứ của dự án nằm ở ổ chứa mã nguồn, không ghi gì vào hồ sơ người dùng ở ổ C."""

    def test_data_tools_and_temporary_files_stay_on_the_drive_of_the_code(self):
        if os.name == "nt":
            self.assertEqual(rt.BASE, Path(rt.ROOT.anchor) / "KMG")
        for place in (rt.HOME, demo.REDIS_EXE, demo.HAND_MODEL, online.CLOUDFLARED, online.TUNNEL_HOME):
            self.assertIn(rt.BASE, place.parents)
        launchers = list((rt.ROOT / "trinh-dien").glob("*.bat"))
        code = [file for file in (rt.ROOT / "deployment/v800").rglob("*.py") if not file.name.startswith("test_")]
        self.assertTrue(launchers and code)
        for file, word in [(file, "%LOCALAPPDATA%") for file in launchers] + [(file, "LOCALAPPDATA") for file in code]:
            self.assertNotIn(word, file.read_text(encoding="utf-8"), file.name)
        self.assertIn(r'set "TEMP=%KMG_DATA%\tmp"', (rt.ROOT / "trinh-dien/_python.bat").read_text(encoding="utf-8"))
