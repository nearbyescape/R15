"""KorouX HTTP + WebSocket API (private: super admin and invited users only).

Run:   uvicorn trader.live.api:app --host 0.0.0.0 --port 8000      (from backend/)
First: python -m trader.live.admin create-superadmin <user-id>     (or set KX_ADMIN_USER / KX_ADMIN_PASSWORD)

Env:   KX_SCHEDULER=0 disables the 4h scheduler (tests) · KX_DB=path overrides the database file
       KX_ORIGINS=comma-separated browser origins allowed to call the API with cookies (dev: http://localhost:3000)
       KX_SECURE_COOKIE=1 marks the session cookie Secure (set this behind HTTPS)
       KX_WEB_DIR=path to the built web app (default ../web/out); served at / when present, so web and API
       share one origin in production.
"""
from __future__ import annotations

import asyncio
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from trader.live.activity import ActivityLog, now_ms
from trader.live.auth import COOKIE, SESSION_SECONDS, Auth, AuthError, Captcha, RateLimiter
from trader.live.engine import Engine
from trader.live.provider import FAPI, MarketData
from trader.live.push import ExpoPush
from trader.live.relay import TradeRelay
from trader.live.store import Store
from trader.live.system import ASSETS, BAR_HOURS, DISPLAY, LOOKBACKS, PRODUCT_NAME, RISK_LEVELS, SYMBOLS

log = ActivityLog()                 # engine activity: shared with every signed-in user
admin_log = ActivityLog(maxlen=1000)  # sign-ins, invites, devices, settings: super admin only, never broadcast
store = Store(os.environ.get("KX_DB"))
auth = Auth(store)
captcha = Captcha()
captcha_throttle = RateLimiter(max_failures=20, window=60, lockout=60)   # captcha issuance per IP
limiter = RateLimiter()
SIZE_FIELDS = ("qty", "notional", "risk_usdt", "pnl", "risk_to_stop", "risk0")


def user_scale(username: str | None) -> float:
    paper = (engine.state or {}).get("equity_paper") or 0
    u = auth.user(username) if username else None
    return (u["equity"] / paper) if (u and paper) else 1.0


def scaled(obj: dict, k: float) -> dict:
    return {key: (v * k if key in SIZE_FIELDS and isinstance(v, (int, float)) else v) for key, v in obj.items()}


def push_sizer(username: str | None, ev: dict) -> str:
    if ev.get("type") != "ORDER" or "qty" not in ev:
        return ""
    k = user_scale(username)
    return f"size {ev['qty'] * k:.4f} · risk {ev.get('risk_usdt', 0) * k:,.2f} USDT"


push = ExpoPush(store, log, sizer=push_sizer)
engine = Engine(store, log, MarketData(log), notifier=push.send)


def bootstrap_admin() -> None:
    u, p = os.environ.get("KX_ADMIN_USER"), os.environ.get("KX_ADMIN_PASSWORD")
    if u and p and not auth.has_super_admin():
        auth.create_user(u, p, "super_admin")
        admin_log.emit("auth", f"super admin '{u}' created from environment")


bootstrap_admin()


# --------------------------------------------------------------------------------- websocket hub
class Hub:
    """Fans activity, signals and cycle summaries out to every authenticated WebSocket."""

    def __init__(self):
        self.clients: dict[WebSocket, str] = {}
        self.signals_only: set[WebSocket] = set()      # phones' background connections: signals + pings only
        self.trade_subs: set[WebSocket] = set()        # screens that want the relayed Binance trades (?trades=1)
        self.phone_seen: dict[str, int] = {}            # user -> last contact from their phone's alert service (ms)
        self.phone_ack: dict[str, dict] = {}            # user -> {"id": newest signal id the phone confirmed, "at": ms}
        self.loop: asyncio.AbstractEventLoop | None = None

    def publish(self, msg: dict, per_user=None, only_user: str | None = None) -> None:
        if self.loop is None:
            return
        for ws, user in list(self.clients.items()):
            if only_user is not None and user != only_user:
                continue
            if ws in self.signals_only and msg.get("type") != "signal":
                continue
            out = per_user(user, msg) if per_user else msg
            asyncio.run_coroutine_threadsafe(self._send(ws, out), self.loop)

    def publish_trades(self, msg: dict) -> None:
        """Called on the event loop by the relay: only to screens that subscribed."""
        for ws in list(self.trade_subs):
            asyncio.create_task(self._send(ws, msg))

    async def _send(self, ws: WebSocket, msg: dict):
        try:
            await ws.send_json(msg)
        except Exception:
            self.clients.pop(ws, None)
            self.signals_only.discard(ws)
            self.trade_subs.discard(ws)

    def live_count(self) -> int:
        return len(self.clients)

    def phones(self, user: str | None = None) -> int:
        """Phone alert services connected now (optionally for one user)."""
        return sum(1 for ws in self.signals_only if user is None or self.clients.get(ws) == user)


