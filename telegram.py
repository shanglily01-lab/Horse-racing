"""Post a finished race to Telegram: the finish picture, who won, and how much."""

import html
import http.client
import json
import logging
import os
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import db

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
PHOTO = ROOT / "assets" / "races"
KEYS = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
SITE = "https://jphorseracing.xyz/"
APP = "https://t.me/jphorsebot/jphorseracing"
GROUP = "https://t.me/horseracingdis"
CAPTION_LIMIT = 1024
MESSAGE_LIMIT = 4096


def _note(text):
    print(text, flush=True)


def _clean(value):
    return str(value or "").strip().strip('"').strip("'").strip()


def _load_env():
    for key in KEYS:
        if key in os.environ:
            os.environ[key] = _clean(os.environ.get(key))
    if not ENV_FILE.exists():
        return
    try:
        text = ENV_FILE.read_text(encoding="utf-8-sig")
    except OSError as error:
        _note(f"telegram: 读不到 {ENV_FILE}（{error}）")
        return
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().lstrip("\ufeff")
        if key not in KEYS or _clean(os.environ.get(key)):
            continue
        value = _clean(value)
        if value:
            os.environ[key] = value


def configured():
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))


def configure():
    _load_env()
    if not configured():
        _note("telegram: missing token or chat ID, announcements disabled")
    return configured()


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


def _footer():
    return (
        f'\n\n▶ <a href="{SITE}">jphorseracing.xyz</a>'
        f'\n▶ <a href="{APP}">t.me/jphorsebot/jphorseracing</a>'
        f'\n▶ Join the discussion <a href="{GROUP}">@horseracingdis</a>'
    )


def _play_button():
    return json.dumps({
        "inline_keyboard": [
            [{"text": "▶ Play now", "url": SITE}],
            [{"text": "▶ Open in Telegram", "url": APP}],
            [{"text": "▶ Join discussion @horseracingdis", "url": GROUP}],
        ],
    })


def _pages(table_id, round_no, code, odds, winners):
    # Existing queued pages use a flat list. Preserve their page boundaries on upgrade.
    simulated = winners.get("simulated", []) if isinstance(winners, dict) else []
    players = winners["players"] if isinstance(winners, dict) else winners
    winners = players + sorted(simulated, key=lambda row: -row[1])
    title = f"<b>Race {round_no}</b> · Table {table_id}"
    result = f"Result <b>{html.escape(str(code))}</b> · Odds <b>{odds}</b>"
    page = title + "\n" + result + "\n"
    footer = _footer()
    pages = []
    for index, (name, won) in enumerate(winners):
        name = " ".join(str(name or "").split())[:64] or "Player"
        line = f"\n{_cheer(won, index)} <b>{html.escape(name)}</b> won <b>{won}</b>"
        limit = MESSAGE_LIMIT if pages else CAPTION_LIMIT
        heading = "\n<b>Simulation</b>" if index == len(players) else ""
        if len((page + heading + line + footer).encode("utf-16-le")) > limit * 2:
            pages.append(page.rstrip() + footer)
            page = f"{title} · Winners ({len(pages) + 1})\n"
            footer = ""
            if index >= len(players):
                heading = "\n<b>Simulation</b>"
        page += heading + line
    pages.append(page.rstrip() + footer)
    return pages


class _IPv4Connection(http.client.HTTPSConnection):
    def connect(self):
        host = self.host
        port = self.port
        if host.count(":") == 1 and not host.startswith("["):
            host, _, extra = host.rpartition(":")
            port = int(extra)
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        if not infos:
            raise OSError(f"no IPv4 address for {host}")
        sock = socket.create_connection(infos[0][4], self.timeout)
        context = self._context or ssl.create_default_context()
        self.sock = context.wrap_socket(sock, server_hostname=host)


class _IPv4Handler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_IPv4Connection, req, context=ssl.create_default_context())


def _open(request, timeout):
    return urllib.request.build_opener(_IPv4Handler).open(request, timeout=timeout)


def _scrub(text, token):
    return str(text).replace(token, "***")


