# Trading Platform

A personal research and signal platform for **BTC, ETH, Gold, Silver and US Oil** on Binance
USD-M perpetuals. It finds strategies that survive realistic costs and walk-forward testing, then
(in later phases) sends signals with entry, stop-loss, target and position size. You place the
trades yourself.

See [docs/PLAN.md](docs/PLAN.md) for the roadmap and [reports/](reports/) for research results.

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e "backend[dev]"
cd backend
python -m trader download                      # Binance perps (15m) + Yahoo proxies (1h)
python -m trader research                      # Phase 1 walk-forward study -> reports/
python -m trader phase2                        # Phase 2 portfolio study with holdout -> reports/
python -m trader search                        # strategy search, trial log, deflated Sharpe -> reports/
python -m trader backtest BTC trend_breakout -p n_entry=55
pytest -q
```

## What the backtester accounts for
- Fills at the next bar's open after a signal (no look-ahead; tested)
- Binance taker fee 0.05% per side, 1–4 bps slippage, real historical Binance funding for crypto
  (flat 0.01%/8h elsewhere)
- Stops that gap fill at the open; when a stop and a target are hit in the same bar, the stop is assumed hit first
- 1% risk per trade, 3x leverage cap, and a skip on trades whose costs exceed 25% of the risk
- Worst-case Indian tax view: 30% of every winning trade, with no loss set-off

## Layout
```
backend/trader/
  config.py      instruments, fees, risk defaults
  data.py        Binance archive + Yahoo download, caching, resampling
  indicators.py  EMA, ATR, RSI, Bollinger, ADX, Donchian
  strategies.py  trend_breakout (4h), ema_momentum (1h), bb_reversion (15m)
  backtest.py    bar-by-bar execution engine, single instrument or shared-capital portfolio
  metrics.py     return, drawdown, Sharpe, profit factor, R-multiples, after-tax
  research.py    walk-forward optimisation (out-of-sample results only)
  portfolio.py   multi-asset trend portfolio, holdout test, sensitivity, Monte Carlo
  search.py      strategy search: two-period rule, survivorship-free universes, stress tests
  report.py      markdown report
backend/tests/   engine, portfolio, session and no-look-ahead tests
```
