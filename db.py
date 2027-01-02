"""SQLite file for the current game. The old MySQL th_* tables are not used."""

import json
from contextlib import contextmanager
import os
import sqlite3
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
DB_FILE = Path(os.environ.get("RACING_DB") or ROOT / "data" / "racing.sqlite")
KEYS = ("MYSQL_HOST", "MYSQL_PORT", "MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_TIMEZONE")
_ready = False
_ready_lock = threading.Lock()

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS promotions (
        code TEXT PRIMARY KEY, label TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
        created INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS promotion_daily (
        code TEXT NOT NULL, day TEXT NOT NULL, visits INTEGER NOT NULL DEFAULT 0,
        signups INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(code,day))""",
    """CREATE TABLE IF NOT EXISTS promotion_tickets (
        ticket TEXT PRIMARY KEY, code TEXT NOT NULL, day TEXT NOT NULL, expires INTEGER NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS promotion_expiry ON promotion_tickets(expires)",
    """
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player TEXT NOT NULL,
        content TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','declined')),
        created INTEGER NOT NULL,
        reviewed INTEGER,
        reviewer TEXT,
        reward INTEGER NOT NULL DEFAULT 0,
        UNIQUE(player,content)
    )
    """,
    "CREATE INDEX IF NOT EXISTS feedback_queue ON feedback(status,id)",
    "CREATE INDEX IF NOT EXISTS feedback_player ON feedback(player,id)",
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
        recover_sent DOUBLE NOT NULL DEFAULT 0,
        ip VARCHAR(64) NOT NULL DEFAULT ''
    )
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
    )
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
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS admin_account (
        id INTEGER NOT NULL PRIMARY KEY,
        name VARCHAR(32) NOT NULL,
        salt VARCHAR(64) NOT NULL,
        pass_hash VARCHAR(128) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS invites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name VARCHAR(32) NOT NULL,
        host_name VARCHAR(32) NOT NULL,
        coins INT NOT NULL,
        created INT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS checkins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name VARCHAR(32) NOT NULL,
        day VARCHAR(10) NOT NULL,
        coins INT NOT NULL,
        created INT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS recent_races (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code VARCHAR(8) NOT NULL,
        odds INT NOT NULL,
        bet INT NOT NULL,
        won INT NOT NULL
    )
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
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS geo_cache (
        ip VARCHAR(64) NOT NULL PRIMARY KEY,
        region VARCHAR(80) NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS bet_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name VARCHAR(32) NOT NULL,
        round_no INT NOT NULL,
        code VARCHAR(8) NOT NULL,
        odds INT NOT NULL,
        bet INT NOT NULL,
        won INT NOT NULL,
        bets_json VARCHAR(1024) NOT NULL,
        created INT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS coin_ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name VARCHAR(32) NOT NULL,
        kind VARCHAR(24) NOT NULL,
        delta INT NOT NULL,
        balance INT NOT NULL,
        note VARCHAR(200) NOT NULL DEFAULT '',
        created INT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS ads (
        id VARCHAR(16) NOT NULL PRIMARY KEY,
        slot VARCHAR(16) NOT NULL,
        href VARCHAR(300) NOT NULL DEFAULT '',
        sort_no INT NOT NULL DEFAULT 0,
        enabled TINYINT NOT NULL DEFAULT 1,
        ext VARCHAR(8) NOT NULL,
        created INT NOT NULL,
        views INT NOT NULL DEFAULT 0,
        clicks INT NOT NULL DEFAULT 0
    )
    """,
    "CREATE INDEX IF NOT EXISTS ads_slot ON ads (slot, enabled, sort_no)",
    """
    CREATE TABLE IF NOT EXISTS odds_weight (
        odds INT NOT NULL PRIMARY KEY,
        tickets INT NOT NULL
    )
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


class _Cursor:
    def __init__(self, raw):
        self._cur = raw.cursor()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self._cur.close()
        return False

    def execute(self, sql, params=None):
        sql = sql.replace("%s", "?")
        if params is None:
            self._cur.execute(sql)
        else:
            self._cur.execute(sql, params)
        return self

    def executemany(self, sql, seq):
        self._cur.executemany(sql.replace("%s", "?"), seq)
        return self

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    @property
    def rowcount(self):
        return self._cur.rowcount


class _Conn:
    def __init__(self, raw):
        self._raw = raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self._raw.commit()
            else:
                self._raw.rollback()
        finally:
            self._raw.close()
        return False

    def cursor(self):
        return _Cursor(self._raw)

    def commit(self):
        self._raw.commit()

    def rollback(self):
        self._raw.rollback()


_scope = threading.local()


class _Borrowed(_Conn):
    """Only the outer wallet transaction can commit or close this connection."""
    def __exit__(self, exc_type, exc, tb):
        return False

    def commit(self):
        pass


@contextmanager
def atomic():
    ensure()
    if getattr(_scope, "raw", None) is not None:
        yield
        return
    with connect() as conn:
        conn._raw.execute("BEGIN IMMEDIATE")
        _scope.raw = conn._raw
        try:
            yield
        finally:
            _scope.raw = None


def connect():
    if getattr(_scope, "raw", None) is not None:
        return _Borrowed(_scope.raw)
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(DB_FILE, timeout=10)
    raw.execute("PRAGMA journal_mode=WAL").fetchone()
    raw.execute("PRAGMA busy_timeout=5000")
    raw.execute("PRAGMA synchronous=NORMAL")
    return _Conn(raw)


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
                cur.execute("CREATE INDEX IF NOT EXISTS user_recent ON bet_history (user_name, id)")
                cur.execute("CREATE INDEX IF NOT EXISTS coin_ledger_user ON coin_ledger (user_name, id)")
                _ads_counters(cur)
                _account_ip(cur)
            conn.commit()
        if not os.environ.get("RACING_DB"):
            _import_mysql_if_empty()
        backfill_coin_ledger()
        enrich_coin_ledger()
        _ready = True


def _ads_counters(cur):
    cur.execute("PRAGMA table_info(ads)")
    names = {row[1] for row in cur.fetchall()}
    if "views" not in names:
        cur.execute("ALTER TABLE ads ADD COLUMN views INT NOT NULL DEFAULT 0")
    if "clicks" not in names:
        cur.execute("ALTER TABLE ads ADD COLUMN clicks INT NOT NULL DEFAULT 0")


def _account_ip(cur):
    cur.execute("PRAGMA table_info(account)")
    names = {row[1] for row in cur.fetchall()}
    if "ip" not in names:
        cur.execute("ALTER TABLE account ADD COLUMN ip VARCHAR(64) NOT NULL DEFAULT ''")


def ping():
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        conn.commit()


_COPY_TABLES = (
    "account",
    "orders",
    "payouts",
    "admin_account",
    "invites",
    "checkins",
    "recent_races",
    "visits",
    "geo_cache",
    "bet_history",
    "coin_ledger",
    "odds_weight",
)


def _import_mysql_if_empty():
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM account")
            if int(cur.fetchone()[0]):
                return
    if not configured():
        return
    try:
        import pymysql
    except ImportError:
        print("SQLite is empty and pymysql is not installed, so existing accounts were not copied")
        return
    try:
        src = pymysql.connect(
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
        )
    except Exception as exc:
        print(f"SQLite is empty and the old database could not be read: {exc.__class__.__name__}")
        return
    try:
        loaded = _read_mysql(src)
    finally:
        src.close()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM account")
            if int(cur.fetchone()[0]):
                return
            for table, columns, rows in loaded:
                if not rows:
                    continue
                names = ", ".join(columns)
                marks = ", ".join(["%s"] * len(columns))
                cur.executemany(f"INSERT INTO {table} ({names}) VALUES ({marks})", rows)
        conn.commit()
    print("copied " + ", ".join(f"{table} {len(rows)}" for table, _columns, rows in loaded))


def _read_mysql(src):
    loaded = []
    with src.cursor() as mcur:
        for table in _COPY_TABLES:
            mcur.execute("SHOW TABLES LIKE %s", (table,))
            if mcur.fetchone() is None:
                loaded.append((table, (), []))
                continue
            with connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(f"PRAGMA table_info({table})")
                    columns = [row[1] for row in cur.fetchall()]
            quoted = ", ".join(f"`{column}`" for column in columns)
            mcur.execute(f"SELECT {quoted} FROM `{table}`")
            loaded.append((table, columns, mcur.fetchall()))
    return loaded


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
        str(user.get("ip") or "")[:64],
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
    if len(row) > 20 and row[20]:
        user["ip"] = row[20]
    return row[0], user


_USER_SQL = """
INSERT INTO account (
    name_key, name, salt, pass_hash, nickname, avatar, email, coins, stake, checkin, created,
    is_bot, invited_by, tron, blocked, email_pending, email_code, email_expires, email_sent, recover_sent, ip
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                       is_bot, invited_by, tron, blocked, email_pending, email_code, email_expires, email_sent, recover_sent, ip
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
        ON CONFLICT(id) DO UPDATE SET
            name=excluded.name, salt=excluded.salt, pass_hash=excluded.pass_hash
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


def _visit_legacy(cur, visits=None, geo=None):
    # Preserve lazy JSON import without counting every row on every request.
    for table, path, replace in (("visits", visits, _replace_visits), ("geo_cache", geo, _replace_geo)):
        if path and not cur.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
            data = _read_file(path)
            if isinstance(data, dict) and data:
                if not cur._cur.connection.in_transaction:
                    cur.execute("BEGIN IMMEDIATE")
                if not cur.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                    replace(cur, data)


def record_visit(day, ip, now, device, cutoff, legacy):
    ensure()
    with connect() as conn, conn.cursor() as cur:
        _visit_legacy(cur, visits=legacy)
        cur.execute("""
            INSERT INTO visits(day, ip, hits, first_at, last_at, device)
            VALUES (?, ?, 1, ?, ?, COALESCE(?, '—'))
            ON CONFLICT(day, ip) DO UPDATE SET hits=hits+1,
                first_at=MIN(first_at, excluded.first_at),
                device=CASE WHEN excluded.last_at >= last_at THEN COALESCE(?, device) ELSE device END,
                last_at=MAX(last_at, excluded.last_at)
        """, (day, ip, now, now, device or None, device or None))
        cur.execute("DELETE FROM visits WHERE day < ?", (cutoff,))


def visit_snapshot(start, today, chosen, legacy, geo):
    ensure()
    with connect() as conn, conn.cursor() as cur:
        _visit_legacy(cur, legacy, geo)
        if not conn._raw.in_transaction:
            cur.execute("BEGIN")
        cur.execute("""SELECT day, SUM(hits), COUNT(*) FROM visits
                       WHERE day BETWEEN ? AND ? GROUP BY day""", (start, today))
        totals = {day: (hits, ips) for day, hits, ips in cur.fetchall()}
        cur.execute("""SELECT v.ip, v.hits, v.first_at, v.last_at, v.device, g.region
                       FROM visits v LEFT JOIN geo_cache g ON g.ip = v.ip
                       WHERE v.day = ? ORDER BY v.last_at DESC, v.first_at DESC, v.ip""", (chosen,))
        return totals, cur.fetchall()


def cached_regions(ips, legacy):
    ensure()
    cache = {}
    with connect() as conn, conn.cursor() as cur:
        _visit_legacy(cur, geo=legacy)
        for offset in range(0, len(ips), 500):
            batch = ips[offset:offset+500]
            slots = ",".join("?" for _ in batch)
            cur.execute(f"SELECT ip, region FROM geo_cache WHERE ip IN ({slots})", batch)
            cache.update(cur.fetchall())
    return cache


def cache_region(ip, region):
    ensure()
    with connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT OR IGNORE INTO geo_cache(ip, region) VALUES (?, ?)", (ip, region))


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


def has_staked(name_key):
    name_key = str(name_key or "").strip().lower()
    if not name_key:
        return False
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM bet_history WHERE user_name=%s AND bet>0 LIMIT 1",
                (name_key,),
            )
            row = cur.fetchone()
        conn.commit()
    return row is not None


def display_name(name_key):
    name_key = str(name_key or "").strip().lower()
    if not name_key:
        return ""
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name, nickname FROM account WHERE name_key=%s", (name_key,))
            row = cur.fetchone()
        conn.commit()
    if row is None:
        return ""
    nick = str(row[1] or "").strip()
    return nick or str(row[0] or "")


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


def log_coins(user_name, kind, delta, balance, note=""):
    user_name = str(user_name or "").strip().lower()
    if not user_name or user_name.startswith("guest:"):
        return
    try:
        delta = int(delta)
        balance = max(0, int(balance))
    except (TypeError, ValueError):
        return
    if delta == 0:
        return
    kind = str(kind or "adjust")[:24]
    note = str(note or "")[:200]
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO coin_ledger (user_name, kind, delta, balance, note, created)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (user_name, kind, delta, balance, note, int(time.time())),
            )
        conn.commit()


def coin_log(user_name, limit=500, before=None):
    user_name = str(user_name or "").strip().lower()
    if not user_name:
        return []
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        limit = 300
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT kind, delta, balance, note, created, id
                FROM coin_ledger
                WHERE user_name=%s AND id<%s
                ORDER BY id DESC
                LIMIT %s
                """,
                (user_name, before or 2**63-1, limit),
            )
            rows = [
                {
                    "kind": row[0],
                    "delta": int(row[1]),
                    "balance": int(row[2]),
                    "note": row[3] or "",
                    "time": int(row[4]),
                    "id": row[5],
                }
                for row in cur.fetchall()
            ]
        conn.commit()
    return rows


def _placed_parts(bets_json):
    try:
        placed = json.loads(bets_json or "{}")
    except (TypeError, ValueError):
        placed = {}
    parts = []
    if isinstance(placed, dict):
        for code, amount in placed.items():
            try:
                amount = int(amount)
            except (TypeError, ValueError):
                continue
            if amount > 0:
                parts.append((str(code), amount))
    return parts


def race_bet_note(round_no, bets_json, code="", odds=0):
    parts = _placed_parts(bets_json)
    detail = "、".join(f"{item} {amount}" for item, amount in parts)
    note = f"第{int(round_no or 0)}场"
    if detail:
        note += f" 押 {detail}"
    if code:
        note += f"；开出 {code} {int(odds or 0)}倍"
    return note[:200]


def race_win_note(round_no, code, odds, bets_json):
    hit = 0
    for item, amount in _placed_parts(bets_json):
        if item == str(code or ""):
            hit = amount
            break
    note = f"第{int(round_no or 0)}场 中 {code}，{int(odds or 0)}倍"
    if hit:
        note += f"，押中 {hit}"
    return note[:200]


def enrich_coin_ledger():
    import re
    pattern = re.compile(r"^第(\d+)场$")
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_name, round_no, code, odds, bets_json, created
                FROM bet_history
                """
            )
            history = {}
            for user_name, round_no, code, odds, bets_json, created in cur.fetchall():
                key = (str(user_name or "").strip().lower(), int(round_no or 0))
                history.setdefault(key, []).append((int(created or 0), str(code or ""), int(odds or 0), bets_json))
            cur.execute(
                """
                SELECT id, user_name, kind, note, created
                FROM coin_ledger
                WHERE kind IN ('bet', 'win')
                """
            )
            updates = []
            for row_id, user_name, kind, note, created in cur.fetchall():
                match = pattern.match(str(note or ""))
                if not match:
                    continue
                found = history.get((str(user_name or "").strip().lower(), int(match.group(1))))
                if not found:
                    continue
                stamp = int(created or 0)
                chosen = min(found, key=lambda item: abs(item[0] - stamp))
                _created, code, odds, bets_json = chosen
                if kind == "win":
                    text = race_win_note(match.group(1), code, odds, bets_json)
                else:
                    text = race_bet_note(match.group(1), bets_json, code, odds)
                updates.append((text, int(row_id)))
            if updates:
                cur.executemany("UPDATE coin_ledger SET note=%s WHERE id=%s", updates)
        conn.commit()


def backfill_coin_ledger():
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM coin_ledger")
            if int(cur.fetchone()[0]):
                return
            cur.execute(
                """
                SELECT name_key, name, coins, created, is_bot
                FROM account
                """
            )
            accounts = cur.fetchall()
            if not accounts:
                return
            cur.execute("SELECT user_name, host_name, coins, created FROM invites")
            invites = cur.fetchall()
            cur.execute("SELECT user_name, day, coins, created FROM checkins")
            checkins = cur.fetchall()
            cur.execute("SELECT user_name, coins, channel, status, created FROM orders")
            orders = cur.fetchall()
            cur.execute("SELECT user_name, coins, status, created FROM payouts")
            payouts = cur.fetchall()
            cur.execute("SELECT user_name, round_no, code, odds, bet, won, bets_json, created FROM bet_history")
            races = cur.fetchall()
            events = {str(row[0]).lower(): [] for row in accounts if not int(row[4] or 0)}
            names = {str(row[1] or row[0]).lower(): str(row[0]).lower() for row in accounts}

            def key_of(name):
                text = str(name or "").strip().lower()
                return names.get(text, text)

            for row in accounts:
                if int(row[4] or 0):
                    continue
                key = str(row[0]).lower()
                events.setdefault(key, []).append((int(row[3] or 0), 0, "start", 500, "注册赠送"))
            for user_name, host_name, coins, created in invites:
                host = key_of(host_name)
                if host in events:
                    events[host].append((int(created or 0), 1, "invite", int(coins or 0), str(user_name or "")))
            for user_name, day, coins, created in checkins:
                key = key_of(user_name)
                if key in events:
                    events[key].append((int(created or 0), 2, "checkin", int(coins or 0), str(day or "")))
            for user_name, coins, channel, status, created in orders:
                if str(status or "") != "paid":
                    continue
                key = key_of(user_name)
                if key in events:
                    events[key].append((int(created or 0), 3, "deposit", int(coins or 0), str(channel or "")))
            for user_name, coins, status, created in payouts:
                key = key_of(user_name)
                if key not in events:
                    continue
                amount = int(coins or 0)
                stamp = int(created or 0)
                events[key].append((stamp, 4, "withdraw", -amount, str(status or "")))
                if str(status or "") == "rejected":
                    events[key].append((stamp, 5, "payout_refund", amount, "驳回退回"))
            for user_name, round_no, code, odds, bet, won, bets_json, created in races:
                key = key_of(user_name)
                if key not in events:
                    continue
                stamp = int(created or 0)
                stake = int(bet or 0)
                gained = int(won or 0)
                if stake:
                    events[key].append((stamp, 6, "bet", -stake, race_bet_note(round_no, bets_json, code, odds)))
                if gained:
                    events[key].append((stamp, 7, "win", gained, race_win_note(round_no, code, odds, bets_json)))
            payload = []
            now = int(time.time())
            for row in accounts:
                if int(row[4] or 0):
                    continue
                key = str(row[0]).lower()
                rows = events.get(key) or []
                known = [stamp for stamp, _order, _kind, _delta, _note in rows if stamp]
                if known:
                    first = min(known)
                    rows = [
                        (first if kind == "start" and not stamp else stamp, order, kind, delta, note)
                        for stamp, order, kind, delta, note in rows
                    ]
                    events[key] = rows
                balance = 0
                for stamp, _order, kind, delta, note in sorted(events.get(key) or []):
                    if not delta:
                        continue
                    balance = max(0, balance + int(delta))
                    payload.append((key, kind, int(delta), balance, str(note or "")[:200], int(stamp or 0)))
                current = max(0, int(row[2] or 0))
                if current != balance:
                    payload.append((key, "adjust", current - balance, current, "对齐当前余额", now))
            if payload:
                cur.executemany(
                    """
                    INSERT INTO coin_ledger (user_name, kind, delta, balance, note, created)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    payload,
                )
        conn.commit()


