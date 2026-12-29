"""Isolated SMTP doubles. No external recipient is contacted."""
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.forms import RegisterForm
from accounts.models import User, EmailOTP
from accounts.services import send_email_otp, OTPError, verify_email_otp
from . import public_mail as pm


@override_settings(KMG_EMAIL_MODE="public", KMG_DEMO_EMAIL_ONLY=True,
                   KMG_APPROVED_RECIPIENTS=(), EMAIL_HOST_USER="sender@mock.test",
                   EMAIL_HOST="smtp.gmail.com", EMAIL_PORT=587, EMAIL_USE_TLS=True,
                   EMAIL_USE_SSL=False, EMAIL_BACKEND="deployment.access_c.public_mail.ClosedBackend",
                   MIDDLEWARE=[*settings.MIDDLEWARE, "deployment.access_c.public_mail.AccountSource"])
class PublicMail(TestCase):
    def setUp(self):
        cache.clear()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        config = self.settings(KMG_PUBLIC_LEDGER=self.path/"quota.db", KMG_MAIL_PAUSE=self.path/"pause")
        config.enable()
        self.addCleanup(config.disable)
        key = pm.source.set("127.0.0.1")
        self.addCleanup(pm.source.reset, key)
        for attr, name, value in [
            ("smtp", "django.core.mail.backends.smtp.EmailBackend.send_messages", 1),
            ("dns", "socket.getaddrinfo", [(2, 1, 6, "", ("8.8.8.8", 587))]),
        ]:
            mock = patch(name, return_value=value)
            setattr(self, attr, mock.start())
            self.addCleanup(mock.stop)
        self.addr = "unused-qa@outlook.com"
        self.password = "Workflow-72!qaTest"
        self.fields = dict(registration_nonce=RegisterForm().registration_nonce, affiliation="PUBLIC", full_name="Demo KMG", email=self.addr,
                           password1=self.password, password2=self.password)

    def user(self):
        return User.objects.create_user(username="newguest", email=self.addr, password=self.password)

    def message(self):
        return self.smtp.call_args.args[0][0]

    def test_complete(self):
        self.assertEqual(self.client.post(reverse("accounts:register"), self.fields).status_code, 302)
        code = re.search(r"\b\d{6}\b", self.message().body).group()
        self.assertEqual(self.client.post(reverse("accounts:verify_email"), {"code": code}).status_code, 302)
        u = User.objects.get(email=self.addr)
        self.assertTrue(u.is_otp_verified)
        self.assertEqual(u.role, "GUEST")
        self.assertTrue(self.client.login(username=u.username, password=self.password))
        self.client.logout()

    def test_nonce(self):
        self.assertTrue(RegisterForm(self.fields).is_valid())
        self.assertFalse(RegisterForm(self.fields).is_valid())

    def test_concurrent(self):
        def attempt(i):
            try:
                pm.reserve(self.addr, i, i+1, "otp")
                return 1
            except pm.Limited:
                return 0
        with ThreadPoolExecutor(6) as pool:
            self.assertEqual(sum(pool.map(attempt, range(12))), 1)


def case(name, fn, *args):
    setattr(PublicMail, "test_"+name, lambda self: fn(self, *args))


def form(t, valid, changes):
    if "duplicate" in changes:
        t.user()
    f = RegisterForm({**t.fields, **changes})
    t.assertEqual(f.is_valid(), valid, list(f.errors))
    t.smtp.assert_not_called()


for label, changes in {
    "gmail": {"email": "test68@gmail.com"}, "outlook": {}, "hotmail": {"email":"test@hotmail.com"},
    "edu": {"email":"test@kma.edu.vn"}, "case": {"email":"TEST@GMAIL.COM"},
    "strip": {"email":" test@gmail.com "}, "plus": {"email":"qa+tag@proton.me"},
    "dots": {"email":"qa.user@proton.me"}, "no_sms": {"otp_channel":"SMS"},
}.items():
    case("A_"+label, form, True, changes)
