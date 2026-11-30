"""SQLite persistence: signal events, engine state, push tokens, user settings."""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from trader.config import DATA_DIR

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, type TEXT NOT NULL,
    asset TEXT, label TEXT, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS push_tokens (token TEXT PRIMARY KEY, platform TEXT, created INTEGER, enabled INTEGER DEFAULT 1,
    username TEXT);
"""
DEFAULT_SETTINGS = {"risk_level": "standard", "sizing": "shadow"}   # global (super admin); capital is per user


class _Result:
    """A query's rows, fetched while the connection lock was held."""

    def __init__(self, cur: sqlite3.Cursor):
        self.rows = cur.fetchall() if cur.description else []
        self.rowcount, self.lastrowid = cur.rowcount, cur.lastrowid

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows

    def __iter__(self):
        return iter(self.rows)


class SafeDB:
    """One SQLite connection shared by FastAPI's worker threads and the engine thread. sqlite3 connections are
    not safe for concurrent use (simultaneous reads fail with "bad parameter or other API misuse"), so every
    statement runs under one re-entrant lock and its rows are read before the lock is released."""

    def __init__(self, path: str):
        self.lock = threading.RLock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row

    def execute(self, sql: str, params=()) -> _Result:
        with self.lock:
            return _Result(self._db.execute(sql, params))

    def executescript(self, sql: str) -> None:
        with self.lock:
            self._db.executescript(sql)

    def commit(self) -> None:
        with self.lock:
            self._db.commit()

    def backup(self, target: sqlite3.Connection) -> None:
        with self.lock:
            self._db.backup(target)

    def close(self) -> None:
        with self.lock:
            self._db.close()


class Store:
    def __init__(self, path: Path | str | None = None):
        self.path = str(path or DATA_DIR / "live.db")
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = SafeDB(self.path)
        self._lock = self.db.lock
        self.db.executescript(SCHEMA)
        try:                                              # migration from the first release
            self.db.execute("ALTER TABLE push_tokens ADD COLUMN username TEXT")
        except sqlite3.OperationalError:
            pass

    # events ------------------------------------------------------------------------------
    def add_event(self, ev: dict) -> dict:
        with self._lock:
            cur = self.db.execute("INSERT INTO events (ts, type, asset, label, payload) VALUES (?,?,?,?,?)",
                                  (ev["ts"], ev["type"], ev.get("asset"), ev.get("label"), json.dumps(ev)))
            self.db.commit()
        return {**ev, "id": cur.lastrowid}

    def events(self, limit: int = 50, after_id: int | None = None) -> list[dict]:
        if after_id is not None:
            rows = self.db.execute("SELECT id, payload FROM events WHERE id > ? ORDER BY id DESC LIMIT ?",
                                   (after_id, limit)).fetchall()
        else:
            rows = self.db.execute("SELECT id, payload FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{**json.loads(r["payload"]), "id": r["id"]} for r in rows]

    def clear_events(self) -> int:
        """Deletes the signal history. AUTOINCREMENT keeps ids rising, so phones never mistake new signals for seen ones."""
        with self._lock:
            n = self.db.execute("DELETE FROM events").rowcount
            self.db.commit()
        return n

    # key/value -----------------------------------------------------------------------------
    def get(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def put(self, key: str, value) -> None:
        with self._lock:
            self.db.execute("INSERT INTO kv (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                            (key, json.dumps(value)))
            self.db.commit()

    def settings(self) -> dict:
        return {**DEFAULT_SETTINGS, **(self.get("settings", {}) or {})}

    def update_settings(self, **changes) -> dict:
        s = {**self.settings(), **{k: v for k, v in changes.items() if v is not None}}
        self.put("settings", s)
        return s

    # push tokens ---------------------------------------------------------------------------
    def add_token(self, token: str, platform: str, ts: int, username: str | None = None) -> None:
        with self._lock:
            self.db.execute("INSERT INTO push_tokens (token, platform, created, enabled, username) VALUES (?,?,?,1,?) "
                            "ON CONFLICT(token) DO UPDATE SET enabled=1, platform=excluded.platform, username=excluded.username",
                            (token, platform, ts, username))
            self.db.commit()

    def disable_token(self, token: str) -> None:
        with self._lock:
            self.db.execute("UPDATE push_tokens SET enabled = 0 WHERE token = ?", (token,))
            self.db.commit()

    def tokens(self) -> list[str]:
        return [r["token"] for r in self.db.execute("SELECT token FROM push_tokens WHERE enabled = 1")]

    def tokens_by_user(self) -> list[tuple[str, str | None]]:
        return [(r["token"], r["username"]) for r in self.db.execute("SELECT token, username FROM push_tokens WHERE enabled = 1")]
