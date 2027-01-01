"""Local names and passwords. The race table does not use this."""

import datetime
import hashlib
import secrets
import os
import time
from pathlib import Path

import db
import mail
import pay
import journal
import promotions

DATA = Path(__file__).resolve().parent / "data" / "users.json"
ORDERS = Path(__file__).resolve().parent / "data" / "orders.json"
PAYOUTS = Path(__file__).resolve().parent / "data" / "payouts.json"
START_COINS = 500
CHECKIN_COINS = 100
INVITE_COINS = 200
INVITE_LIMIT = 3
INVITE_FULL = "This code has reached its 3-person limit. Remove it or use another code."

_lock = journal.wallet_lock
_sessions = {}
_live = {}
_kicked = {}
_active_key = ""
_wallet_ready = False
_saved_coins = None


def _load():
    data = db.load_users(DATA)
    return data if isinstance(data, dict) else {}


def _touch(key, user, fields):
    db.update_user_fields(key, user, fields)


def _hash(password, salt):
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000)
    return digest.hex()


def _issue(name):
    token = secrets.token_hex(16)
    key = name.lower()
    old = _live.get(key)
    if old and old != token:
        _sessions.pop(old, None)
        _kicked[old] = key
    _sessions[token] = name
    _live[key] = token
    return token


def _check_name(name):
    if not 3 <= len(name) <= 16 or not name.isalnum():
        return "Use 3 to 16 letters or numbers"
    return ""


def _check_password(password):
    if not 4 <= len(password) <= 32:
        return "Use 4 to 32 characters"
    return ""


def register(name, password, invite="", ip="", promotion=""):
    name = str(name or "").strip()
    password = str(password or "")
    invite = str(invite or "").strip()
    ip = str(ip or "").strip()[:64]
    message = _check_name(name) or _check_password(password)
    if message:
        return message, "", ""
    with _lock, db.atomic():
        users = _load()
        key = name.lower()
        if key in users:
            return "That name is taken", "", ""
        host = users.get(invite.lower()) if invite else None
        if invite and (host is None or invite.lower() == key or host.get("bot")):
            return "That invite code is wrong", "", ""
        if host is not None and _invite_counts(users).get(invite.lower(), 0) >= INVITE_LIMIT:
            return INVITE_FULL, "", ""
        salt = secrets.token_hex(16)
        users[key] = {
            "name": name,
            "salt": salt,
            "hash": _hash(password, salt),
            "nickname": "",
            "avatar": 1,
            "email": "",
            "coins": START_COINS,
            "stake": 5,
            "checkin": "",
            "created": int(time.time()),
            "ip": ip,
        }
        if host is not None:
            _ready(host)
            host_key = invite.lower()
            base = int(host.get("coins", 0))
            host["coins"] = base + INVITE_COINS
            users[key]["invitedBy"] = host["name"]
            _add_invite(users[key]["name"], host["name"])
        db.insert_user(key, users[key])
        db.log_coins(key, "start", START_COINS, START_COINS, "注册赠送")
        if host is not None:
            db.set_coins(host_key, host["coins"])
            db.log_coins(host_key, "invite", INVITE_COINS, host["coins"], users[key]["name"])
        promotions.convert(promotion)
        token = _issue(users[key]["name"])
        return "", token, users[key]["name"]


def login(name, password):
    name = str(name or "").strip()
    password = str(password or "")
    with _lock:
        user = _load().get(name.lower())
        if user is None or user.get("bot") or _hash(password, user["salt"]) != user["hash"]:
            return "Name or password is wrong", "", ""
        if user.get("blocked"):
            return "This account is blocked", "", ""
        token = _issue(user["name"])
        return "", token, user["name"]


def logout(token):
    token = str(token or "")
    with _lock:
        name = _sessions.pop(token, "")
        _kicked.pop(token, None)
        if name and _live.get(name.lower()) == token:
            _live.pop(name.lower(), None)


def who(token):
    with _lock:
        return _sessions.get(str(token or ""), "")


def owner(token):
    with _lock:
        return _key_for(token)


def taken(token):
    with _lock:
        return str(token or "") in _kicked


