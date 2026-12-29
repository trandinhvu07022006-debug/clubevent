from django.test import SimpleTestCase, override_settings
from .account_help import GUIDES, account_help
from .chatbot import answer, stream_answer


class PublicGuides(SimpleTestCase):
    @override_settings(KMG_EMAIL_MODE="public")
    def test_followup(self):
        history = [{"role": "user", "content": "Xin chào"}, {"role": "assistant", "content": "Chào bạn"}]
        for q, expected in GUIDES.items():
            with self.subTest(q=q):
                self.assertEqual(answer(q+"?", history=history, allow_ai=False)["text"], expected)
                chunks = list(stream_answer(q, history=history, allow_ai=False))
                self.assertEqual("".join(x.get("token", "") for x in chunks), expected)
                self.assertIsNone(account_help(q+" của người khác"))

    @override_settings(KMG_EMAIL_MODE="restricted")
    def test_restricted(self):
        self.assertFalse(any(account_help(q) for q in GUIDES))
