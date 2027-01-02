"""Daily visits to the game page. State polls are not visits."""

import ipaddress
import logging
import mmap
import struct
import time
from functools import lru_cache
from datetime import date, timedelta
from pathlib import Path

import db

ROOT = Path(__file__).resolve().parent
VISITS = ROOT / "data" / "visits.json"
GEO = ROOT / "data" / "geo.json"
KEEP_DAYS = 30
GEO_DIR = ROOT / "geoip"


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
        place = _region(ip, cached)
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


def _address(ip):
    text = str(ip or "").strip()
    if text.startswith("[") and "]" in text:  # [IPv6]:port
        host, suffix = text[1:].split("]", 1)
        if suffix and not (suffix.startswith(":") and suffix[1:].isdigit()):
            return None
        text = host
    elif text.count(":") == 1 and text.rsplit(":", 1)[1].isdigit():
        text = text.split(":", 1)[0]
    try:
        addr = ipaddress.ip_address(text)
    except ValueError:
        return None
    return getattr(addr, "ipv4_mapped", None) or addr


def _kind(ip):
    return _address_kind(_address(ip))


def _address_kind(addr):
    if addr is None or addr.is_unspecified or addr.is_multicast:
        return "bad"
    if addr.is_loopback:
        return "local"
    if not addr.is_global or addr.is_reserved:
        return "lan"
    return "public"


@lru_cache(maxsize=2)
def _database(version):
    # Share read-only pages between requests; never seek a shared file handle.
    try:
        with (GEO_DIR / f"ip2region_v{version}.xdb").open("rb") as source:
            data = mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ)
        if len(data) >= 256 + 65536 * 8:
            fmt, first, last, family, ptr = struct.unpack_from("<H6xIIHH", data)
            if (fmt == 3 and family == version and ptr == 4
                    and 256 + 65536 * 8 <= first <= last
                    and last + (14 if version == 4 else 38) == len(data)):
                return data
        data.close()
        logging.error("Invalid IPv%s region database", version)
    except (OSError, ValueError):
        logging.exception("Cannot open IPv%s region database", version)
    return None


def _lookup(addr):
    data = _database(addr.version)
    if data is None:
        return "地区库不可用"
    key = addr.packed
    size = len(key)
    stride = size * 2 + 6
    # XDB v3 indexes the first 16 address bits. IPv4 endpoints are
    # little-endian, IPv6 endpoints are stored in network order.
    bucket = int.from_bytes(key[:2], "big")
    low, high = struct.unpack_from("<II", data, 256 + bucket * 8)
    if not low or high + stride > len(data):
        return "未知"
    while low <= high:
        mid = low + (high - low) // (2 * stride) * stride
        start = data[mid:mid + size]
        end = data[mid + size:mid + 2 * size]
        if size == 4:
            start, end = start[::-1], end[::-1]
        if key < start:
            high = mid - stride
        elif key > end:
            low = mid + stride
        else:
            length, offset = struct.unpack_from("<HI", data, mid + size * 2)
            fields = data[offset:offset + length].decode("utf8", errors="replace").split("|")
            parts = (v.strip() for v in fields[:3])
            return " ".join(dict.fromkeys(v for v in parts if v not in ("", "0", "Reserved", "未知"))) or "未知"
    return "未知"


@lru_cache(maxsize=32768)
def _uncached(ip):
    addr = _address(ip)
    kind = _address_kind(addr)
    if kind == "public":
        return _lookup(addr)
    return {"local": "本机", "lan": "局域网"}.get(kind, "未知")


def _region(ip, cached):
    saved = str(cached or "").strip()
    return saved if saved.lower() not in ("", "未知", "unknown", "—", "0") else _uncached(ip)


def fill_regions(rows):
    ips = {str(row.get("ip") or "").strip() for row in rows}
    cache = db.cached_regions(list(ips), GEO)
    places = {ip: _region(ip, cache.get(ip)) if ip else "—" for ip in ips}
    for row in rows:
        row["region"] = places[str(row.get("ip") or "").strip()]


def _day_ok(value):
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
