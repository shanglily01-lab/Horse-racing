"""Each account keeps its own coins and bet slip. Each table runs its own race."""

import threading

import db
import engine
import telegram
from engine import CELL_CAP, CODES

_lock = threading.Lock()
_rows = {}


def set_coins(key, coins):
    key = str(key or "").strip().lower()
    if not key:
        return
    with _lock:
        slip = _rows.get(key)
        if slip is not None:
            slip["medals"] = max(0, int(coins))


def forget(key):
    key = str(key or "").strip().lower()
    if not key:
        return
    with _lock:
        _rows.pop(key, None)


def medals(key):
    key = str(key or "").strip().lower()
    if not key:
        return None
    with _lock:
        slip = _rows.get(key)
        if slip is None:
            return None
        return slip["medals"]


def bet(key, code, amount, table, table_id):
    key = str(key or "").strip().lower()
    payload = table.state()
    _sync(payload, table_id)
    if payload["phase"] != "bet":
        return "Betting is closed"
    if code not in CODES or type(amount) is not int or not 1 <= amount <= CELL_CAP:
        return "That bet is not allowed"
    odds = 0
    for cell in payload.get("board") or []:
        if str(cell.get("code") or "") == code:
            odds = int(cell.get("odds") or 0)
            break
    if engine.trial_on() and odds > 20:
        return "Trial only opens 3 to 20"
    if not key or key.startswith("guest:"):
        return "Log in to get coins"
    with _lock:
        slip = _slip(key, table_id)
        if slip["medals"] <= 0 or slip["medals"] < amount:
            return "Not enough coins"
        have = slip["bets"].get(code, 0)
        if have >= CELL_CAP:
            return f"{CELL_CAP} coins max on one cell"
        cost = min(amount, CELL_CAP - have, slip["medals"])
        if cost <= 0:
            return "Not enough coins"
        slip["medals"] -= cost
        slip["bets"][code] = have + cost
        medals_now = slip["medals"]
    _store(key, medals_now)
    db.log_coins(key, "bet", -cost, medals_now, f"第{payload.get('round') or 0}场 {code} {odds}倍")
    return ""


def refund(key, table, table_id):
    key = str(key or "").strip().lower()
    payload = table.state()
    _sync(payload, table_id)
    if payload["phase"] != "bet":
        return "Betting is closed"
    with _lock:
        slip = _slip(key, table_id)
        back = sum(slip["bets"].values())
        slip["medals"] += back
        slip["bets"] = {}
        medals_now = slip["medals"]
    _store(key, medals_now)
    if back:
        db.log_coins(key, "refund", back, medals_now, "退注")
    return ""


def refill(key, table, table_id):
    key = str(key or "").strip().lower()
    if not key or key.startswith("guest:"):
        return "Log in to get coins"
    payload = table.state()
    _sync(payload, table_id)
    with _lock:
        slip = _slip(key, table_id)
        if slip["medals"] != 0 or payload["phase"] != "bet":
            return "Can't claim now"
        slip["medals"] += 500
        medals_now = slip["medals"]
    _store(key, medals_now)
    db.log_coins(key, "refill", 500, medals_now, "补币")
    return ""


def apply(payload, key, table_id):
    key = str(key or "").strip().lower()
    _sync(payload, table_id)
    with _lock:
        slip = _slip(key, table_id)
        medals_now = slip["medals"]
        bets = dict(slip["bets"])
    seat = payload["seats"][0]
    seat["medals"] = medals_now
    seat["bets"] = bets
    winner = payload.get("winner") or {}
    won = int(bets.get(winner.get("code"), 0) or 0) * int(winner.get("odds") or 0)
    staked = sum(bets.values())
    for line in payload.get("lines") or []:
        if line.get("id") == 1:
            line["staked"] = staked
            line["won"] = won
            line["net"] = won - staked
    return payload


def _sync(payload, table_id):
    phase = payload.get("phase")
    round_no = payload.get("round")
    winner = payload.get("winner") if phase == "result" else None
    payouts = []
    with _lock:
        for key, slip in _rows.items():
            if slip.get("table") != table_id:
                continue
            if slip.get("round") != round_no:
                slip["bets"] = {}
                slip["round"] = round_no
                slip["paid"] = None
            if winner and slip.get("paid") != round_no:
                code = winner.get("code")
                odds = int(winner.get("odds") or 0)
                bets = dict(slip["bets"])
                gained = int(bets.get(code, 0) or 0) * odds
                slip["medals"] += gained
                slip["paid"] = round_no
                payouts.append((key, slip["medals"], bets, code, odds, gained))
    won_rows = []
    for key, medals_now, bets, code, odds, gained in payouts:
        if gained > 0 and key and not str(key).startswith("guest:"):
            won_rows.append((key, int(gained)))
        try:
            _store(key, medals_now)
            if key and not str(key).startswith("guest:"):
                if gained > 0:
                    stake = int(bets.get(code, 0) or 0)
                    db.log_coins(key, "win", gained, medals_now, f"第{round_no}场 中 {code}，{odds}倍，押中 {stake}")
                db.note_race(key, round_no, {"code": code, "odds": odds}, bets)
        except Exception:
            pass
    bot_rows = []
    if winner:
        try:
            this_round = int(round_no)
        except (TypeError, ValueError):
            this_round = None
        for row in payload.get("feed") or []:
            try:
                won = int(row.get("won") or 0)
                row_round = int(row.get("round") or 0)
            except (TypeError, ValueError):
                continue
            if this_round is None or row_round != this_round or won <= 0:
                continue
            name = str(row.get("name") or "").strip()
            if name:
                bot_rows.append((name, won))
        try:
            telegram.announce(
                table_id,
                round_no,
                winner.get("code"),
                int(winner.get("odds") or 0),
                won_rows,
                bot_rows,
            )
        except Exception as error:
            print("telegram announce failed:", error, flush=True)


def _slip(key, table_id):
    slip = _rows.get(key)
    if slip is None:
        medals_now = 0 if (not key or key.startswith("guest:")) else db.coins_of(key)
        slip = {"medals": medals_now, "bets": {}, "round": None, "paid": None, "table": table_id}
        _rows[key] = slip
        return slip
    if slip.get("table") != table_id:
        slip["bets"] = {}
        slip["round"] = None
        slip["paid"] = None
        slip["table"] = table_id
    if not key.startswith("guest:") and not slip.get("bets") and int(slip.get("medals") or 0) == 0:
        saved = db.coins_of(key)
        if saved > 0:
            slip["medals"] = saved
    return slip


def _store(key, medals_now):
    if key and not str(key).startswith("guest:"):
        db.set_coins(key, medals_now)