_ROW_COLUMNS = (
    "name_key", "name", "salt", "pass_hash", "nickname", "avatar", "email", "coins", "stake", "checkin", "created",
    "is_bot", "invited_by", "tron", "blocked", "email_pending", "email_code", "email_expires", "email_sent", "recover_sent",
    "ip",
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
    "ip": "ip",
}


def insert_user(key, user):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(_USER_SQL, _user_row(key, user))
        conn.commit()


def delete_user(name_key):
    name_key = str(name_key or "").strip().lower()
    if not name_key:
        return False
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM account WHERE name_key=%s AND is_bot=0", (name_key,))
            changed = cur.rowcount
            if changed:
                cur.execute("DELETE FROM feedback WHERE player=%s", (name_key,))
                cur.execute("DELETE FROM coin_ledger WHERE user_name=%s", (name_key,))
        conn.commit()
    return changed > 0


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


_DATA_TABLES = {
    "account": {
        "label": "账号",
        "pk": ("name_key",),
        "order": "name_key",
        "hidden": ("salt", "pass_hash", "email_code"),
        "editable": ("nickname", "avatar", "email", "coins", "stake", "checkin", "invited_by", "tron", "blocked", "email_pending"),
        "ints": ("avatar", "coins", "stake", "created", "is_bot", "blocked"),
        "floats": ("email_expires", "email_sent", "recover_sent"),
        "deletable": False,
    },
    "orders": {
        "label": "充值",
        "pk": ("order_no",),
        "order": "created DESC",
        "hidden": (),
        "editable": ("user_name", "yuan", "coins", "channel", "status", "address"),
        "ints": ("yuan", "coins", "created"),
        "floats": (),
        "deletable": True,
    },
    "payouts": {
        "label": "提现",
        "pk": ("payout_id",),
        "order": "created DESC",
        "hidden": (),
        "editable": ("user_name", "coins", "usdt", "address", "status"),
        "ints": ("coins", "created"),
        "floats": (),
        "deletable": True,
    },
    "invites": {
        "label": "邀请",
        "pk": ("id",),
        "order": "id DESC",
        "hidden": (),
        "editable": ("user_name", "host_name", "coins"),
        "ints": ("id", "coins", "created"),
        "floats": (),
        "deletable": True,
    },
    "checkins": {
        "label": "签到",
        "pk": ("id",),
        "order": "id DESC",
        "hidden": (),
        "editable": ("user_name", "day", "coins"),
        "ints": ("id", "coins", "created"),
        "floats": (),
        "deletable": True,
    },
    "recent_races": {
        "label": "最近开奖",
        "pk": ("id",),
        "order": "id DESC",
        "hidden": (),
        "editable": ("code", "odds", "bet", "won"),
        "ints": ("id", "odds", "bet", "won"),
        "floats": (),
        "deletable": True,
    },
    "bet_history": {
        "label": "下注记录",
        "pk": ("id",),
        "order": "id DESC",
        "hidden": (),
        "editable": ("user_name", "round_no", "code", "odds", "bet", "won", "bets_json"),
        "ints": ("id", "round_no", "odds", "bet", "won", "created"),
        "floats": (),
        "deletable": True,
    },
    "coin_ledger": {
        "label": "金币流水",
        "pk": ("id",),
        "order": "id DESC",
        "hidden": (),
        "editable": (),
        "ints": ("id", "delta", "balance", "created"),
        "floats": (),
        "deletable": False,
    },
    "visits": {
        "label": "访问",
        "pk": ("day", "ip"),
        "order": "day DESC",
        "hidden": (),
        "editable": ("hits", "device"),
        "ints": ("hits", "first_at", "last_at"),
        "floats": (),
        "deletable": True,
    },
    "geo_cache": {
        "label": "地区缓存",
        "pk": ("ip",),
        "order": "ip",
        "hidden": (),
        "editable": ("region",),
        "ints": (),
        "floats": (),
        "deletable": True,
    },
}

