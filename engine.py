"""Race rules taken from HorseCore, without the mutable odds table or the idle gaps."""

import random
import secrets
import journal
import threading
import time
from pathlib import Path

import db

# Same cells, same order as HorseCore.horscode.
CODES = (
    "1-6", "1-5", "1-4", "1-3", "1-2",
    "2-6", "2-5", "2-4", "2-3",
    "3-6", "3-5", "3-4",
    "4-6", "4-5",
    "5-6",
)

# Odds stay the same. Tickets are out of 10000 so 500 and 1000 can return less than the stake.
# Old 1000-ticket table paid 500 at 2/1000 and 1000 at 1/1000, both break-even.
TICKET_TOTAL = 10000
TICKETS = (
    (3, 2890),
    (4, 2171),
    (5, 1740),
    (8, 1087),
    (10, 870),
    (20, 435),
    (30, 290),
    (60, 145),
    (80, 108),
    (100, 87),
    (125, 69),
    (175, 49),
    (250, 34),
    (500, 17),
    (1000, 8),
)

ODDS = tuple(odds for odds, _count in TICKETS)
assert sum(count for _odds, count in TICKETS) == TICKET_TOTAL
assert len(ODDS) == len(CODES) == 15
assert len(set(ODDS)) == 15
MAX_RETURN = 9500
assert all(odds * count <= MAX_RETURN for odds, count in TICKETS)

TUNABLE = (3, 4, 5, 8, 10, 20)
SYSTEM = {odds: count for odds, count in TICKETS}
POOL = sum(SYSTEM[odds] for odds in TUNABLE)
# Trial: only 3x-20x can win. The board still shows the original 15 odds.
TRIAL = {
    3: 3150,
    4: 2362,
    5: 1890,
    8: 1181,
    10: 945,
    20: 472,
}
assert sum(TRIAL.values()) == TICKET_TOTAL
assert all(odds * TRIAL[odds] <= MAX_RETURN for odds in TUNABLE)
HIGH = tuple(odds for odds, _count in TICKETS if odds not in TUNABLE)
_weight_lock = threading.Lock()
_custom = None
_weights_ready = False

# Frames in the shipped race films. Playback is 130ms a frame.
FILM_FRAMES = {
    "1-2": 201, "1-3": 198, "1-4": 201, "1-5": 199, "1-6": 200,
    "2-3": 196, "2-4": 200, "2-5": 196, "2-6": 202,
    "3-4": 202, "3-5": 201, "3-6": 204,
    "4-5": 197, "4-6": 200, "5-6": 198,
}
FRAME_MS = 130
BET_SECONDS = 30
RESULT_SECONDS = 4
STAKE_CHOICES = (1, 5, 10, 50)
CELL_CAP = 1000
SEAT_COUNT = 6
START_MEDALS = 1000
RECENT_FILE = Path(__file__).resolve().parent / "data" / "recent.json"


def load_recent():
    try:
        rows = db.load_recent(RECENT_FILE)
    except (OSError, ValueError, RuntimeError):
        return []
    if not isinstance(rows, list):
        return []
    kept = []
    for row in rows[:10]:
        if not isinstance(row, dict):
            continue
        kept.append({
            "code": str(row.get("code", "")),
            "odds": row.get("odds", 0),
            "bet": row.get("bet", 0),
            "won": row.get("won", 0),
        })
    return kept


_recent_lock = threading.Lock()
_recent_pending = None
_recent_worker = None


def _flush_recent():
    global _recent_pending
    while True:
        with _recent_lock:
            rows = _recent_pending
            _recent_pending = None
        if rows is None:
            return
        try:
            db.save_recent(rows)
        except Exception:
            return


def save_recent(rows):
    global _recent_worker
    with _recent_lock:
        _recent_pending = list(rows)
        if _recent_worker is not None and _recent_worker.is_alive():
            return
        _recent_worker = threading.Thread(target=_flush_recent, daemon=True)
        _recent_worker.start()


def _read_tunable(found, pool):
    cleaned = {}
    for odds in TUNABLE:
        try:
            tickets = int(found[odds])
        except (TypeError, ValueError, KeyError):
            return None
        if tickets < 1 or odds * tickets > MAX_RETURN:
            return None
        cleaned[odds] = tickets
    if sum(cleaned.values()) != pool:
        return None
    return cleaned


def _clean_weights(found):
    if not isinstance(found, dict) or not found:
        return None
    keys = set(found)
    if keys == set(ODDS) or keys == set(TUNABLE) | set(HIGH):
        cleaned = _read_tunable(found, TICKET_TOTAL)
        if cleaned is None:
            return None
        for odds in HIGH:
            try:
                tickets = int(found[odds])
            except (TypeError, ValueError, KeyError):
                return None
            if tickets != 0:
                return None
            cleaned[odds] = 0
        return cleaned
    if keys != set(TUNABLE):
        return None
    cleaned = _read_tunable(found, POOL)
    if cleaned is None:
        return None
    for odds, count in TICKETS:
        if odds not in cleaned:
            cleaned[odds] = count
    return cleaned


