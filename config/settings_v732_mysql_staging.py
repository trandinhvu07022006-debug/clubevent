"""Cấu hình thử trên bản MySQL riêng của V7.3.2, chỉ trong máy. Không bao giờ đọc .env của bản chính thức."""
import json
import os
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from deployment.v732.restore import home

_root = home()
_profile = os.environ["KMG_V732_PROFILE"]
_meta = json.loads((_root / "profile.json").read_text())
if _profile not in ("qa", "rehearsal", "migration"):
    raise ImproperlyConfigured("Invalid staging profile")
_qa = _profile == "qa"
_schema = "v732_qa" if _qa else _meta["schema"]
if not _qa and not re.fullmatch(r"v732_restore_[a-f0-9]{12}", _schema):
    raise ImproperlyConfigured("Unexpected clone name")
_storage = _root / _schema
for _path in (_storage, *(_storage / name for name in ("media", "private_vault", "static", "logs"))):
    if _path.resolve() != _path:
        raise ImproperlyConfigured("Linked staging storage")
    _path.mkdir(exist_ok=True)
_role = {"qa": "qa", "migration": "migrate", "rehearsal": "read"}[_profile]
_cache = f"redis://:{(_root / 'redis').read_text()}@127.0.0.1:19932/1"
os.environ.update(KMG_TEST_DB_ENGINE="mysql", KMG_TEST_DB_NAME=_schema,
                  KMG_TEST_DB_USER="v732_" + _role, KMG_TEST_DB_PASSWORD=(_root / _role).read_text(),
                  KMG_TEST_DB_HOST="127.0.0.1", KMG_TEST_DB_PORT="18932", KMG_TEST_REDIS_URL=_cache,
                  KMG_ENV="test", MUSIC_COACH_ENABLED="True", MUSIC_COACH_RESEARCH_ENABLED="False",
                  SITE_URL="http://127.0.0.1:19832")
from .settings_test import *  # noqa: E402,F401,F403

DEBUG = False
ALLOW_DEMO_SEED = _qa
MEDIA_ROOT = _storage / "media"
PRIVATE_VAULT_ROOT = _storage / "private_vault"
STATIC_ROOT = _storage / "static"
SESSION_COOKIE_NAME = "kmg732qa"
CSRF_COOKIE_NAME = "kmg732csrf"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:19832"]
CACHES["default"]["KEY_PREFIX"] = "kmg732_" + _schema
if not _qa:
    from deployment.windows.backup_windows import release as _release
    CHAT_MASTER_KEK = _release.read_env(_storage / "config/.env.production")["CHAT_MASTER_KEK"]
else:
    import hashlib as _hashlib
    import hmac as _hmac

    def _key(label):
        return _hmac.new((_root / "qa-key").read_bytes(), label, _hashlib.sha256).hexdigest()

    SECRET_KEY = _key(b"django")
    CHAT_MASTER_KEK = _key(b"chat")
    CERT_SIGNING_KEY = _key(b"cert")