for label, changes in {
    "missing_nonce":{"registration_nonce":""}, "bot":{"contact_website":"bad"}, "missing":{"email":""}, "invalid":{"email":"bad"}, "fake":{"email":"qa@example.invalid"},
    "example":{"email":"a@example.com"}, "local":{"email":"a@localhost"},
    "test":{"email":"a@qa.test"}, "empty_name":{"full_name":""}, "duplicate":{"duplicate":True},
    "mssv":{"affiliation":"KMA"}, "mismatch":{"password2":"bad"}, "short":{"password1":"x","password2":"x"},
    "crlf":{"email":"a@outlook.com\r\nbcc:b@outlook.com"}, "multiple":{"email":"a@gmail.com,b@outlook.com"},
}.items():
    case("A_reject_"+label, form, False, changes)


def delivered(t, field, expected):
    u = t.user()
    send_email_otp(u)
    msg = t.message()
    t.assertEqual(getattr(msg, field), expected)


for attr, expected in dict(to=["unused-qa@outlook.com"], from_email="sender@mock.test", cc=[], bcc=[],
                           subject="Xác minh tài khoản · KMG Club", reply_to=[], attachments=[],
                           extra_headers={}).items():
    case("B_"+attr, delivered, attr, expected)


def failure(t, error):
    t.smtp.side_effect = error
    t.smtp.return_value = 0
    with t.assertRaises(OTPError):
        send_email_otp(t.user())
    t.assertEqual(EmailOTP.objects.count(), 0)
    with closing(pm.ledger()) as db:
        t.assertEqual(db.execute("SELECT state FROM sends").fetchone()[0], "failure")


for error in (TimeoutError, ConnectionError, OSError, ValueError, None):
    case("B_"+(error.__name__ if error else "rejected"), failure, error)


def rejected(t, kwargs):
    with t.assertRaises(RuntimeError):
        with t.settings(**kwargs):
            pm.deliver(pm_transport(), EmailMessage())
    t.dns.assert_not_called()


def pm_transport():
    from django.core.mail.backends.smtp import EmailBackend
    return EmailBackend()


for key, value in dict(EMAIL_HOST="localhost", EMAIL_PORT=25, EMAIL_USE_TLS=False).items():
    case("B_"+key, rejected, {key:value})


def verification(t, variant):
    u = t.user()
    otp = send_email_otp(u)
    msg = t.message()
    code = re.search(r"\b\d{6}\b", msg.body).group()
    if variant == "html":
        t.assertIn(code, msg.alternatives[0][0])
    elif variant == "text":
        t.assertIn("5 phút", msg.body)
    elif variant == "privacy":
        t.assertNotIn(code, otp.code_hash)
    elif variant == "cooldown":
        with t.assertRaises(OTPError):
            send_email_otp(u, resend=True)
    elif variant == "replay":
        verify_email_otp(u, code)
        with t.assertRaises(OTPError):
            verify_email_otp(u, code)
    elif variant == "binding":
        u.email = "new@outlook.com"
        u.save()
        with t.assertRaises(ValueError):
            pm.send_account(u, otp=code)
    elif variant == "different_user":
        other = User.objects.create_user(username="other", email="second@outlook.com")
        with t.assertRaises(OTPError):
            verify_email_otp(other, code)
    elif variant == "purpose":
        with t.assertRaises(ValueError):
            pm.send_account(u, reset=code)
    elif variant == "used":
        verify_email_otp(u, code)
        with t.assertRaises(ValueError):
            pm.send_account(u, otp=code)
    elif variant == "expiry":
        from django.utils import timezone
        EmailOTP.objects.update(created_at=timezone.now()-timezone.timedelta(seconds=300))
        with t.assertRaises(OTPError):
            verify_email_otp(u, code)
    elif variant == "valid":
        verify_email_otp(u, code)
        u.refresh_from_db()
        t.assertTrue(u.is_otp_verified)
    else:
        bad = str((int(code)+1)%1000000).zfill(6) if variant == "wrong" else variant
        with t.assertRaises(OTPError):
            verify_email_otp(u, bad)


for i, arg in enumerate(["html","text","privacy","cooldown","replay","binding","different_user","purpose","used",
                         "expiry","valid","wrong","","12","1234567","abc123","-1","12 34","0000","12345"]):
    case(f"C_{i}_{arg if arg.isalpha() else 'format'}", verification, arg)


