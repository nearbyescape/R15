"""Millisecond-stamped activity log of everything the engine does, with live subscribers."""
from __future__ import annotations

import threading
import time
from collections import deque
from contextlib import contextmanager


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class ActivityLog:
    def __init__(self, maxlen: int = 2000):
        self.events: deque = deque(maxlen=maxlen)
        self._lock = threading.Lock()
        self._seq = 0
        self.listeners: list = []          # callables(event) — the API bridges these to WebSockets

    def emit(self, stage: str, message: str, asset: str | None = None, duration_ms: float | None = None,
             level: str = "info", data: dict | None = None) -> dict:
        with self._lock:
            self._seq += 1
            ev = {"id": self._seq, "ts": now_ms(), "stage": stage, "message": message, "asset": asset,
                  "duration_ms": None if duration_ms is None else round(duration_ms, 2), "level": level,
                  "data": data or {}}
            self.events.append(ev)
        for fn in list(self.listeners):
            try:
                fn(ev)
            except Exception:
                pass
        return ev

    @contextmanager
    def step(self, stage: str, message: str, asset: str | None = None, **data):
        """Time a block and emit one event when it finishes (message may be updated via the dict)."""
        info = {"message": message, **data}
        t = time.perf_counter()
        try:
            yield info
        except Exception as e:
            self.emit(stage, f"{info['message']} failed: {e}", asset, (time.perf_counter() - t) * 1000, "error")
            raise
        msg = info.pop("message")
        self.emit(stage, msg, asset, (time.perf_counter() - t) * 1000, data=info)

    def recent(self, limit: int = 200) -> list[dict]:
        with self._lock:
            return list(self.events)[-limit:]
