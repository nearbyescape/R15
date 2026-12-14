# KorouX: private crypto signal terminal

A private, invite-only trading terminal (koroux.chaliyaboy.com) and Telegram bot that publish crypto
signals validated out-of-sample on 2017–2026 Binance data, and track every signal to its result.

**The channel publishes strategy D only**, so every posted signal plans a reward of at least 1.5× its risk
(stop 1R, trailing stop, stretch target 6R). A, B and C run in *shadow*: they are tracked on the website
and in the admin console but not posted, because they trade a small target against a wide stop
(about 1 : 0.2). Any of them can be switched live from *Admin → Strategies*.

| | Strategy | Out-of-sample (2022 → Oct 2026) |
|---|---|---|
| A | **Regime Pullback** `RGP-4H`: RSI(2) washout inside a coin + BTC trend | 1,800 signals · 90.5% win rate · PF 1.30 |
| B | **Sweep Reversal** `RSR-4H`: failed breakdown/breakout of the 4-day range | 947 signals · 88.3% · PF 1.47 |
| C | **ML-Ranked** `MLR-4H`: LightGBM, top ~7% confidence (threshold 0.881), retrained quarterly | 4,168 signals · 87.9% · PF 1.47 |
| D | **ML Swing** `MLS-4H`: second LightGBM model (top 5%), confirmed by C's model; stop 2 ATR, then a trailing stop | 554 published · 51.1% · PF 1.40 · avg win +1.38R / loss −1.0R · max fall 11.7% alone |
| | **Published channel A+B+C (09:00–23:00 IST), live targets and stops** | about 2.1 signals a day · 89.2% win rate · PF 1.48 · +66% at 0.5% risk · max fall 8.5% |
| | **Published channel A+B+C+D** | about 2.4 signals a day · 84.3% win rate · PF 1.46 · +197% at 0.5% risk · max fall 17.9% |
| | **Published channel as shipped: D only** | about 2 signals a week · 51.1% win rate · PF 1.40 · +79% at 0.5% risk · max fall 11.7% |

D is the professional-style strategy: a fixed 1R stop, no fixed target. After a 4H close at +1R the stop moves
just past the entry and then trails 2 ATR behind the best 4H close in steps of 0.5R, each posted to members, so winners run (exits: 47% stop, 36%
trailing stop, 14% time, 3% stretch target at 6R). It is taken only when C's model agrees on the direction and
holds at most 3 open signals in one direction; both rules were chosen on 2022–23 and checked on 2024–26, and they
halve D's worst fall. Fixed 1:1.5 and 1:2 targets were tested too and did worse; so did tighter stops on A and B,
a gold strategy, 1:2 trend strategies and a shorter coin list (`research/results/trend_rr2.txt`).

**The terminal.** The chart fills the screen: drag to move, scroll or pinch to zoom, 15m / 30m / 1H / 4H / 1D
candles straight from Binance Futures, support and resistance lines for 1D, 4H, 1H, 30m and 15m (swing highs
and lows merged within 0.6 × ATR), and every active signal's entry, stop and targets on the chart.

**Accounts.** One super admin (`ADMIN_USERNAME` / `ADMIN_PASSWORD`). Members join only with a personal
invitation link from *Admin → Members & invitations*; each link creates one account and stops working the
moment that account exists (unused links expire after `INVITE_DAYS`). Disabling a member signs them out at once.

A, B and C signals (when live) carry three targets: **TP1 / TP2 / TP3 at 0.5 / 1.0 / 1.5 × ATR**, closing 50 / 30 / 20%
of the position, with the stop moved to entry once TP1 fills. Over 2022–26 that kept the win rate (89.3%) and
return per signal, while 45% of signals also reached TP2 and 30% TP3
([research §4](docs/crypto-signal-strategy-research.md#multiple-targets-tp1--tp2--tp3)).
D signals have a trailing stop instead: every move of at least 0.5R is posted to the channel and drawn on the chart.

A **risk guard** shows members their open risk (signals still before TP1) on the website and in Telegram, pins
member rules in the channel, warns administrators early when live results leave the tested range, and lets them
pause all new signals at once ([deployment §5](docs/deployment.md#5-strategy-controls-the-kill-switch-and-the-risk-guard)).

## Repository

| Path | What |
|---|---|
| [`docs/crypto-signal-strategy-research.md`](docs/crypto-signal-strategy-research.md) | Research report: what was tested, what survived, why |
| [`docs/deployment.md`](docs/deployment.md) | Docker deployment, Telegram (@BotFather) setup, operations, security |
| `research/` | Backtesting harness, results, the production ML model |
| `backend/` | Python: signal engine, FastAPI API, Telegram bot, PostgreSQL schema (Alembic) |
| `frontend/` | React + TypeScript dashboard, served by nginx |
| `docker-compose.yml` | Production stack (db, migrate, api, engine, web, daily backups, optional Caddy TLS) |
| `.github/workflows/ci.yml` | CI: lint, tests, migrations, frontend build, Docker build and a search-blocking smoke test |

## Quick start

```bash
cp .env.example .env        # set POSTGRES_PASSWORD, SECRET_KEY, ADMIN_PASSWORD, Telegram
docker compose build
docker compose run --rm engine python -m app.cli preflight --send   # launch checks: must end with READY
docker compose up -d
open http://localhost:8080
```

Signals are published during a session, **09:00 AM – 11:00 PM IST** by default (`SESSION_*` in
`.env`). The Telegram channel gets a greeting at the start, every signal with its TP1 / TP2 / TP3 /
SL updates as replies (silent overnight), and a summary of the day at the end. See
[deployment §3](docs/deployment.md#3-telegram-with-botfather).

The website is private by default: everything sits behind the admin login (password and a
self-hosted arithmetic question), and search engines are blocked (robots.txt + `X-Robots-Tag` + meta
tag). See [deployment §4](docs/deployment.md#4-private-site-and-search-engine-blocking-both-default).

## Development

```bash
# backend
cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
python -m pytest            # unit, API, Telegram; parity + engine E2E tests run when research data exists
ruff check .

# frontend (proxies /api to 127.0.0.1:8000)
cd frontend && npm ci && npm run dev
```

CI runs on every push. The parity and engine E2E tests need the research candles
(`python research/data/fetch_klines.py`, ~90 MB), so CI skips them; run them locally before
changing anything in `backend/app/core` or `backend/app/engine`.

The engine's signals are tested against the research harness:
- `backend/tests/test_parity.py` checks rules, all 48 ML features and model scores, and that a
  replay reproduces every research trade.
- `backend/tests/test_engine_replay.py` drives the real engine candle by candle and compares its
  signals with that replay.

*Research and education only, not investment advice.*
