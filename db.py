"""MySQL tables for the current game. The old th_* tables are not used."""

import json
import os
import threading
import time
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
KEYS = ("MYSQL_HOST", "MYSQL_PORT", "MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_TIMEZONE")
_ready = False
_ready_lock = threading.Lock()

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS account (
        name_key VARCHAR(32) NOT NULL PRIMARY KEY,
        name VARCHAR(32) NOT NULL,
        salt VARCHAR(64) NOT NULL,
        pass_hash VARCHAR(128) NOT NULL,
        nickname VARCHAR(32) NOT NULL DEFAULT '',
        avatar INT NOT NULL DEFAULT 1,
        email VARCHAR(80) NOT NULL DEFAULT '',
        coins BIGINT NOT NULL DEFAULT 0,
        stake INT NOT NULL DEFAULT 5,
        checkin VARCHAR(10) NOT NULL DEFAULT '',
        created INT NOT NULL DEFAULT 0,
        is_bot TINYINT NOT NULL DEFAULT 0,
        invited_by VARCHAR(32) NOT NULL DEFAULT '',
        tron VARCHAR(64) NOT NULL DEFAULT '',
        blocked TINYINT NOT NULL DEFAULT 0,
        email_pending VARCHAR(80) NOT NULL DEFAULT '',
        email_code VARCHAR(128) NOT NULL DEFAULT '',
        email_expires DOUBLE NOT NULL DEFAULT 0,
        email_sent DOUBLE NOT NULL DEFAULT 0,
        recover_sent DOUBLE NOT NULL DEFAULT 0
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS orders (
        order_no VARCHAR(40) NOT NULL PRIMARY KEY,
        user_name VARCHAR(32) NOT NULL,
        yuan INT NOT NULL,
        coins INT NOT NULL,
        channel VARCHAR(16) NOT NULL,
        status VARCHAR(16) NOT NULL,
        address VARCHAR(80) NOT NULL DEFAULT '',
        created INT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS payouts (
        payout_id VARCHAR(40) NOT NULL PRIMARY KEY,
        user_name VARCHAR(32) NOT NULL,
        coins INT NOT NULL,
        usdt VARCHAR(32) NOT NULL,
        address VARCHAR(80) NOT NULL,
        status VARCHAR(16) NOT NULL,
        created INT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS admin_account (
        id TINYINT NOT NULL PRIMARY KEY,
        name VARCHAR(32) NOT NULL,
        salt VARCHAR(64) NOT NULL,
        pass_hash VARCHAR(128) NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS invites (
        id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        user_name VARCHAR(32) NOT NULL,
        host_name VARCHAR(32) NOT NULL,
        coins INT NOT NULL,
        created INT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS checkins (
        id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        user_name VARCHAR(32) NOT NULL,
        day VARCHAR(10) NOT NULL,
        coins INT NOT NULL,
        created INT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS recent_races (
        id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(8) NOT NULL,
        odds INT NOT NULL,
        bet INT NOT NULL,
        won INT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS visits (
        day VARCHAR(10) NOT NULL,
        ip VARCHAR(64) NOT NULL,
        hits INT NOT NULL,
        first_at INT NOT NULL,
        last_at INT NOT NULL,
        device VARCHAR(16) NOT NULL,
        PRIMARY KEY (day, ip)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS geo_cache (
        ip VARCHAR(64) NOT NULL PRIMARY KEY,
        region VARCHAR(80) NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS bet_history (
        id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        user_name VARCHAR(32) NOT NULL,
        round_no INT NOT NULL,
        code VARCHAR(8) NOT NULL,
        odds INT NOT NULL,
        bet INT NOT NULL,
        won INT NOT NULL,
        bets_json VARCHAR(1024) NOT NULL,
        created INT NOT NULL,
        KEY user_recent (user_name, id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
)


def _load_env():
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key not in KEYS or os.environ.get(key):
            continue
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ[key] = value


_load_env()


def configured():
    return bool(os.environ.get("MYSQL_HOST") and os.environ.get("MYSQL_USER") and os.environ.get("MYSQL_DATABASE"))


def connect():
    if not configured():
        raise RuntimeError("MySQL is not configured")
    return pymysql.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ.get("MYSQL_PORT") or 3306),
        user=os.environ["MYSQL_USER"],
        password=os.environ.get("MYSQL_PASSWORD") or "",
        database=os.environ["MYSQL_DATABASE"],
        charset="utf8mb4",
        autocommit=False,
        connect_timeout=8,
        read_timeout=20,
        write_timeout=20,
        init_command="SET time_zone = '+00:00'",
    )


def _script(cur, sql):
    cur.execute(sql)


def ensure():
    global _ready
    if _ready:
        return
    with _ready_lock:
        if _ready:
            return
        with connect() as conn:
            with conn.cursor() as cur:
                for statement in SCHEMA:
                    _script(cur, statement)
                _rename_users_table(cur)
                _drop_blob_store(cur)
            conn.commit()
        _ready = True


def ping():
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        conn.commit()


def _rename_users_table(cur):
    cur.execute("SHOW TABLES LIKE 'users'")
    if cur.fetchone() is None:
        return
    cur.execute("SHOW COLUMNS FROM users LIKE 'name_key'")
    if cur.fetchone() is None:
        return
    cur.execute("SELECT COUNT(*) FROM users")
    old_rows = int(cur.fetchone()[0])
    cur.execute("SHOW TABLES LIKE 'account'")
    has_account = cur.fetchone() is not None
    new_rows = 0
    if has_account:
        cur.execute("SELECT COUNT(*) FROM account")
        new_rows = int(cur.fetchone()[0])
    if old_rows and not new_rows:
        if has_account:
            cur.execute("DROP TABLE account")
        cur.execute("RENAME TABLE users TO account")
        return
    if old_rows == 0:
        cur.execute("DROP TABLE users")


def _drop_blob_store(cur):
    cur.execute("SHOW TABLES LIKE 'app_store'")
    if cur.fetchone() is None:
        return
    cur.execute("SELECT name, body FROM app_store")
    docs = {}
    for name, body in cur.fetchall():
        try:
            docs[name] = json.loads(body)
        except ValueError:
            continue
    if _count(cur, "account") == 0 and isinstance(docs.get("users"), dict) and docs["users"]:
        _replace_users(cur, docs["users"])
    if _count(cur, "orders") == 0 and isinstance(docs.get("orders"), dict) and docs["orders"]:
        _replace_orders(cur, docs["orders"])
    if _count(cur, "payouts") == 0 and isinstance(docs.get("payouts"), dict) and docs["payouts"]:
        _replace_payouts(cur, docs["payouts"])
    if _count(cur, "admin_account") == 0 and isinstance(docs.get("admin"), dict) and docs["admin"].get("name"):
        _write_admin(cur, docs["admin"])
    if _count(cur, "invites") == 0 and isinstance(docs.get("invites"), list) and docs["invites"]:
        _replace_invites(cur, docs["invites"])
    if _count(cur, "checkins") == 0 and isinstance(docs.get("checkins"), list) and docs["checkins"]:
        _replace_checkins(cur, docs["checkins"])
    if _count(cur, "recent_races") == 0 and isinstance(docs.get("recent"), list) and docs["recent"]:
        _replace_recent(cur, docs["recent"])
    if _count(cur, "visits") == 0 and isinstance(docs.get("visits"), dict) and (docs["visits"].get("days") or {}):
        _replace_visits(cur, docs["visits"])
    if _count(cur, "geo_cache") == 0 and isinstance(docs.get("geo"), dict) and docs["geo"]:
        _replace_geo(cur, docs["geo"])
    _script(cur, "DROP TABLE app_store")


def _read_file(path):
    file = Path(path) if path else None
    if file is None or not file.is_file():
        return None
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _count(cur, table):
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    return int(cur.fetchone()[0])


def _user_row(key, user):
    return (
        str(key).lower(),
        str(user.get("name") or key),
        str(user.get("salt") or ""),
        str(user.get("hash") or ""),
        str(user.get("nickname") or ""),
        int(user.get("avatar") or 1),
        str(user.get("email") or ""),
        int(user.get("coins") or 0),
        int(user.get("stake") or 5),
        str(user.get("checkin") or ""),
        int(user.get("created") or 0),
        1 if user.get("bot") else 0,
        str(user.get("invitedBy") or ""),
        str(user.get("tron") or ""),
        1 if user.get("blocked") else 0,
        str(user.get("email_pending") or ""),
        str(user.get("email_code") or ""),
        float(user.get("email_expires") or 0),
        float(user.get("email_sent") or 0),
        float(user.get("recover_sent") or 0),
    )


def _user_from_row(row):
    user = {
        "name": row[1],
        "salt": row[2],
        "hash": row[3],
        "nickname": row[4],
        "avatar": int(row[5]),
        "email": row[6],
        "coins": int(row[7]),
        "stake": int(row[8]),
        "checkin": row[9],
        "created": int(row[10]),
    }
    if row[11]:
        user["bot"] = True
    if row[12]:
        user["invitedBy"] = row[12]
    if row[13]:
        user["tron"] = row[13]
    if row[14]:
        user["blocked"] = True
    if row[15]:
        user["email_pending"] = row[15]
    if row[16]:
        user["email_code"] = row[16]
    if row[17]:
        user["email_expires"] = float(row[17])
    if row[18]:
        user["email_sent"] = float(row[18])
    if row[19]:
        user["recover_sent"] = float(row[19])
    return row[0], user


_USER_SQL = """
INSERT INTO account (
    name_key, name, salt, pass_hash, nickname, avatar, email, coins, stake, checkin, created,
    is_bot, invited_by, tron, blocked, email_pending, email_code, email_expires, email_sent, recover_sent
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def load_users(legacy=None):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            if _count(cur, "account") == 0:
                data = _read_file(legacy)
                if isinstance(data, dict) and data:
                    _replace_users(cur, data)
                    conn.commit()
            cur.execute(
                """
                SELECT name_key, name, salt, pass_hash, nickname, avatar, email, coins, stake, checkin, created,
                       is_bot, invited_by, tron, blocked, email_pending, email_code, email_expires, email_sent, recover_sent
                FROM account
                """
            )
            users = {}
            for row in cur.fetchall():
                key, user = _user_from_row(row)
                users[key] = user
        conn.commit()
    return users


def save_users(users):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            _replace_users(cur, users)
        conn.commit()


def _replace_users(cur, users):
    _script(cur, "DELETE FROM account")
    rows = [_user_row(key, user) for key, user in users.items() if isinstance(user, dict)]
    if rows:
        cur.executemany(_USER_SQL, rows)


def load_orders(legacy=None):
    return _load_keyed(
        "orders",
        """
        SELECT order_no, user_name, yuan, coins, channel, status, address, created
        FROM orders
        """,
        lambda row: (row[0], {
            "user": row[1], "yuan": int(row[2]), "coins": int(row[3]), "channel": row[4],
            "status": row[5], "address": row[6], "created": int(row[7]),
        }),
        legacy,
        _replace_orders,
    )


def save_orders(orders):
    _save_keyed("orders", orders, _replace_orders)


def _replace_orders(cur, orders):
    _script(cur, "DELETE FROM orders")
    rows = [
        (key, item.get("user") or "", int(item.get("yuan") or 0), int(item.get("coins") or 0),
         item.get("channel") or "", item.get("status") or "", item.get("address") or "", int(item.get("created") or 0))
        for key, item in orders.items() if isinstance(item, dict)
    ]
    if rows:
        cur.executemany(
            "INSERT INTO orders (order_no, user_name, yuan, coins, channel, status, address, created) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            rows,
        )


def load_payouts(legacy=None):
    return _load_keyed(
        "payouts",
        "SELECT payout_id, user_name, coins, usdt, address, status, created FROM payouts",
        lambda row: (row[0], {
            "user": row[1], "coins": int(row[2]), "usdt": row[3], "address": row[4],
            "status": row[5], "created": int(row[6]),
        }),
        legacy,
        _replace_payouts,
    )


def save_payouts(rows):
    _save_keyed("payouts", rows, _replace_payouts)


def _replace_payouts(cur, rows):
    _script(cur, "DELETE FROM payouts")
    payload = [
        (key, item.get("user") or "", int(item.get("coins") or 0), str(item.get("usdt") or ""),
         item.get("address") or "", item.get("status") or "", int(item.get("created") or 0))
        for key, item in rows.items() if isinstance(item, dict)
    ]
    if payload:
        cur.executemany(
            "INSERT INTO payouts (payout_id, user_name, coins, usdt, address, status, created) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            payload,
        )


def load_admin(legacy=None):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            if _count(cur, "admin_account") == 0:
                data = _read_file(legacy)
                if isinstance(data, dict) and data.get("name"):
                    _write_admin(cur, data)
                    conn.commit()
            cur.execute("SELECT name, salt, pass_hash FROM admin_account WHERE id=1")
            row = cur.fetchone()
        conn.commit()
    if row is None:
        return None
    return {"name": row[0], "salt": row[1], "hash": row[2]}


def save_admin(record):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            _write_admin(cur, record)
        conn.commit()


def _write_admin(cur, record):
    cur.execute(
        """
        INSERT INTO admin_account (id, name, salt, pass_hash) VALUES (1, %s, %s, %s)
        ON DUPLICATE KEY UPDATE name=VALUES(name), salt=VALUES(salt), pass_hash=VALUES(pass_hash)
        """,
        (record.get("name") or "", record.get("salt") or "", record.get("hash") or ""),
    )


def load_invites(legacy=None):
    return _load_list(
        "invites",
        "SELECT user_name, host_name, coins, created FROM invites ORDER BY id",
        lambda row: {"user": row[0], "host": row[1], "coins": int(row[2]), "time": int(row[3])},
        legacy,
        _replace_invites,
    )


def save_invites(rows):
    _save_list("invites", rows, _replace_invites)


def _replace_invites(cur, rows):
    _script(cur, "DELETE FROM invites")
    payload = [
        (item.get("user") or "", item.get("host") or "", int(item.get("coins") or 0), int(item.get("time") or 0))
        for item in rows if isinstance(item, dict)
    ]
    if payload:
        cur.executemany("INSERT INTO invites (user_name, host_name, coins, created) VALUES (%s, %s, %s, %s)", payload)


def load_checkins(legacy=None):
    return _load_list(
        "checkins",
        "SELECT user_name, day, coins, created FROM checkins ORDER BY id",
        lambda row: {"user": row[0], "date": row[1], "coins": int(row[2]), "time": int(row[3])},
        legacy,
        _replace_checkins,
    )


def save_checkins(rows):
    _save_list("checkins", rows, _replace_checkins)


def _replace_checkins(cur, rows):
    _script(cur, "DELETE FROM checkins")
    payload = [
        (item.get("user") or "", item.get("date") or "", int(item.get("coins") or 0), int(item.get("time") or 0))
        for item in rows if isinstance(item, dict)
    ]
    if payload:
        cur.executemany("INSERT INTO checkins (user_name, day, coins, created) VALUES (%s, %s, %s, %s)", payload)


def load_recent(legacy=None):
    rows = _load_list(
        "recent_races",
        "SELECT code, odds, bet, won FROM recent_races ORDER BY id",
        lambda row: {"code": row[0], "odds": row[1], "bet": int(row[2]), "won": int(row[3])},
        legacy,
        _replace_recent,
    )
    return rows[:10]


def save_recent(rows):
    _save_list("recent_races", list(rows)[:10], _replace_recent)


def _replace_recent(cur, rows):
    _script(cur, "DELETE FROM recent_races")
    payload = [
        (str(item.get("code") or ""), int(item.get("odds") or 0), int(item.get("bet") or 0), int(item.get("won") or 0))
        for item in rows if isinstance(item, dict)
    ]
    if payload:
        cur.executemany("INSERT INTO recent_races (code, odds, bet, won) VALUES (%s, %s, %s, %s)", payload)


def load_visits(legacy=None):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            if _count(cur, "visits") == 0:
                data = _read_file(legacy)
                if isinstance(data, dict) and data.get("days"):
                    _replace_visits(cur, data)
                    conn.commit()
            cur.execute("SELECT day, ip, hits, first_at, last_at, device FROM visits")
            book = {"days": {}}
            for day, ip, hits, first_at, last_at, device in cur.fetchall():
                bucket = book["days"].setdefault(day, {})
                bucket[ip] = {"count": int(hits), "first": int(first_at), "last": int(last_at), "device": device}
        conn.commit()
    return book


def save_visits(book):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            _replace_visits(cur, book if isinstance(book, dict) else {})
        conn.commit()


def _replace_visits(cur, book):
    _script(cur, "DELETE FROM visits")
    rows = []
    for day, bucket in (book.get("days") or {}).items():
        if not isinstance(bucket, dict):
            continue
        for ip, item in bucket.items():
            if not isinstance(item, dict):
                continue
            rows.append((
                str(day), str(ip), int(item.get("count") or 0), int(item.get("first") or 0),
                int(item.get("last") or 0), str(item.get("device") or "—"),
            ))
    if rows:
        cur.executemany(
            "INSERT INTO visits (day, ip, hits, first_at, last_at, device) VALUES (%s, %s, %s, %s, %s, %s)",
            rows,
        )


def load_geo(legacy=None):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            if _count(cur, "geo_cache") == 0:
                data = _read_file(legacy)
                if isinstance(data, dict) and data:
                    _replace_geo(cur, data)
                    conn.commit()
            cur.execute("SELECT ip, region FROM geo_cache")
            cache = {ip: region for ip, region in cur.fetchall()}
        conn.commit()
    return cache


def save_geo(cache):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            _replace_geo(cur, cache if isinstance(cache, dict) else {})
        conn.commit()


def _replace_geo(cur, cache):
    _script(cur, "DELETE FROM geo_cache")
    rows = [(str(ip), str(region)) for ip, region in cache.items() if isinstance(region, str) and region]
    if rows:
        cur.executemany("INSERT INTO geo_cache (ip, region) VALUES (%s, %s)", rows)


def _load_keyed(table, query, pack, legacy, replace):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            if _count(cur, table) == 0:
                data = _read_file(legacy)
                if isinstance(data, dict) and data:
                    replace(cur, data)
                    conn.commit()
            cur.execute(query)
            payload = {}
            for row in cur.fetchall():
                key, item = pack(row)
                payload[key] = item
        conn.commit()
    return payload


def _save_keyed(table, payload, replace):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            replace(cur, payload if isinstance(payload, dict) else {})
        conn.commit()


def _load_list(table, query, pack, legacy, replace):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            if _count(cur, table) == 0:
                data = _read_file(legacy)
                if isinstance(data, list) and data:
                    replace(cur, data)
                    conn.commit()
            cur.execute(query)
            rows = [pack(row) for row in cur.fetchall()]
        conn.commit()
    return rows


def _save_list(table, rows, replace):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            replace(cur, rows if isinstance(rows, list) else [])
        conn.commit()


_history_lock = threading.Lock()
_history_saved = None


def note_race(user_name, round_no, winner, bets):
    """Store one finished race for this account. Later races stay in the table."""
    global _history_saved
    user_name = str(user_name or "").strip().lower()
    if not user_name or not isinstance(winner, dict):
        return
    try:
        round_no = int(round_no)
    except (TypeError, ValueError):
        return
    placed = {}
    for code, amount in (bets or {}).items():
        try:
            amount = int(amount)
        except (TypeError, ValueError):
            continue
        if amount > 0:
            placed[str(code)] = amount
    key = (user_name, round_no)
    with _history_lock:
        if key == _history_saved:
            return
        code = str(winner.get("code") or "")
        odds = int(winner.get("odds") or 0)
        bet = sum(placed.values())
        won = placed.get(code, 0) * odds
        ensure()
        with connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO bet_history (user_name, round_no, code, odds, bet, won, bets_json, created)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (user_name, round_no, code, odds, bet, won, json.dumps(placed, ensure_ascii=False), int(time.time())),
                )
            conn.commit()
        _history_saved = key


def coins_map():
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name_key, coins FROM account")
            found = {row[0]: int(row[1]) for row in cur.fetchall()}
        conn.commit()
    return found


def coins_of(name_key):
    name_key = str(name_key or "").strip().lower()
    if not name_key:
        return 0
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT coins FROM account WHERE name_key=%s", (name_key,))
            row = cur.fetchone()
        conn.commit()
    if row is None:
        return 0
    return int(row[0])


def load_bots():
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name, nickname, coins, stake FROM account WHERE is_bot=1")
            rows = cur.fetchall()
        conn.commit()
    return rows


def set_coins(name_key, coins):
    name_key = str(name_key or "").strip().lower()
    if not name_key:
        return
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE account SET coins=%s WHERE name_key=%s", (max(0, int(coins)), name_key))
        conn.commit()


_ROW_COLUMNS = (
    "name_key", "name", "salt", "pass_hash", "nickname", "avatar", "email", "coins", "stake", "checkin", "created",
    "is_bot", "invited_by", "tron", "blocked", "email_pending", "email_code", "email_expires", "email_sent", "recover_sent",
)

_FIELD_COLUMN = {
    "name": "name",
    "salt": "salt",
    "hash": "pass_hash",
    "nickname": "nickname",
    "avatar": "avatar",
    "email": "email",
    "coins": "coins",
    "stake": "stake",
    "checkin": "checkin",
    "created": "created",
    "bot": "is_bot",
    "invitedBy": "invited_by",
    "tron": "tron",
    "blocked": "blocked",
    "email_pending": "email_pending",
    "email_code": "email_code",
    "email_expires": "email_expires",
    "email_sent": "email_sent",
    "recover_sent": "recover_sent",
}


def insert_user(key, user):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(_USER_SQL, _user_row(key, user))
        conn.commit()


def _field_params(key, user, fields):
    row = _user_row(key, user)
    index = {name: pos for pos, name in enumerate(_ROW_COLUMNS)}
    columns = []
    params = []
    for field in fields:
        column = _FIELD_COLUMN.get(field)
        if not column or column in columns:
            continue
        columns.append(column)
        params.append(row[index[column]])
    return columns, params


def update_user_fields(key, user, fields):
    key = str(key or "").strip().lower()
    columns, params = _field_params(key, user, fields)
    if not key or not columns:
        return
    params.append(key)
    assignments = ", ".join(f"{column}=%s" for column in columns)
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE account SET {assignments} WHERE name_key=%s", params)
        conn.commit()


def move_user(old_key, new_key, user, fields):
    old_key = str(old_key or "").strip().lower()
    new_key = str(new_key or "").strip().lower()
    if not old_key or not new_key:
        return
    row = _user_row(new_key, user)
    columns, params = _field_params(new_key, user, fields)
    columns.insert(0, "name_key")
    params.insert(0, row[0])
    params.append(old_key)
    assignments = ", ".join(f"{column}=%s" for column in columns)
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE account SET {assignments} WHERE name_key=%s", params)
        conn.commit()


def update_bot_coins(rows):
    cleaned = []
    for name, coins in rows or []:
        key = str(name or "").strip().lower()
        if key:
            cleaned.append((max(0, int(coins)), key))
    if not cleaned:
        return
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE account SET coins=%s WHERE name_key=%s AND is_bot=1",
                cleaned,
            )
        conn.commit()


def recent_for(user_name, limit=10):
    user_name = str(user_name or "").strip().lower()
    if not user_name:
        return []
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT code, odds, bet, won
                FROM bet_history
                WHERE user_name=%s
                ORDER BY id DESC
                LIMIT %s
                """,
                (user_name, int(limit)),
            )
            rows = [
                {"code": row[0], "odds": int(row[1]), "bet": int(row[2]), "won": int(row[3])}
                for row in cur.fetchall()
            ]
        conn.commit()
    return rows
