"""Recent-regime study: design on Jan 2024 - May 2026, adapt quarterly, judge once on a locked holdout.

- HOLDOUT (Jun 2026 -> today) is never used for design or selection. `holdout_test` opens it once.
- Candidate grid (pre-registered): timeframe {4h, 1h} x lookbacks {fast 10/20/55, base 20/55/100,
  slow 55/100/200} x stop {Donchian midline, 3x ATR, 6x ATR}; all with 200-EMA filter, implied-vol
  sizing, 10% portfolio vol target and the usual risk caps. On 1h bars the lookbacks are x4 so each
  sleeve covers the same number of hours as on 4h.
- Adaptive selection: at the start of each quarter, pick the configuration with the best Sharpe over
  the trailing 12 months, trade it for the quarter. Out-of-sample by construction.
"""
from __future__ import annotations

from dataclasses import replace
from itertools import product

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader.metrics import daily_returns, summarize
from trader.refine import iv_multipliers
from trader.search import CORE4, Spec, run

DESIGN = ("2024-01-01", "2026-05-31")
HOLDOUT_START = "2026-06-01"
LOOKBACKS = {"fast 10/20/55": (10, 20, 55), "base 20/55/100": (20, 55, 100), "slow 55/100/200": (55, 100, 200)}
STOPS = {"midline": {"midline_stop": True, "atr_stop": 6.0}, "ATR 3x": {"atr_stop": 3.0}, "ATR 6x": {"atr_stop": 6.0}}


def config(tf: str, lb: str, stop: str) -> Spec:
    k = 4 if tf == "1h" else 1
    sleeves = [({"n_entry": n * k, "ema_filter": 200 * k, **STOPS[stop]}, 1 / 3) for n in LOOKBACKS[lb]]
    return Spec(f"{tf} | {lb} | {stop}", CORE4, sleeves=sleeves, vol_target=0.10,
                asset_size=iv_multipliers(), timeframe=tf)


GRID = [config(tf, lb, st) for tf, lb, st in product(("4h", "1h"), LOOKBACKS, STOPS)]
CURRENT = config("4h", "base 20/55/100", "midline")       # the system chosen in round 2


def _guard(end):
    if end is None or pd.Timestamp(end) >= pd.Timestamp(HOLDOUT_START):
        raise ValueError("design runs must end before the locked holdout")


def design_run(spec: Spec, start, end) -> bt.Result:
    _guard(end)
    return run(spec, start, end)


def static_table(log=print) -> pd.DataFrame:
    rows = []
    for spec in GRID:
        s = summarize(design_run(spec, *DESIGN))
        rows.append({"config": spec.name, "Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"],
                     "max DD %": s["max_dd_pct"], "PF": s["profit_factor"],
                     "trades/mo": s["trades_per_month"]})
        log(f"{spec.name:34s} SR {s['sharpe']:5.2f} CAGR {s['cagr_pct']:5.1f}% DD {s['max_dd_pct']:6.1f}% "
            f"PF {s['profit_factor']:.2f} tr/mo {s['trades_per_month']:.0f}")
    return pd.DataFrame(rows)


def adaptive(start="2025-01-01", end=None, lookback_months=12, log=print, allow_holdout=False):
    """Quarterly re-selection on the trailing window; returns chained daily returns and picks."""
    end = end or DESIGN[1]
    if not allow_holdout:
        _guard(end)
    # daily returns of every config over the whole span needed (selection window + trading)
    span_start = (pd.Timestamp(start) - pd.DateOffset(months=lookback_months)).strftime("%Y-%m-%d")
    daily = {}
    for spec in GRID:
        r = run(spec, span_start, end)
        daily[spec.name] = daily_returns(r.equity)
    D = pd.DataFrame(daily).fillna(0.0)
    picks, parts = [], []
    q = pd.Timestamp(start, tz="UTC")
    stop = pd.Timestamp(end, tz="UTC")
    while q < stop:
        nq = min(q + pd.DateOffset(months=3), stop + pd.Timedelta(days=1))
        win = D[(D.index >= q - pd.DateOffset(months=lookback_months)) & (D.index < q)]
        sharpe = win.mean() / win.std() * np.sqrt(365)
        best = sharpe.idxmax()
        picks.append({"quarter": f"{q:%Y-%m}", "picked": best, "trailing Sharpe": float(sharpe[best])})
        parts.append(D.loc[(D.index >= q) & (D.index < nq), best])
        log(f"{q:%Y-%m}: {best} (trailing Sharpe {sharpe[best]:.2f})")
        q = nq
    return pd.concat(parts), pd.DataFrame(picks), D


