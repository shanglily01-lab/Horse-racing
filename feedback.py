"""Private feedback and one-time review rewards."""
import time

import accounts
import db
import journal

REWARD = 50
PAGE_SIZE = 20


def _list(sql, body, player=None):
    before = body.get("before")
    if before is not None and (type(before) is not int or not 0 < before < 2**63):
        return {"ok": False, "message": "Invalid cursor"}
    clauses, params = [], []
    if player is not None:
        clauses.append("player=?")
        params.append(player)
    elif body.get("status") in ("pending", "accepted", "declined"):
        clauses.append("status=?")
        params.append(body["status"])
    if before:
        clauses.append("id<?")
        params.append(before)
    where = " AND ".join(clauses) or "1"
    fields = "id,content,status,created,reviewed,reward"
    if player is None:
        fields += ",player,reviewer"
    records = sql(f"SELECT {fields} FROM feedback WHERE {where} ORDER BY id DESC LIMIT ?",
                  (*params, PAGE_SIZE + 1)).fetchall()
    rows = [dict(zip(fields.split(","), record)) for record in records[:PAGE_SIZE]]
    return {"ok": True, "rows": rows, "more": len(records) > PAGE_SIZE, "reward": REWARD}


def player_request(token, body):
    with journal.wallet_lock:
        player = accounts.owner(token)
        if not player:
            return {"ok": False, "message": "Please log in"}
        action = body.get("action", "list")
        if action == "list":
            with db.connect() as conn:
                return _list(conn._raw.execute, body, player)
        content = body.get("content")
        if action != "submit" or not isinstance(content, str):
            return {"ok": False, "message": "Invalid feedback"}
        content = content.strip()
        if not 1 <= len(content) <= 1000 or "\x00" in content:
            return {"ok": False, "message": "Invalid feedback"}
        with journal.transaction() as sql:
            if not sql("SELECT 1 FROM account WHERE name_key=? AND blocked=0 AND is_bot=0",
                       (player,)).fetchone():
                return {"ok": False, "message": "Please log in"}
            created = sql("""INSERT INTO feedback(player, content, created) VALUES(?,?,?)
                             ON CONFLICT(player, content) DO NOTHING""",
                          (player, content, int(time.time()))).rowcount
            return {**_list(sql, {}, player), "duplicate": not created}


def admin_request(token, body):
    with journal.wallet_lock:
        reviewer = accounts.admin_who(token)
        if not reviewer:
            return {"ok": False, "message": "请重新登录"}
        action = body.get("action", "list")
        if action == "list":
            with db.connect() as conn:
                return _list(conn._raw.execute, body)
        item = body.get("id")
        if action not in ("accept", "decline") or type(item) is not int or not 0 < item < 2**63:
            return {"ok": False, "message": "无效的审核请求"}
        accepted = action == "accept"
        status = "accepted" if accepted else "declined"
        reward = REWARD if accepted else 0
        with journal.transaction() as sql:
            changed = sql("""UPDATE feedback SET status=?, reviewed=?, reviewer=?, reward=?
                             WHERE id=? AND status='pending'""",
                          (status, int(time.time()), reviewer, reward, item)).rowcount
            if not changed:
                return {"ok": False, "message": "该意见已处理或不存在，请刷新列表"}
            if accepted:
                player = sql("SELECT player FROM feedback WHERE id=?", (item,)).fetchone()[0]
                journal.change_coins(sql, player, reward, "feedback", f"意见采纳 #{item}")
            return {"ok": True, "reward": reward}
