from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from deployment.v735.monitor import alerts, inspect


class AlertTests(TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.sha = "a" * 40

    @patch("deployment.v735.monitor.probe", return_value={})
    def test_offline_skips_dependency_probe(self, probe):
        result = inspect(self.sha)
        self.assertFalse(result["ready"])
        self.assertIn("đang tắt", result["alerts"][0])
        probe.assert_called_once_with("/health/live/")

    @patch("deployment.v735.monitor.probe")
    def test_wrong_identity_does_not_disclose_foreign_version(self, probe):
        probe.side_effect = [{"ok": True}, {"commit": "foreign", "profile": "MYSQL QA"}]
        result = inspect(self.sha, self.now)
        self.assertIsNone(result["verified_sha"])
        self.assertFalse(result["ready"])
        self.assertEqual(probe.call_count, 2)

    @patch("deployment.v735.monitor.probe")
    def test_unavailable_dependency(self, probe):
        probe.side_effect = [{"ok": True}, {"commit": self.sha, "profile": "MYSQL QA"}, {"ok": False}]
        result = inspect(self.sha, self.now)
        self.assertFalse(result["ready"])
        self.assertTrue(any("MySQL" in alert for alert in result["alerts"]))

    def test_disk_and_backup_alerts(self):
        state = dict(live=True, ready=True, identity=True, free_gib=4, backup_age_hours=25)
        self.assertEqual(len(alerts(state)), 2)
        self.assertEqual(alerts({**state, "free_gib": 8, "backup_age_hours": 2}), [])

    def test_requires_time_zone(self):
        with patch("deployment.v735.monitor.probe", return_value={}):
            with self.assertRaises(ValueError):
                inspect(self.sha, datetime(2026, 1, 1))