_DATA_LABELS = {
    "name_key": "账号键", "name": "账号", "nickname": "昵称", "avatar": "头像", "email": "邮箱",
    "coins": "金币", "stake": "注码", "checkin": "签到日", "created": "创建", "is_bot": "机器人",
    "invited_by": "邀请人", "tron": "波场地址", "blocked": "停用", "email_pending": "待绑邮箱",
    "email_expires": "验证到期", "email_sent": "验证发送", "recover_sent": "找回发送",
    "order_no": "单号", "user_name": "用户", "yuan": "金额", "channel": "渠道", "status": "状态",
    "address": "地址", "payout_id": "单号", "usdt": "USDT", "id": "编号", "host_name": "邀请人",
    "day": "日期", "code": "组合", "odds": "赔率", "bet": "下注", "won": "赢得",
    "round_no": "场次", "bets_json": "下注明细", "ip": "IP", "hits": "次数",
    "kind": "类型", "delta": "变化", "balance": "余额", "note": "说明",
    "first_at": "首次", "last_at": "最后", "device": "设备", "region": "地区",
}


def _data_spec(table):
    return _DATA_TABLES.get(str(table or ""))


def _data_columns(cur, table):
    spec = _DATA_TABLES[table]
    cur.execute(f"PRAGMA table_info({table})")
    hidden = set(spec["hidden"])
    return [row[1] for row in cur.fetchall() if row[1] not in hidden]


