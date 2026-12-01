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
| `backend/trader/live/` | Live signal engine, API (FastAPI + WebSocket), auth, live signal stream |
| `web/` | Web dashboard (Next.js, static export served by the API) |
| `mobile/` | Android app (React Native + Kotlin live-alert service, no Firebase) |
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

### 3. Android app
A native Android app (React Native + a Kotlin live-alert service), signed in against the same server as the
web dashboard. **No Firebase or Google services:** the app's foreground service keeps one private WebSocket
to your server and shows each signal with KorouX's own sounds. The full guide (building the APK on GitHub
Actions with your own key, installing it, battery settings) is in **[docs/ANDROID.md](docs/ANDROID.md)**.
```bash
cd mobile && npm ci
npx expo prebuild -p android && cd android && ./gradlew assembleRelease
```
- **Two signature sounds** (`koroux_order.wav`, a rising three-note chime, and `koroux_update.wav`, a soft
  two-note tone) on two Android channels, *New orders* and *Trade updates*. Regenerate them with
  `python scripts/make_sounds.py`.
- **Permissions on demand:** nothing is requested at install. The app asks for notification permission (and
  the battery-optimisation exemption) only when the user taps *Enable notifications*.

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
- **Fresh start** (admin page on the web, *You* tab in the app; super admin only, confirmation required):
  removes every open trade and pending order, clears the signal feed and restarts the paper account from the
  latest 4h bar. No "closed" alerts are sent for the removed trades, and from then on trades open only on new
  breakouts. Exchange positions are never touched.

## Signals and what to expect
- **Notifications are signals only:** new orders (one per market per 4h cycle) and stop moves (one per cycle).
  Fills and closes go to the feed only. Stops move only in steps of at least 0.25R, which gives the same tested
  results with far fewer stop updates to type in by hand.
- **Delivery receipts:** the phone confirms every signal; unconfirmed signals after 10 minutes are logged and shown
  on the admin **Go-live status** card.
- **Expected (Jan 2024-Nov 2026, four markets, Standard risk):** about 10 new trades a week (usually 3-18):
  BTC ~3.5, ETH ~3.3, Gold ~1.8, Silver ~1.9, arriving in a few bursts. Win rate ~36%: many small losses, paid for
  by fewer, larger winners; ~22% a year with a worst fall of ~10%. A typical 4 weeks is flat to slightly up
  (median +0.35%, usually -2.7% to +7%); the year is made by a few big trends.

## Model sizing (Lab)
A gradient-boosted model (meta-labeling) rates every breakout signal from the market at the signal bar and sizes
it x0.5 to x1.5: strong breakouts larger, weak ones smaller; on average sizes stay about the same. In research it
raised return by about a third at the same drawdown in Jan 2024-May 2026 (`reports/expand-*`, `frontier-*`).
- **Shadow (default):** the engine runs a second, model-sized paper account beside the live one and shows both on
  the admin page's **Lab** card, counted only after the model's training data ends (out of sample). Every new
  order also shows the model's rating (strong / average / weak) for information.
- **Live:** one switch on the Lab card. Order sizes then include the model's rating; trades are unchanged.
- **Retrain** on fresh research data with `python -m trader sizing-train` (writes
  `backend/trader/live/models/sizing.joblib`), then rebuild the image. scikit-learn is pinned to the version that
  trained the file; if the file or version doesn't match, the engine runs without model sizing and says why.

## Live charts and signals
- **Candles** come from `/api/candles/{asset}?interval=1m|5m|15m|1h|4h`, which the server fetches from Binance
  USD-M futures (cached for 3 s). Each chart then streams its own candles from Binance and folds every trade tick
  into the forming candle, so charts are current to the second and independent of the 4h engine cycle. On 1m,
  15m and 1h the price scale follows the candles; the engine's 4h levels are drawn as steps.
- **Signals:** every signal shows a live trade bar in R (1R = the risk at entry), with the stop, entry, live
  price and any profit the stop has locked in, plus live P&L or the distance to the limit. A *Next signals*
  strip shows how close each market is to its next breakout, with a countdown to the 4h close. Tap a signal for
  its full card: what to do on Binance step by step, every number (tap to copy) and why the engine fired.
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