hub = Hub()
log.listeners.append(lambda ev: hub.publish({"type": "activity", "event": ev}))
relay = TradeRelay([SYMBOLS[a] for a in ASSETS], hub.publish_trades, log)


ACTIONABLE = {"ORDER", "STOP_MOVE"}          # trade signals that notify the phone; fills and closes are feed-only


def check_delivery(newest: int) -> None:
    """10 minutes after actionable signals: every user whose phone has alerts must have confirmed them."""
    for user, seen in list(hub.phone_seen.items()):
        acked = hub.phone_ack.get(user, {}).get("id", 0)
        if acked < newest:
            msg = (f"signal #{newest} not confirmed by {user}'s phone after 10 minutes "
                   f"(last confirmed #{acked}); it is delivered when the phone reconnects")
            log.emit("delivery", msg, level="warn")
            admin_log.emit("delivery", msg, level="warn")


def run_cycle() -> list[dict]:
    events = engine.cycle()
    act = [e["id"] for e in events if e.get("type") in ACTIONABLE and e.get("id")]
    if act and hub.loop is not None:
        newest = max(act)
        hub.loop.call_soon_threadsafe(lambda: hub.loop.call_later(600, check_delivery, newest))
    for e in events:
        hub.publish({"type": "signal", "event": e}, per_user=lambda u, m: {**m, "event": scaled(m["event"], user_scale(u))})
    if events:
        phones = hub.phones()
        log.emit("notify", f"{len(events)} signal(s) delivered live to {phones} phone alert link(s) and "
                 f"{hub.live_count() - phones} open screen(s)" + ("" if phones else
                 " · no phone connected: phones fetch it when they reconnect (within 15 min)"),
                 level="info" if phones else "warn")
    hub.publish({"type": "cycle", "overview": engine.overview})
    return events


async def scheduler():
    """A cycle at start-up, then 20 s after every 4h bar close; heartbeat every 30 s."""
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
    tasks = [asyncio.create_task(scheduler())] if os.environ.get("KX_SCHEDULER", "1") != "0" else []
    if os.environ.get("KX_RELAY", "1") != "0":
        tasks += [asyncio.create_task(relay.run()), asyncio.create_task(relay.pump())]
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title=f"{PRODUCT_NAME} API", lifespan=lifespan)

CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "font-src 'self' data:; media-src 'self'; connect-src 'self' wss://fstream.binance.com; frame-ancestors 'none'; "
       "base-uri 'self'; form-action 'self'")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Security headers set by the app itself, so they hold behind any reverse proxy."""
    response = await call_next(request)
    h = response.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("X-Frame-Options", "DENY")
    h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    h.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
    h.setdefault("Content-Security-Policy", CSP)
    if os.environ.get("KX_SECURE_COOKIE") == "1":
        h.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    path = request.url.path
    if path.startswith("/api/"):
        h["Cache-Control"] = "no-store"
    elif path.startswith("/_next/static/"):
        h["Cache-Control"] = "public, max-age=31536000, immutable"      # content-hashed: never changes
    else:
        # pages, sounds, icons: always revalidate (cheap 304 via ETag). Without this, browsers reuse an old page
        # for hours after a deploy (heuristic caching), and new features seem not to arrive.
        h["Cache-Control"] = "no-cache"
    return response
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("KX_ORIGINS", "http://localhost:3000").split(","),
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


# --------------------------------------------------------------------------------- auth helpers
def _token(request: Request) -> str | None:
    h = request.headers.get("authorization", "")
    return h[7:] if h.lower().startswith("bearer ") else request.cookies.get(COOKIE)


def _set_cookie(response: Response, token: str, request: Request) -> None:
    secure = os.environ.get("KX_SECURE_COOKIE") == "1" or request.url.scheme == "https"
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="lax", secure=secure, path="/")


def current_user(request: Request, response: Response) -> dict:
    token = _token(request)
    user, renewed = auth.session_user(token)
    if not user:
        raise HTTPException(401, "Please sign in.")
    if renewed and request.cookies.get(COOKIE) == token:
        _set_cookie(response, token, request)
    return user


def super_admin(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "super_admin":
        raise HTTPException(403, "Super admin only.")
    return user


def _ip(request: Request) -> str:
    """Client address. Behind the reverse proxy uvicorn runs with --proxy-headers, which resolves the real
    client from X-Forwarded-For set by the trusted proxy; the raw header is never trusted here (spoofable)."""
    return request.client.host if request.client else "?"


# --------------------------------------------------------------------------------- public endpoints
client_error_limit = RateLimiter(max_failures=30, window=600, lockout=600)


class ClientError(BaseModel):
    message: str = Field("", max_length=2000)
    stack: str = Field("", max_length=6000)
    where: str = Field("", max_length=100)
    version: str = Field("", max_length=40)
    platform: str = Field("", max_length=40)


@app.post("/api/client-error")
def client_error(body: ClientError, request: Request):
    """Crash reports from the apps (also before sign-in), shown to the super admin. Rate-limited per IP."""
    key = f"ce:{_ip(request)}"
    if client_error_limit.locked(key):
        return {"ok": False}
    client_error_limit.fail(key)
    user, _ = auth.session_user(_token(request))
    who = user["username"] if user else "signed out"
    admin_log.emit("app.error", f"{body.platform or 'app'} {body.version} ({who}) at {body.where or '?'}: {body.message[:400]}",
                   level="error", data={"stack": body.stack[:3000]})
    return {"ok": True}


@app.get("/api/health")
def health():
    return {"ok": True, "product": PRODUCT_NAME, "time": now_ms(),
            "relay": {"connected": relay.connected, "trades": relay.count,
                      "last_trade_s_ago": round(time.time() - relay.last_trade, 1) if relay.last_trade else None}}


@app.get("/api/auth/captcha")
def get_captcha(request: Request):
    key = f"ip:{_ip(request)}"
    if captcha_throttle.locked(key):
        raise HTTPException(429, "Too many captcha requests. Wait a minute.")
    captcha_throttle.fail(key)                     # counts issuances: 20 per minute per IP
    try:
        return captcha.new()
    except OverflowError:
        raise HTTPException(503, "Too many pending captchas. Try again shortly.")


class Login(BaseModel):
    username: str
    password: str
    captcha_id: str
    captcha: str
    ready: bool = False


@app.post("/api/auth/login")
def login(body: Login, request: Request, response: Response):
    ip_key = f"ip:{_ip(request)}"
    keys = (f"user:{body.username.lower()}", ip_key)
    if (wait := limiter.locked(*keys)) > 0:
        raise HTTPException(429, f"Too many attempts. Try again in {wait // 60 + 1} minutes.")
    if not body.ready:
        raise HTTPException(400, "Please confirm you are ready for the trade.")
    if not captcha.verify(body.captcha_id, body.captcha):
        limiter.fail(ip_key)          # never the username: otherwise anyone could lock any account without solving it
        raise HTTPException(400, "The captcha didn't match. A new one has been loaded.")
    user = auth.authenticate(body.username, body.password)
    if not user:
        limiter.fail(*keys)
        raise HTTPException(401, "Wrong user ID or password.")
    limiter.success(*keys)
    token = auth.create_session(user["username"], request.headers.get("user-agent", ""))
    _set_cookie(response, token, request)
    admin_log.emit("auth", f"{user['username']} signed in")
    return {"user": user, "token": token, "expires_in": SESSION_SECONDS}


class Join(BaseModel):
    code: str
    username: str
    password: str = Field(min_length=8)
    captcha_id: str
    captcha: str


@app.post("/api/auth/join")
def join(body: Join, request: Request):
    keys = (f"ip:{_ip(request)}",)
    if (wait := limiter.locked(*keys)) > 0:
        raise HTTPException(429, f"Too many attempts. Try again in {wait // 60 + 1} minutes.")
    if not captcha.verify(body.captcha_id, body.captcha):
        limiter.fail(*keys)
        raise HTTPException(400, "The captcha didn't match. A new one has been loaded.")
    try:
        u = auth.redeem_invite(body.code, body.username, body.password)
    except AuthError as e:
        limiter.fail(*keys)
        raise HTTPException(400, str(e))
    admin_log.emit("auth", f"invited user '{u['username']}' joined (invited by {u['invited_by']})")
    return {"ok": True, "username": u["username"]}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response):
    if token := _token(request):
        auth.revoke(token)
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


# --------------------------------------------------------------------------------- signed-in endpoints
@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return {**user, "scale": user_scale(user["username"])}


@app.get("/api/meta")
def meta(user: dict = Depends(current_user)):
    return {"product": PRODUCT_NAME, "assets": [{"asset": a, "symbol": SYMBOLS[a], "name": DISPLAY[a]} for a in ASSETS],
            "lookbacks": LOOKBACKS, "timeframe": f"{BAR_HOURS}h", "risk_levels": RISK_LEVELS}


@app.get("/api/overview")
def overview(user: dict = Depends(current_user)):
    ov = engine.overview or {"settings": store.settings(), "markets": []}
    return {**ov, "settings": {**ov.get("settings", {}), "equity": user["equity"]}}


@app.get("/api/signals")
def signals(limit: int = 50, after_id: int | None = None, user: dict = Depends(current_user)):
    """Newest first. after_id returns only events newer than that id (the phone's catch-up after a gap)."""
    k = user_scale(user["username"])
    return [scaled(e, k) for e in store.events(min(limit, 500), after_id)]


@app.get("/api/positions")
def positions(user: dict = Depends(current_user)):
    s, k = engine.state or {}, user_scale(user["username"])
    return {"positions": [scaled(p, k) for p in s.get("positions", {}).values()],
            "orders": [scaled(o, k) for o in s.get("pending", {}).values()], "equity": user["equity"]}


@app.get("/api/performance")
def performance(user: dict = Depends(current_user)):
    return engine.performance


@app.get("/api/chart/{asset}")
def chart(asset: str, user: dict = Depends(current_user)):
    asset = asset.upper()
    if asset not in SYMBOLS:
        raise HTTPException(404, f"unknown asset {asset}")
    if asset not in engine.charts:
        raise HTTPException(503, "The engine is still running its first cycle. Charts appear in a moment.")
    k = user_scale(user["username"])
    c = engine.charts[asset]
    return {**c, "positions": [scaled(p, k) for p in c["positions"]], "orders": [scaled(o, k) for o in c["orders"]]}


# Live candles straight from Binance USD-M futures, including the candle still forming, so charts are
# current to the second and independent of the 4h engine cycle. Cached briefly: many screens, one request.
CANDLE_INTERVALS = ("1m", "5m", "15m", "1h", "4h")
_candles: dict[tuple, tuple[float, dict]] = {}


async def fetch_klines(symbol: str, interval: str, limit: int) -> list:
    async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "koroux/1.0"}) as http:
        r = await http.get(FAPI, params={"symbol": symbol, "interval": interval, "limit": limit})
        r.raise_for_status()
        return r.json()