def _is_trial(weights):
    return weights is not None and all(weights[odds] == 0 for odds in HIGH)


def _load_weights():
    global _custom, _weights_ready
    with _weight_lock:
        if _weights_ready:
            return _custom
        found = db.load_odds_weights()
        _custom = _clean_weights(found)
        _weights_ready = True
        return _custom


def active_tickets():
    custom = _load_weights()
    if custom is None:
        return list(TICKETS)
    return [(odds, custom[odds]) for odds, _count in TICKETS]


def odds_admin():
    custom = _load_weights()
    trial = _is_trial(custom)
    rows = []
    for odds, system in TICKETS:
        tickets = custom[odds] if custom is not None else system
        rows.append({
            "odds": odds,
            "system": system,
            "tickets": tickets,
            "tunable": odds in TUNABLE,
            "percent": f"{tickets / 100:.2f}%",
            "back": f"{tickets * odds / 100:.1f}%",
        })
    mode = "trial" if trial else ("custom" if custom is not None else "system")
    return {
        "pool": TICKET_TOTAL if trial else POOL,
        "total": TICKET_TOTAL,
        "custom": custom is not None,
        "trial": trial,
        "mode": mode,
        "maxBack": MAX_RETURN / 100,
        "rows": rows,
    }


def _store_weights(found):
    db.save_odds_weights([(odds, found[odds]) for odds, _count in TICKETS if odds in found])
    global _custom, _weights_ready
    with _weight_lock:
        _custom = found
        _weights_ready = True


def set_tunable(raw):
    if not isinstance(raw, dict):
        return "请填写 3、4、5、8、10、20 的张数"
    trial = _is_trial(_load_weights())
    pool = TICKET_TOTAL if trial else POOL
    found = {}
    for odds in TUNABLE:
        value = raw.get(str(odds), raw.get(odds))
        try:
            tickets = int(value)
        except (TypeError, ValueError):
            return "张数要是整数"
        if tickets < 1 or tickets > pool:
            return "每一项至少 1 张"
        if odds * tickets > MAX_RETURN:
            return f"{odds} 倍最多 {MAX_RETURN // odds} 张，再多庄家优势不够"
        found[odds] = tickets
    if sum(found.values()) != pool:
        return f"3、4、5、8、10、20 加起来必须是 {pool} 张"
    if trial:
        for odds in HIGH:
            found[odds] = 0
        _store_weights(found)
        return ""
    stored = dict(found)
    for odds, count in TICKETS:
        if odds not in stored:
            stored[odds] = count
    db.save_odds_weights([(odds, found[odds]) for odds in TUNABLE])
    global _custom, _weights_ready
    with _weight_lock:
        _custom = stored
        _weights_ready = True
    return ""


def set_trial():
    found = dict(TRIAL)
    for odds in HIGH:
        found[odds] = 0
    _store_weights(found)
    return ""


def reset_tunable():
    db.save_odds_weights([])
    global _custom, _weights_ready
    with _weight_lock:
        _custom = None
        _weights_ready = True


def draw_odds(tickets):
    """Pick the winning odds. Low odds come up more often."""
    ticket = secrets.randbelow(TICKET_TOTAL)
    covered = 0
    last = None
    for odds, count in tickets:
        if count <= 0:
            continue
        covered += count
        last = odds
        if ticket < covered:
            return odds
    return last if last is not None else ODDS[0]


def fresh_board():
    """Place each odds on one cell. The master list is never rewritten."""
    board = list(ODDS)
    random.shuffle(board)
    return board


