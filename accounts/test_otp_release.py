import re
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.core import mail
from django.db import connections
from django.test import TestCase, TransactionTestCase, override_settings, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone

from .models import EmailOTP, OtpChannel, Role, User
from .services import (
    OTPError, OtpVerificationError, issue_otp_challenge, send_email_otp,
    verify_email_otp, verify_otp_challenge,
)


def issue_email(user):
    row = send_email_otp(user)
    code = re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()
    return row, code


def issue_multi(user):
    return issue_otp_challenge(user, OtpChannel.EMAIL)


def wrong(code):
    return f"{(int(code) + 1) % 1000000:06d}"


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OtpPolicyTests(TestCase):
    def user(self, suffix):
        return User.objects.create_user(username=suffix, email=f"{suffix}@example.invalid")

    def test_registration_rejects_duplicate_invalid_fields_and_mismatch(self):
        from .forms import RegisterForm
        self.user("existing")
        password = secrets.token_urlsafe(20)
        base = dict(affiliation="PUBLIC", full_name="Khách thử", username="signup",
                    email="signup@example.invalid", password1=password, password2=password)
        for field, value in (("email", "bad"), ("username", "EXISTING"),
                             ("email", " EXISTING@example.invalid "), ("full_name", ""),
                             ("password2", password + "x")):
            with self.subTest(field=field):
                form = RegisterForm(dict(base, **{field: value}))
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)
        valid = RegisterForm(base)
        self.assertTrue(valid.is_valid(), valid.errors)
        user = valid.save()
        self.assertTrue(user.check_password(password))
        self.assertEqual(user.role, Role.GUEST)
        self.assertFalse(RegisterForm(base).is_valid())

    def test_expiry_boundary_at_119_120_121_for_both_flows(self):
        start = timezone.now()
        for issue, verify, error in ((issue_email, verify_email_otp, OTPError),
                                     (issue_multi, verify_otp_challenge, OtpVerificationError)):
            for age in (119, 120, 121):
                with self.subTest(channel=issue.__name__, age=age):
                    user = self.user(f"{issue.__name__}{age}")
                    with patch("django.utils.timezone.now", return_value=start):
                        row, code = issue(user)
                    self.assertNotEqual(row.code_hash, code)
                    with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=age)):
                        if age == 119:
                            verify(user, code)
                            with self.assertRaises(error):
                                verify(user, code)
                        else:
                            with self.assertRaises(error):
                                verify(user, code)
                    user.refresh_from_db()
                    self.assertEqual(bool(user.email_verified_at), age == 119)
                    self.assertEqual(user.role, Role.GUEST)

    def test_sixty_second_resend_cross_flow_binding_and_replacement(self):
        start = timezone.now()
        user = self.user("switch")
        other = self.user("different")
        with patch("django.utils.timezone.now", return_value=start):
            row, old = issue_email(user)
        with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=59)):
            with self.assertRaises(OtpVerificationError):
                issue_multi(user)
        with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=60)):
            challenge, code = issue_multi(user)
            row.refresh_from_db()
            self.assertIsNotNone(row.used_at)
            with self.assertRaises(OTPError):
                verify_email_otp(user, code)
            with self.assertRaises(OtpVerificationError):
                verify_otp_challenge(user, old)
            with self.assertRaises(OtpVerificationError):
                verify_otp_challenge(other, code)
            with self.assertRaises(OtpVerificationError):
                verify_otp_challenge(user, code, OtpChannel.SMS)
            user.email = "changed@example.invalid"
            user.save(update_fields=["email"])
            with self.assertRaises(OtpVerificationError):
                verify_otp_challenge(user, code)

    @override_settings(OTP_FAILURE_LIMIT=8)
    def test_five_attempts_and_aggregate_persist_across_resend(self):
        start = timezone.now()
        user = self.user("budget")
        with patch("django.utils.timezone.now", return_value=start):
            row, code = issue_multi(user)
            for _ in range(5):
                with self.assertRaises(OtpVerificationError):
                    verify_otp_challenge(user, wrong(code))
            row.refresh_from_db()
            self.assertEqual(row.attempts, 5)
            self.assertIsNotNone(row.invalidated_at)
        with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=61)):
            row, code = issue_email(user)
            for _ in range(3):
                with self.assertRaises(OTPError):
                    verify_email_otp(user, wrong(code))
            row.refresh_from_db()
            self.assertIsNotNone(row.used_at)
            self.assertEqual(row.attempts, 3)
        with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=123)):
            with self.assertRaises(OTPError):
                issue_email(user)
        with patch("django.utils.timezone.now", return_value=start + timedelta(minutes=19)):
            issue_email(user)

    def test_provider_failure_keeps_previous_code(self):
        start = timezone.now()
        user = self.user("transport")
        with patch("django.utils.timezone.now", return_value=start):
            row, code = issue_email(user)
        with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=61)):
            with patch("accounts.services.send_mail", return_value=0), self.assertRaises(OtpVerificationError):
                issue_multi(user)
            with patch("notifications.services.send_templated_email", return_value=0), self.assertRaises(OTPError):
                issue_email(user)
            row.refresh_from_db()
            self.assertIsNone(row.used_at)
            verify_email_otp(user, code)

    def test_pending_email_correction_requires_password_and_replaces_old_destination(self):
        user = self.user("correction")
        password = secrets.token_urlsafe(24)
        user.set_password(password)
        user.save()
        self.client.force_login(user)
        row, code = issue_email(user)
        url = reverse("accounts:correct_pending_email")
        args = dict(email="corrected@example.invalid", current_password=wrong(code))
        self.client.post(url, args)
        user.refresh_from_db()
        self.assertEqual(user.email, "correction@example.invalid")
        EmailOTP.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(seconds=61))
        args["current_password"] = password
        self.client.post(url, args)
        user.refresh_from_db()
        row.refresh_from_db()
        self.assertEqual(user.normalized_email, args["email"])
        self.assertIsNotNone(row.used_at)
        self.assertEqual(mail.outbox[-1].to, [args["email"]])
        new_code = re.search(r"\b\d{6}\b", mail.outbox[-1].body).group()
        verify_email_otp(user, new_code)


@skipUnlessDBFeature("has_select_for_update")
@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ConcurrentOtpTests(TransactionTestCase):
    def parallel(self, fn):
        barrier = Barrier(2)

        def run():
            try:
                barrier.wait(timeout=10)
                return fn()
            except OtpVerificationError as exc:
                return exc.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(lambda _: run(), range(2)))

    def test_two_issuers_and_two_consumers_share_user_lock(self):
        user = User.objects.create_user(username="parallel", email="parallel@example.invalid")
        def issue():
            return issue_multi(user)[1]
        results = self.parallel(issue)
        self.assertEqual(results.count("OTP_COOLDOWN"), 1)
        code = next(v for v in results if v != "OTP_COOLDOWN")
        def verify():
            verify_otp_challenge(user, code)
            return "verified"
        self.assertCountEqual(self.parallel(verify), ["verified", "OTP_NOT_FOUND"])
        user.refresh_from_db()
        self.assertEqual(user.role, Role.GUEST)
        self.assertIsNotNone(user.email_verified_at)
