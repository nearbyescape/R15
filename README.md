# KorouX

A private trend-following signal platform for **BTC, ETH, Gold and Silver** USDT-M perpetual futures on
Binance. A research engine finds and validates the strategy; a live engine turns it into orders you place
yourself, shown on a web dashboard and a mobile app with real-time prices and a millisecond log of
everything the machine does.

Access is private: one **super admin**, plus users they invite.

## What's in the repository

| Folder | What it is |
|---|---|
| `backend/trader/` | Research engine: data, backtester, strategies, walk-forward and robustness studies |
| `backend/trader/live/` | Live signal engine, API (FastAPI + WebSocket), auth, push notifications |
| `web/` | Web dashboard (Next.js, static export served by the API) |
| `mobile/` | Mobile app (Expo / React Native, iOS + Android) |
| `assets/` | Brand assets (from the supplied logo) and the signature notification sound |
| `reports/` | Every research and backtest report |
| `docs/PLAN.md` | Roadmap and the findings behind each decision |

## The strategy, in one paragraph
Every 4 hours the engine checks whether each market is above or below its 200-candle EMA (long-only or
short-only). It enters when a candle closes beyond the 20, 35, 55, 75 or 100-candle high/low (five
independent sleeves at 1/5 size). Stops start at, and ratchet toward, the breakout channel's midline. Position
size is set by a fixed risk per trade, implied volatility (Deribit DVOL, CBOE GVZ) and a 10% portfolio
volatility target, with caps on total risk and leverage. Entries are limit orders. Trades are held until the
stop is hit. See `docs/PLAN.md` and `reports/` for the evidence, including what was tried and rejected.

## Production
KorouX runs at **https://koroux.chaliyaboy.com** on a Docker VPS shared with other sites.
`docker compose up -d --build` starts the app on `127.0.0.1:8015` only, without taking ports 80/443. Your
existing reverse proxy adds the domain; configs for nginx, Nginx Proxy Manager, Traefik, nginx-proxy, Caddy
and Apache are in `deploy/`. The step-by-step guide is in **[docs/DEPLOY.md](docs/DEPLOY.md)**.

## Run it locally

### 1. Backend (API + live engine)
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e "backend[dev,ml,live]"
cd backend
python -m trader download                                   # market history for research (optional for live)
python -m trader.live.admin create-superadmin <your-id>     # asks for a password (8+ chars)
uvicorn trader.live.api:app --host 0.0.0.0 --port 8000
```
The engine runs a cycle at start-up and 20 seconds after every 4h candle closes.

**Binance's live futures API blocks some regions (including US servers).** Host the API in a region it
serves, such as AWS Mumbai or Singapore. Where the live API is blocked, the engine automatically falls back to
Binance's public archive, which lags by about a day. That fallback is fine for development, not for trading.

### 2. Web dashboard
```bash
cd web && npm ci && npm run build      # writes web/out, which the API serves at /
```
Open `http://<server>:8000/`. Web and API share one origin, so the session cookie just works.
For live-reload development: `NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev` (the API allows
`http://localhost:3000` by default; change it with `KX_ORIGINS`).

### 3. Mobile app
```bash
cd mobile && npm ci
npx expo start                     # uses https://koroux.chaliyaboy.com by default
EXPO_PUBLIC_API_URL=http://<lan-ip>:8000 npx expo start         # or point it at a local backend
```
- **Push notifications** need a development or store build and an Expo project ID:
  `npx eas init` writes it to `app.json` (`extra.eas.projectId`), then `npx eas build`.
- **The signature sound** `signal.wav` is bundled through the `expo-notifications` plugin and used for every
  alert on a high-priority Android channel. Nothing is requested at install: the app asks for
  notification permission only when the user taps *Enable notifications*.

## Accounts and security
- **Sign-in:** user ID and password, a self-hosted captcha (a PNG drawn by the server, no third-party
  service) and the "Are you ready for the trade?" checkbox, which reveals the login button.
- **Sessions:** last **7 days** and renew while in use. The web uses an HttpOnly, SameSite=Lax cookie; the
  app keeps its token in the device keychain.
- **Passwords:** PBKDF2-SHA256 with 310k iterations.
- **Lockout:** 5 failed logins per user ID or IP address lock that key for 15 minutes.
- **Admin page:** the super admin creates **one-time invite codes** (with a join link), adds or disables
  users, and sets the platform risk level. Each user sets their own capital, and every order size is scaled
  to it.
- **Command line:** `python -m trader.live.admin invite --note "Name"`, `... users`, `... reset-password <id>`.
- **Production:**
  - Serve behind HTTPS and set `KX_SECURE_COOKIE=1`.
  - Keep `backend/data/` (the SQLite database) backed up.
  - For a first start without the CLI, you can set `KX_ADMIN_USER` / `KX_ADMIN_PASSWORD` once.

## Holding guidance
Every open position shows:
- the system's rule (keep it until the stop is hit)
- a countdown to the next stop update (each 4h close)
- how long similar trades have typically lasted, and a "review by" time (longer than 90% of past trades)
- the maximum loss if stopped now, or that profit is locked in

Pending limit orders show how long they remain valid.

## Research commands
```bash
python -m trader research | phase2 | search | sleeves | meta | refine | recent | moretrades
pytest -q
```

## Important
KorouX shows signals from a systematic model for research and paper trading. Futures trading carries a high
risk of loss, and backtested or simulated results overstate live results (plan on roughly half the backtested
risk-adjusted return). You place and manage every order yourself.