def _key_for(token):
    name = _sessions.get(str(token or ""), "")
    return name.lower() if name else ""


def _ready(user):
    user.setdefault("nickname", "")
    user.setdefault("avatar", 1)
    user.setdefault("email", "")
    user.setdefault("coins", 1000)
    user.setdefault("stake", 5)
    user.setdefault("checkin", "")
    return user


def _public(user):
    nick = user.get("nickname") or ""
    return {
        "name": user["name"],
        "nickname": nick,
        "avatar": int(user.get("avatar") or 1),
        "email": user.get("email") or "",
        "coins": user.get("coins", 1000),
        "stake": user.get("stake", 5),
        "display": nick or user["name"],
        "code": user["name"],
        "checked": user.get("checkin") == _today(),
        "tron": user.get("tron") or "",
    }


def activate(token):
    with _lock:
        key = _key_for(token)
        if not key:
            return None
        user = _load().get(key)
        if user is None:
            return None
        return _public(_ready(user))


def has_active():
    with _lock:
        return bool(_active_key)


def active_name():
    with _lock:
        return _active_key


def wallet_ready():
    with _lock:
        return _wallet_ready


def active_coins():
    with _lock:
        if not _active_key:
            return 0
        user = _load().get(_active_key)
        if user is None:
            return 0
        return int(_ready(user).get("coins", 1000))


def mark_wallet_ready():
    global _wallet_ready
    with _lock:
        _wallet_ready = True


def save_active_coins(coins):
    global _saved_coins
    coins = int(coins)
    with _lock:
        if not _active_key or coins == _saved_coins:
            return
        db.set_coins(_active_key, coins)
        _saved_coins = coins


def clear_active():
    global _active_key, _wallet_ready, _saved_coins
    with _lock:
        _active_key = ""
        _wallet_ready = False
        _saved_coins = None


def profile(token):
    with _lock:
        key = _key_for(token)
        if not key:
            return None
        user = _load().get(key)
        if user is None:
            return None
        return _public(_ready(user))


def _active_user(token):
    key = _key_for(token)
    if not key:
        return None, None, "Log in again"
    users = _load()
    user = users.get(key)
    if user is None or user.get("blocked"):
        return None, None, "Log in again"
    return users, _ready(user), ""


def _today():
    return datetime.date.today().isoformat()


def checkin(token, live=None):
    global _saved_coins
    with _lock, db.atomic():
        users, user, message = _active_user(token)
        if message:
            return message, None
        if user.get("checkin") == _today():
            return "Already checked in today", None
        base = int(user.get("coins", 0)) if live is None else int(live)
        user["checkin"] = _today()
        user["coins"] = base + CHECKIN_COINS
        _add_checkin(user["name"], user["checkin"])
        _touch(user["name"], user, ("checkin", "coins"))
        db.log_coins(user["name"], "checkin", CHECKIN_COINS, user["coins"], user["checkin"])
        _saved_coins = user["coins"]
        return "", _public(user)


def set_password(token, old, new):
    old = str(old or "")
    new = str(new or "")
    message = _check_password(new)
    if message:
        return message, None
    with _lock:
        users, user, message = _active_user(token)
        if message:
            return message, None
        if _hash(old, user["salt"]) != user["hash"]:
            return "Current password is wrong", None
        salt = secrets.token_hex(16)
        user["salt"] = salt
        user["hash"] = _hash(new, salt)
        _touch(user["name"], user, ("salt", "hash"))
        return "", _public(user)


def set_nickname(token, nickname, avatar=1):
    nickname = str(nickname or "").strip()
    if not 1 <= len(nickname) <= 16 or any(ch.isspace() for ch in nickname):
        return "Use 1 to 16 characters", None
    try:
        avatar = int(avatar)
    except (TypeError, ValueError):
        avatar = 0
    if not 1 <= avatar <= 20:
        return "Pick an avatar", None
    with _lock:
        users, user, message = _active_user(token)
        if message:
            return message, None
        user["nickname"] = nickname
        user["avatar"] = avatar
        _touch(user["name"], user, ("nickname", "avatar"))
        return "", _public(user)


