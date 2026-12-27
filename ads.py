"""Banner ads. Files live in data/ads so a git pull does not remove them."""

import base64
import re
import secrets
import threading
import time
from pathlib import Path

import db

ROOT = Path(__file__).resolve().parent
ADS_DIR = ROOT / "data" / "ads"

# slot: width, height, still-image bytes, gif bytes
SLOTS = {
    "main": (1120, 108, 150_000, 800_000),
    "foot": (1120, 88, 150_000, 800_000),
    "sheet": (720, 80, 150_000, 500_000),
    "mobile_main": (720, 120, 150_000, 800_000),
    "mobile_foot": (720, 100, 150_000, 800_000),
    "mobile_sheet": (640, 96, 150_000, 500_000),
}
_ID = re.compile(r"[a-f0-9]{16}")
_FILE = re.compile(r"[a-f0-9]{16}\.(gif|png|jpg)")
_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
_COLUMNS = "id, slot, href, sort_no, enabled, ext, created, views, clicks"
_seen = {}
_seen_lock = threading.Lock()


def public():
    # Missing mobile key inherits desktop. An explicitly disabled slot stays empty.
    grouped = {slot: [] for slot in SLOTS if not slot.startswith("mobile_")}
    for row in _rows(""):
        if row[1] not in SLOTS:
            continue
        grouped.setdefault(row[1], [])
        if not row[4]:
            continue
        item = _public_item(row)
        if item:
            grouped[row[1]].append(item)
    return grouped


def record(ad_id, kind, ip):
    kind = "clicks" if str(kind or "") == "click" else "views" if str(kind or "") == "view" else ""
    ad_id = str(ad_id or "").strip().lower()
    if not kind or not _ID.fullmatch(ad_id):
        return
    stamp = time.monotonic()
    key = (str(ip or "")[:64], ad_id, kind)
    with _seen_lock:
        if stamp - _seen.get(key, 0) < 1:
            return
        _seen[key] = stamp
        if len(_seen) > 4000:
            cutoff = stamp - 30
            for old in [item for item, seen in _seen.items() if seen < cutoff]:
                _seen.pop(old, None)
    db.ensure()
    with db.connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE ads SET {kind}={kind}+1 WHERE id=%s AND enabled=1", (ad_id,))


def admin_rows():
    rows = []
    for row in _rows(""):
        item = _admin_item(row)
        if item:
            rows.append(item)
    return rows


def open_file(name):
    if not _FILE.fullmatch(str(name or "")):
        return None
    path = (ADS_DIR / name).resolve()
    if path.parent != ADS_DIR.resolve() or not path.is_file():
        return None
    return path


def mime(suffix):
    return {"gif": "image/gif", "png": "image/png", "jpg": "image/jpeg"}.get(suffix.lstrip(".").lower(), "application/octet-stream")


def save(slot, href, sort, enabled, image, ad_id=""):
    db.ensure()
    slot = str(slot or "")
    if slot not in SLOTS:
        return "请选择广告位置", None
    link = _href(href)
    if link is None:
        return "链接需要以 http:// 或 https:// 开头", None
    try:
        order = int(sort if sort not in (None, "") else 0)
    except (TypeError, ValueError):
        return "排序要填数字", None
    if order < 0 or order > 9999:
        return "排序要在 0 到 9999", None
    on = 1 if enabled in (True, 1, "1", "true", "on") else 0
    ad_id = str(ad_id or "").strip().lower()
    if ad_id and not _ID.fullmatch(ad_id):
        return "没有这条广告", None
    raw = None
    kind = ""
    if image:
        raw, kind = _decode(image)
        if raw is None:
            return "只接受 JPG、PNG、GIF", None
        message = _check(raw, kind, slot)
        if message:
            return message, None
    ADS_DIR.mkdir(parents=True, exist_ok=True)
    with db.connect() as conn:
        with conn.cursor() as cur:
            existing = None
            if ad_id:
                cur.execute("SELECT id, ext FROM ads WHERE id=%s", (ad_id,))
                existing = cur.fetchone()
                if existing is None:
                    return "没有这条广告", None
            ext = existing[1] if existing else ""
            if raw is None:
                if existing is None:
                    return "请上传图片", None
                path = ADS_DIR / f"{ad_id}.{ext}"
                if not path.is_file():
                    return "图片文件丢了，请重新上传", None
                stored = path.read_bytes()
                message = _check(stored, ext, slot)
                if message:
                    return "换位置要重新上传对应尺寸的图", None
            else:
                ext = kind
            new_id = ad_id or secrets.token_hex(8)
            if raw is not None:
                _write(new_id, ext, raw)
                if existing and existing[1] != ext:
                    old = ADS_DIR / f"{new_id}.{existing[1]}"
                    if old.is_file():
                        old.unlink()
            if existing:
                cur.execute(
                    "UPDATE ads SET slot=%s, href=%s, sort_no=%s, enabled=%s, ext=%s WHERE id=%s",
                    (slot, link, order, on, ext, new_id),
                )
            else:
                cur.execute(
                    "INSERT INTO ads (id, slot, href, sort_no, enabled, ext, created) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (new_id, slot, link, order, on, ext, int(time.time())),
                )
            cur.execute(f"SELECT {_COLUMNS} FROM ads WHERE id=%s", (new_id,))
            row = cur.fetchone()
    return "", _admin_item(row)


