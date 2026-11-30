"""Optional push through the Expo push service (for a future iOS build; Expo uses Apple's APNs there).

The Android app does NOT use this: it receives signals over its own live connection to the KorouX server
(a native foreground service, no Firebase / Google services). See docs/ANDROID.md.

Two channels, each with its own signature sound bundled in the app:
  orders   koroux_order   new orders, fills, test alerts    (max importance)
  updates  koroux_update  stop moves, closed trades         (high importance)
Order sizes are added per user, scaled to that user's own trading capital.
"""
from __future__ import annotations

from typing import Callable

import httpx

from trader.live.activity import ActivityLog
from trader.live.store import Store

EXPO_URL = "https://exp.host/--/api/v2/push/send"
CHANNELS = {"orders": "koroux_order", "updates": "koroux_update"}


def channel_for(ev_type: str | None) -> str:
    return "updates" if ev_type in ("STOP_MOVE", "CLOSED") else "orders"


def _data(ev: dict) -> dict:
    return {k: str(ev.get(k, "")) for k in ("type", "id", "asset", "label")}


def expo_message(token: str, ev: dict, extra: str = "") -> dict:
    ch = channel_for(ev.get("type"))
    body = ev.get("body", "") + (f" · {extra}" if extra else "")
    return {"to": token, "title": ev.get("title", "KorouX"), "body": body, "sound": f"{CHANNELS[ch]}.wav",
            "channelId": ch, "priority": "high", "data": _data(ev)}


class ExpoPush:
    """Sends to every registered Expo token (or one user's)."""

    def __init__(self, store: Store, log: ActivityLog, sizer: Callable[[str | None, dict], str] | None = None):
        self.store, self.log, self.sizer = store, log, sizer
        self.client = httpx.Client(timeout=10.0)

    def send(self, events: list[dict], only_user: str | None = None) -> int:
        tokens = [(t, u) for t, u in self.store.tokens_by_user()
                  if t.startswith("ExponentPushToken") and (only_user is None or u == only_user)]
        if not tokens:
            return 0
        sent = self._send_expo(events, tokens)
        self.log.emit("notify", f"Expo push: {sent}/{len(events) * len(tokens)} notifications")
        return sent

    def _extra(self, user, ev) -> str:
        return self.sizer(user, ev) if self.sizer else ""

    def _send_expo(self, events, tokens) -> int:
        msgs = [expo_message(t, e, self._extra(u, e)) for e in events for t, u in tokens]
        sent = 0
        for i in range(0, len(msgs), 100):
            batch = msgs[i:i + 100]
            r = self.client.post(EXPO_URL, json=batch, headers={"Accept": "application/json"})
            r.raise_for_status()
            for m, res in zip(batch, r.json().get("data", [])):
                if res.get("status") == "ok":
                    sent += 1
                elif res.get("details", {}).get("error") == "DeviceNotRegistered":
                    self.store.disable_token(m["to"])
        return sent
