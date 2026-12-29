"""Exercise the web forms with real CSRF middleware, without sending network mail."""
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User, Role


@override_settings(
    KMG_DEMO_EMAIL_ONLY=True,
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    MIDDLEWARE=[*settings.MIDDLEWARE, "deployment.access_c.policy_c.Policy"],
    EMAIL_BACKEND="deployment.access_c.gmail.GmailAcceptanceBackend",
    EMAIL_HOST="smtp.gmail.com", EMAIL_PORT=587, EMAIL_USE_TLS=True, EMAIL_USE_SSL=False,
    DEFAULT_FROM_EMAIL="sender@example.org", SERVER_EMAIL="sender@example.org",
)
class AcceptanceFlow(TestCase):
    def test_three_isolated_sessions(self):
        for index in range(3):
            email = f"demo{index}@example.org"
            with self.subTest(index=index), tempfile.TemporaryDirectory() as temp:
                cache.clear()
                with self.settings(KMG_APPROVED_RECIPIENTS={email}, KMG_MAIL_LEDGER=Path(temp)/"quota.db"):
                    self.exercise_flow(email)

    @patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 587))])
    @patch("django.core.mail.backends.smtp.EmailBackend.send_messages", return_value=1)
    def exercise_flow(self, email, smtp, dns):
        client = Client(enforce_csrf_checks=True)

        def submit(name, **data):
            url = reverse("accounts:" + name)
            response = client.get(url, secure=True)
            self.assertEqual(response.status_code, 200)
            token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', response.content.decode()).group(1)
            return client.post(url, dict(data, csrfmiddlewaretoken=token),
                               HTTP_REFERER="https://testserver"+url, secure=True)

        password = "Workflow-72!qaTest"
        fields = dict(affiliation="PUBLIC", full_name="Khách thử", password1=password, password2=password)
        invalid = submit("register", email="other@example.org", **fields)
        self.assertContains(invalid, "ten@example.invalid")
        self.assertNotContains(invalid, 'name="phone"')
        smtp.assert_not_called()
        registered = submit("register", email=email, **fields)
        self.assertEqual(registered.status_code, 302)
        message = smtp.call_args.args[0][0]
        self.assertEqual(message.to, [email])
        code = re.search(r"\b[0-9]{6}\b", message.body).group()
        verified = submit("verify_email", code=code)
        self.assertEqual(verified.status_code, 302)
        user = User.objects.get(email=email)
        self.assertTrue(user.is_otp_verified)
        self.assertEqual(user.role, Role.GUEST)
        client.logout()
        reset = submit("password_reset", email=email)
        self.assertEqual(reset.status_code, 302)
        self.assertEqual(smtp.call_count, 2)
        self.assertIn("/taikhoan/datlai/", smtp.call_args.args[0][0].body)
