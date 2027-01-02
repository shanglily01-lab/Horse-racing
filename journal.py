"""Durable race journal. All real-player mutations use one SQLite transaction."""
import json
import datetime
import threading
import time
from contextlib import contextmanager

import db

wallet_lock = threading.RLock()


@contextmanager
def transaction():
    db.ensure()
    with wallet_lock, db.connect() as conn:
        sql = conn._raw.execute
        sql("BEGIN IMMEDIATE")
        yield sql


_queue_results = False


def initialize(telegram_enabled=False):
    global _queue_results
    _queue_results = telegram_enabled
    with transaction() as sql:
        sql("""CREATE TABLE IF NOT EXISTS races(
            id INTEGER PRIMARY KEY AUTOINCREMENT, room INTEGER NOT NULL, opened INTEGER,
            board TEXT, tickets TEXT, status TEXT, code TEXT, odds INTEGER, finished INTEGER)""")
        sql("""CREATE TABLE IF NOT EXISTS stakes(
            id INTEGER PRIMARY KEY, race INTEGER, player TEXT, request TEXT,
            code TEXT, amount INTEGER, odds INTEGER, status TEXT, payout INTEGER DEFAULT 0,
            created INTEGER, updated INTEGER, UNIQUE(player,request))""")
        sql("""CREATE TABLE IF NOT EXISTS telegram_outbox(
            race INTEGER PRIMARY KEY, winners TEXT NOT NULL, page INTEGER DEFAULT 0,
            attempts INTEGER DEFAULT 0, due INTEGER DEFAULT 0)""")
        sql("CREATE INDEX IF NOT EXISTS stakes_by_race ON stakes(race,player,status)")
        sql("CREATE INDEX IF NOT EXISTS stakes_open ON stakes(player) WHERE status='open'")
        sql("CREATE INDEX IF NOT EXISTS unfinished ON races(status)")
        sql("CREATE INDEX IF NOT EXISTS room_results ON races(room,id) WHERE status='settled'")
        sql("CREATE INDEX IF NOT EXISTS daily_stakes ON stakes(player,created) WHERE status!='refunded'")
        sql("""CREATE TABLE IF NOT EXISTS play_limits(
            player TEXT PRIMARY KEY, daily INTEGER DEFAULT 0, pause_until INTEGER DEFAULT 0)""")
        if not sql("SELECT 1 FROM races LIMIT 1").fetchone():
            last = sql("SELECT MAX(round_no) FROM bet_history").fetchone()[0] or 0
            sql("INSERT INTO races(id,room,status) VALUES(?,0,'legacy')", (last,))
        # Single-server startup only. Never redraw an outcome already committed.
        for race, in sql("SELECT id FROM races WHERE status IN ('open','closed')").fetchall():
            _finish(sql, race)


def start(room, board, tickets):
    with transaction() as sql:
        return sql("""INSERT INTO races(room,opened,board,tickets,status)
                      VALUES(?,?,?,?,'open')""",
                   (room, int(time.time()), json.dumps(board), json.dumps(tickets))).lastrowid


def close(race, code, odds, simulated=()):
    with transaction() as sql:
        if not sql("UPDATE races SET status='closed',code=?,odds=? WHERE id=? AND status='open'",
                   (code, odds, race)).rowcount:
            raise RuntimeError("Race already closed")
        # Save simulated results before animation. Delivery waits for settlement.
        if _queue_results and simulated:
            sql("INSERT INTO telegram_outbox(race,winners) VALUES(?,?)",
                (race, json.dumps({"simulated": simulated})))


def change_coins(sql, player, delta, kind, note):
    if not sql("UPDATE account SET coins=coins+? WHERE name_key=? AND coins+?>=0",
               (delta, player, delta)).rowcount:
        raise ValueError("Missing account or insufficient balance")
    balance = sql("SELECT coins FROM account WHERE name_key=?", (player,)).fetchone()[0]
    sql("""INSERT INTO coin_ledger(user_name,kind,delta,balance,note,created)
           VALUES(?,?,?,?,?,?)""", (player, kind, delta, balance, note, int(time.time())))


