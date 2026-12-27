import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from . import live


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        def mock(name, **kw):
            item = patch.object(live, name, **kw)
            self.addCleanup(item.stop)
            return item.start()
        for name in ["start","check","verify_bootstrap","spawn","connector","open_port"]:
            setattr(self,name,mock(name))
        mock("HOME",new=self.root)
        mock("TOKEN",new=self.root/"token")
        self.get=mock("get")
        self.get.side_effect=lambda key: {"sha":"a"} if key=="origin-identity.json" else self.receipt
        self.receipt={"sha":"a","url":live.URL,"owner_verified":True}
        self.connector.return_value=123
        self.open_port.return_value=True
        self.spawn.return_value.poll.return_value=None
        self.url=patch.object(live.urllib.request,"urlopen")
        self.url.start().return_value.__enter__.return_value.status=200
        self.addCleanup(self.url.stop)

    def run_action(self,name):
        with patch.object(sys,"argv",["live",name]):return live.main()

    def enable(self):
        (self.root/"access-verified.json").touch()
        (self.root/"token").touch()

    def test_without_receipt(self):
        self.assertEqual(self.run_action("open"),2);self.spawn.assert_not_called()

    def test_wrong_sha(self):
        self.enable();self.receipt["sha"]="b"
        with self.assertRaises(RuntimeError):self.run_action("check")

    def test_wrong_url(self):
        self.enable();self.receipt["url"]="https://example.invalid/"
        with self.assertRaises(RuntimeError):self.run_action("check")

    def test_not_verified(self):
        self.enable();self.receipt["owner_verified"]=False
        with self.assertRaises(RuntimeError):self.run_action("open")

    def test_verified(self):
        self.enable();self.assertEqual(self.run_action("check"),0)

    def test_start_first_connector(self):
        self.connector.side_effect=[None,123]
        self.assertEqual(self.run_action("bootstrap"),0)
        self.verify_bootstrap.assert_called_once();self.spawn.assert_called_once()
        self.assertFalse((self.root/"access-verified.json").exists())

    def test_existing_connector(self):
        self.assertEqual(self.run_action("bootstrap"),0);self.spawn.assert_not_called()

    def test_wrong_owner(self):
        self.connector.side_effect=RuntimeError("wrong owner")
        with self.assertRaises(RuntimeError):self.run_action("bootstrap")
        self.spawn.assert_not_called()

    def test_maintenance_not_verified(self):
        self.verify_bootstrap.side_effect=RuntimeError("maintenance required")
        with self.assertRaises(RuntimeError):self.run_action("bootstrap")
        self.spawn.assert_not_called()
