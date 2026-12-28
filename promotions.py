"""Channel reports grouped by the landing date. No per-user data in reports."""

import re
import secrets
import time
from datetime import date, timedelta

import db

WINDOW = 7 * 86400
CODE = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")


def landing(code):
    if not CODE.fullmatch(code):
        return ""
    db.ensure()
    now = int(time.time())
    today = date.today().isoformat()
    with db.connect() as conn:
        sql = conn._raw.execute
        sql("BEGIN IMMEDIATE")
        if not sql("SELECT 1 FROM promotions WHERE code=? AND enabled=1", (code,)).fetchone():
            return ""
        ticket = secrets.token_hex(16)
        sql("DELETE FROM promotion_tickets WHERE expires<=?", (now,))
        sql("INSERT INTO promotion_tickets VALUES(?,?,?,?)", (ticket, code, today, now + WINDOW))
        sql("""INSERT INTO promotion_daily(code,day,visits) VALUES(?,?,1)
               ON CONFLICT(code,day) DO UPDATE SET visits=visits+1""", (code, today))
        return ticket


def convert(ticket):
    """Consume at most one visit inside the existing registration transaction."""
    if not ticket or not re.fullmatch("[0-9a-f]{32}", ticket):
        return
    with db.connect() as conn:
        sql = conn._raw.execute
        row = sql("SELECT code,day FROM promotion_tickets WHERE ticket=? AND expires>?",
                  (ticket, int(time.time()))).fetchone()
        if row:
            sql("DELETE FROM promotion_tickets WHERE ticket=?", (ticket,))
            sql("UPDATE promotion_daily SET signups=signups+1 WHERE code=? AND day=?", row)


def admin_request(body):
    action = body.get("action", "list")
    days = body.get("days", 0)
    if type(days) is not int or days not in (0, 1, 7, 30):
        return {"ok": False, "message": "统计时间无效"}
    since = (date.today() - timedelta(days=days-1)).isoformat() if days else ""
    code = str(body.get("code") or "").strip().lower()
    db.ensure()
    with db.connect() as conn:
        sql = conn._raw.execute
        if action == "create":
            label = str(body.get("label") or "").strip()
            code = code or secrets.token_hex(5)
            if not 1 <= len(label) <= 50 or not CODE.fullmatch(code):
                return {"ok": False, "message": "请输入渠道名称和有效的链接标识"}
            if not sql("INSERT OR IGNORE INTO promotions(code,label,created) VALUES(?,?,?)",
                       (code, label, int(time.time()))).rowcount:
                return {"ok": False, "message": "链接标识已使用，请换一个"}
        elif action == "toggle":
            if type(body.get("enabled")) is not bool or not sql(
                    "UPDATE promotions SET enabled=? WHERE code=?", (int(body["enabled"]), code)).rowcount:
                return {"ok": False, "message": "渠道不存在或状态无效"}
        elif action != "list":
            return {"ok": False, "message": "操作无效"}
        rows = sql("""SELECT p.code,p.label,p.enabled,COALESCE(SUM(d.visits),0),COALESCE(SUM(d.signups),0)
                      FROM promotions p LEFT JOIN promotion_daily d ON p.code=d.code AND d.day>=?
                      GROUP BY p.code ORDER BY p.created DESC,p.rowid DESC""", (since,)).fetchall()
    return {"ok": True, "rows": [dict(code=c, label=label, enabled=bool(on), visits=v, signups=s)
                                for c, label, on, v, s in rows]}
