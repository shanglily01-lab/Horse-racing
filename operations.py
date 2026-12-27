"""One scheduler per server. SQLite backups are separate from release files."""
import datetime
import logging
import os
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

import bots
import db
import journal
import rooms
import telegram

status = {"tick": 0, "errors": 0, "backup": 0, "audit": {}}


def backup():
    directory = Path(os.environ.get("RACING_BACKUPS") or db.DB_FILE.parent / "backups")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / f"racing-{datetime.date.today().isoformat()}.sqlite"
    temp = path.with_suffix(".partial")
    with closing(sqlite3.connect(db.DB_FILE)) as source, closing(sqlite3.connect(temp)) as copy:
        source.backup(copy)
        if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise RuntimeError("Backup validation failed")
    temp.chmod(0o600)
    temp.replace(path)
    for old in sorted(directory.glob("racing-????-??-??.sqlite"))[:-14]:
        old.unlink()
    status["backup"] = int(time.time())


def maintain():
    previous = None
    while True:
        try:
            today = datetime.date.today()
            if previous != today:
                backup()
                previous = today
            status["audit"] = journal.audit()
            if any(status["audit"][k] for k in ("balanceAlerts", "stakeErrors")):
                logging.warning("Review wallet audit: %s", status["audit"])
        except Exception:
            status["errors"] += 1
            logging.exception("Backup or audit failed")
        time.sleep(300)


def schedule():
    announced = {}
    while True:
        for room in list(rooms.FLOOR.rooms):
            try:
                table = room.table
                # A dormant betting table needs no simulated activity. Always
                # finish closed races and any room with unresolved real stakes.
                if (table.phase == "bet" and time.monotonic() - room.last_visit > 65
                        and not getattr(table, "has_orders", False)):
                    continue
                bots.sync(table, room.id)
                if table.phase == "result" and announced.get(room.id) != table.round_no:
                    winner = table.winner
                    crowd = [(row["name"], row["won"]) for row in bots.feed(room.id)
                             if row["round"] == table.round_no]
                    telegram.announce(room.id, table.round_no, winner["code"], winner["odds"], table.paid, crowd)
                    announced[room.id] = table.round_no
            except Exception:
                status["errors"] += 1
                logging.exception("Room %s failed, retrying", room.id)
        status["tick"] = int(time.time())
        time.sleep(0.5)


def start():
    for job in (schedule, maintain):
        threading.Thread(target=job, daemon=True).start()