@app.get("/api/candles/{asset}")
async def candles(asset: str, interval: str = "4h", limit: int = 300, user: dict = Depends(current_user)):
    asset = asset.upper()
    if asset not in SYMBOLS:
        raise HTTPException(404, f"unknown asset {asset}")
    if interval not in CANDLE_INTERVALS:
        raise HTTPException(400, f"interval must be one of {', '.join(CANDLE_INTERVALS)}")
    limit = 1000 if limit > 500 else 500 if limit > 300 else 300
    key = (asset, interval, limit)
    hit = _candles.get(key)
    if hit and time.time() - hit[0] < 3.0:
        return hit[1]
    try:
        rows = await fetch_klines(SYMBOLS[asset], interval, limit)
        out = {"asset": asset, "symbol": SYMBOLS[asset], "interval": interval, "source": "binance-futures-live",
               "candles": [{"time": int(k[0]) // 1000, "open": float(k[1]), "high": float(k[2]), "low": float(k[3]),
                            "close": float(k[4])} for k in rows]}
    except Exception as e:
        if interval == "4h" and asset in engine.charts:          # the engine's closed bars are better than nothing
            out = {"asset": asset, "symbol": SYMBOLS[asset], "interval": "4h", "source": "engine",
                   "candles": engine.charts[asset]["candles"]}
        else:
            raise HTTPException(503, f"Live candles are unavailable from this server ({type(e).__name__}).")
    if len(_candles) > 64:
        _candles.clear()
    _candles[key] = (time.time(), out)
    return out


