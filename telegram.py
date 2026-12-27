"""Post a finished race to Telegram: the finish picture, who won, and how much."""

import html
import http.client
import json
import os
import re
import socket
import ssl
import threading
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
CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")

_sent = set()
_inflight = set()
_sent_lock = threading.Lock()


def _note(text):
    with _sent_lock:
        if text in _sent:
            return
        _sent.add(text)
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


def announce(table_id, round_no, code, odds, winners, bots=None):
    """winners is a list of (account key, coins won). bots is (name, coins won)."""
    bots = list(bots or [])
    _load_env()
    if not configured():
        _note(f"telegram: 没读到 TELEGRAM_BOT_TOKEN 或 TELEGRAM_CHAT_ID，文件是 {ENV_FILE}")
        return
    code = str(code or "")
    parts = code.split("-")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        _note(f"telegram: 赛果编号无法推送 {code}")
        return
    shot = PHOTO / f"{code}-end.png"
    if not shot.is_file():
        _note(f"telegram: 缺少结算图 {shot}")
        return
    try:
        table_id = int(table_id)
        round_no = int(round_no)
        odds = int(odds)
    except (TypeError, ValueError):
        return
    players = _named(winners, lookup=True)
    crowd = _named(bots, lookup=False)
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
        args=(token, chat, photo, shot.name, caption, _play_button(), mark),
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
            name = _plain_name(db.display_name(key), key)
        else:
            name = _plain_name(key)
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


def _plain_name(name, fallback=""):
    for value in (name, fallback, "Player"):
        text = str(value or "").strip()
        if text and not CJK.search(text):
            return text
    return "Player"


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


def _caption(table_id, round_no, code, odds, players, bots):
    lines = [
        f"<b>Race {round_no}</b> · Table {table_id}",
        f"Result <b>{html.escape(str(code))}</b> · Odds <b>{odds}</b>",
    ]
    rows = [(_plain_name(name), won) for name, won in players]
    rows.extend(("[BOT] " + _plain_name(name), won) for name, won in bots)
    rows.sort(key=lambda row: row[1], reverse=True)
    if rows:
        lines.append("")
    for index, (name, won) in enumerate(rows):
        lines.append(f"{_cheer(won, index)} <b>{html.escape(name)}</b> won <b>{won}</b>")
    footer = _footer()
    text = "\n".join(lines).rstrip()
    room = CAPTION_LIMIT - len(footer)
    if len(text) > room:
        text = text[:room].rsplit("\n", 1)[0].rstrip() + "\n…"
    caption = text + footer
    if CJK.search(caption):
        caption = CJK.sub("", caption)
    return caption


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


def _send(token, chat, photo, filename, caption, markup, mark):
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
    ok = False
    try:
        with _open(request, 20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        ok = bool(payload.get("ok"))
        if not ok:
            _note("telegram: 推送被拒绝 " + _scrub(_desc(payload), token))
    except Exception as error:
        _note("telegram: 推送失败 " + _scrub(error, token))
    with _sent_lock:
        _inflight.discard(mark)
        if ok:
            _sent.add(mark)


def _probe():
    try:
        _load_env()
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


threading.Thread(target=_probe, daemon=True).start()
