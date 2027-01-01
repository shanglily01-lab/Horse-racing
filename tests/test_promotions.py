from concurrent.futures import ThreadPoolExecutor
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import accounts
import db
import promotions


class PromotionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "test.sqlite"
        for ctx in [patch.dict(os.environ, RACING_DB=str(path)),
                    patch.object(db, "DB_FILE", path), patch.object(db, "_ready", False),
                    patch.object(accounts, "DATA", path.parent / "users.json"),
                    patch.object(accounts, "INVITES", path.parent / "invites.json"),
                    patch.object(accounts, "_sessions", {}), patch.object(accounts, "_live", {})]:
            ctx.start()
            self.addCleanup(ctx.stop)
        self.assertTrue(promotions.admin_request(dict(action="create", label="频道", code="TG_01"))["ok"])

    def report(self, days=0):
        row = promotions.admin_request({"days": days})["rows"][0]
        return row["visits"], row["signups"]

    def test_invite_and_registration(self):
        self.assertFalse(accounts.register("host", "testpass")[0])
        ticket = promotions.landing("tg_01")
        self.assertTrue(accounts.register("host", "testpass", promotion=ticket)[0])
        self.assertTrue(accounts.register("player", "testpass", "invalid", promotion=ticket)[0])
        self.assertEqual(self.report(), (1, 0))
        self.assertFalse(accounts.register("player", "testpass", "host", promotion=ticket)[0])
        self.assertEqual(db.coins_of("host"), accounts.START_COINS + accounts.INVITE_COINS)
        self.assertFalse(accounts.register("other", "testpass", promotion=ticket)[0])
        self.assertEqual(self.report(1), (1, 1))

    def test_invite_limit_concurrent_and_optional_code(self):
        self.assertFalse(accounts.register("Host", "pass")[0])
        def signup(i):
            return accounts.register(f"user{i}", "pass", " hOST ")[0]
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(signup, range(6)))
        self.assertEqual(results.count(""), 3)
        self.assertEqual(results.count(accounts.INVITE_FULL), 3)
        self.assertEqual(len(accounts.admin_invites()), 3)
        self.assertEqual(db.coins_of("host"), accounts.START_COINS + 600)
        ticket = promotions.landing("tg_01")
        self.assertEqual(accounts.register("extra", "pass", "host", promotion=ticket),
                         (accounts.INVITE_FULL, "", ""))
        self.assertEqual(self.report(), (1, 0))
        self.assertFalse(accounts.register("extra", "pass", promotion=ticket)[0])
        self.assertEqual(self.report(), (1, 1))
        error, _ = accounts.save_admin_data("account", {"name_key": "extra"}, {"invited_by": "Host"})
        self.assertTrue(error)
        self.assertFalse(accounts._load()["extra"].get("invitedBy"))
        self.assertFalse(accounts.register("another", "pass", "extra")[0])

    def test_invite_limit_keeps_history_and_legacy_links(self):
        self.assertFalse(accounts.register("host", "pass")[0])
        for i in range(3):
            self.assertFalse(accounts.register(f"invited{i}", "pass", "host")[0])
        db.save_invites(db.load_invites()[:2])
        self.assertTrue(db.delete_user("invited0"))
        self.assertEqual(accounts.register("extra", "pass", "host")[0], accounts.INVITE_FULL)
        self.assertEqual(len(accounts.admin_invites()), 3)

    def test_expiry_pause_and_resume(self):
        expired = promotions.landing("tg_01")
        valid = promotions.landing("tg_01")
        with db.connect() as conn:
            conn._raw.execute("UPDATE promotion_tickets SET expires=0 WHERE ticket=?", (expired,))
        action = dict(action="toggle", code="tg_01", enabled=False)
        self.assertTrue(promotions.admin_request(action)["ok"])
        self.assertFalse(promotions.landing("tg_01"))
        self.assertFalse(accounts.register("expired", "testpass", promotion=expired)[0])
        self.assertEqual(self.report(), (2, 0))
        self.assertFalse(accounts.register("valid", "testpass", promotion=valid)[0])
        self.assertEqual(self.report(), (2, 1))
        self.assertTrue(promotions.admin_request(dict(action, enabled=True))["ok"])
        self.assertTrue(promotions.landing("tg_01"))
        self.assertEqual(self.report(), (3, 1))

    def test_date_and_validation(self):
        for code in ("bad/name", "TG_01", "x"*41):
            self.assertFalse(promotions.admin_request(dict(action="create", code=code, label="test"))["ok"])
        self.assertFalse(promotions.landing("unknown"))
        with db.connect() as conn:
            conn._raw.execute("INSERT INTO promotion_daily VALUES ('tg_01','2000-01-01',8,2)")
        self.assertEqual(self.report(7), (0, 0))
        self.assertEqual(self.report(), (8, 2))
        self.assertTrue(promotions.admin_request(dict(action="create", label="自动"))["rows"][0]["code"])

    def test_rollback(self):
        ticket = promotions.landing("tg_01")
        with patch.object(accounts, "_issue", side_effect=RuntimeError("test")):
            with self.assertRaises(RuntimeError):
                accounts.register("player", "testpass", promotion=ticket)
        self.assertEqual(self.report(), (1, 0))
        self.assertFalse(accounts.register("player", "testpass", promotion=ticket)[0])
        self.assertEqual(self.report(), (1, 1))
