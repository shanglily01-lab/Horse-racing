"""Upgrade a single-table Ubuntu service from an isolated Git export. See deploy/README.md."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing

SERVICE = "horse-racing.service"
HOST = "jphorseracing.xyz"
BASE = "http://127.0.0.1:8765"
CONF = Path("/etc/nginx/conf.d/horse-racing.conf")
BACKUPS = Path("/var/backups/horse-racing")
PROXY = "proxy_pass http://127.0.0.1:8765;"


def require(value, message):
    if not value:
        raise RuntimeError(message)


def run(*args):
    return subprocess.check_output(args, text=True, timeout=120).strip()


def stage_release(source, work):
    """Copy only runtime files. Never deploy a checkout's database or environment."""
    stage = work / "release"
    stage.mkdir()
    files = [Path(name) for name in (
        "index.html", "admin.html", "requirements.txt", "accounts.py", "ads.py", "bots.py",
        "db.py", "engine.py", "feedback.py", "journal.py", "mail.py", "operations.py",
        "pay.py", "promotions.py", "rooms.py", "server.py", "slips.py", "telegram.py", "visits.py",
    )]
    for folder in ("css", "js", "assets", "geoip"):
        files.extend(p.relative_to(source) for p in (source / folder).rglob("*") if p.is_file())
    for rel in files:
        src = source / rel
        require(src.is_file() and src.resolve() == src and not any(part.startswith(".") for part in rel.parts),
                "发布文件缺失或路径异常 " + str(rel))
        dst = stage / rel
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dst)
        if rel.suffix == ".py":
            compile(dst.read_bytes(), str(rel), "exec")
    for version in (4, 6):
        path = stage / "geoip" / f"ip2region_v{version}.xdb"
        require(path.is_file() and path.stat().st_size > 524544, "地区库缺失或过小 " + path.name)
    require((stage / "css/style.css").is_file() and (stage / "js/game.js").is_file()
            and len(list(stage.glob("assets/races/*.mp4"))) == 15, "代码或比赛视频不完整")
    return stage


def property_of(name):
    return run("systemctl", "show", SERVICE, "--property=" + name, "--value")


def check():
    run("systemctl", "is-active", SERVICE)
    run("systemctl", "is-active", "nginx")
    run("nginx", "-t")
    location = property_of("WorkingDirectory")
    require(location.startswith("/") and location != "/", "无法识别 service 工作目录")
    root = Path(location).resolve()
    db = root / "data/racing.sqlite"
    python = root / "venv/bin/python"
    require((root / "server.py").is_file() and (root / "slips.py").is_file()
            and python.is_file() and str(python) in property_of("ExecStart")
            and "server.py" in property_of("ExecStart"), "服务目录或启动方式不匹配，未升级")
    require(db.is_file() and db.stat().st_size and not db.is_symlink()
            and db.resolve() == db, "未找到现有 SQLite 数据库，禁止创建空库")
    pid = int(property_of("MainPID"))
    env = Path("/proc/{}/environ".format(pid)).read_bytes().split(b"\0")
    require(not any(x.startswith(b"RACING_DB=") and x != b"RACING_DB=" for x in env),
            "服务使用自定义 RACING_DB，请先核对数据路径")
    require(CONF.is_file() and not CONF.is_symlink(), "未找到原有的站点配置")
    config = CONF.read_text()
    require("server_name " + HOST + ";" in config and PROXY in config and "V21-MAINT" not in config,
            "站点配置与项目模板不匹配，或仍处于维护中")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        players = conn.execute("SELECT COUNT(*) FROM account WHERE is_bot=0").fetchone()[0]
        print("升级前真人账户数", players, "（请与后台核对）", flush=True)
    require(shutil.disk_usage(root).free > 240000000, "应用目录空间不足")
    require(shutil.disk_usage("/var").free > db.stat().st_size * 3 + 260000000, "备份空间不足")
    print("服务目录", root, "数据库", db, flush=True)
    return root, config


def gate(config):
    with tempfile.NamedTemporaryFile(dir=str(CONF.parent), delete=False) as temp:
        temp.write(config.encode())
    shutil.copystat(CONF, temp.name)
    os.chown(temp.name, CONF.stat().st_uid, CONF.stat().st_gid)
    os.replace(temp.name, CONF)
    run("nginx", "-t")
    run("systemctl", "reload", "nginx")


