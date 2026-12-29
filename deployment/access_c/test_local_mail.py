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