def _data_value(spec, field, value):
    if field in spec["ints"]:
        number = int(value)
        if field == "coins" and not 0 <= number <= 100_000_000:
            raise ValueError("金币超出范围")
        if field == "blocked" and number not in (0, 1):
            raise ValueError("停用只能填 0 或 1")
        if field == "yuan" and not 0 <= number <= 1_000_000:
            raise ValueError("金额超出范围")
        return number
    if field in spec["floats"]:
        return float(value)
    text = str(value if value is not None else "")
    cap = 1024 if field == "bets_json" else 200
    if len(text) > cap:
        raise ValueError("内容太长")
    return text


def _data_key(spec, key):
    if not isinstance(key, dict):
        raise ValueError("没有选中这一行")
    found = []
    for field in spec["pk"]:
        if field not in key or key[field] in ("", None):
            raise ValueError("没有选中这一行")
        found.append(_data_value(spec, field, key[field]))
    return found


def data_overview():
    ensure()
    size = DB_FILE.stat().st_size if DB_FILE.is_file() else 0
    tables = []
    with connect() as conn:
        with conn.cursor() as cur:
            for name, spec in _DATA_TABLES.items():
                cur.execute(f"SELECT COUNT(*) FROM {name}")
                tables.append({"name": name, "label": spec["label"], "count": int(cur.fetchone()[0])})
        conn.commit()
    return {"file": "data/racing.sqlite", "bytes": size, "tables": tables}


