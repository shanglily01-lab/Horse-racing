"""Player views use SQLite as the only source of balances and accepted stakes."""
import db
import journal
from engine import CELL_CAP, CODES


def change(key, body, table, refund=False):
    if not key or key.startswith("guest:"):
        return "Log in to get coins"
    with table.lock, journal.wallet_lock:
        table.tick()
        if table.phase != "bet" or body.get("round") != table.round_no:
            return "Betting is closed"
        if refund:
            return journal.refund(table.round_no, key)
        code, amount, request = body.get("code"), body.get("amount"), body.get("request")
        if (code not in CODES or type(amount) is not int or not 1 <= amount <= CELL_CAP
                or not isinstance(request, str) or not 1 <= len(request) <= 80):
            return "That bet is not allowed"
        odds = table.board[CODES.index(code)]
        if not dict(table.tickets)[odds]:
            return "That bet is not allowed"
        result = journal.place(table.round_no, key, request, code, amount, odds, CELL_CAP)
        if not result:
            table.has_orders = True
        return result


def apply(payload, key):
    seat = payload["seats"][0]
    seat.update(medals=0, bets={})
    payload["recent"] = []
    if not key or key.startswith("guest:"):
        return payload
    with db.connect() as conn:
        sql = conn._raw.execute
        sql("BEGIN")
        row = sql("SELECT coins FROM account WHERE name_key=?", (key,)).fetchone()
        seat["medals"] = row[0] if row else 0
        seat["bets"] = dict(sql("""SELECT code,SUM(amount) FROM stakes
            WHERE race=? AND player=? AND status!='refunded' GROUP BY code""", (payload["round"], key)))
        rows = sql("""SELECT round_no,code,odds,bet,won FROM bet_history
                   WHERE user_name=? ORDER BY id DESC LIMIT 10""", (key,))
        payload["recent"] = [dict(zip(("round","code","odds","bet","won"), r)) for r in rows]
    for line in payload.get("lines", []):
        if line["id"] == 1:
            winner = payload["winner"]
            won = seat["bets"].get(winner["code"], 0) * winner["odds"]
            total = sum(seat["bets"].values())
            line.update(staked=total, won=won, net=won-total)
    return payload