def _email_ok(email):
    email = str(email or "").strip()
    if not 5 <= len(email) <= 80 or email.count("@") != 1 or "." not in email.split("@", 1)[1]:
        return ""
    return email


def send_email_code(token, email):
    email = _email_ok(email)
    if not email:
        return "Enter a real email", None, ""
    with _lock:
        users, user, message = _active_user(token)
        if message:
            return message, None, ""
        if (user.get("email") or "").lower() == email.lower():
            return "This email is already bound", None, ""
        for other in users.values():
            if other is not user and (other.get("email") or "").lower() == email.lower():
                return "That email is already used", None, ""
        sent = float(user.get("email_sent") or 0)
        if time.time() - sent < 60 and user.get("email_pending"):
            return "Wait a minute before sending again", None, ""
        if not mail.configured():
            return "Could not send the email", None, ""
        code = f"{secrets.randbelow(1_000_000):06d}"
        try:
            mail.send_code(email, code, user.get("nickname") or user["name"])
        except Exception:
            return "Could not send the email", None, ""
        user["email_pending"] = email
        user["email_code"] = hashlib.sha256(code.encode("utf-8")).hexdigest()
        user["email_expires"] = time.time() + 600
        user["email_sent"] = time.time()
        _touch(user["name"], user, ("email_pending", "email_code", "email_expires", "email_sent"))
        return "", _public(user), ""


def confirm_email(token, code):
    code = str(code or "").strip()
    if len(code) != 6 or not code.isdigit():
        return "That code is wrong", None
    digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
    with _lock:
        users, user, message = _active_user(token)
        if message:
            return message, None
        pending = user.get("email_pending") or ""
        if not pending or not user.get("email_code"):
            return "Send a code first", None
        if time.time() > float(user.get("email_expires") or 0):
            return "That code expired", None
        if digest != user.get("email_code"):
            return "That code is wrong", None
        for other in users.values():
            if other is not user and (other.get("email") or "").lower() == pending.lower():
                return "That email is already used", None
        user["email"] = pending
        user.pop("email_pending", None)
        user.pop("email_code", None)
        user.pop("email_expires", None)
        _touch(user["name"], user, ("email", "email_pending", "email_code", "email_expires"))
        return "", _public(user)


def _new_password():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(8))


def recover(email):
    email = _email_ok(email)
    if not email:
        return "Enter a real email", None
    with _lock:
        users = _load()
        user = None
        for item in users.values():
            if (item.get("email") or "").lower() == email.lower():
                user = item
                break
        if user is None:
            return "That email is not bound", None
        if time.time() - float(user.get("recover_sent") or 0) < 60:
            return "Wait a minute before sending again", None
        if not mail.configured():
            return "Could not send the email", None
        password = _new_password()
        try:
            mail.send_recover(email, user.get("nickname") or user["name"], user["name"], password)
        except Exception:
            return "Could not send the email", None
        salt = secrets.token_hex(16)
        user["salt"] = salt
        user["hash"] = _hash(password, salt)
        user["recover_sent"] = time.time()
        _touch(user["name"], user, ("salt", "hash", "recover_sent"))
        _drop_sessions(user["name"])
        return "", None


def set_stake(token, stake):
    if type(stake) is not int or not 1 <= stake <= 300:
        return "Bet 1 to 300 coins", None
    with _lock:
        users, user, message = _active_user(token)
        if message:
            return message, None
        user["stake"] = stake
        _touch(user["name"], user, ("stake",))
        return "", _public(user)


def cash(token, action, amount, live=None):
    if action == "deposit":
        return "Pick a pay method", None
    if action == "withdraw":
        return "Enter a Tron address", None
    return "That action is not allowed", None


def _payouts():
    data = db.load_payouts(PAYOUTS)
    return data if isinstance(data, dict) else {}


def _save_payouts(rows):
    db.save_payouts(rows)


def wallet_coins(name, live=None):
    key = str(name or "").strip().lower()
    if not key:
        return 0
    stored = max(0, int(db.coins_of(key)))
    if live is None:
        return stored
    have = max(0, int(live))
    return have if have < stored else stored


