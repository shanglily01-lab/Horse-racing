"""Seat people at tables. One table holds 300 people, then the next one opens."""

import threading
import journal
import time

from engine import Table

CAP = 300
STALE = 5.0


class Room:
    def __init__(self, room_id):
        self.id = room_id
        self.table = Table(room=room_id, persist_recent=(room_id == 1))
        self.seen = {}
        self.last_visit = time.monotonic()


class Floor:
    def __init__(self):
        self._lock = threading.Lock()
        self.rooms = []
        self.where = {}

    def release_guest(self, client_id):
        client_id = _clean(client_id)
        if not client_id:
            return
        with self._lock:
            self._drop("guest:" + client_id)

    def join(self, identity):
        identity = _clean(identity)
        now = time.monotonic()
        with self._lock:
            self._prune(now)
            room = self._room_for(self.where.get(identity))
            if room is None:
                pin = journal.pending(identity[5:]) if identity.startswith("user:") else None
                room = (self._room_for(pin[0]) if pin else None) or self._room_with_space()
                self.where[identity] = room.id
            room.seen[identity] = now
            room.last_visit = now
            return room

    def snapshot(self):
        now = time.monotonic()
        with self._lock:
            self._prune(now)
            tables = [{"id": room.id, "online": len(room.seen)} for room in self.rooms]
            return {"online": len(self.where), "cap": CAP, "tables": tables}

    def _room_for(self, room_id):
        for room in self.rooms:
            if room.id == room_id:
                return room
        return None

    def _room_with_space(self):
        for room in self.rooms:
            if len(room.seen) < CAP:
                return room
        room = Room(len(self.rooms) + 1)
        self.rooms.append(room)
        return room

    def _prune(self, now):
        stale = [ident for ident in self.where if self._idle(ident, now)]
        for ident in stale:
            self._drop(ident)

    def _idle(self, ident, now):
        room = self._room_for(self.where.get(ident))
        if room is None:
            return True
        return now - room.seen.get(ident, 0) > STALE

    def _drop(self, ident):
        room_id = self.where.pop(ident, None)
        room = self._room_for(room_id) if room_id else None
        if room is not None:
            room.seen.pop(ident, None)


def _clean(value):
    return str(value or "").strip().lower()


FLOOR = Floor()