def usage(sql, player):
    daily, until = sql("SELECT daily,pause_until FROM play_limits WHERE player=?",
                       (player,)).fetchone() or (0, 0)
    now = datetime.datetime.now()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    spent, net, returned = sql("""SELECT COALESCE(SUM(amount),0),
        COALESCE(SUM(CASE WHEN status='settled' THEN payout-amount ELSE 0 END),0),
        COALESCE(SUM(CASE WHEN status='settled' THEN payout ELSE 0 END),0)
        FROM stakes WHERE player=? AND created>=? AND status!='refunded'""",
        (player, int(start.timestamp()))).fetchone()
    return dict(daily=daily, remaining=max(0, until-int(now.timestamp())),
                spent=spent, net=net, returned=returned, day=start.date().isoformat())


def set_limits(player, daily, minutes):
    if (type(daily) is not int or not 0 <= daily <= 100000000 or
            type(minutes) is not int or minutes not in (0, 15, 60, 1440)):
        return {"ok": False, "message": "Invalid limit"}
    until = int(time.time()) + minutes * 60 if minutes else 0
    with transaction() as sql:
        sql("""INSERT INTO play_limits(player,daily,pause_until) VALUES(?,?,?)
               ON CONFLICT(player) DO UPDATE SET daily=excluded.daily,
               pause_until=MAX(play_limits.pause_until,excluded.pause_until)""", (player, daily, until))
        return dict(ok=True, **usage(sql, player))


def place(race, player, request, code, amount, odds, cap):
    with transaction() as sql:
        prev = sql("SELECT race,code,amount FROM stakes WHERE player=? AND request=?",
                   (player, request)).fetchone()
        if prev:
            return "" if prev == (race, code, amount) else "Duplicate request"
        if not sql("SELECT 1 FROM races WHERE id=? AND status='open'", (race,)).fetchone():
            return "Betting is closed"
        row = sql("SELECT coins FROM account WHERE name_key=? AND blocked=0 AND is_bot=0", (player,)).fetchone()
        if not row or row[0] < amount:
            return "Not enough coins"
        limits = usage(sql, player)
        if limits["remaining"]:
            return "Play is paused"
        if limits["daily"] and limits["spent"] + amount > limits["daily"]:
            return "Daily stake limit reached"
        existing = sql("""SELECT COALESCE(SUM(amount),0) FROM stakes
                          WHERE player=? AND race=? AND code=? AND status='open'""",
                       (player, race, code)).fetchone()[0]
        if existing + amount > cap:
            return f"{cap} coins max on one cell"
        now = int(time.time())
        sql("""INSERT INTO stakes(race,player,request,code,amount,odds,status,created,updated)
               VALUES(?,?,?,?,?,?,'open',?,?)""", (race, player, request, code, amount, odds, now, now))
        change_coins(sql, player, -amount, "bet", f"第{race}场 {code} {odds}倍")
    return ""


def _refund(sql, race, player):
    total = sql("SELECT SUM(amount) FROM stakes WHERE race=? AND player=? AND status='open'",
                (race, player)).fetchone()[0]
    if total:
        change_coins(sql, player, total, "refund", f"第{race}场 退注")
        sql("""UPDATE stakes SET status='refunded',updated=?
               WHERE race=? AND player=? AND status='open'""", (int(time.time()), race, player))


def refund(race, player, last=None):
    with transaction() as sql:
        if not sql("SELECT 1 FROM races WHERE id=? AND status='open'", (race,)).fetchone():
            return "Betting is closed"
        if last is None:
            _refund(sql, race, player)
        else:
            row = sql("""SELECT id,amount,code FROM stakes WHERE race=? AND player=?
                         AND status='open' ORDER BY id DESC LIMIT 1""", (race, player)).fetchone()
            if not row or type(last) is not int or row[0] != last:
                return "Stake changed"
            sql("UPDATE stakes SET status='refunded',updated=? WHERE id=?", (int(time.time()), last))
            change_coins(sql, player, row[1], "refund", f"第{race}场 撤销 {row[2]}")
    return ""