def withdraw(token, amount, address, save, live=None):
    global _saved_coins
    try:
        amount = int(amount)
    except (TypeError, ValueError):
        amount = 0
    address = str(address or "").strip()
    if amount <= pay.MIN_WITHDRAW:
        return "More than 10000 coins", None, ""
    if not pay.tron_ok(address):
        return "Enter a Tron address", None, ""
    with _lock, db.atomic():
        users, user, message = _active_user(token)
        if message:
            return message, None, ""
        key = user["name"].lower()
        base = wallet_coins(key, live)
        if base < amount:
            return "Not enough coins", None, ""
        user["coins"] = base - amount
        if save:
            user["tron"] = address
        rows = _payouts()
        rows[f"PO{int(time.time())}{secrets.token_hex(3)}"] = {
            "user": user["name"],
            "coins": amount,
            "usdt": pay.usdt_text(amount),
            "address": address,
            "status": "pending",
            "created": int(time.time()),
        }
        fields = ["coins"]
        if save:
            fields.append("tron")
        _touch(user["name"], user, tuple(fields))
        _save_payouts(rows)
        db.log_coins(key, "withdraw", -amount, user["coins"], pay.usdt_text(amount))
        _saved_coins = user["coins"]
        return "", _public(user), pay.usdt_text(amount)


def _orders():
    data = db.load_orders(ORDERS)
    return data if isinstance(data, dict) else {}


def _save_orders(orders):
    db.save_orders(orders)


def start_deposit(token, yuan, channel):
    try:
        yuan = int(yuan)
    except (TypeError, ValueError):
        yuan = 0
    channel = str(channel or "")
    if yuan not in pay.YUAN_PACKS:
        return "Pick an amount", None, {}
    if channel not in pay.CHANNELS:
        return "Pick a pay method", None, {}
    coins = pay.coins_for(yuan)
    with _lock:
        users, user, message = _active_user(token)
        if message:
            return message, None, {}
        name = user["name"]
    order_no = f"HR{int(time.time())}{secrets.token_hex(3)}"
    extra = {"yuan": yuan, "coins": coins, "channel": channel}
    if channel == "usdt":
        address = pay.usdt_address()
        if not address:
            return "USDT address is not configured", None, {}
        extra.update({"address": address, "network": "TRON", "asset": "USDT"})
    else:
        if not pay.card_configured():
            return "Card payment is not configured", None, {}
        try:
            pay_url, serial = pay.create_card(order_no, yuan * 100, name, f"充值{coins}金币", pay.CHANNELS[channel])
        except Exception:
            return "Could not start payment", None, {}
        extra.update({"payUrl": pay_url, "serial": serial})
    with _lock:
        orders = _orders()
        orders[order_no] = {
            "user": name,
            "yuan": yuan,
            "coins": coins,
            "channel": channel,
            "status": "pending",
            "address": extra.get("address") or "",
            "created": int(time.time()),
        }
        _save_orders(orders)
    return "", None, extra


def fulfill_order(order_no, active_name=""):
    global _saved_coins
    order_no = str(order_no or "")
    with _lock, db.atomic():
        orders = _orders()
        order = orders.get(order_no)
        if not order:
            return False, None, ""
        if order.get("status") == "paid":
            return True, None, ""
        users = _load()
        key = str(order.get("user") or "").lower()
        user = users.get(key)
        if user is None:
            return False, None, ""
        _ready(user)
        base = wallet_coins(key)
        gained = int(order.get("coins") or 0)
        user["coins"] = base + gained
        order["status"] = "paid"
        db.set_coins(key, user["coins"])
        db.log_coins(key, "deposit", gained, user["coins"], str(order.get("channel") or ""))
        _save_orders(orders)
        if key and key == str(active_name or "").lower():
            _saved_coins = user["coins"]
        return True, user["coins"], key


ADMIN_FILE = DATA.parent / "admin.json"
INVITES = DATA.parent / "invites.json"
CHECKINS = DATA.parent / "checkins.json"
_admin_sessions = {}


def _read_list(path):
    if path == CHECKINS:
        rows = db.load_checkins(path)
    else:
        rows = db.load_invites(path)
    return rows if isinstance(rows, list) else []