def data_page(table, query="", offset=0, limit=40):
    spec = _data_spec(table)
    if spec is None:
        return None
    try:
        offset = max(0, int(offset))
    except (TypeError, ValueError):
        offset = 0
    limit = 40
    text = str(query or "").strip()[:40]
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            columns = _data_columns(cur, table)
            where = ""
            params = []
            if text:
                where = "WHERE " + " OR ".join(f"CAST({column} AS TEXT) LIKE ?" for column in columns)
                params = [f"%{text}%"] * len(columns)
            cur.execute(f"SELECT COUNT(*) FROM {table} {where}", params)
            total = int(cur.fetchone()[0])
            names = ", ".join(columns)
            cur.execute(
                f"SELECT {names} FROM {table} {where} ORDER BY {spec['order']} LIMIT ? OFFSET ?",
                params + [limit, offset],
            )
            rows = []
            for raw in cur.fetchall():
                item = {}
                for column, value in zip(columns, raw):
                    if column in spec["ints"] and value is not None:
                        value = int(value)
                    elif column in spec["floats"] and value is not None:
                        value = float(value)
                    item[column] = value
                rows.append(item)
        conn.commit()
    return {
        "label": spec["label"],
        "columns": [
            {"name": column, "label": _DATA_LABELS.get(column, column), "editable": column in spec["editable"]}
            for column in columns
        ],
        "pk": list(spec["pk"]),
        "deletable": spec["deletable"],
        "rows": rows,
        "total": total,
        "offset": offset,
        "limit": limit,
    }


