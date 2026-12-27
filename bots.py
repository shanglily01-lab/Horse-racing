"""House players. Five of them bet each race, on their own coins, never on seat 1."""

import random
import threading

import accounts

PICK = 5
# Same ticket weights as the draw. Low odds are chosen more often.
POOL = ((3, 2890), (4, 2171), (5, 1740), (8, 1087), (10, 870), (20, 435))

_lock = threading.Lock()
_slots = {}


def feed(room_id):
    with _lock:
        return list(_slot(room_id)["feed"])


def sync(table, room_id):
    payout = None
    deal_round = None
    with _lock:
        slot = _slot(room_id)
        payload = table.state()
        if slot["seat_bots"] and not (payload["round"] == slot["played_round"] and payload["phase"] in ("bet", "race")):
            payout = _take(slot, payload)
        if payload["phase"] == "bet" and payload["round"] != slot["played_round"]:
            slot["played_round"] = payload["round"]
            deal_round = payload["round"]
    if deal_round is not None:
        threading.Thread(target=_deal_round, args=(table, room_id, deal_round), daemon=True).start()
    if payout:
        threading.Thread(target=_write_coins, args=(payout,), daemon=True).start()


def _deal_round(table, room_id, round_no):
    try:
        roster = accounts.bot_roster()
    except Exception:
        with _lock:
            slot = _slot(room_id)
            if slot["played_round"] == round_no and not slot["seat_bots"]:
                slot["played_round"] = 0
        return
    with _lock:
        slot = _slot(room_id)
        payload = table.state()
        if payload["phase"] == "bet" and payload["round"] == round_no:
            _deal(table, payload, slot, roster)


def _write_coins(rows):
    try:
        accounts.set_bot_coins_many(rows)
    except Exception:
        return


def _slot(room_id):
    slot = _slots.get(room_id)
    if slot is None:
        slot = {"id": room_id, "played_round": 0, "seat_bots": {}, "feed": []}
        _slots[room_id] = slot
    return slot


def _busy_names(room_id):
    names = set()
    for other_id, slot in _slots.items():
        if other_id == room_id:
            continue
        for who in slot["seat_bots"].values():
            names.add(str(who["name"]).lower())
    return names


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


def _deal(table, payload, slot, roster=None):
    busy = _busy_names(slot["id"])
    ready = [
        bot for bot in (roster if roster is not None else accounts.bot_roster())
        if bot["coins"] >= 15 and bot["name"].lower() not in busy
    ]
    random.shuffle(ready)
    chosen = ready[:PICK]
    if len(chosen) == PICK and len({bot["stake"] for bot in chosen}) == 1:
        for other in ready[PICK:]:
            if other["stake"] != chosen[0]["stake"]:
                chosen[-1] = other
                break
    codes_by_odds = {}
    for cell in payload["board"]:
        codes_by_odds.setdefault(cell["odds"], []).append(cell["code"])
    seated = {}
    for seat_id, bot in enumerate(chosen, start=2):
        coins = bot["coins"]
        table.set_medals(seat_id, coins)
        count = random.randint(3, min(6, coins // 5))
        left = coins
        for odds in _pick_odds(count):
            codes = codes_by_odds.get(odds) or []
            if not codes or left < 5:
                continue
            code = random.choice(codes)
            amount = random.choice((5, 10))
            if amount > left:
                amount = 5
            table.bet(seat_id, code, amount, bot_name=bot.get("nickname") or bot["name"])
            left -= amount
        seated[seat_id] = {"name": bot["name"], "nick": bot.get("nickname") or bot["name"]}
    slot["seat_bots"] = seated
    slot["played_round"] = payload["round"]


def _take(slot, payload):
    winner = payload.get("winner") or {}
    code = winner.get("code")
    odds = int(winner.get("odds") or 0)
    winners = []
    coins = []
    for seat in payload["seats"]:
        who = slot["seat_bots"].get(seat["id"])
        if not who:
            continue
        coins.append((who["name"], seat["medals"]))
        if payload["phase"] == "result" and code:
            won = int(seat["bets"].get(code, 0) or 0) * odds
            if won > 0:
                winners.append({"bot": True, "name": who["nick"], "won": won, "round": payload["round"]})
    if payload["phase"] == "result":
        slot["feed"] = winners
    slot["seat_bots"] = {}
    return coins