def _write_list(path, rows):
    if path == CHECKINS:
        db.save_checkins(rows)
    else:
        db.save_invites(rows)


def _add_invite(user, host):
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO invites (user_name, host_name, coins, created) VALUES (?, ?, ?, ?)",
                    (user, host, INVITE_COINS, int(time.time())))


def _add_checkin(user, day):
    rows = _read_list(CHECKINS)
    rows.append({"user": user, "date": day, "coins": CHECKIN_COINS, "time": int(time.time())})
    _write_list(CHECKINS, rows)


def _staff(user, invites):
    return {
        "name": user["name"],
        "nickname": user.get("nickname") or "",
        "email": user.get("email") or "",
        "coins": int(user.get("coins") or 0),
        "tron": user.get("tron") or "",
        "invitedBy": user.get("invitedBy") or "",
        "invites": int(invites),
        "checkin": user.get("checkin") or "",
        "blocked": bool(user.get("blocked")),
        "created": int(user.get("created") or 0),
        "ip": user.get("ip") or "",
    }


def _invite_rows(users):
    # Keep historical rewards even after account deletion. Older accounts
    # sometimes have only invitedBy, so include missing links once.
    rows = _read_list(INVITES)
    seen = {(row["host"].strip().lower(), row["user"].lower()) for row in rows}
    for key, user in users.items():
        host = (user.get("invitedBy") or "").strip()
        if host and (host.lower(), key) not in seen:
            rows.append({"user": user["name"], "host": host, "coins": INVITE_COINS,
                         "time": int(user.get("created") or 0)})
    return rows


def _invite_counts(users):
    counts = {}
    for row in _invite_rows(users):
        host = row["host"].strip().lower()
        counts[host] = counts.get(host, 0) + 1
    return counts


def _drop_sessions(name):
    key = str(name or "").lower()
    dead = [token for token, who in _sessions.items() if str(who).lower() == key]
    for token in dead:
        _sessions.pop(token, None)
        _kicked.pop(token, None)
    if _live.get(key) in dead:
        _live.pop(key, None)


def ensure_admin():
    with _lock:
        return _ensure_admin()


