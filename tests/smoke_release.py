"""Extract the release, start it twice on a local ephemeral port, verify persistence."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time

RUN = """
import http.server, telegram, visits, runpy
from pathlib import Path
telegram.configure = telegram.configured = lambda: False
visits.hit = lambda *args: None
real = http.server.ThreadingHTTPServer
def isolated(addr, handler):
    instance = real(('127.0.0.1', 0), handler)
    Path('port').write_text(str(instance.server_port))
    return instance
http.server.ThreadingHTTPServer = isolated
runpy.run_module('server', run_name='__main__')
"""


def call(port, path, body=None, cookie=""):
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        client.request("GET" if body is None else "POST", path, json.dumps(body) if body else None,
                       headers={"Cookie": cookie} if cookie else {})
        res = client.getresponse()
        if path.startswith("/go/"):
            assert res.status == 302 and res.getheader("Location") == "/"
            return res.getheader("Set-Cookie").split(";", 1)[0]
        assert res.status == 200, (path, res.status)
        raw = res.read()
        if path.startswith("/api/"):
            return json.loads(raw)
        return res.getheader("Cache-Control")
    finally:
        client.close()


def smoke(root, n):
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("TELEGRAM_", "MYSQL_", "SMTP_", "PAY_", "RACING_"))}
    portfile = root / "port"
    portfile.unlink(missing_ok=True)
    started = time.monotonic()
    proc = subprocess.Popen([sys.executable, "-X", "utf8", "-c", RUN], cwd=root, env=env)
    try:
        for _ in range(80):
            if proc.poll() is not None:
                raise RuntimeError("startup failed")
            if portfile.exists() and portfile.stat().st_size:
                break
            time.sleep(.1)
        port = int(portfile.read_text())
        for _ in range(20):
            if call(port, "/api/health")["ok"]:
                break
            time.sleep(.1)
        assert call(port, "/api/health")["ok"]
        print("Ready in", round(time.monotonic()-started,2), "s")
        assert call(port, "/") == "no-store"
        assert call(port, "/assets/races/1-2.mp4").startswith("public")
        pw = (root/"data/first-admin.txt").read_text()
        token = call(port, "/api/admin/login", {"name":"admin", "password":pw})["token"]
        assert token
        status = call(port, "/api/admin/status", {"token":token})
        assert status["ok"]
        channel = "/api/admin/promotions"
        assert not call(port, channel, {})["ok"]
        cookie = ""
        if not n:
            assert call(port, channel, dict(token=token, action="create", label="Test", code="demo"))["ok"]
            cookie = call(port, "/go/demo")
        player = call(port, "/api/login" if n else "/api/register",
                      {"name":"suggestion", "password":"localfixture"}, cookie)["token"]
        report = call(port, channel, {"token": token})["rows"]
        assert [(r["code"], r["visits"], r["signups"]) for r in report] == [("demo", 1, 1)]
        assert player
        if n == 0:
            submitted = call(port, "/api/feedback", {"token":player, "action":"submit",
                                                     "content":"请增加赛果筛选"})
            item = submitted["rows"][0]["id"]
            assert submitted["rows"][0]["status"] == "pending"
            assert not call(port, "/api/admin/feedback", {"token":player})["ok"]
            queue = call(port, "/api/admin/feedback", {"token":token,"status":"pending"})
            assert queue["rows"][0]["id"] == item
            review = {"token":token,"action":"accept","id":item}
            assert call(port, "/api/admin/feedback", review)["reward"] == 50
            assert not call(port, "/api/admin/feedback", review)["ok"]
        mine = call(port, "/api/feedback", {"token":player})["rows"]
        assert len(mine) == 1 and mine[0]["status"] == "accepted" and mine[0]["reward"] == 50
        ledger = call(port, "/api/ledger", {"token":player})["rows"]
        assert [r["delta"] for r in ledger if r["kind"] == "feedback"] == [50]
        assert call(port, "/api/me", {"token":player})["profile"]["coins"] == 550
        print("Feedback, ledger and balance OK")
        state = call(port, "/api/state")
        assert state["round"] == n + 1
        assert len(state["board"]) == 15
        print("release", n, "health OK, assets OK, admin OK, race", state["round"])
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open("dist/horse-racing-v2.1.tar.gz") as package:
            names = package.getnames()
            assert all("/data/" not in n and ".sqlite" not in n and "/.env" not in n for n in names)
            assert sum(n.endswith(".mp4") for n in names) == 15
            package.extractall(folder, filter="data")
        for n in range(2):
            smoke(Path(folder) / names[0].split("/")[0], n)
