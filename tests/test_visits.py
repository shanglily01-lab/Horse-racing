import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import db
import visits


class VisitTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        path = root / "test.sqlite"
        for context in (patch.dict(os.environ, RACING_DB=str(path)),
                        patch.object(db, "DB_FILE", path), patch.object(db, "_ready", False),
                        patch.object(visits, "VISITS", root / "visits.json"),
                        patch.object(visits, "GEO", root / "geo.json")):
            context.start()
            self.addCleanup(context.stop)
        self.today = date.today().isoformat()

    def test_legacy_and_concurrent_hits(self):
        old = (date.today() - timedelta(days=30)).isoformat()
        item = {"first": 1, "last": 2, "count": 3, "device": "手机"}
        visits.VISITS.write_text(json.dumps({"days": {
            self.today: {"127.0.0.1": item}, old: {"127.0.0.1": item}}}))
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(lambda _: visits.hit("127.0.0.1", "电脑"), range(20)))
        row = visits.report()["rows"][0]
        self.assertEqual((row["count"], row["first"], row["device"], row["region"]),
                         (23, 1, "电脑", "本机"))
        self.assertEqual(visits.report(old)["ips"], 0)

    def test_paged_details_whole_day_totals(self):
        db.save_visits({"days": {self.today: {
            f"10.0.0.{i}": {"count": 2, "last": i} for i in range(105)}}})
        a, b = visits.report(page=1), visits.report(page=2)
        self.assertEqual([len(a["rows"]), len(b["rows"])], [100, 5])
        self.assertEqual(b["rows"][0]["ip"], "10.0.0.4")
        self.assertEqual(a["days"][0], {"date": self.today, "ips": 105, "views": 210})
        self.assertEqual(b["regions"], [{"name": "局域网", "views": 210}])
        self.assertEqual(a["rows"] + b["rows"], visits.report()["rows"])
        self.assertEqual(len(b["days"]), 14)

    def test_regions_resolve_immediately_and_preserve_existing_labels(self):
        visits.GEO.write_text(json.dumps({"8.8.8.8": "已缓存", "223.5.5.5": "未知"}))
        for ip in ("8.8.8.8", "223.5.5.5", "2400:3200::1", "::ffff:223.5.5.5"):
            visits.hit(ip, "手机")
        with patch("socket.create_connection", side_effect=AssertionError("unexpected network")):
            rows = visits.report()["rows"]
            places = {r["ip"]: r["region"] for r in rows}
            self.assertEqual(places["8.8.8.8"], "已缓存")
            self.assertIn("中国", places["223.5.5.5"])
            self.assertIn("中国", places["2400:3200::1"])
            self.assertEqual(places["::ffff:223.5.5.5"], places["223.5.5.5"])
            users = [{"ip": ip} for ip in places]
            visits.fill_regions(users)
            self.assertEqual({u["ip"]: u["region"] for u in users}, places)

    def test_geo_multiple_pages_without_queue_limit(self):
        db.save_visits({"days": {self.today: {
            f"223.5.{i // 256}.{i % 256}": {"count": 1, "last": i} for i in range(600)
        }}})
        page = visits.report(page=6)
        self.assertEqual(page["ips"], 600)
        self.assertEqual(len(page["rows"]), 100)
        self.assertTrue(all("中国" in r["region"] for r in page["rows"]))
        self.assertNotIn("未知", [r["name"] for r in page["regions"]])

    def test_special_and_port_addresses(self):
        rows = [{"ip": v} for v in ("::1", "::ffff:127.0.0.1", "192.168.9.9", "invalid",
                                   "", "[2400:3200::1]:1234", "223.5.5.5:5555")]
        visits.fill_regions(rows)
        self.assertEqual([r["region"] for r in rows[:5]], ["本机", "本机", "局域网", "未知", "—"])
        self.assertTrue(all("中国" in r["region"] for r in rows[5:]))
