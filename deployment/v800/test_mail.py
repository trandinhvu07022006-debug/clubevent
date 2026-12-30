"""Gửi thư thật của V8: không bài nào mở kết nối ra ngoài."""
import json
import smtplib
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.core.mail import EmailMessage
from django.test import SimpleTestCase, override_settings

from deployment.v800 import demo, mail, mail_setup, runtime as rt

LOCAL_CACHE = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "v8mail"}}


def letter(*to):
    return EmailMessage("Mã", "123456", "kmg@gmail.com", list(to))


@override_settings(CACHES=LOCAL_CACHE)
class RealMailTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.server = MagicMock(connection=object())
        self.server.send_messages.return_value = 1
        self.box = MagicMock()
        for name, value in (("Smtp", self.server), ("Mailbox", self.box)):
            started = patch.object(mail, name, return_value=value)
            started.start()
            self.addCleanup(started.stop)

    def send(self, *messages, online=False, **options):
        with patch.object(rt, "ONLINE", online), self.assertLogs(mail.logger) as logs:
            mail.logger.warning("mốc")
            try:
                return mail.Backend(**options).send_messages(messages)
            finally:
                self.logs = " ".join(logs.output)

    def test_sample_addresses_never_leave_the_machine(self):
        for address in ("tv08@demo.kmg.invalid", "a@example.com", "Tên <a@kmg.test>", "a@localhost", "a@kmg.local"):
            self.assertFalse(mail.is_real(address), address)
        self.assertTrue(mail.is_real("Tên <ai.do@gmail.com>"))
        for online in (False, True):
            self.assertEqual(self.send(letter("tv08@demo.kmg.invalid"), online=online), 1)
        self.server.send_messages.assert_not_called()
        self.assertEqual(self.box.send_messages.call_count, 2)

    def test_only_the_local_copy_keeps_a_readable_code(self):
        self.assertEqual(self.send(letter("a@gmail.com"), online=True), 1)
        self.box.send_messages.assert_not_called()
        self.assertEqual(self.send(letter("a@gmail.com")), 1)
        self.box.send_messages.assert_called_once()
        self.assertEqual(self.server.send_messages.call_count, 2)

    def test_lost_network_does_not_stop_the_local_show(self):
        self.server.connection = None
        self.server.open.side_effect = OSError("bí mật")
        self.assertEqual(self.send(letter("a@gmail.com"), letter("b@gmail.com")), 2)
        self.assertEqual(self.server.open.call_count, 1)
        self.assertEqual(self.box.send_messages.call_count, 2)
        self.assertNotIn("bí mật", self.logs)

    def test_public_copy_reports_a_failed_mail(self):
        self.server.send_messages.side_effect = smtplib.SMTPServerDisconnected()
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self.send(letter("a@gmail.com"), online=True)
        self.assertEqual(self.send(letter("a@gmail.com"), online=True, fail_silently=True), 0)
        self.box.send_messages.assert_not_called()

    def test_strangers_cannot_use_up_the_mailbox(self):
        with patch.object(mail, "PER_ADDRESS", ((3600, 2),)):
            self.assertEqual(self.send(letter("a@gmail.com"), letter("a@gmail.com"), online=True), 2)
            with self.assertRaises(mail.MailLimit):
                self.send(letter("A@gmail.com"), online=True)
            self.assertEqual(self.send(letter("b@gmail.com"), online=True), 1)
        with patch.object(mail, "LIMITS", ((3600, 3),)), self.assertRaises(mail.MailLimit):
            self.send(letter("c@gmail.com"), online=True)
        self.assertEqual(self.server.send_messages.call_count, 3)

    def test_real_and_sample_addresses_are_not_mixed(self):
        with self.assertRaises(ValueError):
            self.send(letter("a@gmail.com", "tv08@demo.kmg.invalid"))


class MailboxTests(SimpleTestCase):
    def test_reminders_do_not_hide_the_code(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(demo, "HOME", Path(folder)), \
                patch.object(rt, "active", return_value={"storage": "data"}), patch.object(demo, "say") as said:
            with override_settings(EMAIL_FILE_PATH=str(Path(folder) / "data/mail")):
                box = mail.Mailbox()
                box.send_messages([letter("a@gmail.com"), *(EmailMessage(f"Nhắc lịch {n}", "Tập", "k@x.vn", ["b@kmg.test"])
                                                            for n in range(5))])
            demo.mailbox()
        shown = [call.args[0] for call in said.call_args_list]
        self.assertEqual(len(shown), 3)
        self.assertIn("123456", shown[-1])
        self.assertIn("Nhắc lịch 4", shown[-2])


class MailSetupTests(SimpleTestCase):
    GOOD = "abcd efgh ijkl mnop"

    def test_gmail_needs_an_app_password(self):
        found = mail_setup.build(" kmg@gmail.com ", self.GOOD)
        self.assertEqual((found["host"], found["port"], found["user"], found["password"]),
                         ("smtp.gmail.com", 587, "kmg@gmail.com", "abcdefghijklmnop"))
        for user, password in (("kmg@gmail.com", "MatKhau@123"), ("kmg", self.GOOD), ("a b@gmail.com", self.GOOD)):
            with self.assertRaises(SystemExit) as failed:
                mail_setup.build(user, password)
            self.assertNotIn(password, str(failed.exception))

    def test_rejected_password_is_not_saved_or_printed(self):
        config = mail_setup.build("kmg@gmail.com", self.GOOD)
        server = MagicMock()
        server.__enter__.return_value = server
        server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"abcdefghijklmnop")
        with patch.object(mail_setup.smtplib, "SMTP", return_value=server), self.assertRaises(SystemExit) as failed:
            mail_setup.verify(config)
        self.assertNotIn("abcdefghijklmnop", str(failed.exception))
        server.send_message.assert_not_called()

    def test_only_demo_profiles_receive_the_password(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(rt, "BASE", Path(folder)):
            for home, *_ in rt.PROFILES.values():
                (Path(folder) / home).mkdir()
                (Path(folder) / home / "runtime.json").write_text("{}")
            mail_setup.save(mail_setup.build("kmg@gmail.com", self.GOOD))
            written = {file.parent.name for file in Path(folder).glob("*/mail.json")}
            self.assertEqual(written, {"demo-v800", "demo-v800-online"})
            self.assertEqual(json.loads((Path(folder) / "demo-v800/mail.json").read_text("utf-8"))["user"], "kmg@gmail.com")
            mail_setup.save(None)
            self.assertFalse(list(Path(folder).glob("*/mail.json*")))
