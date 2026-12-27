import os
import subprocess
import sys

from django.test import SimpleTestCase


class SettingsIsolationTests(SimpleTestCase):
    def test_test_cache_rejects_unscoped_urls_before_connecting(self):
        for url in ("redis://example.invalid/1", "redis://127.0.0.1/0",
                    "redis://127.0.0.1/1?db=0", "redis://127.0.0.1/1#other"):
            with self.subTest(url=url):
                result = subprocess.run(
                    [sys.executable, "-c", "import config.settings_test"],
                    env={**os.environ, "KMG_TEST_DB_ENGINE": "sqlite", "KMG_TEST_REDIS_URL": url},
                    capture_output=True, text=True, timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("KMG_TEST_REDIS_URL requires loopback", result.stderr)
