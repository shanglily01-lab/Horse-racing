"""House players. Five of them bet each race, on their own coins, never on seat 1."""

import random
import threading

import accounts

PICK = 5
# Same ticket weights as the draw. Low odds are chosen more often.
POOL = ((3, 290), (4, 220), (5, 169), (8, 112), (10, 86), (20, 42))

_lock = threading.Lock()
_played_round = 0
_seat_bots = {}
_feed = []


def feed():
    with _lock:
        return list(_feed)


def sync(table):
    with _lock:
        payload = table.state()
        if _seat_bots and not (payload["round"] == _played_round and payload["phase"] in ("bet", "race")):
            _save(payload)
        if payload["phase"] == "bet" and payload["round"] != _played_round:
            _deal(table, payload)


def _pick_odds(count):
    pool = list(POOL)
    chosen = []
    for _ in range(count):
        total = sum(weight for _odds, weight in pool)
        ticket = random.randrange(total)
        covered = 0
        for index, (odds, weight) in enumerate(pool):
            covered += weight
            if ticket < covered:
                chosen.append(odds)
                del pool[index]
                break
    return chosen


def _deal(table, payload):
    global _played_round, _seat_bots
    ready = [bot for bot in accounts.bot_roster() if bot["coins"] >= bot["stake"] * 3]
    random.shuffle(ready)
    chosen = ready[:PICK]
    if len(chosen) == PICK and len({bot["stake"] for bot in chosen}) == 1:
        for other in ready[PICK:]:
            if other["stake"] != chosen[0]["stake"]:
                chosen[-1] = other
                break
    code_by_odds = {cell["odds"]: cell["code"] for cell in payload["board"]}
    seated = {}
    for seat_id, bot in enumerate(chosen, start=2):
        coins = bot["coins"]
        stake = bot["stake"]
        table.set_medals(seat_id, coins)
        count = random.randint(3, min(6, coins // stake))
        for odds in _pick_odds(count):
            code = code_by_odds.get(odds)
            if code:
                table.bet(seat_id, code, stake)
        seated[seat_id] = {"name": bot["name"], "nick": bot.get("nickname") or bot["name"]}
    _seat_bots = seated
    _played_round = payload["round"]


def _save(payload):
    global _seat_bots
    winner = payload.get("winner") or {}
    code = winner.get("code")
    odds = int(winner.get("odds") or 0)
    winners = []
    for seat in payload["seats"]:
        who = _seat_bots.get(seat["id"])
        if not who:
            continue
        accounts.set_bot_coins(who["name"], seat["medals"])
        if payload["phase"] == "result" and code:
            won = int(seat["bets"].get(code, 0) or 0) * odds
            if won > 0:
                winners.append({"name": who["nick"], "won": won, "round": payload["round"]})
    if payload["phase"] == "result":
        _feed[:] = winners
    _seat_bots = {}