class Table:
    def __init__(self, persist_recent=True, room=1):
        self.room = room
        self.lock = threading.Lock()
        self.persist_recent = persist_recent
        self.seats = [
            {"id": seat, "medals": START_MEDALS, "bets": {}}
            for seat in range(1, SEAT_COUNT + 1)
        ]
        self.round_no = 0
        self.phase = "bet"
        self.board = []
        self.winner = None
        self.lines = []
        self.recent = load_recent() if persist_recent else []
        self.bet_ends = 0.0
        self.race_ends = 0.0
        self.result_ends = 0.0
        self._open_round()

    def _open_round(self):
        board = fresh_board()
        tickets = tuple(active_tickets())
        self.round_no = journal.start(self.room, dict(zip(CODES, board)), tickets)
        self.tickets = tickets
        self.has_orders = False
        self.bot_names = {}
        self.paid = []
        self.phase = "bet"
        self.board = board
        self.winner = None
        self.lines = []
        self.bet_ends = time.monotonic() + BET_SECONDS
        for seat in self.seats:
            seat["bets"] = {}

    def tick(self):
        now = time.monotonic()
        if self.phase == "bet" and now >= self.bet_ends:
            self._close()
        elif self.phase == "race" and now >= self.race_ends:
            self._finish()
        elif self.phase == "result" and now >= self.result_ends:
            self._open_round()

    def _close(self):
        rolled = draw_odds(self.tickets)
        index = self.board.index(rolled)
        code = CODES[index]
        simulated = [(self.bot_names[s["id"]], s["bets"][code] * rolled)
                     for s in self.seats if s["id"] in self.bot_names and s["bets"].get(code)]
        journal.close(self.round_no, code, rolled, simulated)
        self.winner = {"index": index, "code": code, "odds": rolled}
        self.phase = "race"
        delay = 120 if code in ("3-5", "3-6") else FRAME_MS
        self.race_ends = time.monotonic() + FILM_FRAMES[code] * delay / 1000

    def _finish(self):
        self.paid = journal.settle(self.round_no)
        code = self.winner["code"]
        odds = self.winner["odds"]
        lines = []
        for seat in self.seats:
            staked = sum(seat["bets"].values())
            won = seat["bets"].get(code, 0) * odds
            seat["medals"] += won
            lines.append({
                "id": seat["id"],
                "staked": staked,
                "won": won,
                "net": won - staked,
            })
        self.lines = lines
        player = next(row for row in lines if row["id"] == 1)
        self.recent.insert(0, {
            "code": code,
            "odds": odds,
            "bet": player["staked"],
            "won": player["won"],
        })
        del self.recent[10:]
        self.phase = "result"
        self.result_ends = time.monotonic() + RESULT_SECONDS
        if self.persist_recent:
            save_recent(self.recent)

    def close_now(self):
        with self.lock:
            self.tick()
            if self.phase != "bet":
                return "Betting is closed"
            self._close()
            return ""

    def next_round(self):
        with self.lock:
            self.tick()
            if self.phase != "result":
                return "This race is still on"
            self._open_round()
            return ""

    def bet(self, seat_id, code, amount, *, bot_name=None):
        with self.lock:
            self.tick()
            if self.phase != "bet":
                return "Betting is closed"
            if code not in CODES or type(amount) is not int or not 1 <= amount <= CELL_CAP or not 1 <= seat_id <= SEAT_COUNT:
                return "That bet is not allowed"
            seat = self.seats[seat_id - 1]
            have = seat["bets"].get(code, 0)
            if have >= CELL_CAP:
                return f"{CELL_CAP} coins max on one cell"
            cost = min(amount, CELL_CAP - have, seat["medals"])
            if cost <= 0:
                return "Not enough coins"
            seat["medals"] -= cost
            seat["bets"][code] = have + cost
            if bot_name:
                self.bot_names[seat_id] = bot_name
            return ""

    def refund(self, seat_id):
        with self.lock:
            self.tick()
            if self.phase != "bet" or not 1 <= seat_id <= SEAT_COUNT:
                return "Betting is closed"
            seat = self.seats[seat_id - 1]
            seat["medals"] += sum(seat["bets"].values())
            seat["bets"] = {}
            return ""

    def refill(self, seat_id):
        with self.lock:
            self.tick()
            if not 1 <= seat_id <= SEAT_COUNT:
                return "Can't claim now"
            seat = self.seats[seat_id - 1]
            if seat["medals"] != 0 or self.phase != "bet":
                return "Can't claim now"
            seat["medals"] += 500
            return ""

    def set_medals(self, seat_id, amount):
        with self.lock:
            if 1 <= seat_id <= SEAT_COUNT:
                self.seats[seat_id - 1]["medals"] = max(0, int(amount))

    def medals(self, seat_id):
        with self.lock:
            self.tick()
            if not 1 <= seat_id <= SEAT_COUNT:
                return 0
            return self.seats[seat_id - 1]["medals"]

    def state(self):
        with self.lock:
            return self._state()

    def _state(self):
        self.tick()
        now = time.monotonic()
        if self.phase == "bet":
            remain = max(0, self.bet_ends - now)
        elif self.phase == "race":
            remain = max(0, self.race_ends - now)
        else:
            remain = max(0, self.result_ends - now)
        payload = {
            "phase": self.phase,
            "round": self.round_no,
            "remain": round(remain, 2),
            "board": [
                {"code": code, "odds": odds, "enabled": dict(self.tickets)[odds] > 0}
                for code, odds in zip(CODES, self.board)
            ],
            "recent": list(self.recent),
            "tickets": [[odds, count] for odds, count in self.tickets],
            "ticketTotal": TICKET_TOTAL,
            "cellCap": CELL_CAP,
            "seats": [
                {"id": seat["id"], "medals": seat["medals"], "bets": dict(seat["bets"])}
                for seat in self.seats
            ],
        }
        if self.winner is not None:
            payload["winner"] = self.winner
        if self.phase == "result":
            payload["lines"] = [line.copy() for line in self.lines]
        return payload
