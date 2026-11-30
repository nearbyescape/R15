"""Mobile push notifications through the Expo push service (iOS and Android builds).

Every message uses KorouX's signature sound (`signal.wav`, bundled in the mobile app) and the
high-importance Android channel `signals` that the app creates with that sound. Order sizes are
added per user, scaled to that user's own trading capital.
"""
from __future__ import annotations

from typing import Callable

import httpx

from trader.live.activity import ActivityLog
from trader.live.store import Store

EXPO_URL = "https://exp.host/--/api/v2/push/send"
SOUND = "signal.wav"
CHANNEL = "signals"


def message(token: str, ev: dict, extra: str = "") -> dict:
    body = ev.get("body", "") + (f" · {extra}" if extra else "")
    return {"to": token, "title": ev.get("title", "KorouX"), "body": body, "sound": SOUND, "channelId": CHANNEL,
            "priority": "high", "data": {"type": ev.get("type"), "id": ev.get("id"), "asset": ev.get("asset"), "label": ev.get("label")}}


class ExpoPush:
    def __init__(self, store: Store, log: ActivityLog, sizer: Callable[[str | None, dict], str] | None = None):
        self.store, self.log, self.sizer = store, log, sizer
        self.client = httpx.Client(timeout=10.0)

    def send(self, events: list[dict], only_user: str | None = None) -> int:
        tokens = [(t, u) for t, u in self.store.tokens_by_user() if only_user is None or u == only_user]
        if not tokens:
            self.log.emit("notify", f"{len(events)} signal(s) ready; no devices have enabled notifications yet")
            return 0
        msgs = [message(t, e, self.sizer(u, e) if self.sizer else "") for e in events for t, u in tokens]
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
        self.log.emit("notify", f"push sent: {sent}/{len(msgs)} notifications to {len(tokens)} device(s)")
        return sent
