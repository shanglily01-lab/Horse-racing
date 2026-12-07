"""WeChat, Alipay, and Tron USDT top-up, using the same gateway as the juben project."""

import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILES = (
    ROOT / ".env",
    Path(r"D:\juben\.env.local"),
)
PAY_KEYS = ("PAY_MCH_KEY", "PAY_MCH_SECRET", "PAY_API_BASE", "APP_ORIGIN", "TRON_USDT_ADDRESS")
YUAN_PACKS = (10, 30, 50, 100, 200, 300)
COIN_PER_YUAN = 10
YUAN_PER_USDT = 7
MIN_WITHDRAW = 10000
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
CHANNELS = {"alipay": "004", "wechat": "005", "usdt": "usdt"}


def _load_env():
    for path in ENV_FILES:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key not in PAY_KEYS or os.environ.get(key):
                continue
            value = value.strip().strip('"').strip("'")
            if value:
                os.environ[key] = value


_load_env()


def card_configured():
    return bool(os.environ.get("PAY_MCH_KEY") and os.environ.get("PAY_MCH_SECRET"))


def usdt_address():
    return (os.environ.get("TRON_USDT_ADDRESS") or "").strip()


def coins_for(yuan):
    return int(yuan) * COIN_PER_YUAN


def usdt_text(coins):
    # 1 yuan = 10 coins, 1 USDT = 7 yuan. USDT is shown to 6 decimals.
    scale = 1_000_000
    per = COIN_PER_YUAN * YUAN_PER_USDT
    micro = (int(coins) * scale + per // 2) // per
    whole, frac = divmod(micro, scale)
    if frac == 0:
        return str(whole)
    return f"{whole}.{frac:06d}".rstrip("0")


def tron_ok(address):
    address = str(address or "").strip()
    if len(address) != 34 or not address.startswith("T"):
        return False
    num = 0
    for char in address:
        index = _B58.find(char)
        if index < 0:
            return False
        num = num * 58 + index
    try:
        raw = num.to_bytes(25, "big")
    except OverflowError:
        return False
    body, check = raw[:21], raw[21:]
    digest = hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4]
    return body[:1] == b"\x41" and check == digest


def tron_in_text(text):
    for match in re.findall(r"T[1-9A-HJ-NP-Za-km-z]{33}", str(text or "")):
        if tron_ok(match):
            return match
    return ""


def read_tron_qr(raw):
    import cv2
    import numpy as np

    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return ""
    detector = cv2.QRCodeDetector()
    scales = (image, cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
    for picture in scales:
        text, _, _ = detector.detectAndDecode(picture)
        address = tron_in_text(text)
        if address:
            return address
        try:
            ok, decoded, _, _ = detector.detectAndDecodeMulti(picture)
        except cv2.error:
            continue
        if not ok:
            continue
        for item in decoded or []:
            address = tron_in_text(item)
            if address:
                return address
    return ""


def _sign(params, secret):
    pairs = [f"{key}={params[key]}" for key in sorted(params) if key != "sign" and f"{params[key]}" != ""]
    raw = "&".join(pairs) + secret
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def verify(params, secret):
    incoming = f"{params.get('sign') or ''}".lower()
    if not incoming:
        return False
    flat = {}
    for key, value in params.items():
        if key == "sign" or value is None or f"{value}" == "":
            continue
        flat[key] = value if isinstance(value, (int, str)) else str(value)
    return _sign(flat, secret).lower() == incoming


def create_card(mch_order_no, amount_fen, user_id, remark, product):
    if product not in ("004", "005"):
        raise ValueError("bad channel")
    if not card_configured():
        raise RuntimeError("Card payment is not configured")
    api = (os.environ.get("PAY_API_BASE") or "https://tsapi-ruihe.tsqqai.com").rstrip("/")
    origin = (os.environ.get("APP_ORIGIN") or "http://127.0.0.1:8765").rstrip("/")
    payload = {
        "mchKey": os.environ["PAY_MCH_KEY"],
        "product": product,
        "mchOrderNo": mch_order_no,
        "amount": amount_fen,
        "nonce": os.urandom(8).hex(),
        "timestamp": str(int(__import__("time").time() * 1000)),
        "notifyUrl": f"{origin}/api/pay/notify",
        "returnUrl": f"{origin}/",
        "mchUserId": str(user_id),
        "userIp": "127.0.0.1",
        "remark": remark[:40],
    }
    payload["sign"] = _sign(payload, os.environ["PAY_MCH_SECRET"])
    request = urllib.request.Request(
        f"{api}/api/v1/payment/init",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(detail or "Could not start payment") from error
    if f"{data.get('code')}" != "200":
        raise RuntimeError(data.get("msg") or "Could not start payment")
    pay_url = ((data.get("data") or {}).get("url") or {}).get("payUrl") or ""
    if not pay_url:
        raise RuntimeError("Could not start payment")
    return pay_url, (data.get("data") or {}).get("serialOrderNo") or ""