def maintenance_active():
    for _ in range(20):
        status = run("curl", "--noproxy", "*", "--resolve", HOST + ":443:127.0.0.1",
                     "--max-time", "4", "-ksS", "-o", "/dev/null", "-w", "%{http_code}",
                     "https://" + HOST + "/api/state")
        if status == "503":
            return
        time.sleep(.5)
    raise RuntimeError("未能确认维护模式，保留原版本")


def local(path):
    return run("curl", "--noproxy", "*", "-fsS", "--max-time", "5", BASE + path)


def drain():
    # The legacy process only advances a table while /api/state is being polled.
    start = time.monotonic()
    while time.monotonic() - start < 95:
        state = json.loads(local("/api/state"))
        require(state.get("table") == 1, "当前不是一号桌，已中止")
        if state["phase"] == "result" and time.monotonic() - start >= 5:
            print("已取得一号桌第 {} 场结算状态".format(state["round"]), flush=True)
            time.sleep(2)
            return
        time.sleep(.5)
    raise RuntimeError("等待结算超时，保留原版本")


def snapshot(db, target):
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as src, \
            closing(sqlite3.connect(str(target))) as dst:
        src.backup(dst)
        require(dst.execute("PRAGMA quick_check").fetchone() == ("ok",), "数据库快照校验失败")
        dst.execute("SELECT name_key,coins FROM account LIMIT 1").fetchone()


def verify_players(db, snap):
    """Compare persisted player records before allowing traffic. Never print private fields."""
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        conn.execute("ATTACH DATABASE ? AS original", (snap.as_uri() + "?mode=ro",))
        conn.execute("BEGIN")
        tables = {r[0] for r in conn.execute("SELECT name FROM original.sqlite_master WHERE type='table'")}
        require("account" in tables, "快照中没有账户表")
        for table in ("account", "orders", "payouts", "admin_account", "invites", "checkins",
                      "bet_history", "coin_ledger", "feedback"):
            if table not in tables:
                continue
            # The legacy ledger migration may rewrite descriptive notes only.
            fields = [r[1] for r in conn.execute("PRAGMA original.table_info(" + table + ")")
                      if not (table == "coin_ledger" and r[1] == "note")]
            columns = ",".join('"' + f.replace('"', '""') + '"' for f in fields)
            condition = " WHERE is_bot=0" if table == "account" else ""
            def records(schema):
                return ("SELECT " + columns + ",COUNT(*) FROM " + schema + "." + table
                        + condition + " GROUP BY " + columns)
            old, new = records("original"), records("main")
            require(not conn.execute(old + " EXCEPT " + new + " LIMIT 1").fetchone(),
                    table + " 原有记录不一致，拒绝开放站点")
            if table == "account":
                require(not conn.execute(new + " EXCEPT " + old + " LIMIT 1").fetchone(),
                        "真人账户数量或内容变化，拒绝开放站点")
        count = conn.execute("SELECT COUNT(*) FROM account WHERE is_bot=0").fetchone()[0]
        print("核对通过：{} 个真人账户，余额及原有业务记录一致".format(count), flush=True)


def replace_file(source, dest):
    missing = []
    parent = dest.parent
    while not parent.exists():
        missing.append(parent)
        parent = parent.parent
    for directory in reversed(missing):
        directory.mkdir()
        directory.chmod(0o755)
    with tempfile.NamedTemporaryFile(dir=str(dest.parent), delete=False) as temp:
        with source.open("rb") as src:
            shutil.copyfileobj(src, temp)
    shutil.copystat(source, temp.name)
    os.chown(temp.name, source.stat().st_uid, source.stat().st_gid)
    os.replace(temp.name, dest)


def install(root, stage, backup):
    files = [p.relative_to(stage) for p in stage.rglob("*") if p.is_file()]
    owner = (root / "server.py").stat()
    for rel in files:
        old = root / rel
        require(old.resolve() == old and not old.is_symlink(), "目标路径含符号链接 " + str(rel))
        if old.exists():
            target = backup / "code" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(old, target)
            os.chown(target, old.stat().st_uid, old.stat().st_gid)
    manifest = backup / "files.tmp"
    manifest.write_text(json.dumps([str(p) for p in files]))
    manifest.rename(backup / "files.json")
    for rel in files:
        src = stage / rel
        src.chmod(0o644)
        os.chown(src, owner.st_uid, owner.st_gid)
        replace_file(src, root / rel)


def restore(root, backup):
    for path in json.loads((backup / "files.json").read_text()):
        old = backup / "code" / path
        if old.is_file():
            replace_file(old, root / path)
        elif (root / path).is_file():
            (root / path).unlink()
    db = root / "data/racing.sqlite"
    snap = backup / "racing.sqlite"
    for suffix in ("-wal", "-shm", "-journal", ""):
        current = Path(str(db) + suffix)
        if current.exists():
            shutil.move(str(current), str(backup / ("failed.sqlite" + suffix)))
    replace_file(snap, db)