@app.get("/api/activity")
def activity(limit: int = 200, user: dict = Depends(current_user)):
    return log.recent(min(limit, 2000))


class Settings(BaseModel):
    equity: float | None = Field(None, gt=0)
    risk_level: str | None = None
    sizing: str | None = None              # "shadow" (default) or "live": model sizing, super admin only


@app.put("/api/settings")
async def update_settings(s: Settings, user: dict = Depends(current_user)):
    if s.equity is not None:
        auth.set_equity(user["username"], s.equity)
    if s.risk_level is not None:
        if user["role"] != "super_admin":
            raise HTTPException(403, "Only the super admin can change the risk level.")
        if s.risk_level not in RISK_LEVELS:
            raise HTTPException(400, f"risk_level must be one of {list(RISK_LEVELS)}")
        store.update_settings(risk_level=s.risk_level)
        admin_log.emit("settings", f"risk level set to {s.risk_level} by {user['username']}")
        log.emit("settings", f"platform risk level set to {s.risk_level}")
        asyncio.create_task(asyncio.to_thread(run_cycle))
    if s.sizing is not None:
        if user["role"] != "super_admin":
            raise HTTPException(403, "Only the super admin can change model sizing.")
        if s.sizing not in ("shadow", "live"):
            raise HTTPException(400, 'sizing must be "shadow" or "live"')
        if s.sizing == "live" and not engine.sizer.available:
            raise HTTPException(409, f"The sizing model is not available on this server ({engine.sizer.error}).")
        store.update_settings(sizing=s.sizing)
        admin_log.emit("settings", f"model sizing set to {s.sizing} by {user['username']}")
        log.emit("settings", f"model sizing: {s.sizing}")
        asyncio.create_task(asyncio.to_thread(run_cycle))
    return {"equity": auth.user(user["username"])["equity"], **store.settings()}


class Token(BaseModel):
    token: str
    platform: str = "unknown"


@app.post("/api/push/register")
def register(t: Token, user: dict = Depends(current_user)):
    store.add_token(t.token, t.platform, now_ms(), user["username"])
    admin_log.emit("notify", f"{user['username']} enabled notifications on {t.platform}")
    return {"ok": True}


@app.delete("/api/push/register")
def unregister(t: Token, user: dict = Depends(current_user)):
    store.disable_token(t.token)
    return {"ok": True}


@app.post("/api/push/test")
async def push_test(user: dict = Depends(current_user)):
    ev = {"ts": now_ms(), "type": "TEST", "asset": "BTC", "label": "TEST", "demo": True,
          "title": "KorouX test alert", "body": "This is how a new order will sound and look."}
    hub.publish({"type": "signal", "event": ev}, only_user=user["username"])      # only the caller's screens
    sent = await asyncio.to_thread(push.send, [ev], user["username"])            # and only the caller's devices
    return {"ok": True, "sent": sent}


@app.post("/api/engine/run")
async def run_now(user: dict = Depends(super_admin)):
    events = await asyncio.to_thread(run_cycle)
    return {"events": len(events)}


