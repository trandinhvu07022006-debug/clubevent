"""Thử đăng ký và OTP bằng dữ liệu mẫu, trong vùng cache riêng của bài kiểm."""
import json
import re
import uuid
from collections import Counter

from .route_qa import Client, get_user_model, settings, transaction, signup_secret, validation_result
from accounts.models import OTPVerificationChallenge
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone


def exercise():
    assert settings.EMAIL_BACKEND == "django.core.mail.backends.locmem.EmailBackend"
    cache = dict(settings.CACHES["default"])
    assert cache["LOCATION"].endswith(":19932/1")
    cache["KEY_PREFIX"] += "_signup_" + uuid.uuid4().hex
    stats = Counter()
    model = get_user_model()
    before = model.objects.count()

    def post(client, name, payload):
        return client.post(reverse("api_v1:auth_" + name), payload, content_type="application/json")

    def fixture():
        marker = uuid.uuid4().hex
        return dict(username="qa" + marker[:12], full_name="QA member", affiliation="PUBLIC",
                    email=marker + "@example.invalid", password1=signup_secret(), otp_channel="EMAIL")

    with override_settings(CACHES={"default": cache}):
        for i in range(40):
            with transaction.atomic():
                client = Client(REMOTE_ADDR=f"192.0.2.{i + 1}")
                body = fixture()
                response = post(client, "register", body)
                if response.status_code != 201:
                    print(json.dumps(validation_result(response)))
                    stats["unexpected"] += 1
                    transaction.set_rollback(True)
                    continue
                account = model.objects.get(pk=response.json()["data"]["user_id"])
                assert not account.has_active_club_access and not account.email_verified_at
                assert mail.outbox[-1].to == [body["email"]]
                stats["created"] += 1
                if i < 6:
                    for key in ("username", "email", "password1"):
                        bad = fixture()
                        bad[key] = body[key] if key != "password1" else "1"
                        denied = post(Client(REMOTE_ADDR=f"198.51.100.{i+1}"), "register", bad)
                        result = validation_result(denied)
                        assert result["status"] == 400 and result["code"] == "VALIDATION_ERROR" and ("password2" if key == "password1" else key) in result["fields"], result
                        stats[key] += 1
                    retry = post(Client(REMOTE_ADDR=f"198.51.100.{i+1}"), "register", body)
                    assert retry.status_code == 400 and model.objects.count() == before + 1
                    stats["duplicate"] += 1
                    issued = OTPVerificationChallenge.objects.get(user=account)
                    code = re.search(r"[0-9]{6}$", mail.outbox[-1].subject).group()
                    def confirm(value):
                        return post(client, "otp_verify", dict(channel="EMAIL", code=value))
                    assert confirm(f"{(int(code)+1)%1000000:06}").status_code == 400
                    issued.expires_at = timezone.now() - timezone.timedelta(seconds=1)
                    issued.created_at -= timezone.timedelta(hours=1)
                    issued.save(update_fields=["expires_at", "created_at"])
                    assert confirm(code).status_code == 400
                    assert post(client, "otp_send", {"channel":"EMAIL"}).json()["ok"]
                    assert confirm(re.search(r"[0-9]{6}$", mail.outbox[-1].subject).group()).json()["ok"]
                    account.refresh_from_db()
                    assert account.email_verified_at and not account.has_active_club_access
                    stats["wrong_expired_resend_verify"] += 1
                transaction.set_rollback(True)
        assert model.objects.count() == before
    print(json.dumps(stats))
    assert stats["created"] == 40 and not stats["unexpected"]


if __name__ == "__main__":
    exercise()
