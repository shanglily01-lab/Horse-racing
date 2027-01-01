"""Daily visits to the game page. State polls are not visits."""

import ipaddress
import json
import logging
import queue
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
    today = date.today()
    cutoff = today - timedelta(days=KEEP_DAYS - 1)
    db.record_visit(today.isoformat(), ip, int(time.time()), device, cutoff.isoformat(), VISITS)


PAGE_SIZE = 100


def report(day="", page=None):
    today = date.today()
    chosen = str(day or "")
    if not _day_ok(chosen):
        chosen = today.isoformat()
    dates = [(today - timedelta(days=i)).isoformat() for i in range(14)]
    totals, records = db.visit_snapshot(dates[-1], dates[0], chosen, VISITS, GEO)
    pages = max(1, (len(records) + PAGE_SIZE - 1) // PAGE_SIZE)
    try:
        number = min(pages, max(1, int(page or 1)))
    except (ValueError, TypeError, OverflowError):
        number = 1
    start = (number - 1) * PAGE_SIZE
    rows, regions, devices = [], {}, {}
    for index, (ip, count, first, last, device, cached) in enumerate(records):
        place = cached or _uncached(ip)
        name = device or "—"
        regions[place] = regions.get(place, 0) + count
        devices[name] = devices.get(name, 0) + count
        if page is None or start <= index < start + PAGE_SIZE:
            rows.append(dict(ip=ip, region=place, device=name, count=count, first=first, last=last))
    return {
        "today": dates[0], "date": chosen,
        "views": sum(devices.values()), "ips": len(records),
        "days": [dict(date=d, views=totals.get(d, (0, 0))[0], ips=totals.get(d, (0, 0))[1]) for d in dates],
        "regions": [{"name": k, "views": v} for k, v in sorted(regions.items(), key=lambda x: -x[1])],
        "devices": [{"name": k, "views": v} for k, v in sorted(devices.items(), key=lambda x: -x[1])],
        "rows": rows, "page": number, "pages": pages,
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


_jobs = queue.Queue(maxsize=256)
_pending = set()
_retry = {}
_worker = None


def _resolve():
    while True:
        ip = _jobs.get()
        success = False
        try:
            place = _lookup(ip)
            if place:
                db.cache_region(ip, place)
                success = True
        except Exception:
            logging.exception("Could not update region cache")
        finally:
            with _lock:
                _pending.discard(ip)
                if not success:
                    if len(_retry) >= 2048:
                        _retry.pop(next(iter(_retry)))
                    _retry[ip] = time.monotonic() + 600
            _jobs.task_done()
        time.sleep(1.5)


def _schedule(ip):
    global _worker
    with _lock:
        if ip in _pending or _retry.get(ip, 0) > time.monotonic() or _jobs.full():
            return
        _retry.pop(ip, None)
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_resolve, daemon=True, name="visit-geo")
            _worker.start()
        _pending.add(ip)
        _jobs.put_nowait(ip)


def _uncached(ip):
    kind = _kind(ip)
    if kind == "public":
        _schedule(ip)
    return {"local": "本机", "lan": "局域网"}.get(kind, "未知")


def fill_regions(rows):
    ips = {str(row.get("ip") or "").strip() for row in rows}
    cache = db.cached_regions(list(ips), GEO)
    places = {ip: (cache.get(ip) or _uncached(ip)) if ip else "—" for ip in ips}
    for row in rows:
        row["region"] = places[str(row.get("ip") or "").strip()]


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