def _ensure_admin():
    record = db.load_admin(ADMIN_FILE)
    if isinstance(record, dict) and record.get("name"):
        return record
    salt = secrets.token_hex(16)
    password = os.environ.get("RACING_INITIAL_ADMIN_PASSWORD") or secrets.token_urlsafe(18)
    if not os.environ.get("RACING_INITIAL_ADMIN_PASSWORD"):
        target = db.DB_FILE.parent / "first-admin.txt"
        with open(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
            out.write(password)
    record = {"name": "admin", "salt": salt, "hash": _hash(password, salt)}
    db.save_admin(record)
    return record


BOT_COINS = 10000
STAKES = (1, 2, 3, 5, 10)
# Account name, then the name shown on the win banner. No numbered house labels.
PEOPLE = (
    ("linxiao", "Lin Xiao"),
    ("zhoukai", "Zhou Kai"),
    ("suwan", "Su Wan"),
    ("helei", "He Lei"),
    ("chenyinuo", "Chen Yinuo"),
    ("wudi", "Wu Di"),
    ("zhaoxin", "Zhao Xin"),
    ("sunhao", "Sun Hao"),
    ("zhengqi", "Zheng Qi"),
    ("majie", "Ma Jie"),
    ("liuyan", "Liu Yan"),
    ("xujing", "Xu Jing"),
    ("gaofei", "Gao Fei"),
    ("dengli", "Deng Li"),
    ("caiwen", "Cai Wen"),
    ("panhao", "Pan Hao"),
    ("fengyu", "Feng Yu"),
    ("luwei", "Lu Wei"),
    ("tangmin", "Tang Min"),
    ("hanxue", "Han Xue"),
    ("caojun", "Cao Jun"),
    ("pengying", "Peng Ying"),
    ("yuanbo", "Yuan Bo"),
    ("jiangnan", "Jiang Nan"),
    ("weiling", "Wei Ling"),
    ("xielei", "Xie Lei"),
    ("songjia", "Song Jia"),
    ("luoyan", "Luo Yan"),
    ("fangyuan", "Fang Yuan"),
    ("shilei", "Shi Lei"),
    ("yaowen", "Yao Wen"),
    ("tanjing", "Tan Jing"),
    ("mengyao", "Meng Yao"),
    ("qinlang", "Qin Lang"),
    ("baijie", "Bai Jie"),
    ("cuitao", "Cui Tao"),
    ("renhui", "Ren Hui"),
    ("duanhao", "Duan Hao"),
    ("xiangyu", "Xiang Yu"),
    ("kangli", "Kang Li"),
    ("shenyan", "Shen Yan"),
    ("peijie", "Pei Jie"),
    ("gongmin", "Gong Min"),
    ("wanqing", "Wan Qing"),
    ("yifan", "Yi Fan"),
    ("chaoran", "Chao Ran"),
    ("wangyutong", "Wang Yutong"),
    ("limuyan", "Li Muyan"),
    ("zhangke", "Zhang Ke"),
    ("yangfan", "Yang Fan"),
    ("miachen", "Mia"),
    ("leozhao", "Leo"),
    ("amyliu", "Amy"),
    ("ninafeng", "Nina"),
    ("ericguo", "Eric"),
    ("lilygao", "Lily"),
    ("tomxu", "Tom"),
    ("sophiwu", "Sophie"),
    ("davidhe", "David"),
    ("akai", "Akai"),
)


def ensure_bots():
    """Create the house players once. Later races keep whatever coins they have left."""
    with _lock, db.atomic():
        users = _load()
        for index, (name, nick) in enumerate(PEOPLE):
            key = name.lower()
            legacy = f"bot{index + 1:02d}"
            stake = STAKES[index % len(STAKES)]
            if legacy in users and users[legacy].get("bot") and key not in users:
                user = users.pop(legacy)
                user["name"] = name
                user["nickname"] = nick
                user["bot"] = True
                user["stake"] = stake
                users[key] = user
                db.move_user(legacy, key, user, ("name", "nickname", "stake", "bot"))
                continue
            if key in users and users[key].get("bot"):
                user = users[key]
                if user.get("nickname") != nick or user.get("name") != name or user.get("stake") != stake:
                    user["name"] = name
                    user["nickname"] = nick
                    user["stake"] = stake
                    db.update_user_fields(key, user, ("name", "nickname", "stake"))
                continue
            if key in users or legacy in users:
                continue
            salt = secrets.token_hex(16)
            users[key] = {
                "name": name,
                "salt": salt,
                "hash": secrets.token_hex(32),  # Bot accounts have no login password.
                "nickname": nick,
                "avatar": (index % 20) + 1,
                "email": "",
                "coins": BOT_COINS,
                "stake": stake,
                "checkin": "",
                "created": int(time.time()),
                "bot": True,
            }
            db.insert_user(key, users[key])


def bot_roster():
    rows = []
    for name, nickname, coins, stake in db.load_bots():
        stake = int(stake or 1)
        if stake not in STAKES:
            stake = 1
        rows.append({
            "name": name,
            "nickname": nickname or name,
            "coins": int(coins or 0),
            "stake": stake,
        })
    return rows


def set_bot_coins(name, coins):
    db.update_bot_coins([(name, coins)])


def set_bot_coins_many(rows):
    db.update_bot_coins(rows)


def admin_login(name, password):
    name = str(name or "").strip()
    password = str(password or "")
    with _lock:
        record = _ensure_admin()
        if name != record.get("name") or _hash(password, record["salt"]) != record["hash"]:
            return "账号或密码不对", ""
        token = secrets.token_hex(16)
        _admin_sessions[token] = record["name"]
        return "", token


def admin_logout(token):
    with _lock:
        _admin_sessions.pop(str(token or ""), None)


def admin_who(token):
    with _lock:
        return _admin_sessions.get(str(token or ""), "")


def admin_set_password(token, old, new):
    old = str(old or "")
    new = str(new or "")
    if not 4 <= len(new) <= 32:
        return "新密码请用 4 到 32 位"
    with _lock:
        if not _admin_sessions.get(str(token or "")):
            return "请重新登录"
        record = _ensure_admin()
        if _hash(old, record["salt"]) != record["hash"]:
            return "原密码不对"
        salt = secrets.token_hex(16)
        record["salt"] = salt
        record["hash"] = _hash(new, salt)
        db.save_admin(record)
        return ""


def remember_coins(coins):
    global _saved_coins
    with _lock:
        _saved_coins = int(coins)


def admin_users():
    with _lock:
        users = _load()
        counts = _invite_counts(users)
        rows = []
        for key, user in users.items():
            if user.get("bot"):
                continue
            row = _staff(user, counts.get(key, 0))
            row["coins"] = wallet_coins(key)
            rows.append(row)
    rows.sort(key=lambda row: (-row["created"], row["name"].lower()))
    return rows


def admin_update_user(name, coins=None, blocked=None, live=None):
    key = str(name or "").strip().lower()
    if coins is not None:
        try:
            coins = int(coins)
        except (TypeError, ValueError):
            return "金币要是整数", None, None, False
        if coins < 0 or coins > 100_000_000:
            return "金币超出范围", None, None, False
    if blocked is not None:
        blocked = bool(blocked)
    with _lock, db.atomic():
        users = _load()
        user = users.get(key)
        if user is None:
            return "没有这个用户", None, None, False
        _ready(user)
        before = wallet_coins(key, live)
        if live is not None and coins is None:
            user["coins"] = int(live)
        changed = None
        if coins is not None:
            user["coins"] = coins
            changed = coins
        kick = False
        if blocked is not None:
            user["blocked"] = blocked
            if blocked:
                _drop_sessions(user["name"])
                kick = True
        fields = []
        if coins is not None or live is not None:
            fields.append("coins")
        if blocked is not None:
            fields.append("blocked")
        if fields:
            _touch(key, user, tuple(fields))
        if coins is not None:
            db.log_coins(key, "admin", int(coins) - before, int(coins), "后台改金币")
        counts = _invite_counts(users)
        row = _staff(user, counts.get(key, 0))
        row["coins"] = wallet_coins(key) if coins is None else int(coins)
        return "", row, changed, kick


def admin_delete_user(name):
    global _active_key, _wallet_ready, _saved_coins
    key = str(name or "").strip().lower()
    if not key:
        return "没有这个用户"
    with _lock:
        users = _load()
        user = users.get(key)
        if user is None or user.get("bot"):
            return "没有这个用户"
        if journal.pending(key):
            return "有未结算注单，暂不能删除"
        if not db.delete_user(key):
            return "没有这个用户"
        _drop_sessions(user["name"])
        if _active_key == key:
            _active_key = ""
            _wallet_ready = False
            _saved_coins = None
    return ""


def admin_orders():
    with _lock:
        orders = _orders()
    rows = []
    for order_no, order in orders.items():
        rows.append({
            "id": order_no,
            "user": order.get("user") or "",
            "yuan": int(order.get("yuan") or 0),
            "coins": int(order.get("coins") or 0),
            "channel": order.get("channel") or "",
            "status": order.get("status") or "pending",
            "created": int(order.get("created") or 0),
        })
    rows.sort(key=lambda row: row["created"], reverse=True)
    return rows


def admin_credit(name, yuan, channel, live=None):
    key = str(name or "").strip().lower()
    try:
        yuan = int(yuan)
    except (TypeError, ValueError):
        yuan = 0
    channel = str(channel or "")
    if yuan <= 0 or yuan > 1_000_000:
        return "金额不对", None
    if channel not in ("alipay", "wechat", "usdt", "manual"):
        return "请选择渠道", None
    coins = yuan * pay.COIN_PER_YUAN
    with _lock, db.atomic():
        users = _load()
        user = users.get(key)
        if user is None:
            return "没有这个用户", None
        _ready(user)
        base = wallet_coins(key, live)
        user["coins"] = base + coins
        db.log_coins(key, "deposit", coins, user["coins"], channel)
        orders = _orders()
        order_no = f"HR{int(time.time())}{secrets.token_hex(3)}"
        orders[order_no] = {
            "user": user["name"],
            "yuan": yuan,
            "coins": coins,
            "channel": channel,
            "status": "paid",
            "address": "",
            "created": int(time.time()),
        }
        db.set_coins(key, user["coins"])
        _save_orders(orders)
        if live is not None:
            global _saved_coins
            _saved_coins = user["coins"]
            return "", user["coins"]
        return "", None


def admin_confirm_order(order_no, active_name=""):
    ok, coins, key = fulfill_order(order_no, active_name)
    if not ok:
        return "没有这笔充值", None, ""
    return "", coins, key


def admin_payouts():
    with _lock:
        rows_in = _payouts()
    rows = []
    for pid, row in rows_in.items():
        name = row.get("user") or ""
        rows.append({
            "id": pid,
            "user": name,
            "coins": int(row.get("coins") or 0),
            "have": wallet_coins(name),
            "usdt": row.get("usdt") or "",
            "address": row.get("address") or "",
            "status": row.get("status") or "pending",
            "created": int(row.get("created") or 0),
        })
    rows.sort(key=lambda row: row["created"], reverse=True)
    return rows


def admin_payout(pid, action, live_name="", live_coins=None):
    action = str(action or "")
    if action not in ("done", "reject"):
        return "这个操作不允许", None
    with _lock, db.atomic():
        global _saved_coins
        rows = _payouts()
        row = rows.get(str(pid or ""))
        if row is None:
            return "没有这笔提现", None
        if row.get("status") != "pending":
            return "这笔已经处理过", None
        sync = None
        if action == "done":
            row["status"] = "paid"
        else:
            users = _load()
            key = str(row.get("user") or "").lower()
            user = users.get(key)
            if user is None:
                return "没有这个用户", None
            _ready(user)
            amount = int(row.get("coins") or 0)
            live = live_coins if key == str(live_name or "").lower() else None
            base = wallet_coins(key, live)
            user["coins"] = base + amount
            row["status"] = "rejected"
            db.set_coins(key, user["coins"])
            db.log_coins(key, "payout_refund", amount, user["coins"], "驳回退回")
            if key == str(live_name or "").lower():
                _saved_coins = user["coins"]
                sync = user["coins"]
        _save_payouts(rows)
        return "", sync


def admin_checkins():
    with _lock:
        rows = list(_read_list(CHECKINS))
        seen = {(str(row.get("user") or "").lower(), row.get("date") or "") for row in rows}
        for user in _load().values():
            day = user.get("checkin") or ""
            if day and (user["name"].lower(), day) not in seen:
                rows.append({"user": user["name"], "date": day, "coins": CHECKIN_COINS, "time": 0})
    rows.sort(key=lambda row: (int(row.get("time") or 0), row.get("date") or ""), reverse=True)
    return rows


def admin_coin_log(name):
    key = str(name or "").strip().lower()
    if not key:
        return None
    with _lock:
        user = _load().get(key)
        if user is None or user.get("bot"):
            return None
        display = user["name"]
    return {
        "name": display,
        "coins": wallet_coins(key),
        "rows": db.coin_log(key),
    }


def save_admin_data(table, key, values):
    fields = {"account": {"invited_by"}, "invites": {"host_name", "user_name"}}
    if not isinstance(values, dict) or not fields.get(str(table), set()).intersection(values):
        return db.data_save(table, key, values)
    # Only reject increases, so pre-existing over-limit records remain editable.
    with _lock, db.atomic(), db.connect() as conn, conn.cursor() as cur:
        before = _invite_counts(_load())
        cur.execute("SAVEPOINT invite_edit")
        message, applied = db.data_save(table, key, values)
        if not message:
            after = _invite_counts(_load())
            if any(n > max(INVITE_LIMIT, before.get(host, 0)) for host, n in after.items()):
                cur.execute("ROLLBACK TO invite_edit")
                message, applied = "每个账号累计最多邀请 3 人", {}
        cur.execute("RELEASE invite_edit")
        return message, applied


def admin_invites():
    with _lock:
        rows = _invite_rows(_load())
    rows.sort(key=lambda row: int(row.get("time") or 0), reverse=True)
    return rows
