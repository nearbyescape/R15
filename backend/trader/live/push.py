"""Mobile push notifications through the Expo push service (works for iOS and Android builds).

Every message uses the app's signature sound (`signal.wav`, bundled in the mobile app) and the
high-importance Android channel `signals` that the app creates with that sound.
"""
from __future__ import annotations

import httpx

from trader.live.activity import ActivityLog
from trader.live.store import Store

EXPO_URL = "https://exp.host/--/api/v2/push/send"
SOUND = "signal.wav"
CHANNEL = "signals"


def message(token: str, ev: dict) -> dict:
    return {"to": token, "title": ev.get("title", "TrendPilot"), "body": ev.get("body", ""), "sound": SOUND,
            "channelId": CHANNEL, "priority": "high",
            "data": {"type": ev.get("type"), "id": ev.get("id"), "asset": ev.get("asset"), "label": ev.get("label")}}


class ExpoPush:
    def __init__(self, store: Store, log: ActivityLog):
        self.store, self.log = store, log
        self.client = httpx.Client(timeout=10.0)

    def send(self, events: list[dict]) -> int:
        tokens = self.store.tokens()
        if not tokens:
            self.log.emit("notify", f"{len(events)} signal(s) ready; no devices have enabled notifications yet")
            return 0
        msgs = [message(t, e) for e in events for t in tokens]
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
