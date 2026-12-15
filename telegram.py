"""Post a finished race to Telegram: the finish picture, who won, and how much."""

import html
import json
import os
import threading
import urllib.request
from pathlib import Path

import db

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
PHOTO = ROOT / "assets" / "races"
KEYS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")

_sent = set()
_inflight = set()
_sent_lock = threading.Lock()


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
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))


def announce(table_id, round_no, code, odds, winners, bots=None):
    """winners is a list of (account key, coins won). bots is (name, coins won)."""
    bots = list(bots or [])
    if not configured() or not (winners or bots):
        return
    code = str(code or "")
    parts = code.split("-")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        return
    shot = PHOTO / f"{code}-end.png"
    if not shot.is_file():
        return
    try:
        table_id = int(table_id)
        round_no = int(round_no)
        odds = int(odds)
    except (TypeError, ValueError):
        return
    players = _named(winners, lookup=True)
    crowd = _named(bots, lookup=False)
    if not players and not crowd:
        return
    mark = (table_id, round_no)
    with _sent_lock:
        if mark in _sent or mark in _inflight:
            return
        _inflight.add(mark)
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat = os.environ["TELEGRAM_CHAT_ID"]
    caption = _caption(table_id, round_no, code, odds, players, crowd)
    photo = shot.read_bytes()
    threading.Thread(
        target=_send,
        args=(token, chat, photo, shot.name, caption, mark),
        daemon=True,
    ).start()


def _named(rows, lookup):
    named = []
    for key, won in rows:
        try:
            won = int(won)
        except (TypeError, ValueError):
            continue
        if won <= 0:
            continue
        if lookup:
            name = db.display_name(key) or str(key)
        else:
            name = str(key or "").strip()
        if name:
            named.append((name, won))
    named.sort(key=lambda row: row[1], reverse=True)
    return named


# Same prize bands as the scrolling win banner.
CHEERS = (
    (5000, ("👑💎🏆", "💎👑✨", "🏆💎👑")),
    (2000, ("✨🏆🎉", "🔥✨🏆", "🎉👑✨")),
    (1000, ("👑💎✨", "👑🏆💰", "💎👑🎉")),
    (700, ("💐🎁🌹", "🎀🌹🎁", "🎁🌸🎊")),
    (400, ("🏆🥇✨", "🏅🏆✨", "🥇🏆🎉")),
    (200, ("💰💵✨", "💵💰🎉", "💰✨🎁")),
    (100, ("🎉🎈🎁", "🎊🎁✨", "🎈🎉🎊")),
    (50, ("🌸🌷🌺", "🌼💐🌸", "🌺🌷🌼")),
    (20, ("🍬🎀🎉", "🍭🎉🎀", "🎊🍬✨")),
    (0, ("👏🙌", "👍🎵", "🙌👏")),
)


def _cheer(won, index):
    for minimum, sets in CHEERS:
        if won >= minimum:
            return sets[index % len(sets)]
    return CHEERS[-1][1][0]


def _caption(table_id, round_no, code, odds, players, bots):
    lines = [
        f"<b>Race {round_no}</b> · Table {table_id}",
        f"Result <b>{html.escape(str(code))}</b> · Odds <b>{odds}</b>",
        "",
    ]
    rows = list(players) + list(bots)
    rows.sort(key=lambda row: row[1], reverse=True)
    for index, (name, won) in enumerate(rows):
        lines.append(f"{_cheer(won, index)} <b>{html.escape(name)}</b> won <b>{won}</b>")
    text = "\n".join(lines)
    if len(text) > 1000:
        text = text[:1000].rsplit("\n", 1)[0] + "\n…"
    return text


def _send(token, chat, photo, filename, caption, mark):
    boundary = "----horse-racing-telegram"
    body = b"".join((
        f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'.encode(),
        f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n'.encode(),
        caption.encode("utf-8"),
        b"\r\n",
        f'--{boundary}\r\nContent-Disposition: form-data; name="parse_mode"\r\n\r\nHTML\r\n'.encode(),
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{filename}"\r\n'
            f"Content-Type: image/png\r\n\r\n"
        ).encode(),
        photo,
        f"\r\n--{boundary}--\r\n".encode(),
    ))
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    request = urllib.request.Request(url, data=body, method="POST")
    request.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    ok = False
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        ok = bool(payload.get("ok"))
        if not ok:
            print("telegram push failed", flush=True)
    except Exception as error:
        print("telegram push failed:", str(error).replace(token, "***"), flush=True)
    with _sent_lock:
        _inflight.discard(mark)
        if ok:
            _sent.add(mark)