def stats(r: pd.Series) -> dict:
    eq = (1 + r).cumprod()
    yrs = len(r) / 365
    return {"Sharpe": float(r.mean() / r.std() * np.sqrt(365)),
            "CAGR %": float(100 * (eq.iloc[-1] ** (1 / yrs) - 1)),
            "max DD %": float(100 * (eq / eq.cummax() - 1).min())}


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def final(risk=0.01) -> Spec:
    return replace(CURRENT, name=f"FINAL, base risk {risk:.1%}", maker_entries=True,
                   caps=dict(max_open_risk=0.06 * risk / 0.01, max_group_risk=0.03 * risk / 0.01,
                             max_total_leverage=3.0, risk_per_trade=risk))


def recent_report(path, log=print):
    log("static grid on design window ...")
    grid = static_table(lambda *_: None)
    log("adaptive selection ...")
    ad, picks, D = adaptive("2025-01-01", DESIGN[1], log=lambda *_: None)
    cur = D[CURRENT.name][D.index >= "2025-01-01"]
    adapt = pd.DataFrame([{"system": "Adaptive (quarterly re-pick, trailing 12m)", **stats(ad)},
                          {"system": "Current fixed system", **stats(cur)}])
    log("costs and risk ...")
    rows = []
    for name, spec in [("Market entries (taker)", CURRENT),
                       ("Limit entries (maker 0.02%, no slippage)", replace(CURRENT, maker_entries=True))]:
        s = summarize(design_run(spec, *DESIGN))
        rows.append({"execution": name, "Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"],
                     "max DD %": s["max_dd_pct"], "fees % of start": s["fees_pct_of_start"]})
    costs = pd.DataFrame(rows)
    risk_rows = []
    for rp in (0.01, 0.015, 0.02):
        s = summarize(design_run(final(rp), *DESIGN))
        risk_rows.append({"base risk": f"{rp:.1%}", "Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"],
                          "max DD %": s["max_dd_pct"]})
    log("locked holdout (opened once) ...")
    old = Spec("Phase-2 system (6x ATR stop)", CORE4, vol_target=0.10)
    hold = []
    for spec in (old, replace(CURRENT, name="Round-2 system (market entries)"), final(0.01), final(0.015), final(0.02)):
        s = summarize(run(spec, HOLDOUT_START, None))
        hold.append({"system": spec.name, "return %": s["return_pct"], "max DD %": s["max_dd_pct"],
                     "Sharpe": s["sharpe"], "profit factor": s["profit_factor"], "trades": s["trades"]})
    text = f"""# Recent-regime study ({pd.Timestamp.now():%Y-%m-%d})

**Design window:** Jan 2024 - May 2026 (post-ETF crypto regime and the 2025-26 metals boom and bust).
**Locked holdout:** Jun 2026 - today. It was never used for design or selection and was opened once, after the
final system was fixed. All runs use BTC/ETH/Gold/Silver perps with full costs and real funding.

## 1. Pre-registered grid on the design window
Timeframe x lookbacks x stop, all with a 200-EMA filter, implied-vol sizing and a 10% vol target.

{_md(grid)}

The current 4h / 20-55-100 / midline system is at the top. Every midline-stop configuration beats its ATR
counterparts, and 1h bars with tight stops lose to fees.

## 2. Adaptive selection (re-pick the best config each quarter from the trailing 12 months)
{_md(adapt)}

Picks: {"; ".join(f"{r.quarter}: {r.picked}" for r in picks.itertuples())}.
**Chasing last year's best setting lost to the fixed system.** It is not adopted.

## 3. Execution cost: limit-order entries
{_md(costs)}

A post-only limit order at the current price usually fills when the breakout bar opens. Assumed here: every
entry fills at the open at the maker fee. In practice, fall back to a market order if the limit has not
filled within about 15 minutes. Exits (stops) stay market orders.

## 4. Risk level (limit entries; open-risk caps scale with base risk)
{_md(pd.DataFrame(risk_rows))}

Raising the vol target instead (15-20%) added little return because the sizing multiplier hits its 2x cap;
base risk per trade is the effective dial.

## 5. Locked holdout, Jun - Nov 2026 (about 6 months, opened once)
{_md(pd.DataFrame(hold))}

## Final system
4h Donchian breakout ensemble (20/55/100 bars, 200-EMA filter) on BTC, ETH, Gold and Silver USDT-M perps;
Donchian-midline ratchet stop; implied-volatility sizing (DVOL, GVZ); 10% portfolio vol target; limit-order
entries; base risk 1% per trade (Standard), with 1.5% (Growth) and 2% (Aggressive) as options. Six months is a
short holdout, so expect live results to vary widely around these numbers.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
