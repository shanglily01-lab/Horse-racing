import json
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import accounts
import bots
import db
import engine
import journal
import operations
import rooms
import slips
import telegram


class RaceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "test.sqlite"
        for ctx in [patch.dict(os.environ, RACING_DB=str(path), RACING_BACKUPS=str(path.parent / "backups")),
                    patch.object(db, "DB_FILE", path), patch.object(db, "_ready", False),
                    patch.object(engine,"_weights_ready",False), patch.object(engine,"_custom",None),
                    patch.object(accounts, "DATA", path.parent / "users.json"),
                    patch.object(accounts, "_sessions", {}), patch.object(accounts, "_live", {})]:
            ctx.start()
            self.addCleanup(ctx.stop)
        journal.initialize()
        msg, self.token, _ = accounts.register("tester", "testonly")
        self.assertFalse(msg)
        self.table = engine.Table(False)
        self.race = self.table.round_no
        self.code = engine.CODES[self.table.board.index(3)]

    def bet(self, request="one", amount=50, **extra):
        body = dict(request=request, amount=amount, round=self.race, code=self.code)
        return slips.change("tester", {**body, **extra}, self.table)

    def sql(self, query):
        with db.connect() as conn:
            return conn._raw.execute(query).fetchall()

    def test_undo_and_history(self):
        self.assertFalse(self.bet())
        self.assertFalse(self.bet("second", 20))
        seat = slips.apply(self.table.state(), "tester")["seats"][0]
        undo = dict(round=self.race, last=seat["last"])
        self.assertFalse(slips.change("tester", undo, self.table, True))
        self.assertTrue(slips.change("tester", undo, self.table, True))
        self.assertEqual(db.coins_of("tester"), 450)
        self.assertFalse(slips.results(1, "tester", 10)["rows"])
        journal.close(self.race, self.code, 3)
        self.assertFalse(slips.results(1, "tester", 10)["rows"])
        journal.settle(self.race)
        result = slips.results(1, "tester", 10)
        self.assertEqual(result["rows"][0]["bets"], {self.code: 50})
        self.assertEqual(result["usage"]["net"], 100)
        self.assertEqual(result["usage"]["returned"], 150)
        self.assertEqual(slips.results(1, "guest:abc", 10)["rows"][0]["bet"], 0)
        self.assertFalse(slips.results(2, "tester", 10)["rows"])
        first = db.coin_log("tester", 1)[0]
        self.assertLess(db.coin_log("tester", 1, first["id"])[0]["id"], first["id"])

    def test_daily_and_pause(self):
        self.assertTrue(journal.set_limits("tester", 50, 0)["ok"])
        self.assertFalse(self.bet())
        self.assertTrue(self.bet("two"))
        self.assertFalse(journal.refund(self.race, "tester"))
        self.assertFalse(self.bet("three"))
        journal.set_limits("tester", 0, 15)
        self.assertGreater(journal.set_limits("tester", 0, 0)["remaining"], 0)
        self.assertFalse(journal.refund(self.race, "tester"))
        self.assertTrue(self.bet("four"))
        self.assertEqual(db.coins_of("tester"), 500)

    def test_payout_once(self):
        self.assertFalse(self.bet())
        self.assertFalse(self.bet())
        self.assertEqual(db.coins_of("tester"),450)
        journal.close(self.race,self.code,3)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(journal.settle, [self.race]*8))
        self.assertEqual(db.coins_of("tester"),600)
        self.assertEqual(len(db.recent_for("tester")),1)
        self.assertEqual(journal.audit()["stakeErrors"],0)

    def test_failed_write_retry(self):
        self.bet()
        journal.close(self.race,self.code,3)
        self.sql("CREATE TRIGGER fail BEFORE INSERT ON bet_history BEGIN SELECT RAISE(ABORT,'offline'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            journal.settle(self.race)
        self.assertEqual(db.coins_of("tester"),450)
        self.sql("DROP TRIGGER fail")
        journal.initialize()
        journal.initialize()
        self.assertEqual(db.coins_of("tester"),600)

    def test_telegram_recovery_and_aggregation(self):
        self.assertFalse(self.bet("a", 5))
        self.assertFalse(self.bet("b", 10))
        self.sql("UPDATE account SET nickname='小马 & A' WHERE name_key='tester'")
        journal.close(self.race, self.code, 3)
        with patch.object(journal, "_queue_results", True):
            journal.initialize(telegram_enabled=True)
            journal.initialize(telegram_enabled=True)
            rows = self.sql("SELECT winners FROM telegram_outbox")
            self.assertEqual(len(rows), 1)
            self.assertEqual(json.loads(rows[0][0]), [["小马 & A", 45]])
            with patch.object(telegram, "_post", return_value={"ok": True}) as post:
                telegram._deliver_one()
                telegram._deliver_one()
                post.assert_called_once()
                self.assertIn("小马 &amp; A", post.call_args.args[0])
            self.assertEqual(self.sql("SELECT * FROM telegram_outbox"), [])

    def test_telegram_mixed_winners_from_table(self):
        roster = [dict(name=f"house{i}", nickname=f"Guest {i}", coins=100, stake=5)
                  for i in range(5)]
        slot = {"id": 1}
        self.assertFalse(self.bet(amount=1))
        with patch.object(bots, "_pick_odds", return_value=[3]), patch.object(
                bots.random, "choice", side_effect=lambda values: values[0]):
            bots._deal(self.table, self.table.state(), slot, roster)
        with patch.object(journal, "_queue_results", True), patch.object(
                engine, "draw_odds", return_value=3), patch.object(
                telegram, "_post", return_value={"ok": True}) as post:
            self.table.close_now()
            telegram._deliver_one()
            post.assert_not_called()
            self.table._finish()
            bots._take(slot, self.table.state())
            telegram._deliver_one()
            telegram._deliver_one()
            post.assert_called_once()
            text = post.call_args.args[0]
            self.assertEqual(len(slot["feed"]), 5)
            self.assertNotIn("[BOT]", text)
            self.assertNotIn("Includes simulated players", text)
            self.assertNotIn("Simulation", text)
            self.assertIn("<b>tester</b> won <b>3</b>", text)
            self.assertLess(text.index("tester"), text.index("Guest"))
            for winner in slot["feed"]:
                self.assertEqual(text.count("<b>{name}</b> won <b>{won}</b>".format(**winner)), 1)
            self.assertEqual(self.table.paid, [("tester", 3)])
            self.assertEqual(db.coins_of("tester"), 502)

    def test_telegram_simulated_only_after_restart(self):
        with patch.object(journal, "_queue_results", True), patch.object(
                telegram, "_post", return_value={"ok": True}) as post:
            journal.close(self.race, self.code, 3, [("Guest", 30)])
            journal.initialize(telegram_enabled=True)
            telegram._deliver_one()
            post.assert_called_once()
            text = post.call_args.args[0]
            self.assertIn("<b>Guest</b> won <b>30</b>", text)
            self.assertNotIn("Simulation", text)
            self.assertNotIn("[BOT]", text)
            self.assertNotIn("tester", text)
            self.assertEqual(self.sql("SELECT COUNT(*) FROM bet_history"), [(0,)])

    def test_telegram_mixed_pagination(self):
        players = [(f"Player{i}", 12) for i in range(120)]
        simulated = [(f"Guest{i}", 30) for i in range(5)]
        pages = telegram._pages(1, 100, "2-5", 3, dict(players=players, simulated=simulated))
        self.assertGreater(len(pages), 1)
        body = "".join(pages)
        self.assertNotIn("Simulation", body)
        self.assertNotIn("[BOT]", body)
        for name, amount in players + simulated:
            self.assertEqual(body.count(f"<b>{name}</b> won <b>{amount}</b>"), 1)

    def test_telegram_photo_fallback(self):
        with patch.object(journal, "_queue_results", True), patch.dict(
                os.environ, TELEGRAM_BOT_TOKEN="dummy", TELEGRAM_CHAT_ID="test"), patch.object(
                telegram, "_open") as send:
            self.assertFalse(self.bet())
            journal.close(self.race, self.code, 3)
            journal.settle(self.race)
            send.return_value.__enter__.return_value.read.side_effect = [
                b'{"ok":false,"error_code":400}', b'{"ok":true}']
            telegram._deliver_one()
            photo, text = [call.args[0] for call in send.call_args_list]
            self.assertTrue(photo.full_url.endswith("/sendPhoto"))
            self.assertTrue(text.full_url.endswith("/sendMessage"))
            for request in (photo, text):
                self.assertIn(b"tester", request.data)
                self.assertIn(b"150", request.data)
            self.assertFalse(self.sql("SELECT * FROM telegram_outbox"))

    def test_telegram_pages_and_retry(self):
        winners = [[f"P{i:03d}🐎", 300-i] for i in range(300)]
        with patch.object(journal, "_queue_results", True):
            journal.close(self.race, self.code, 3)
            journal.settle(self.race)
            self.assertEqual(self.sql("SELECT winners FROM telegram_outbox"), [("[]",)])
            with journal.transaction() as sql:
                sql("UPDATE telegram_outbox SET winners=?", (json.dumps(winners),))
            sent = []
            def post(text, shot):
                if len(sent) == 1 and not failed:
                    failed.append(text)
                    return {"ok": False, "error_code": 429, "parameters": {"retry_after": 30}}
                sent.append((text, shot))
                return {"ok": True}
            failed = []
            with patch.object(telegram, "_post", side_effect=post), patch.dict(
                    os.environ, TELEGRAM_BOT_TOKEN="dummy"):
                telegram._deliver_one()
                with self.assertLogs(level="WARNING"):
                    self.assertGreaterEqual(telegram._deliver_one(), 30)
                journal.initialize(telegram_enabled=True)
                self.assertEqual(self.sql("SELECT page,attempts FROM telegram_outbox"), [(1, 1)])
                telegram._deliver_one()
                self.assertEqual(len(sent), 1)
                self.sql("UPDATE telegram_outbox SET due=0")
                for _ in range(20):
                    telegram._deliver_one()
            self.assertEqual(self.sql("SELECT * FROM telegram_outbox"), [])
            self.assertEqual(failed[0], sent[1][0])
            self.assertIsNotNone(sent[0][1])
            for i, (text, shot) in enumerate(sent):
                self.assertLessEqual(len(text.encode("utf-16-le")) // 2, 4096 if i else 1024)
                if i:
                    self.assertIsNone(shot)
            body = "".join(text for text, _ in sent)
            self.assertNotIn("[BOT]", body)
            for name, won in winners:
                self.assertEqual(body.count(f"<b>{name}</b> won <b>{won}</b>"), 1)

    def test_restart(self):
        self.bet()
        journal.initialize()
        journal.initialize()
        self.assertEqual(db.coins_of("tester"),500)
        self.assertFalse(journal.pending("tester"))

    def test_rejoin(self):
        floor = rooms.Floor()
        other = rooms.Room(2)
        floor.rooms = [other, rooms.Room(1)]
        self.bet()
        self.assertEqual(floor.join("user:tester").id,1)
        self.assertEqual(slips.apply(self.table.state(),"tester")["seats"][0]["bets"],{self.code:50})

    def test_refund(self):
        self.bet()
        for _ in range(2):
            self.assertFalse(slips.change("tester",{"round":self.race},self.table,True))
        self.assertEqual(db.coins_of("tester"),500)

    def test_concurrency(self):
        with ThreadPoolExecutor(5) as pool:
            results = list(pool.map(lambda i:self.bet(str(i),100),range(8)))
        self.assertEqual(results.count(""),5)
        self.assertFalse(accounts.login("tester","testonly")[0])
        self.assertEqual(db.coins_of("tester"),0)

    def test_frozen(self):
        engine.set_trial()
        self.assertEqual(self.table.tickets,engine.TICKETS)
        self.table = engine.Table(False)
        self.assertTrue(self.bet())
        self.race = self.table.round_no
        for cell in self.table.state()["board"]:
            if cell["odds"] > 20:
                self.assertFalse(cell["enabled"])
                self.assertTrue(self.bet(code=cell["code"]))
        self.assertEqual(db.coins_of("tester"),500)

    def test_checkin(self):
        self.bet()
        self.assertFalse(accounts.checkin(self.token)[0])
        journal.close(self.race,self.code,3)
        journal.settle(self.race)
        self.assertEqual(db.coins_of("tester"),700)
        self.assertEqual(journal.audit()["balanceAlerts"],0)

    def test_backup(self):
        self.bet()
        operations.backup()
        path = next((db.DB_FILE.parent / "backups").glob("*.sqlite"))
        backup = sqlite3.connect(path)
        self.addCleanup(backup.close)
        self.assertEqual(backup.execute("SELECT SUM(amount) FROM stakes").fetchone()[0],50)

    def test_deposit_duplicate_and_rollback(self):
        db.save_orders({"demo":{"user":"tester","coins":75,"status":"pending"}})
        with patch.object(accounts, "_save_orders", side_effect=RuntimeError("disk")):
            with self.assertRaises(RuntimeError):
                accounts.fulfill_order("demo")
        self.assertEqual(db.coins_of("tester"),500)
        for _ in range(2):
            self.assertTrue(accounts.fulfill_order("demo")[0])
        self.assertEqual(db.coins_of("tester"),575)
        self.assertEqual(len(db.coin_log("tester")),2)

    def test_race_lifecycle(self):
        self.bet()
        with patch("engine.draw_odds",return_value=3):
            self.table.bet_ends=0
            self.assertEqual(self.table.state()["phase"],"race")
        self.assertTrue(self.bet("late"))
        self.table.race_ends=0
        state=slips.apply(self.table.state(),"tester")
        self.assertEqual(state["lines"][0]["net"],100)
        self.assertEqual(state["seats"][0]["medals"],600)
        self.table.result_ends=0
        self.assertEqual(self.table.state()["phase"],"bet")
        self.assertTrue(self.bet("stale"))

    def test_journal_audit(self):
        self.bet()
        journal.close(self.race,self.code,3)
        journal.settle(self.race)
        self.sql("UPDATE stakes SET payout=1")
        self.sql("UPDATE account SET coins=1")
        info=journal.audit()
        self.assertEqual(info["stakeErrors"],1)
        self.assertEqual(info["balanceAlerts"],1)

    def test_http(self):
        import server
        import threading
        import json
        import http.client
        with patch.object(rooms,"FLOOR",rooms.Floor()), patch.object(engine,"load_recent",return_value=[]):
            httpd = server.ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
            worker = threading.Thread(target=httpd.serve_forever,daemon=True)
            worker.start()
            try:
                def call(path, data=None, token=self.token):
                    client = http.client.HTTPConnection(*httpd.server_address, timeout=5)
                    try:
                        client.request("POST" if data is not None else "GET",path,
                                       json.dumps(data) if data is not None else None,{"X-Token":token})
                        response=client.getresponse()
                        self.assertEqual(response.status,200)
                        self.assertEqual(response.getheader("Cache-Control"),"no-store")
                        return json.loads(response.read())
                    finally:
                        client.close()
                state=call("/api/state")
                body=dict(round=state["round"],request="a",amount=10,code="1-2")
                for _ in range(2):
                    result=call("/api/bet",body)
                    self.assertTrue(result["ok"])
                    self.assertEqual(result["state"]["seats"][0]["medals"],490)
                self.assertEqual(call("/api/ledger",{"token":self.token})["rows"][0]["delta"],-10)
                self.assertFalse(call("/api/ledger",{},token="")["ok"])
                self.assertTrue(call("/api/refund",body)["ok"])
                self.assertEqual(db.coins_of("tester"),500)
            finally:
                httpd.shutdown()
                worker.join()
                httpd.server_close()

    def test_feedback_award_once(self):
        import feedback
        with patch.object(accounts, "_admin_sessions", {"staff":"admin"}):
            submitted = feedback.player_request(self.token, {"action":"submit", "content":"  增加夜间模式  "})
            item = submitted["rows"][0]["id"]
            self.assertEqual(db.coins_of("tester"), 500)
            repeat = feedback.player_request(self.token, {"action":"submit", "content":"增加夜间模式"})
            self.assertTrue(repeat["duplicate"])
            def accept(_):
                return feedback.admin_request("staff", {"action":"accept","id":item,"reward":999})
            with ThreadPoolExecutor(6) as pool:
                results = list(pool.map(accept, range(12)))
            self.assertEqual(sum(result["ok"] for result in results),1)
            self.assertEqual(db.coins_of("tester"),550)
            self.assertEqual([r["delta"] for r in db.coin_log("tester") if r["kind"]=="feedback"], [50])
            self.assertEqual(journal.audit()["balanceAlerts"],0)
            self.assertEqual(feedback.player_request(self.token, {})["rows"][0]["reward"],50)
            self.assertFalse(feedback.admin_request("staff", {"action":"decline","id":item})["ok"])

    def test_feedback_rollback(self):
        import feedback
        with patch.object(accounts,"_admin_sessions",{"staff":"admin"}):
            submitted = feedback.player_request(self.token,{"action":"submit","content":"意见 A"})
            body = {"action":"accept","id":submitted["rows"][0]["id"]}
            self.sql("CREATE TRIGGER fail BEFORE INSERT ON coin_ledger BEGIN SELECT RAISE(ABORT,'offline'); END")
            with self.assertRaises(sqlite3.IntegrityError):
                feedback.admin_request("staff",body)
            self.assertEqual(db.coins_of("tester"),500)
            self.assertEqual(feedback.player_request(self.token,{})["rows"][0]["status"],"pending")
            self.sql("DROP TRIGGER fail")
            self.assertTrue(feedback.admin_request("staff",body)["ok"])
            self.assertEqual(db.coins_of("tester"),550)

    def test_feedback_privacy_and_decline(self):
        import feedback
        with patch.object(accounts,"_admin_sessions",{"staff":"admin"}):
            for value in ["   ", "X"*1001, 123]:
                self.assertFalse(feedback.player_request(self.token,{"action":"submit","content":value})["ok"])
            self.assertFalse(feedback.player_request("",{})["ok"])
            self.assertFalse(feedback.admin_request(self.token,{})["ok"])
            data = feedback.player_request(self.token,{"action":"submit","content":"私密意见"})
            other = accounts.register("other","testonly")[1]
            self.assertEqual(feedback.player_request(other,{})["rows"],[])
            item = data["rows"][0]["id"]
            self.assertTrue(feedback.admin_request("staff",{"action":"decline","id":item})["ok"])
            self.assertFalse(feedback.admin_request("staff",{"action":"accept","id":item})["ok"])
            self.assertEqual(db.coins_of("tester"),500)
            self.assertEqual(feedback.admin_request("staff",{"status":"pending"})["rows"],[])

    def test_feedback_pages(self):
        import feedback
        for i in range(22):
            feedback.player_request(self.token,{"action":"submit","content":str(i)})
        page = feedback.player_request(self.token,{})
        self.assertTrue(page["more"])
        tail = feedback.player_request(self.token,{"before":page["rows"][-1]["id"]})
        self.assertEqual([row["content"] for row in tail["rows"]],["1","0"])
        self.assertFalse(tail["more"])

    def test_real_account_with_legacy_bot_name(self):
        msg, _, _ = accounts.register("bot01", "localfixture")
        self.assertFalse(msg)
        accounts.ensure_bots()
        self.assertFalse(accounts.login("bot01", "localfixture")[0])
        self.assertEqual(db.coins_of("bot01"), 500)
