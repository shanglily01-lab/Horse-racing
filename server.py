"""One shared table. The browser only displays what this process has already decided."""

import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import accounts
import bots
import pay
import visits
from engine import Table

ROOT = Path(__file__).resolve().parent
TABLE = Table()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/state":
            self._json(self._live_state())
            return
        if path in ("/admin", "/admin/"):
            self.path = "/admin.html"
            super().do_GET()
            return
        if path.startswith("/data") or path.startswith("/accounts"):
            self.send_error(404)
            return
        if path in ("/", "/index.html"):
            try:
                visits.hit(visits.client_ip(self), visits.device_name(self.headers.get("User-Agent", "")))
            except Exception:
                pass
        super().do_GET()

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/tron-qr":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b""
            address = pay.read_tron_qr(raw)
            self._json({"ok": bool(address), "address": address, "message": "" if address else "Could not read the QR code"})
            return
        body = self._body()
        if path == "/api/bet":
            message = TABLE.bet(1, body.get("code", ""), body.get("amount", 0))
        elif path == "/api/refund":
            message = TABLE.refund(1)
        elif path == "/api/close":
            message = TABLE.close_now()
        elif path == "/api/next":
            message = TABLE.next_round()
        elif path == "/api/refill":
            message = TABLE.refill(1)
        elif path == "/api/pay/notify":
            self._pay_notify(body)
            return
        elif path in ("/api/register", "/api/login", "/api/logout", "/api/me", "/api/profile", "/api/cash", "/api/checkin", "/api/recover"):
            self._json(self._account(path, body))
            return
        elif path.startswith("/api/admin/"):
            self._json(self._admin(path, body))
            return
        else:
            self.send_error(404)
            return
        self._json({"ok": message == "", "message": message, "state": self._table_state()})

    def _table_state(self):
        bots.sync(TABLE)
        payload = TABLE.state()
        payload["feed"] = bots.feed()
        return payload

    def _live_state(self):
        payload = self._table_state()
        if not accounts.has_active():
            return payload
        seat = payload["seats"][0]
        if not accounts.wallet_ready():
            if payload["phase"] == "bet" and not seat["bets"]:
                coins = accounts.active_coins()
                TABLE.set_medals(1, coins)
                accounts.mark_wallet_ready()
                seat["medals"] = coins
            return payload
        accounts.save_active_coins(seat["medals"])
        return payload

    def _account(self, path, body):
        if path == "/api/register":
            message, token, name = accounts.register(body.get("name", ""), body.get("password", ""), body.get("invite", ""))
            profile = accounts.activate(token) if not message else None
        elif path == "/api/login":
            message, token, name = accounts.login(body.get("name", ""), body.get("password", ""))
            profile = accounts.activate(token) if not message else None
        elif path == "/api/logout":
            if accounts.wallet_ready():
                accounts.save_active_coins(TABLE.medals(1))
            accounts.clear_active()
            accounts.logout(body.get("token", ""))
            return {"ok": True, "message": "", "name": "", "token": "", "profile": None}
        elif path == "/api/profile":
            return self._profile(body)
        elif path == "/api/cash":
            return self._cash(body)
        elif path == "/api/checkin":
            return self._checkin(body)
        elif path == "/api/recover":
            message, preview = accounts.recover(body.get("email", ""))
            return {"ok": message == "", "message": message, "preview": preview}
        else:
            profile = accounts.profile(body.get("token", ""))
            if profile is None:
                return {"ok": False, "message": "", "name": "", "token": "", "profile": None}
            accounts.activate(body.get("token", ""))
            return {"ok": True, "message": "", "name": profile["display"], "token": body.get("token", ""), "profile": profile}
        return {
            "ok": message == "",
            "message": message,
            "name": "" if profile is None else profile["display"],
            "token": token,
            "profile": profile,
        }

    def _profile(self, body):
        token = body.get("token", "")
        kind = body.get("kind", "")
        if kind == "nickname":
            message, profile = accounts.set_nickname(token, body.get("value", ""), body.get("avatar", 1))
        elif kind == "email":
            message, profile, preview = accounts.send_email_code(token, body.get("value", ""))
            return {
                "ok": message == "",
                "message": message,
                "name": "" if profile is None else profile["display"],
                "profile": profile,
                "preview": preview,
            }
        elif kind == "email-code":
            message, profile = accounts.confirm_email(token, body.get("value", ""))
        elif kind == "stake":
            message, profile = accounts.set_stake(token, body.get("value", 0))
        else:
            return {"ok": False, "message": "That action is not allowed", "profile": None}
        return {"ok": message == "", "message": message, "name": "" if profile is None else profile["display"], "profile": profile}

    def _checkin(self, body):
        token = body.get("token", "")
        live = TABLE.medals(1) if accounts.wallet_ready() else None
        message, profile = accounts.checkin(token, live)
        if message == "" and accounts.wallet_ready():
            TABLE.set_medals(1, profile["coins"])
        return {"ok": message == "", "message": message, "name": "" if profile is None else profile["display"], "profile": profile}

    def _cash(self, body):
        token = body.get("token", "")
        if body.get("action") == "deposit":
            message, profile, extra = accounts.start_deposit(token, body.get("amount", 0), body.get("channel", ""))
            return {
                "ok": message == "",
                "message": message,
                "name": "" if profile is None else profile["display"],
                "profile": profile,
                **extra,
            }
        if body.get("action") == "withdraw":
            live = TABLE.medals(1) if accounts.wallet_ready() else None
            message, profile, usdt = accounts.withdraw(
                token, body.get("amount", 0), body.get("address", ""), bool(body.get("save")), live,
            )
            if message == "" and accounts.wallet_ready() and profile is not None:
                TABLE.set_medals(1, profile["coins"])
            return {
                "ok": message == "",
                "message": message,
                "name": "" if profile is None else profile["display"],
                "profile": profile,
                "usdt": usdt,
            }
        live = TABLE.medals(1) if accounts.wallet_ready() else None
        message, profile = accounts.cash(token, body.get("action", ""), body.get("amount", 0), live)
        if message == "" and accounts.wallet_ready():
            TABLE.set_medals(1, profile["coins"])
        return {"ok": message == "", "message": message, "name": "" if profile is None else profile["display"], "profile": profile}

    def _admin(self, path, body):
        if path == "/api/admin/login":
            message, token = accounts.admin_login(body.get("name", ""), body.get("password", ""))
            return {"ok": message == "", "message": message, "token": token}
        token = body.get("token", "")
        if path == "/api/admin/logout":
            accounts.admin_logout(token)
            return {"ok": True, "message": ""}
        if not accounts.admin_who(token):
            return {"ok": False, "message": "请重新登录"}
        if path == "/api/admin/password":
            message = accounts.admin_set_password(token, body.get("old", ""), body.get("password", ""))
            return {"ok": message == "", "message": message}
        if path == "/api/admin/users":
            return {"ok": True, "message": "", "rows": accounts.admin_users()}
        if path == "/api/admin/user":
            name = body.get("name", "")
            live = self._admin_live(name)
            coins = body.get("coins", None)
            blocked = body.get("blocked", None)
            message, row, changed, kick = accounts.admin_update_user(name, coins, blocked, live)
            if message == "" and changed is not None and accounts.active_name() == str(name).lower():
                TABLE.set_medals(1, changed)
                accounts.remember_coins(changed)
            if message == "" and kick and accounts.active_name() == str(name).lower():
                accounts.clear_active()
            return {"ok": message == "", "message": message, "row": row}
        if path == "/api/admin/deposits":
            return {"ok": True, "message": "", "rows": accounts.admin_orders()}
        if path == "/api/admin/deposit":
            if body.get("action") == "confirm":
                message, coins = accounts.admin_confirm_order(body.get("id", ""), accounts.active_name())
                if message == "" and coins is not None:
                    TABLE.set_medals(1, coins)
                return {"ok": message == "", "message": message}
            if body.get("action") != "create":
                return {"ok": False, "message": "这个操作不允许"}
            name = body.get("name", "")
            live = self._admin_live(name)
            message, coins = accounts.admin_credit(name, body.get("yuan", 0), body.get("channel", ""), live)
            if message == "" and coins is not None:
                TABLE.set_medals(1, coins)
            return {"ok": message == "", "message": message}
        if path == "/api/admin/payouts":
            return {"ok": True, "message": "", "rows": accounts.admin_payouts()}
        if path == "/api/admin/payout":
            name = ""
            live = None
            rows = accounts.admin_payouts()
            for row in rows:
                if row["id"] == body.get("id"):
                    name = row["user"]
                    live = self._admin_live(name)
                    break
            message, coins = accounts.admin_payout(body.get("id", ""), body.get("action", ""), name, live)
            if message == "" and coins is not None:
                TABLE.set_medals(1, coins)
            return {"ok": message == "", "message": message}
        if path == "/api/admin/checkins":
            return {"ok": True, "message": "", "rows": accounts.admin_checkins()}
        if path == "/api/admin/invites":
            return {"ok": True, "message": "", "rows": accounts.admin_invites()}
        if path == "/api/admin/visits":
            return {"ok": True, "message": "", **visits.report(body.get("date", ""))}
        return {"ok": False, "message": "这个操作不允许"}

    def _admin_live(self, name):
        if accounts.active_name() != str(name or "").strip().lower():
            return None
        if not accounts.wallet_ready():
            return None
        return TABLE.medals(1)

    def _pay_notify(self, body):
        secret = os.environ.get("PAY_MCH_SECRET") or ""
        if not secret or not pay.verify(body, secret):
            self._text("SIGN_ERROR", 400)
            return
        if f"{body.get('payStatus') or ''}" == "SUCCESS":
            ok, coins = accounts.fulfill_order(body.get("mchOrderNo", ""), accounts.active_name())
            if ok and coins is not None:
                TABLE.set_medals(1, coins)
            if not ok:
                self._text("FAIL", 500)
                return
        self._text("SUCCESS", 200)

    def _text(self, text, status):
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _json(self, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        if str(args[0]).startswith("GET /api") or str(args[0]).startswith("POST /api"):
            return
        super().log_message(fmt, *args)


if __name__ == "__main__":
    accounts.ensure_admin()
    accounts.ensure_bots()
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("HORSE RACING http://127.0.0.1:8765")
    server.serve_forever()