def window(t, field, seconds, cap, kind):
    with closing(pm.ledger()) as db, db:
        keys = ["e","u","ip"]
        if field >= 0:
            keys[field] = pm.salted_hmac("mail68", "same", algorithm="sha256").hexdigest()
        # Place prior events just inside the selected boundary.
        for i in range(cap):
            db.execute("INSERT INTO sends VALUES(?,?,?,?,?,'accepted',1)",
                       (100000-seconds+1, *keys, kind))
    with patch.object(pm.time, "time", return_value=100000):
        with t.assertRaises(pm.Limited):
            pm.reserve("same","same","same",kind)
    with patch.object(pm.time, "time", return_value=100002):
        t.assertTrue(pm.reserve("same","same","same",kind))


for field, limits in enumerate([[(60,1),(3600,12),(86400,40)],[(60,1),(3600,12),(86400,40)],
                                [(300,30),(3600,70),(86400,160)]]):
    for seconds, cap in limits:
        case(f"D_scope{field}_{seconds}", window, field, seconds, cap, "otp")
for kind, limits in [("otp",[(60,16),(3600,85),(86400,260)]),("reset",[(60,20),(3600,100),(86400,300)])]:
    for seconds, cap in limits:
        case(f"D_global_{kind}_{seconds}", window, -1, seconds, cap, kind)


def recovery(t, scenario):
    u = t.user()
    if scenario == "locked":
        u.is_locked = True
        u.save()
    if scenario == "inactive":
        u.is_active = False
        u.save()
    if scenario == "unusable":
        u.set_unusable_password()
        u.save()
    if scenario == "paused":
        settings.KMG_MAIL_PAUSE.touch()
    email = {"unknown":"unknown@outlook.com", "case":t.addr.upper(), "invalid":"x@example.invalid"}.get(scenario,t.addr)
    r = t.client.post(reverse("accounts:password_reset"), {"email":email}, secure=True)
    t.assertEqual(r.status_code, 200 if scenario=="invalid" else 302)
    if scenario in ("locked","inactive","unusable","unknown","paused","invalid"):
        t.smtp.assert_not_called()
    else:
        msg = t.message()
        t.assertIn("https://kmg.vudz.workers.dev/taikhoan/datlai/", msg.body)
        t.assertEqual(msg.to, [t.addr])
        t.assertNotIn("localhost", msg.body)
        if scenario == "resubmit":
            t.client.post(reverse("accounts:password_reset"), {"email":email})
            t.assertEqual(t.smtp.call_count, 1)


for x in "locked inactive unusable unknown paused invalid case https recipient resubmit".split():
    case("E_"+x, recovery, x)


def ui(t, text, expected):
    r = t.client.get(reverse("accounts:register"))
    (t.assertContains if expected else t.assertNotContains)(r, text)


for i, text in enumerate(["register-form",'name="email"','name="password1"','name="password2"',
                          'name="affiliation"', "csrfmiddlewaretoken","Đăng nhập","example.invalid",'name="phone"','name="otp_channel"']):
    case(f"F_{i}", ui, text, i<7)


def deny(t, option):
    msg = EmailMessage(**option)
    with t.assertRaises(ValueError):
        msg.send()
    t.smtp.assert_not_called()


for i, fields in enumerate([{}, {"to":["a@qa.test"]},{"cc":["a@qa.test"]},{"bcc":["b@qa.test"]},
                            {"subject":"Xác minh tài khoản · KMG Club"},{"body":"arbitrary"},{"headers":{"X":"a"}},
                            {"from_email":"bad@qa.test"},{"reply_to":["a@qa.test"]},{"to":["a@qa.test","b@qa.test"]}]):
    case(f"G_no_relay_{i}", deny, {"to":["x@qa.test"], **fields})


def persist(t, change):
    pm.reserve("e","u","ip","otp")
    cache.clear()
    with t.assertRaises(pm.Limited):
        pm.reserve("e" if change!=0 else "other","u" if change!=1 else "other",change+1,"reset")
    for i in range(6):
        pm.reserve(str(i),str(i),"ip","otp")


for i in range(5):
    case(f"H_persistence_{i}", persist, i)
