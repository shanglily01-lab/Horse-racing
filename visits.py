"""Daily visits to the game page. State polls are not visits."""

import ipaddress
import json
import threading
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import db

ROOT = Path(__file__).resolve().parent
VISITS = ROOT / "data" / "visits.json"
GEO = ROOT / "data" / "geo.json"
KEEP_DAYS = 30
_lock = threading.Lock()


def client_ip(handler):
    peer = ""
    if handler.client_address:
        peer = str(handler.client_address[0] or "")
    if _kind(peer) == "local":
        forwarded = str(handler.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
        if _kind(forwarded) in ("lan", "public"):
            return forwarded
    return peer or "未知"


def device_name(header):
    text = str(header or "").lower()
    if "ipad" in text or "tablet" in text:
        return "平板"
    if "mobile" in text or "iphone" in text or "android" in text:
        return "手机"
    if text:
        return "电脑"
    return "—"


def hit(ip, device):
    ip = str(ip or "未知")[:64]
    day = date.today().isoformat()
    now = int(time.time())
    with _lock:
        book = _load(VISITS, {})
        days = book.setdefault("days", {})
        bucket = days.setdefault(day, {})
        row = bucket.get(ip) or {"count": 0, "first": now, "device": device or "—"}
        row["count"] = int(row.get("count") or 0) + 1
        row["last"] = now
        row["first"] = int(row.get("first") or now)
        if device:
            row["device"] = device
        bucket[ip] = row
        _trim(days)
        _save(VISITS, book)


def report(day=""):
    today = date.today().isoformat()
    chosen = str(day or "")
    if not _day_ok(chosen):
        chosen = today
    with _lock:
        days = dict((_load(VISITS, {}).get("days") or {}))
    summary = []
    for offset in range(14):
        key = (date.today() - timedelta(days=offset)).isoformat()
        bucket = days.get(key) or {}
        views = sum(int(item.get("count") or 0) for item in bucket.values())
        summary.append({"date": key, "views": views, "ips": len(bucket)})
    bucket = days.get(chosen) or {}
    rows = []
    regions = {}
    devices = {}
    for ip, item in bucket.items():
        place = _region(ip)
        count = int(item.get("count") or 0)
        name = item.get("device") or "—"
        rows.append({
            "ip": ip,
            "region": place,
            "device": name,
            "count": count,
            "first": int(item.get("first") or 0),
            "last": int(item.get("last") or 0),
        })
        regions[place] = regions.get(place, 0) + count
        devices[name] = devices.get(name, 0) + count
    rows.sort(key=lambda item: (-item["last"], -item["first"], item["ip"]))
    return {
        "today": today,
        "date": chosen,
        "views": sum(item["count"] for item in rows),
        "ips": len(rows),
        "days": summary,
        "regions": [{"name": name, "views": views} for name, views in sorted(regions.items(), key=lambda item: -item[1])],
        "devices": [{"name": name, "views": views} for name, views in sorted(devices.items(), key=lambda item: -item[1])],
        "rows": rows,
    }


def _kind(ip):
    try:
        addr = ipaddress.ip_address(str(ip or "").strip())
    except ValueError:
        return "bad"
    if addr.is_loopback:
        return "local"
    if addr.is_private or addr.is_link_local or addr.is_reserved:
        return "lan"
    return "public"


def region_of(ip):
    ip = str(ip or "").strip()
    if not ip:
        return "—"
    return _region(ip)


def _region(ip):
    kind = _kind(ip)
    if kind == "local":
        return "本机"
    if kind == "lan":
        return "局域网"
    if kind != "public":
        return "未知"
    with _lock:
        cache = _load(GEO, {})
        saved = cache.get(ip)
    if isinstance(saved, str) and saved:
        return saved
    place = _lookup(ip)
    if place:
        with _lock:
            cache = _load(GEO, {})
            cache[ip] = place
            _save(GEO, cache)
        return place
    return "未知"


def _lookup(ip):
    url = f"http://ip-api.com/json/{ip}?lang=zh-CN&fields=status,country,regionName,city"
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception:
        return ""
    if payload.get("status") != "success":
        return ""
    parts = [payload.get("country") or "", payload.get("regionName") or "", payload.get("city") or ""]
    return " ".join(part for part in parts if part)[:80]


def _day_ok(value):
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _trim(days):
    cutoff = (date.today() - timedelta(days=KEEP_DAYS - 1)).isoformat()
    for key in list(days):
        if key < cutoff:
            days.pop(key, None)


def _load(path, fallback):
    try:
        if path == VISITS:
            return db.load_visits(path)
        return db.load_geo(path)
    except (OSError, ValueError, RuntimeError):
        return json.loads(json.dumps(fallback))


def _save(path, payload):
    if path == VISITS:
        db.save_visits(payload)
    else:
        db.save_geo(payload)
