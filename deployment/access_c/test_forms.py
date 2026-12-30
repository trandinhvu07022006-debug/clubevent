import re
from unittest.mock import patch
from django.conf import settings
from django.core import mail
from django.test import TestCase, override_settings
from accounts.models import User
from accounts.forms import RegisterForm
from aiassist.chatbot import detect_intent, answer


@override_settings(KMG_DEMO_EMAIL_ONLY=True, KMG_APPROVED_RECIPIENTS=(),
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class DemoTests(TestCase):
    def payload(self, email):
        return dict(email=email, affiliation="PUBLIC", full_name="Demo KMG",
                    password1="Demo-Test-84!rQ", password2="Demo-Test-84!rQ",
                    phone="0901234567", otp_channel="SMS")

    @patch("accounts.views.is_rate_limited", return_value=True)
    def test_throttle(self, limited):
        response = self.client.post("/taikhoan/dangky/", {})
        self.assertContains(response, "<form", status_code=429)

    @override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, "deployment.access_c.policy_c.Policy"])
    def test_invalid(self):
        for url in ("/taikhoan/dangky/", "/taikhoan/quenmatkhau/"):
            response = self.client.post(url, self.payload("demo@example.org"))
            self.assertContains(response, "ten@example.invalid")
            self.assertContains(response, "<form")
        self.assertFalse(User.objects.filter(email="demo@example.org").exists())
        self.assertFalse(mail.outbox)

    def test_synthetic(self):
        response = self.client.post("/taikhoan/dangky/", self.payload("test@example.invalid"))
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="test@example.invalid")
        self.assertFalse(user.phone)
        self.assertFalse(user.is_otp_verified)
        self.assertEqual(len(mail.outbox), 1)
        code = re.search(r"\b[0-9]{6}\b", mail.outbox[0].body).group()
        self.client.post("/taikhoan/xacminh/", {"code": code})
        user.refresh_from_db()
        self.assertTrue(user.is_otp_verified)
        self.assertEqual(answer("Thông báo chưa đọc", user=user, allow_ai=False)["meta"]["classification"], "PRIVATE_PII")

    @override_settings(KMG_APPROVED_RECIPIENTS={"demo@example.org"})
    def test_approved(self):
        form = RegisterForm(self.payload("Demo@example.org"))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["resolved_otp_channel"], "EMAIL")
        self.assertNotIn("phone", form.fields)
        self.assertNotIn("otp_channel", form.fields)

    @override_settings(KMG_DEMO_EMAIL_ONLY=False)
    def test_normal(self):
        self.assertIn("phone", RegisterForm().fields)

    def test_ai(self):
        for question, code in [
            ("Danh sách ban của CLB", "club_departments"),
            ("Em đã được cấp chứng chỉ gì?", "my_training"),
            ("Em đã nộp đơn ứng tuyển rồi", "my_recruitment_status"),
        ]:
            self.assertEqual(detect_intent(question)["code"], code)
        self.assertEqual(answer("Còn địa điểm buổi đó?", allow_ai=False)["intent"], "clarify")
