"""Verify the active database before research code or file storage changes state."""

from pathlib import Path

from django.conf import settings
from django.db import connections


def require_research_database():
    if settings.KMG_ENV.strip().lower() in ("prod", "production"):
        raise ValueError("Thao tác ghi chỉ dành cho cơ sở dữ liệu nghiên cứu.")
    connection = connections["default"]
    config = connection.settings_dict
    expected = getattr(settings, "MUSIC_COACH_RESEARCH_DB_NAME", "")
    test_root = getattr(settings, "MUSIC_COACH_RESEARCH_TEST_ROOT", None)
    if connection.vendor == "sqlite":
        configured = Path(config["NAME"]).resolve()
        allowed = configured.is_relative_to(Path(test_root).resolve()) if test_root else (
            bool(expected) and Path(expected).is_absolute() and configured == Path(expected).resolve()
            and configured != (settings.BASE_DIR / "db.sqlite3").resolve()
        )
        if allowed:
            with connection.cursor() as cursor:
                cursor.execute("PRAGMA database_list")
                actual = next((name for _, alias, name in cursor.fetchall() if alias == "main"), "")
            if actual and Path(actual).resolve() == configured:
                return
    elif connection.vendor == "mysql":
        configured = config["NAME"]
        test_names = getattr(settings, "MUSIC_COACH_RESEARCH_TEST_MYSQL_NAMES", ())
        sandbox = configured in ("kmg_ci", "kmg_coach_qa") or configured.startswith("test_")
        allowed = (sandbox and configured in test_names and config["HOST"] in ("localhost", "127.0.0.1", "::1")) or (
            bool(expected) and configured == expected and configured.startswith("kmg_research_")
        )
        if allowed:
            with connection.cursor() as cursor:
                cursor.execute("SELECT DATABASE()")
                if cursor.fetchone()[0] == configured:
                    return
    raise ValueError("Đích cơ sở dữ liệu chưa khớp cấu hình nghiên cứu. Kiểm tra lại trước khi ghi.")