def ready(new):
    for _ in range(45):
        try:
            if new:
                require(json.loads(local("/api/health"))["ok"], "调度未就绪")
                require("menu-feedback" in local("/") and "openFeedback" in local("/js/game.js")
                        and "paintFeedback" in local("/admin"), "页面版本不匹配")
            else:
                require("game.js" in local("/"), "旧版首页不可用")
            return
        except (RuntimeError, ValueError, KeyError, subprocess.CalledProcessError):
            time.sleep(1)
    raise RuntimeError("服务检查未通过，请查看 journalctl -u horse-racing -n 80")


def check_public():
    for attempt in range(5):
        try:
            page = run("curl", "-fsS", "--max-time", "10", "https://" + HOST + "/")
            if "menu-feedback" in page:
                return
            reason = "首页缺少新版意见箱"
        except (subprocess.SubprocessError, OSError) as error:
            reason = str(error)
        if attempt < 4:
            print("公网尚未确认，2 秒后重试…", flush=True)
            time.sleep(2)
    sys.exit("本机升级已完成，公网验证失败：{}。未回滚，请检查 Nginx、DNS 和缓存，勿重复部署。".format(reason))


def upgrade(root, stage, config):
    db = root / "data/racing.sqlite"
    BACKUPS.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=str(BACKUPS)))
    print("备份目录", backup, flush=True)
    shutil.copy2(CONF, backup / CONF.name)
    if (root / ".env").is_file():
        shutil.copy2(root / ".env", backup / ".env")
    stopped = False
    try:
        gate(config.replace(PROXY, "return 503; # V21-MAINT\n        " + PROXY))
        maintenance_active()
        print("暂时关闭外部请求，等待旧版完成结算…", flush=True)
        drain()
        stopped = True
        run("systemctl", "stop", SERVICE)
        require(property_of("MainPID") == "0", "旧进程尚未退出")
        snap = backup / "racing.sqlite"
        snapshot(db, snap)
        os.chown(snap, db.stat().st_uid, db.stat().st_gid)
        snap.chmod(0o600)
        install(root, stage, backup)
        run("systemctl", "start", SERVICE)
        ready(True)
        verify_players(db, snap)
    except BaseException:
        if stopped:
            print("升级失败，恢复原服务…", flush=True)
            try:
                run("systemctl", "stop", SERVICE)
                if (backup / "files.json").is_file():
                    restore(root, backup)
                run("systemctl", "start", SERVICE)
                ready(False)
            except BaseException:
                print("自动恢复失败，保留维护模式。请检查服务和备份目录", backup, file=sys.stderr)
                raise
        gate(config)
        raise
    # No database rollback once public traffic could have reached the new version.
    gate(config)
    print("本机 V2.1 检查通过，已恢复站点配置。备份目录", backup)
    check_public()
    print("公网首页已确认包含新版意见箱 https://" + HOST + "/")


def main():
    require(sys.argv[1:] in ([], ["--apply"]), "用法 sudo python3 deploy/upgrade.py [--apply]")
    require(sys.platform == "linux" and os.geteuid() == 0, "请在 Ubuntu 服务器用 sudo python3 运行")
    import fcntl
    os.umask(0o077)
    import signal
    def interrupt(*_):
        raise KeyboardInterrupt("部署被中断")
    signal.signal(signal.SIGHUP, interrupt)
    signal.signal(signal.SIGTERM, interrupt)
    with open("/run/horse-racing-upgrade.lock", "w") as lock, tempfile.TemporaryDirectory() as tmp:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        root, config = check()
        source = Path(__file__).resolve().parent.parent
        require(source != root and root not in source.parents, "请从独立 Git 导出目录执行，禁止在运行目录原地升级")
        stage = stage_release(source, Path(tmp))
        if not sys.argv[1:]:
            print("预检通过，尚未部署。仅适用于单桌，确认无充提或支付回调在途后使用 --apply。")
            return
        print("继续将临时暂停站点。仅适用于一号桌，且必须没有在途充值、提现或支付回调。")
        require(input("已核对账户数和上述条件，输入 YES 开始升级：").strip() == "YES", "已取消，未修改线上代码或数据库")
        upgrade(root, stage, config)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, EOFError, sqlite3.Error, OSError, subprocess.SubprocessError) as error:
        sys.exit("部署未完成: {}".format(error))