def _call(token, method, fields=None):
    url = f"https://api.telegram.org/bot{token}/{method}"
    query = urllib.parse.urlencode(fields or {})
    if query:
        url = f"{url}?{query}"
    request = urllib.request.Request(url, method="GET")
    try:
        with _open(request, 20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", "replace")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise RuntimeError(_scrub(raw[:300], token)) from None


def _desc(payload):
    if isinstance(payload, dict):
        return str(payload.get("description") or payload)
    return str(payload)


def _photo_request(token, chat, photo, filename, caption, markup):
    boundary = "----horse-racing-telegram"
    body = b"".join((
        f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'.encode(),
        f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n'.encode(),
        caption.encode("utf-8"),
        b"\r\n",
        f'--{boundary}\r\nContent-Disposition: form-data; name="parse_mode"\r\n\r\nHTML\r\n'.encode(),
        f'--{boundary}\r\nContent-Disposition: form-data; name="reply_markup"\r\n\r\n'.encode(),
        markup.encode("utf-8"),
        b"\r\n",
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
    return request


def _post(text, shot):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat = os.environ["TELEGRAM_CHAT_ID"]
    photo = None
    if shot:
        try:
            photo = shot.read_bytes()
        except OSError:
            logging.warning("telegram: missing photo %s, sending text", shot.name)
    if photo:
        request = _photo_request(token, chat, photo, shot.name, text, _play_button())
    else:
        data = urllib.parse.urlencode(dict(chat_id=chat, text=text, parse_mode="HTML",
                                          reply_markup=_play_button())).encode()
        request = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    try:
        with _open(request, 20) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        return json.loads(error.read())


def _deliver_one():
    # Single worker. Never hold the wallet lock or a DB transaction across HTTP.
    now = int(time.time())
    with db.connect() as conn:
        row = conn._raw.execute("""SELECT q.race,r.room,r.code,r.odds,q.winners,q.page,q.attempts
            FROM telegram_outbox q JOIN races r ON r.id=q.race
            WHERE r.status='settled' AND q.due<=? ORDER BY q.race LIMIT 1""", (now,)).fetchone()
    if not row:
        return 1
    race, room, code, odds, winners, page, attempts = row
    snapshot = json.loads(winners)
    pages = _pages(room, race, code, odds, snapshot)
    shot = PHOTO / f"{code}-end.png" if page == 0 else None
    try:
        result = _post(pages[page], shot)
        if shot and result.get("error_code") == 400:
            result = _post(pages[page], None)
    except Exception as error:
        result = {"description": _scrub(error, os.environ["TELEGRAM_BOT_TOKEN"])}
    pause = 3.2
    with db.connect() as conn:
        sql = conn._raw.execute
        if result.get("ok"):
            if page + 1 == len(pages):
                sql("DELETE FROM telegram_outbox WHERE race=?", (race,))
            else:
                sql("UPDATE telegram_outbox SET page=page+1,attempts=0,due=0 WHERE race=?", (race,))
        else:
            retry = int((result.get("parameters") or {}).get("retry_after", 0))
            delay = max(retry, min(300, 5 * 2 ** min(attempts, 6)))
            pause = max(pause, retry)
            sql("UPDATE telegram_outbox SET attempts=attempts+1,due=? WHERE race=?",
                (int(time.time()) + delay, race))
            logging.warning("telegram: race %s page %s retry in %ss: %s",
                            race, page + 1, delay, _scrub(_desc(result), os.environ["TELEGRAM_BOT_TOKEN"]))
    if result.get("ok") and page + 1 == len(pages):
        players = snapshot["players"] if isinstance(snapshot, dict) else snapshot
        simulated = snapshot.get("simulated", []) if isinstance(snapshot, dict) else []
        _note(f"telegram: sent race={race} players={len(players)} simulated={len(simulated)} pages={len(pages)}")
    return pause


def _probe():
    try:
        if not configured():
            _note(f"telegram: 没读到 TELEGRAM_BOT_TOKEN 或 TELEGRAM_CHAT_ID，文件是 {ENV_FILE}")
            return
        token = os.environ["TELEGRAM_BOT_TOKEN"]
        chat = os.environ["TELEGRAM_CHAT_ID"]
        me = _call(token, "getMe")
        if not me.get("ok"):
            _note("telegram: token 无效 " + _scrub(_desc(me), token))
            return
        info = _call(token, "getChat", {"chat_id": chat})
        if not info.get("ok"):
            _note("telegram: 这个聊天收不到消息 " + _scrub(_desc(info), token) + "。私聊要先给机器人发一句话；群要把机器人拉进去，CHAT_ID 一般是 -100 开头")
            return
        result = info.get("result") or {}
        title = result.get("title") or result.get("username") or result.get("first_name") or chat
        _note(f"telegram: 已连上 {title}")
    except Exception as error:
        token = os.environ.get("TELEGRAM_BOT_TOKEN") or ""
        _note("telegram: 连不上 api.telegram.org " + _scrub(error, token))


def deliver():
    threading.Thread(target=_probe, daemon=True).start()
    while True:
        try:
            time.sleep(_deliver_one())
        except Exception:
            logging.exception("telegram: delivery worker error")
            time.sleep(5)