def _finish(sql, race):
    phase, code, odds = sql("SELECT status,code,odds FROM races WHERE id=?", (race,)).fetchone()
    if phase not in ("open", "closed"):
        return []
    grouped = {}
    for player, pair, amount in sql("""SELECT player,code,SUM(amount) FROM stakes
            WHERE race=? AND status='open' GROUP BY player,code""", (race,)):
        grouped.setdefault(player, {})[pair] = amount
    winners = []
    now = int(time.time())
    for player, bets in grouped.items():
        if phase == "open":
            _refund(sql, race, player)
            continue
        hit = bets.get(code, 0)
        won = hit * odds
        if won:
            change_coins(sql, player, won, "win", f"第{race}场 中 {code}，{odds}倍，押中 {hit}")
            winners.append((player, won))
        sql("""INSERT INTO bet_history(user_name,round_no,code,odds,bet,won,bets_json,created)
               VALUES(?,?,?,?,?,?,?,?)""", (player, race, code, odds, sum(bets.values()), won,
                                            json.dumps(bets), now))
    if phase == "closed":
        sql("""UPDATE stakes SET status='settled',updated=?,payout=CASE WHEN code=? THEN amount*odds ELSE 0 END
               WHERE race=? AND status='open'""", (now, code, race))
        pending = sql("SELECT winners FROM telegram_outbox WHERE race=?", (race,)).fetchone()
        if _queue_results or pending:
            # Names are presentation only. Never filter the actual payout list by profile fields.
            players = []
            for key, amount in sorted(winners, key=lambda item: -item[1]):
                profile = sql("SELECT nickname,name FROM account WHERE name_key=?", (key,)).fetchone()
                name = (str(profile[0] or "").strip() or profile[1]) if profile else None
                players.append((name or "Player", amount))
            if pending:
                snapshot = json.loads(pending[0])
                snapshot["players"] = players
                sql("UPDATE telegram_outbox SET winners=? WHERE race=?", (json.dumps(snapshot), race))
            else:
                sql("INSERT INTO telegram_outbox(race,winners) VALUES(?,?)", (race, json.dumps(players)))
    sql("UPDATE races SET status=?,finished=? WHERE id=?",
        ("cancelled" if phase == "open" else "settled", now, race))
    return winners


def settle(race):
    with transaction() as sql:
        if not sql("SELECT 1 FROM races WHERE id=? AND status='closed'", (race,)).fetchone():
            return []
        return _finish(sql, race)


def pending(player):
    with db.connect() as conn:
        return conn._raw.execute("""SELECT room FROM stakes JOIN races ON races.id=stakes.race
            WHERE player=? AND stakes.status='open' LIMIT 1""", (player,)).fetchone()


def audit():
    with db.connect() as conn:
        sql = conn._raw.execute
        sql("BEGIN")
        bad = sql("""SELECT COUNT(*) FROM stakes s JOIN races r ON r.id=s.race WHERE
            (s.status='open' AND r.status NOT IN ('open','closed')) OR
            (s.status='settled' AND (r.status!='settled' OR
              s.payout!=CASE WHEN s.code=r.code THEN s.amount*r.odds ELSE 0 END))""").fetchone()[0]
        mismatch = sql("""SELECT COUNT(*) FROM account a JOIN coin_ledger l ON l.id=(
            SELECT MAX(id) FROM coin_ledger WHERE user_name=a.name_key)
            WHERE a.is_bot=0 AND a.coins!=l.balance""").fetchone()[0]
        return {"stakeErrors": bad, "balanceAlerts": mismatch, "checked": int(time.time())}
