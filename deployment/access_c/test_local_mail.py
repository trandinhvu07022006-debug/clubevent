import unittest
from unittest.mock import patch
from .local_mail import app_password


class MailTests(unittest.TestCase):
    def test_pop(self):
        env = {"KMG_GMAIL_APP_PASSWORD": "abcd " * 4}
        self.assertEqual(len(app_password(env)), 16)
        self.assertFalse(env)

    @patch("sys.stdin.isatty", return_value=False)
    def test_no_plaintext_fallback(self, _):
        with self.assertRaises(RuntimeError):
            app_password({"KMG_GMAIL_INTERACTIVE": "1"})

    @patch("sys.stdin.isatty", return_value=True)
    @patch("getpass.getpass", return_value="abcd" * 4)
    def test_console(self, prompt, _):
        self.assertEqual(len(app_password({"KMG_GMAIL_INTERACTIVE": "1"})), 16)
        prompt.assert_called_once()

class StoredMailTests(unittest.TestCase):
    def test_credential_must_match_validated_digest(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from hashlib import sha256
        from .local_mail import stored_mail
        with TemporaryDirectory() as temp:
            path = Path(temp)
            self.assertIsNone(stored_mail(path))
            credential = path / "gmail-credential.xml"
            credential.write_bytes(b"fixture")
            self.assertIsNone(stored_mail(path))
            (path / "gmail-approved.sha256").write_text(sha256(b"fixture").hexdigest())
            with patch("deployment.access_c.local_mail.read_credential") as reader:
                stored_mail(path)
                reader.assert_called_once_with(b"fixture")
                credential.write_bytes(b"changed")
                self.assertIsNone(stored_mail(path))