# --------------------------------------------------------------------------------- super admin
class FreshStart(BaseModel):
    confirm: str


@app.post("/api/admin/fresh-start")
async def fresh_start(body: FreshStart, admin: dict = Depends(super_admin)):
    """Removes every open trade and pending order, clears the signal feed and restarts the paper account now."""
    if body.confirm.strip().upper() != "FRESH START":
        raise HTTPException(400, 'Type "FRESH START" to confirm.')
    info = await asyncio.to_thread(engine.fresh_start, admin["username"])
    admin_log.emit("admin", f"fresh start by {admin['username']}: {info['closed_positions']} trades, "
                   f"{info['cancelled_orders']} orders and {info['cleared_signals']} signals removed")
    hub.publish({"type": "fresh_start", "info": info})
    events = await asyncio.to_thread(run_cycle)                 # new account: announce any order due right now
    return {**info, "new_orders": len(events)}


class NewInvite(BaseModel):
    days: int = Field(7, ge=1, le=30)
    note: str = ""


@app.post("/api/admin/invites")
def new_invite(body: NewInvite, admin: dict = Depends(super_admin)):
    inv = auth.create_invite(admin["username"], body.days, body.note)
    admin_log.emit("auth", f"invite created by {admin['username']} ({body.note or 'no note'})")
    return inv


@app.get("/api/admin/invites")
def list_invites(admin: dict = Depends(super_admin)):
    return auth.invites()


@app.get("/api/admin/lab")
def lab(admin: dict = Depends(super_admin)):
    """Model sizing: the live account next to the same signals sized by the model, since the paper account began."""
    lab = engine.lab or {"mode": store.settings().get("sizing", "shadow"), "available": engine.sizer.available,
                         "error": engine.sizer.error, "waiting": True}       # before the first cycle
    if not lab.get("available") or "current" not in lab:
        return lab
    eq = admin["equity"]                                        # profit in this user's capital
    return {**lab, **{k: {**lab[k], "profit_usdt": lab[k]["return_pct"] / 100 * eq} for k in ("current", "model_sized")}}


@app.get("/api/admin/activity")
def admin_activity(limit: int = 200, admin: dict = Depends(super_admin)):
    return admin_log.recent(min(limit, 1000))


@app.get("/api/admin/users")
def list_users(admin: dict = Depends(super_admin)):
    """Users, with their phone alert link: connected now, and the last time it was in touch (ms)."""
    return [{**u, "phone_connected": hub.phones(u["username"]) > 0, "phone_seen": hub.phone_seen.get(u["username"]),
             "phone_ack": hub.phone_ack.get(u["username"])} for u in auth.users()]


