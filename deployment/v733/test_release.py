"""Offline guards for the Windows entry points. No production config is opened."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from . import release


class ReleaseChecks(unittest.TestCase):
    def test_schema_must_match_recorded_migration(self):
        db = MagicMock()
        cursor = db.cursor.return_value.__enter__.return_value
        columns = [("client_nonce", "YES"), ("edited_at", "YES")]
        key = [("sender_id", 0), ("conversation_id", 0), ("client_nonce", 0)]
        for applied, fields, index in [
            (False, columns[:1], []), (False, columns, []), (False, columns, key),
            (True, columns, []), (True, columns, key[::-1]), (True, [], key),
        ]:
            with self.subTest(applied=applied, fields=fields, index=index):
                cursor.fetchall.side_effect = [fields, index]
                with self.assertRaises(ValueError):
                    release.check_chat_schema(db, applied)
        cursor.fetchall.side_effect = [[], [], columns, key]
        release.check_chat_schema(db, False)
        release.check_chat_schema(db, True)

    def test_branch_mismatch_is_rejected(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            manifest = dict(profile="PROD", checkout=str(release.ROOT), branch="unapproved",
                            sha="a" * 40, port=18880)
            (Path(temp) / "current.json").write_text(json.dumps(manifest))
            with patch.object(release, "STATE", Path(temp)), self.assertRaises((RuntimeError, FileNotFoundError)):
                release.selection()

    @unittest.skipUnless(os.name == "nt", "Windows launchers")
    def test_all_launchers_refuse_missing_manifest(self):
        launchers = sorted(Path(__file__).parent.glob("*.bat"))
        self.assertEqual(len(launchers), 8)
        with tempfile.TemporaryDirectory() as temp:
            for script in launchers:
                with self.subTest(script=script.name):
                    process = subprocess.run([os.environ["COMSPEC"], "/d", "/c", str(script.resolve())],
                        env=dict(os.environ, LOCALAPPDATA=temp), capture_output=True, timeout=25)
                    self.assertNotEqual(process.returncode, 0)
                    self.assertIn(b"current.json", process.stderr)
