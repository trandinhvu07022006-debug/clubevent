import concurrent.futures
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.mail import EmailMessage
from django.test import SimpleTestCase, override_settings

from deployment.access_c.gmail import GmailAcceptanceBackend, reserve_message


class DemoMailTests(SimpleTestCase):
    def test_quota_shared_across_workers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "attempts.sqlite"
            def attempt(_):
                try:
                    reserve_message(path)
                except RuntimeError:
                    return False
                return True
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                self.assertEqual(sum(pool.map(attempt, range(12))), 5)

    @override_settings(KMG_APPROVED_RECIPIENTS={"owner@example.org"}, DEFAULT_FROM_EMAIL="sender@example.org")
    def test_rejects_unapproved_recipient_or_subject_without_connecting(self):
        backend = GmailAcceptanceBackend(host="smtp.gmail.com", port=587, use_tls=True)
        with patch("socket.getaddrinfo") as dns:
            for subject, to in [("Xác minh tài khoản · KMG Club","other@example.org"),("General notification","owner@example.org")]:
                with self.assertRaises(ValueError):
                    backend.send_messages([EmailMessage(subject, "test", "sender@example.org", [to])])
            dns.assert_not_called()

