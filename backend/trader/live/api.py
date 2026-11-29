"""HTTP + WebSocket API for the web and mobile apps.

Run:  uvicorn trader.live.api:app --host 0.0.0.0 --port 8000   (from backend/)
Env:  TP_SCHEDULER=0 disables the 4h scheduler (tests), TP_DB=path overrides the database file,
      TP_ORIGINS=comma-separated CORS origins (default: *).
"""
from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from trader.live.activity import ActivityLog, now_ms
from trader.live.engine import Engine
from trader.live.provider import MarketData
from trader.live.push import ExpoPush
from trader.live.store import Store
from trader.live.system import ASSETS, BAR_HOURS, DISPLAY, LOOKBACKS, PRODUCT_NAME, RISK_LEVELS, SYMBOLS

log = ActivityLog()
store = Store(os.environ.get("TP_DB"))
push = ExpoPush(store, log)
engine = Engine(store, log, MarketData(log), notifier=push.send)


class Hub:
    """Fan-out of activity, signals and cycle summaries to every connected WebSocket."""

    def __init__(self):
        self.clients: set[WebSocket] = set()
        self.loop: asyncio.AbstractEventLoop | None = None

    def publish(self, msg: dict) -> None:
        if self.loop is None:
            return
        for ws in list(self.clients):
            asyncio.run_coroutine_threadsafe(self._send(ws, msg), self.loop)

    async def _send(self, ws: WebSocket, msg: dict):
        try:
            await ws.send_json(msg)
        except Exception:
            self.clients.discard(ws)


hub = Hub()
log.listeners.append(lambda ev: hub.publish({"type": "activity", "event": ev}))


def run_cycle() -> list[dict]:
    events = engine.cycle()
    for e in events:
        hub.publish({"type": "signal", "event": e})
    hub.publish({"type": "cycle", "overview": engine.overview})
    return events


async def scheduler():
    """Run a cycle at start-up, then 20 s after every 4h bar close; heartbeat every 30 s."""
    try:
        await asyncio.to_thread(run_cycle)
    except Exception as e:
        log.emit("cycle.error", f"start-up cycle failed: {e}", level="error")
    while True:
        now = pd.Timestamp.now(tz="UTC")
        nxt = now.floor(f"{BAR_HOURS}h") + pd.Timedelta(hours=BAR_HOURS, seconds=20)
        while (left := (nxt - pd.Timestamp.now(tz="UTC")).total_seconds()) > 0:
            await asyncio.sleep(min(30.0, left))
            if left > 30:
                n = len(engine.state.get("positions", {}))
                mins, secs = divmod(int(left), 60)
                log.emit("watch", f"watching {n} open sleeves across {len(ASSETS)} markets — next 4h close in "
                         f"{mins // 60}h {mins % 60:02d}m {secs:02d}s")
        try:
            await asyncio.to_thread(run_cycle)
        except Exception as e:
            log.emit("cycle.error", f"cycle failed: {e}", level="error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    hub.loop = asyncio.get_running_loop()
    task = asyncio.create_task(scheduler()) if os.environ.get("TP_SCHEDULER", "1") != "0" else None
    yield
    if task:
        task.cancel()


app = FastAPI(title=f"{PRODUCT_NAME} API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("TP_ORIGINS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/api/health")
def health():
    return {"ok": True, "product": PRODUCT_NAME, "time": now_ms(), "source": engine.market.source}


@app.get("/api/meta")
def meta():
    return {"product": PRODUCT_NAME, "assets": [{"asset": a, "symbol": SYMBOLS[a], "name": DISPLAY[a]} for a in ASSETS],
            "lookbacks": LOOKBACKS, "timeframe": f"{BAR_HOURS}h", "risk_levels": RISK_LEVELS}


@app.get("/api/overview")
def overview():
    return engine.overview or {"settings": store.settings(), "markets": [], "source": engine.market.source}


@app.get("/api/signals")
def signals(limit: int = 50):
    return store.events(min(limit, 500))


@app.get("/api/positions")
def positions():
    s = engine.state or {}
    return {"positions": list(s.get("positions", {}).values()), "orders": list(s.get("pending", {}).values()),
            "equity_paper": s.get("equity_paper"), "scale": s.get("scale")}


@app.get("/api/performance")
def performance():
    return engine.performance


@app.get("/api/chart/{asset}")
def chart(asset: str):
    asset = asset.upper()
    if asset not in engine.charts:
        raise HTTPException(404, f"unknown asset {asset}")
    return engine.charts[asset]


@app.get("/api/activity")
def activity(limit: int = 200):
    return log.recent(min(limit, 2000))


@app.post("/api/engine/run")
async def run_now():
    events = await asyncio.to_thread(run_cycle)
    return {"events": events}


class Settings(BaseModel):
    equity: float | None = Field(None, gt=0)
    risk_level: str | None = None


@app.put("/api/settings")
async def update_settings(s: Settings):
    if s.risk_level is not None and s.risk_level not in RISK_LEVELS:
        raise HTTPException(400, f"risk_level must be one of {list(RISK_LEVELS)}")
    new = store.update_settings(equity=s.equity, risk_level=s.risk_level)
    log.emit("settings", f"settings updated: equity {new['equity']:,.0f} USDT, risk level {new['risk_level']}")
    asyncio.create_task(asyncio.to_thread(run_cycle))
    return new


class Token(BaseModel):
    token: str
    platform: str = "unknown"


@app.post("/api/push/register")
def register(t: Token):
    store.add_token(t.token, t.platform, now_ms())
    log.emit("notify", f"device registered for notifications ({t.platform})")
    return {"ok": True}


@app.delete("/api/push/register")
def unregister(t: Token):
    store.disable_token(t.token)
    log.emit("notify", f"device unregistered from notifications ({t.platform})")
    return {"ok": True}


@app.post("/api/push/test")
async def push_test():
    """Sends a clearly marked test signal so users can hear the notification sound."""
    ev = {"ts": now_ms(), "type": "TEST", "asset": "BTC", "label": "TEST", "demo": True,
          "title": "TrendPilot test alert", "body": "This is how a new signal will sound and look."}
    hub.publish({"type": "signal", "event": ev})
    sent = await asyncio.to_thread(push.send, [ev])
    return {"ok": True, "sent": sent}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    hub.clients.add(websocket)
    try:
        await websocket.send_json({"type": "hello", "activity": log.recent(150), "overview": engine.overview})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"type": "pong", "ts": now_ms()})
    except WebSocketDisconnect:
        pass
    finally:
        hub.clients.discard(websocket)