@app.get("/api/admin/health")
def health_check(admin: dict = Depends(super_admin)):
    """Go-live checklist: every part of the signal chain, plus the live account against the tested ranges."""
    now, ov, st = now_ms(), engine.overview or {}, engine.state or {}
    items = []

    def item(name, ok, detail, warn=False):
        items.append({"name": name, "status": "ok" if ok else ("warn" if warn else "fail"), "detail": detail})

    src = ov.get("source", "unknown")
    item("Market data", src == "binance-futures-live", f"source: {src}" + ("" if src == "binance-futures-live" else
         " (the live Binance API is not reachable; signals would lag a day)"))
    last = ov.get("last_cycle")
    item("Engine cycle", bool(last) and now - last < (BAR_HOURS * 3600 + 900) * 1000,
         f"last cycle {round((now - last) / 60000)} min ago" if last else "no cycle yet")
    bars = st.get("last_bar", {})
    stale = [a for a, t in bars.items() if now / 1000 - t > (3 * 86400 if a in ("GOLD", "SILVER") else 9 * 3600)]
    item("Latest 4h bars", bool(bars) and not stale, "all markets current" if bars and not stale else f"stale: {', '.join(stale) or 'none yet'}")
    age = time.time() - relay.last_trade if relay.last_trade else None
    item("Live prices (server relay)", relay.connected and age is not None and age < 120,
         f"{'connected' if relay.connected else 'not connected'}, last trade {round(age)} s ago" if age is not None else
         ("connected, waiting for trades" if relay.connected else "not connected"), warn=True)
    item("Model sizing", engine.sizer.available, f"{engine.lab.get('mode', 'off')} · trained to "
         f"{engine.sizer.info.get('trained_through', '')[:10]}" if engine.sizer.available else engine.sizer.error, warn=True)
    phones = {u: hub.phones(u) > 0 for u in hub.phone_seen}
    item("Phone alerts", any(phones.values()), ", ".join(f"{u}: {'connected' if c else 'offline'}" for u, c in phones.items())
         or "no phone has connected yet: open the app and enable notifications", warn=True)
    newest = max((e["id"] for e in store.events(50) if e.get("type") in ACTIONABLE), default=0)
    acks = {u: hub.phone_ack.get(u, {}).get("id", 0) for u in hub.phone_seen}
    item("Signal delivery", all(a >= newest for a in acks.values()) if acks else not newest,
         (f"newest signal #{newest}; confirmed: " + (", ".join(f"{u} #{a}" for u, a in acks.items()) or "no phone yet")) if newest
         else "no signals yet",
         warn=True)
    ps = ov.get("paper_start")
    item("Paper account", True, (f"since {pd.Timestamp(ps, unit='s'):%Y-%m-%d %H:%M} UTC · " if ps else "starts at the first cycle · ") + \
         f"risk {store.settings().get('risk_level')} · {ov.get('positions', 0)} open, {ov.get('orders', 0)} pending")
    return {"items": items, "promise": engine.promise, "ok": all(i["status"] == "ok" for i in items)}


class NewUser(BaseModel):
    username: str
    password: str = Field(min_length=8)


@app.post("/api/admin/users")
def create_user(body: NewUser, admin: dict = Depends(super_admin)):
    try:
        return auth.create_user(body.username, body.password, "user", invited_by=admin["username"])
    except AuthError as e:
        raise HTTPException(400, str(e))


class Active(BaseModel):
    active: bool


@app.put("/api/admin/users/{username}")
def set_active(username: str, body: Active, admin: dict = Depends(super_admin)):
    auth.set_active(username, body.active)
    return auth.user(username)


# --------------------------------------------------------------------------------- websocket
@app.websocket("/ws")
async def ws(websocket: WebSocket):
    token = websocket.cookies.get(COOKIE) or websocket.query_params.get("token")
    user, _ = auth.session_user(token)
    await websocket.accept()
    if not user:
        await websocket.close(code=4401)
        return
    hub.clients[websocket] = user["username"]
    if websocket.query_params.get("mode") == "signals":
        hub.signals_only.add(websocket)
        hub.phone_seen[user["username"]] = now_ms()
    elif websocket.query_params.get("trades") == "1":
        hub.trade_subs.add(websocket)
    try:
        if websocket in hub.signals_only:
            last = store.events(1)
            await websocket.send_json({"type": "hello", "user": user["username"], "last_id": last[0]["id"] if last else 0})
        else:
            await websocket.send_json({"type": "hello", "activity": log.recent(150), "overview": engine.overview,
                                       "user": user["username"]})
        while True:
            text = await websocket.receive_text()
            if websocket in hub.signals_only:
                hub.phone_seen[user["username"]] = now_ms()
                if text.startswith("ack:"):                       # the phone confirms it handled a signal
                    try:
                        sid = int(text[4:])
                        prev = hub.phone_ack.get(user["username"], {}).get("id", 0)
                        hub.phone_ack[user["username"]] = {"id": max(sid, prev), "at": now_ms()}
                    except ValueError:
                        pass
                    continue
            if text == "ping":
                await websocket.send_json({"type": "pong", "ts": now_ms()})
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in hub.signals_only:
            hub.phone_seen[user["username"]] = now_ms()
        hub.clients.pop(websocket, None)
        hub.signals_only.discard(websocket)
        hub.trade_subs.discard(websocket)


# --------------------------------------------------------------------------------- web app (same origin)
WEB_DIR = Path(os.environ.get("KX_WEB_DIR", Path(__file__).resolve().parents[3] / "web" / "out"))
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