def delete(ad_id):
    db.ensure()
    ad_id = str(ad_id or "").strip().lower()
    if not _ID.fullmatch(ad_id):
        return "没有这条广告"
    with db.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT ext FROM ads WHERE id=%s", (ad_id,))
            row = cur.fetchone()
            if row is None:
                return "没有这条广告"
            cur.execute("DELETE FROM ads WHERE id=%s", (ad_id,))
    path = ADS_DIR / f"{ad_id}.{row[0]}"
    if path.is_file():
        path.unlink()
    return ""


def _rows(where):
    db.ensure()
    with db.connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT {_COLUMNS} FROM ads "
                + where
                + " ORDER BY sort_no ASC, created ASC"
            )
            return cur.fetchall()


def _public_item(row):
    path = ADS_DIR / f"{row[0]}.{row[5]}"
    if row[1] not in SLOTS or not path.is_file():
        return None
    width, height = SLOTS[row[1]][:2]
    return {"id": row[0], "src": f"/ads/{row[0]}.{row[5]}", "href": _href(row[2]) or "",
            "width": width, "height": height}


def _admin_item(row):
    if row is None or row[1] not in SLOTS:
        return None
    path = ADS_DIR / f"{row[0]}.{row[5]}"
    size = path.stat().st_size if path.is_file() else 0
    return {
        "id": row[0],
        "slot": row[1],
        "href": row[2],
        "sort": row[3],
        "enabled": bool(row[4]),
        "ext": row[5],
        "src": f"/ads/{row[0]}.{row[5]}",
        "bytes": size,
        "created": row[6],
        "views": int(row[7] or 0),
        "clicks": int(row[8] or 0),
    }


def _href(value):
    text = str(value or "").strip()
    if not text:
        return ""
    if len(text) > 300 or any(ch.isspace() for ch in text):
        return None
    if text.startswith("https://") or text.startswith("http://"):
        return text
    return None


def _decode(image):
    text = str(image or "").strip()
    if text.startswith("data:"):
        parts = text.split(",", 1)
        if len(parts) != 2 or ";base64" not in parts[0]:
            return None, ""
        text = parts[1]
    try:
        raw = base64.b64decode(text, validate=True)
    except (ValueError, TypeError):
        return None, ""
    kind = _kind(raw)
    if not kind:
        return None, ""
    return raw, kind


def _check(raw, kind, slot):
    width, height, still_max, gif_max = SLOTS[slot]
    limit = gif_max if kind == "gif" else still_max
    if len(raw) > limit:
        return f"{'GIF' if kind == 'gif' else '图片'}不能超过 {limit // 1000}KB"
    found = _dimensions(raw, kind)
    if found != (width, height):
        return f"尺寸必须是 {width}×{height}"
    return ""


def _kind(raw):
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "gif"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    return ""


def _dimensions(raw, kind):
    if kind == "png":
        if len(raw) < 24 or raw[12:16] != b"IHDR":
            return None
        return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
    if kind == "gif":
        if len(raw) < 10:
            return None
        return int.from_bytes(raw[6:8], "little"), int.from_bytes(raw[8:10], "little")
    if kind == "jpg":
        return _jpg_size(raw)
    return None


def _jpg_size(raw):
    index = 2
    size = len(raw)
    while index + 3 < size:
        if raw[index] != 0xFF:
            index += 1
            continue
        while index < size and raw[index] == 0xFF:
            index += 1
        if index >= size:
            return None
        marker = raw[index]
        index += 1
        if marker in (0xD8, 0xD9) or marker == 0x01 or 0xD0 <= marker <= 0xD7:
            continue
        if index + 1 >= size:
            return None
        segment = int.from_bytes(raw[index:index + 2], "big")
        if segment < 2 or index + segment > size:
            return None
        if marker in _SOF and segment >= 7:
            height = int.from_bytes(raw[index + 3:index + 5], "big")
            width = int.from_bytes(raw[index + 5:index + 7], "big")
            return width, height
        index += segment
    return None


def _write(ad_id, ext, raw):
    path = ADS_DIR / f"{ad_id}.{ext}"
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(raw)
    temp.replace(path)
