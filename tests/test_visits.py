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

    def test_geo_cache_miss_queued_once(self):
        visits.GEO.write_text(json.dumps({"8.8.8.8": "已缓存"}))
        visits.hit("8.8.8.8", "手机")
        visits.hit("1.1.1.1", "电脑")
        with patch.object(visits, "_worker") as worker, patch.object(visits, "_pending", set()),                 patch.object(visits, "_jobs", visits.queue.Queue()),                 patch.object(visits, "_lookup", side_effect=AssertionError):
            worker.is_alive.return_value = True
            rows = visits.report()["rows"]
            visits.fill_regions(rows)
            self.assertEqual(visits._jobs.qsize(), 1)
            self.assertEqual(visits._jobs.get_nowait(), "1.1.1.1")
            self.assertEqual({r["region"] for r in rows}, {"已缓存", "未知"})
            db.cache_region("1.1.1.1", "新地区")
            self.assertEqual({r["region"] for r in visits.report()["rows"]}, {"已缓存", "新地区"})