def data_save(table, key, values):
    spec = _data_spec(table)
    if spec is None:
        return "没有这张表", {}
    if not isinstance(values, dict):
        return "没有要改的内容", {}
    try:
        chosen = _data_key(spec, key)
        applied = {}
        for field in spec["editable"]:
            if field in values:
                applied[field] = _data_value(spec, field, values[field])
    except ValueError as exc:
        return str(exc), {}
    if not applied:
        return "没有要改的内容", {}
    assignments = ", ".join(f"{field}=?" for field in applied)
    where = " AND ".join(f"{field}=?" for field in spec["pk"])
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE {table} SET {assignments} WHERE {where}",
                list(applied.values()) + chosen,
            )
            changed = cur.rowcount
        conn.commit()
    if changed <= 0:
        return "没有这一行", {}
    return "", applied


def data_delete(table, key):
    spec = _data_spec(table)
    if spec is None:
        return "没有这张表"
    if not spec["deletable"]:
        return "这张表不能在这里删除"
    try:
        chosen = _data_key(spec, key)
    except ValueError as exc:
        return str(exc)
    where = " AND ".join(f"{field}=?" for field in spec["pk"])
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE {where}", chosen)
            changed = cur.rowcount
        conn.commit()
    if changed <= 0:
        return "没有这一行"
    return ""


