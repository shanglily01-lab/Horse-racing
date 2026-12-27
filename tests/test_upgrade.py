"""Run upgrade and rollback against disposable databases with the Linux services mocked."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from deploy import upgrade


class UpgradeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        tmp = Path(folder.name)
        self.root = tmp / "live"
        self.stage = tmp / "release"
        (self.root / "data").mkdir(parents=True)
        self.stage.mkdir()
        self.db = self.root / "data/racing.sqlite"
        self.conf = tmp / "nginx.conf"
        self.original = "location / {\n    " + upgrade.PROXY + "\n}"
        self.conf.write_text(self.original)
        (self.root / ".env").write_text("KEEP=1")
        (self.root / "server.py").write_text("old")
        (self.stage / "server.py").write_text("new")
        (self.stage / "feedback.py").write_text("new")
        self.sql("CREATE TABLE account(name_key TEXT, coins INTEGER, is_bot INTEGER)")
        self.sql("INSERT INTO account VALUES('real',500,0),('bot',100,1)")
        self.sql("CREATE TABLE orders(id INTEGER)")
        self.sql("INSERT INTO orders VALUES(123)")
        mocks = [patch.object(os, "chown", create=True),
                 patch.object(upgrade, "CONF", self.conf),
                 patch.object(upgrade, "BACKUPS", tmp / "backups"),
                 patch.object(upgrade, "maintenance_active"),
                 patch.object(upgrade, "drain"),
                 patch.object(upgrade, "run", return_value="menu-feedback"),
                 patch.object(upgrade, "property_of", return_value="0")]
        for mock in mocks:
            mock.start()
            self.addCleanup(mock.stop)

    def sql(self, query):
        with closing(sqlite3.connect(self.db)) as conn:
            rows = conn.execute(query).fetchall()
            conn.commit()
            return rows

    def test_success(self):
        with patch.object(upgrade, "ready"):
            upgrade.upgrade(self.root, self.stage, self.original)
        self.assertEqual((self.root / "server.py").read_text(), "new")
        self.assertEqual((self.root / ".env").read_text(), "KEEP=1")
        self.assertEqual(self.conf.read_text(), self.original)

    def test_public_retry(self):
        with patch.object(upgrade.time, "sleep"), patch.object(
                upgrade, "run", side_effect=[subprocess.CalledProcessError(22, "curl"),
                                             "old", "menu-feedback"]) as request:
            upgrade.check_public()
            self.assertEqual(request.call_count, 3)

    def test_public_failure_keeps_new_version(self):
        with patch.object(upgrade, "ready"), patch.object(upgrade.time, "sleep"):
            upgrade.run.return_value = "old"
            with self.assertRaisesRegex(SystemExit, "公网验证失败"):
                upgrade.upgrade(self.root, self.stage, self.original)
        self.assertEqual((self.root / "server.py").read_text(), "new")
        self.assertEqual(self.conf.read_text(), self.original)

    def test_rollback_before_reopening(self):
        for query in ["UPDATE account SET coins=0", "DELETE FROM account WHERE is_bot=0",
                      "DELETE FROM orders"]:
            def simulate_start(new):
                if new:
                    self.sql(query)
            with self.subTest(query=query), patch.object(upgrade, "ready", side_effect=simulate_start):
                with self.assertRaisesRegex(RuntimeError, "原有记录不一致"):
                    upgrade.upgrade(self.root, self.stage, self.original)
                self.assertEqual(self.sql("SELECT coins FROM account WHERE is_bot=0"), [(500,)])
                self.assertEqual(self.sql("SELECT id FROM orders"), [(123,)])
                self.assertEqual((self.root / "server.py").read_text(), "old")
                self.assertFalse((self.root / "feedback.py").exists())
                self.assertEqual(self.conf.read_text(), self.original)
