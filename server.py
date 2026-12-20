"""Tables of 300. The browser only displays the table this player is seated at."""

import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import accounts
import ads
import bots
import db
import engine
import pay
import rooms
import slips
import visits

ROOT = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/state":
            kicked = self._kicked_payload()
            if kicked:
                self._json(kicked)
                return
            room, key = self._player()
            self._json(self._view(room, key))
            return
        if path == "/api/ads":
            self._json({"ok": True, "slots": ads.public()})
            return
        if path.startswith("/ads/"):
            self._ad_file(path[len("/ads/"):])
            return
        if path in ("/admin", "/admin/"):
            self.path = "/admin.html"
            super().do_GET()
            return
        if path.startswith("/data") or path.startswith("/accounts") or any(part.startswith(".") for part in path.split("/")):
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
        if path == "/api/admin/ad":
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length > 1_400_000:
                self.close_connection = True
                self._json({"ok": False, "message": "文件太大"})
                return
        body = self._body()
        if path in ("/api/bet", "/api/refund", "/api/close", "/api/next", "/api/refill"):
            kicked = self._kicked_payload(body)
            if kicked:
                self._json(kicked)
                return
            room, key = self._player(body)
            self._prepare(room)
            if path == "/api/bet":
                message = slips.bet(key, body.get("code", ""), body.get("amount", 0), room.table, room.id)
            elif path == "/api/refund":
                message = slips.refund(key, room.table, room.id)
            elif path == "/api/close":
                message = "This table waits for the countdown"
            elif path == "/api/next":
                message = room.table.next_round()
            else:
                message = slips.refill(key, room.table, room.id)
            if message == "Log in to get coins":
                message = ""
                ok = False
            else:
                ok = message == ""
            self._json({"ok": ok, "message": message, "state": self._view(room, key)})
            return
        elif path == "/api/pay/notify":
            self._pay_notify(body)
            return
        elif path in ("/api/register", "/api/login", "/api/logout", "/api/me", "/api/profile", "/api/cash", "/api/checkin", "/api/recover"):
            self._json(self._account(path, body))
            return
        elif path == "/api/ad/stat":
            ads.record(body.get("id", ""), body.get("kind", ""), visits.client_ip(self))
            self._json({"ok": True})
            return
        elif path.startswith("/api/admin/"):
            if path == "/api/admin/backup":
                self._admin_backup(body)
            else:
                self._json(self._admin(path, body))
            return
        else:
            self.send_error(404)

    def _prepare(self, room):
        bots.sync(room.table, room.id)

    def _token(self, body=None):
        header = self.headers.get("X-Token") or ""
        if header:
            return header
        if isinstance(body, dict):
            return body.get("token") or ""
        return ""

    def _client_id(self, body=None):
        raw = self.headers.get("X-Client") or ""
        if not raw and isinstance(body, dict):
            raw = str(body.get("client") or "")
        cleaned = "".join(ch for ch in raw if ch.isalnum())[:40]
        if cleaned:
            return cleaned
        host = self.client_address[0] if self.client_address else "anon"
        return "ip" + "".join(ch for ch in host if ch.isalnum())[:40]

    def _kicked_payload(self, body=None):
        token = self._token(body)
        if token and accounts.taken(token):
            return {"ok": False, "kicked": True, "message": "用户账号已在别处登录"}
        return None

    def _player(self, body=None):
        key = accounts.owner(self._token(body))
        client = self._client_id(body)
        if key:
            rooms.FLOOR.release_guest(client)
            return rooms.FLOOR.join("user:" + key), key
        ident = "guest:" + client
        return rooms.FLOOR.join(ident), ident

    def _view(self, room, key):
        self._prepare(room)
        if key and not str(key).startswith("guest:"):
            accounts.ensure_start(key)
        payload = room.table.state()
        payload["feed"] = bots.feed(room.id)
        payload["table"] = room.id
        payload = slips.apply(payload, key, room.id)
        payload["recent"] = db.recent_for(key) if key and not str(key).startswith("guest:") else []
        return payload

    def _account(self, path, body):
        if path != "/api/logout":
            kicked = self._kicked_payload(body)
            if kicked:
                return kicked
        if path == "/api/register":
            message, token, name = accounts.register(body.get("name", ""), body.get("password", ""), body.get("invite", ""), visits.client_ip(self))
            profile = accounts.activate(token) if not message else None
        elif path == "/api/login":
            message, token, name = accounts.login(body.get("name", ""), body.get("password", ""))
            profile = accounts.activate(token) if not message else None
        elif path == "/api/logout":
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
        elif kind == "password":
            message, profile = accounts.set_password(token, body.get("old", ""), body.get("value", ""))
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
        key = accounts.owner(token)
        live = slips.medals(key)
        message, profile = accounts.checkin(token, live)
        if message == "" and profile is not None:
            slips.set_coins(key, profile["coins"])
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
            key = accounts.owner(token)
            live = slips.medals(key)
            message, profile, usdt = accounts.withdraw(
                token, body.get("amount", 0), body.get("address", ""), bool(body.get("save")), live,
            )
            if message == "" and profile is not None:
                slips.set_coins(key, profile["coins"])
            return {
                "ok": message == "",
                "message": message,
                "name": "" if profile is None else profile["display"],
                "profile": profile,
                "usdt": usdt,
            }
        key = accounts.owner(token)
        live = slips.medals(key)
        message, profile = accounts.cash(token, body.get("action", ""), body.get("amount", 0), live)
        if message == "" and profile is not None:
            slips.set_coins(key, profile["coins"])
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
            rows = accounts.admin_users()
            for row in rows:
                row["region"] = visits.region_of(row.get("ip"))
            return {"ok": True, "message": "", "rows": rows}
        if path == "/api/admin/user/coins":
            payload = accounts.admin_coin_log(body.get("name", ""))
            if payload is None:
                return {"ok": False, "message": "没有这个用户"}
            return {"ok": True, "message": "", **payload}
        if path == "/api/admin/user":
            name = body.get("name", "")
            live = self._admin_live(name)
            coins = body.get("coins", None)
            blocked = body.get("blocked", None)
            message, row, changed, kick = accounts.admin_update_user(name, coins, blocked, live)
            if message == "" and changed is not None:
                slips.set_coins(name, changed)
                accounts.remember_coins(changed)
            return {"ok": message == "", "message": message, "row": row}
        if path == "/api/admin/user/delete":
            message = accounts.admin_delete_user(body.get("name", ""))
            return {"ok": message == "", "message": message}
        if path == "/api/admin/deposits":
            return {"ok": True, "message": "", "rows": accounts.admin_orders()}
        if path == "/api/admin/deposit":
            if body.get("action") == "confirm":
                message, coins, key = accounts.admin_confirm_order(body.get("id", ""), accounts.active_name())
                if message == "" and coins is not None:
                    slips.set_coins(key, coins)
                return {"ok": message == "", "message": message}
            if body.get("action") != "create":
                return {"ok": False, "message": "这个操作不允许"}
            name = body.get("name", "")
            live = self._admin_live(name)
            message, coins = accounts.admin_credit(name, body.get("yuan", 0), body.get("channel", ""), live)
            if message == "" and coins is not None:
                slips.set_coins(name, coins)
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
                slips.set_coins(name, coins)
            return {"ok": message == "", "message": message}
        if path == "/api/admin/checkins":
            return {"ok": True, "message": "", "rows": accounts.admin_checkins()}
        if path == "/api/admin/invites":
            return {"ok": True, "message": "", "rows": accounts.admin_invites()}
        if path == "/api/admin/visits":
            return {"ok": True, "message": "", **visits.report(body.get("date", ""))}
        if path == "/api/admin/data":
            if body.get("table"):
                page = db.data_page(body.get("table"), body.get("q", ""), body.get("offset", 0))
                if page is None:
                    return {"ok": False, "message": "没有这张表"}
                return {"ok": True, "message": "", **page}
            return {"ok": True, "message": "", **db.data_overview()}
        if path == "/api/admin/data/save":
            before = None
            key = body.get("key")
            values = body.get("values")
            if body.get("table") == "account" and isinstance(key, dict) and isinstance(values, dict) and "coins" in values:
                before = db.coins_of(key.get("name_key"))
            message, applied = db.data_save(body.get("table"), body.get("key"), body.get("values"))
            if message == "":
                self._apply_account_edit(body.get("table"), body.get("key"), applied, before)
            return {"ok": message == "", "message": message}
        if path == "/api/admin/data/delete":
            message = db.data_delete(body.get("table"), body.get("key"))
            return {"ok": message == "", "message": message}
        if path == "/api/admin/online":
            return {"ok": True, "message": "", **rooms.FLOOR.snapshot()}
        if path == "/api/admin/odds":
            action = str(body.get("action") or "")
            if action == "save":
                message = engine.set_tunable(body.get("tickets"))
                if message:
                    return {"ok": False, "message": message}
            elif action == "trial":
                engine.set_trial()
            elif action == "reset":
                engine.reset_tunable()
            elif action:
                return {"ok": False, "message": "这个操作不允许"}
            return {"ok": True, "message": "", **engine.odds_admin()}
        if path == "/api/admin/ads":
            return {"ok": True, "message": "", "rows": ads.admin_rows()}
        if path == "/api/admin/ad":
            message, row = ads.save(
                body.get("slot", ""),
                body.get("href", ""),
                body.get("sort", 0),
                body.get("enabled", True),
                body.get("image", ""),
                body.get("id", ""),
            )
            return {"ok": message == "", "message": message, "row": row}
        if path == "/api/admin/ad/delete":
            message = ads.delete(body.get("id", ""))
            return {"ok": message == "", "message": message}
        return {"ok": False, "message": "这个操作不允许"}

    def _admin_live(self, name):
        return slips.medals(name)

    def _apply_account_edit(self, table, key, applied, before=None):
        if table != "account" or not isinstance(key, dict) or not isinstance(applied, dict):
            return
        name = str(key.get("name_key") or "")
        if "coins" in applied:
            old = int(before) if before is not None else db.coins_of(name)
            slips.set_coins(name, applied["coins"])
            db.log_coins(name, "admin", int(applied["coins"]) - old, int(applied["coins"]), "数据管理改金币")
            if accounts.active_name() == name.strip().lower():
                accounts.remember_coins(applied["coins"])
        if "blocked" in applied:
            accounts.admin_update_user(name, blocked=bool(applied["blocked"]))

    def _admin_backup(self, body):
        if not accounts.admin_who(body.get("token", "")):
            self._json({"ok": False, "message": "请重新登录"})
            return
        data = db.backup_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", 'attachment; filename="racing.sqlite"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _pay_notify(self, body):
        secret = os.environ.get("PAY_MCH_SECRET") or ""
        if not secret or not pay.verify(body, secret):
            self._text("SIGN_ERROR", 400)
            return
        if f"{body.get('payStatus') or ''}" == "SUCCESS":
            ok, coins, key = accounts.fulfill_order(body.get("mchOrderNo", ""), accounts.active_name())
            if ok and coins is not None:
                slips.set_coins(key, coins)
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

    def _ad_file(self, name):
        path = ads.open_file(name)
        if path is None:
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ads.mime(path.suffix))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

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
    db.ping()
    accounts.ensure_admin()
    accounts.ensure_bots()
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("HORSE RACING http://127.0.0.1:8765")
    server.serve_forever()