def backup_bytes():
    ensure()
    source = sqlite3.connect(DB_FILE)
    handle = tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False)
    handle.close()
    copy = sqlite3.connect(handle.name)
    try:
        source.backup(copy)
        copy.close()
        return Path(handle.name).read_bytes()
    finally:
        source.close()
        Path(handle.name).unlink(missing_ok=True)


def recent_for(user_name, limit=10):
    user_name = str(user_name or "").strip().lower()
    if not user_name:
        return []
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT round_no, code, odds, bet, won
                FROM bet_history
                WHERE user_name=%s
                ORDER BY id DESC
                LIMIT %s
                """,
                (user_name, int(limit)),
            )
            rows = [
                {"round": int(row[0]), "code": row[1], "odds": int(row[2]), "bet": int(row[3]), "won": int(row[4])}
                for row in cur.fetchall()
            ]
        conn.commit()
    return rows


def load_odds_weights():
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT odds, tickets FROM odds_weight")
            found = {int(row[0]): int(row[1]) for row in cur.fetchall()}
        conn.commit()
    return found


def save_odds_weights(rows):
    ensure()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM odds_weight")
            if rows:
                cur.executemany(
                    "INSERT INTO odds_weight (odds, tickets) VALUES (%s, %s)",
                    [(int(odds), int(tickets)) for odds, tickets in rows],
                )
        conn.commit()
