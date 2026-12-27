import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ads
import db


class AdTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        path = root / "ads.sqlite"
        for ctx in (patch.dict(os.environ, RACING_DB=str(path)),
                    patch.object(db, "DB_FILE", path), patch.object(db, "_ready", False),
                    patch.object(ads, "ADS_DIR", root / "ads")):
            ctx.start()
            self.addCleanup(ctx.stop)

    def image(self, slot):
        w, h = ads.SLOTS[slot][:2]
        header = b"GIF89a" + w.to_bytes(2, "little") + h.to_bytes(2, "little")
        return base64.b64encode(header).decode()

    def test_mobile_inherit_disable_delete(self):
        for slot in ("main", "foot", "sheet"):
            mobile = "mobile_" + slot
            err, original = ads.save(slot, "", 0, True, self.image(slot))
            self.assertFalse(err)
            self.assertNotIn(mobile, ads.public())
            err, _ = ads.save(mobile, "", 0, True, self.image(slot))
            self.assertTrue(err)
            err, item = ads.save(mobile, "", 0, True, self.image(mobile))
            self.assertFalse(err)
            self.assertEqual(ads.public()[mobile][0]["id"], item["id"])
            err, _ = ads.save(mobile, "", 0, False, None, item["id"])
            self.assertFalse(err)
            self.assertEqual(ads.public()[mobile], [])
            self.assertFalse(ads.delete(item["id"]))
            self.assertNotIn(mobile, ads.public())
            self.assertEqual(ads.public()[slot][0]["id"], original["id"])

    def test_independent_sort_and_stats(self):
        for slot, order in [("main", 3), ("mobile_main", 2), ("mobile_main", 1)]:
            err, item = ads.save(slot, "", order, True, self.image(slot))
            self.assertFalse(err)
        self.assertEqual(ads.public()["mobile_main"][0]["id"], item["id"])
        ads.record(item["id"], "click", "test")
        self.assertEqual([row["clicks"] for row in ads.admin_rows()], [1, 0, 0])
