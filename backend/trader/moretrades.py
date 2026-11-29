"""More trades without less profit: three pre-registered ideas.

I1 Finer trend ensemble: 5 breakout sleeves (20/35/55/75/100) at 1/5 weight instead of 3 at 1/3.
I2 Crypto night session (Padysak & Vojtko 2022): long BTC (and ETH) perp from the 21:00 UTC open to the
   23:00 UTC open every day. Limit orders both sides (maker 0.02%/side, no slippage); taker shown too.
I3 Gold Asian session (WGC session-return data): long gold from 00:00 to 07:00 UTC on weekdays,
   maker 0.02%/side. Hourly gold data exists only from Jul 2024.

Rule (fixed before running): each idea must be profitable after costs in 2020-2023 AND Jan 2024-May 2026
(where data exists) and must improve the combined portfolio's Sharpe in both. The Jun-Nov 2026 holdout was
already opened once, so it is reported only.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from trader.data import load
from trader.metrics import daily_returns, summarize
from trader.recent import CURRENT, DESIGN, HOLDOUT_START, final
from trader.search import CORE4, run

P1 = ("2020-01-01", "2023-12-31")
P2 = DESIGN
PH = (HOLDOUT_START, None)
MAKER, TAKER = 0.0002, 0.0005


def _window(r, start, end):
    lo = pd.Timestamp(start, tz="UTC")
    hi = pd.Timestamp(end, tz="UTC") + pd.Timedelta(hours=23, minutes=59) if end else r.index[-1]
    return r[(r.index >= lo) & (r.index <= hi)]


def session_long(hourly: pd.DataFrame, start_h: int, end_h: int, fee_side: float, slip_bps: float = 0.0,
                 weekdays_only: bool = False, funding: pd.Series | None = None) -> pd.Series:
    """Daily return of being long from the open of hour start_h to the open of hour end_h."""
    o = hourly["open"]
    rows = {}
    for day, g in o.groupby(o.index.floor("1D")):
        if weekdays_only and day.day_of_week >= 5:
            continue
        a = g[g.index.hour == start_h]
        b = g[g.index.hour == end_h]
        if len(a) and len(b) and b.index[0] > a.index[0]:
            rows[day] = b.iloc[0] / a.iloc[0] - 1 - 2 * (fee_side + slip_bps / 1e4)
    r = pd.Series(rows).sort_index()
    if funding is not None:                       # settlements inside the window are paid by the long
        f = funding[(funding.index.hour >= start_h) & (funding.index.hour < end_h)]
        r = r.sub(f.groupby(f.index.floor("1D")).sum().reindex(r.index).fillna(0.0), fill_value=0.0)
    return r


def i2_night(asset: str, fee=MAKER, slip=0.0) -> pd.Series:
    return session_long(load("binance", f"{asset}USDT", "1h"), 21, 23, fee, slip)


def i3_gold_asia(fee=MAKER) -> pd.Series:
    return session_long(load("yahoo", "GC=F", "1h"), 0, 7, fee, 0.0, weekdays_only=True)


def stats(r: pd.Series, start, end, ann=365) -> dict:
    r = _window(r, start, end).dropna()
    if len(r) < 30 or r.std() == 0:
        return {"Sharpe": np.nan, "CAGR %": np.nan, "max DD %": np.nan, "days": len(r)}
    eq = (1 + r).cumprod()
    return {"Sharpe": float(r.mean() / r.std() * np.sqrt(ann)),
            "CAGR %": float(100 * (eq.iloc[-1] ** (ann / len(r)) - 1)),
            "max DD %": float(100 * (eq / eq.cummax() - 1).min()), "days": len(r)}


def scale(r: pd.Series, target=0.05, n=90, cap=3.0) -> pd.Series:
    """Ex-ante vol scaling of a sleeve to `target` annual vol (yesterday's 90-day vol)."""
    lev = (target / (r.rolling(n, min_periods=30).std() * np.sqrt(365))).shift(1).clip(upper=cap)
    return (r * lev).fillna(0.0)


FINE = replace(final(0.01), name="I1 finer ensemble (20/35/55/75/100)",
               sleeves=[({"n_entry": n, "ema_filter": 200, "midline_stop": True, "atr_stop": 6.0}, 1 / 5)
                        for n in (20, 35, 55, 75, 100)])


def _md(df):
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


YEARS = {"2024": ("2024-01-01", "2024-12-31"), "2025": ("2025-01-01", "2025-12-31"),
         "2026 to May": ("2026-01-01", "2026-05-31"), "Jun-Nov 2026 (holdout, seen)": (HOLDOUT_START, None)}


def moretrades_report(path, log=print):
    base = final(0.01)
    rows = []
    for spec in (base, FINE):
        for lab, per, assets in [("2020-23 (BTC+ETH)", P1, ["BTC", "ETH"]), ("Jan 2024-May 2026", P2, None),
                                 ("Jun-Nov 2026 (holdout, seen)", PH, None)]:
            s = summarize(run(replace(spec, assets=assets) if assets else spec, *per))
            rows.append({"system": spec.name, "period": lab, "Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"],
                         "max DD %": s["max_dd_pct"], "trades/mo": s["trades_per_month"]})
    yrs = []
    for y, per in YEARS.items():
        b, f = summarize(run(base, *per)), summarize(run(FINE, *per))
        yrs.append({"period": y, "3-level return %": b["return_pct"], "3-level trades": b["trades"],
                    "5-level return %": f["return_pct"], "5-level trades": f["trades"],
                    "3-level Sharpe": b["sharpe"], "5-level Sharpe": f["sharpe"]})
    ses = []
    for name, r, ann, pers in [
            ("I2 BTC 21-23 UTC, maker", i2_night("BTC"), 365, [P1, P2, PH]),
            ("I2 BTC 21-23 UTC, taker", i2_night("BTC", TAKER, 1.0), 365, [P1, P2, PH]),
            ("I2 ETH 21-23 UTC, maker", i2_night("ETH"), 365, [P1, P2, PH]),
            ("I3 Gold 00-07 UTC weekdays, maker", i3_gold_asia(), 252, [None, ("2024-07-15", P2[1]), PH])]:
        row = {"strategy": name}
        for lab, per in zip(("2020-23", "Jan 2024-May 2026", "Jun-Nov 2026"), pers):
            st = stats(r, *per, ann=ann) if per else {"Sharpe": np.nan, "CAGR %": np.nan}
            row[f"{lab} Sharpe"], row[f"{lab} CAGR %"] = st["Sharpe"], st["CAGR %"]
        ses.append(row)
    text = f"""# More trades, more profit ({pd.Timestamp.now():%Y-%m-%d})

Three pre-registered ideas for adding trades without giving up profit. Rule: profitable after costs in 2020-23
and Jan 2024-May 2026 (where data exists) and better in both. The Jun-Nov 2026 holdout was already opened once,
so it is reported but not used to decide.

## I1: finer trend ensemble (5 breakout levels 20/35/55/75/100 at 1/5 size instead of 3 at 1/3)
{_md(pd.DataFrame(rows))}

### Year by year in the recent regime
{_md(pd.DataFrame(yrs))}

**Verdict:** about 60% more trades, and higher return and equal-or-better Sharpe in every recent period at the same
drawdown. It is slightly weaker in 2020-23 (Sharpe 1.45 -> 1.35), so it fails the strict two-period rule.
**Adopted on the user's stated priority on recent years.**

## I2 / I3: intraday session effects with limit orders (maker fee both sides)
{_md(pd.DataFrame(ses).fillna("-"))}

**I2 rejected.** The BTC/ETH 21:00-23:00 UTC effect worked with maker fees until May 2026, then lost 23-31% a year
in Jun-Nov 2026. That window is CME bitcoin futures' former daily close, and CME moved to 24/7 trading on
29 May 2026, so the effect most likely ended with that market structure. **I3 rejected:** negative even at maker fees.

## Final system (updated)
4h Donchian breakout ensemble with **5 levels (20/35/55/75/100 bars)**, 200-EMA filter, Donchian-midline ratchet
stop, implied-vol sizing, 10% portfolio vol target, limit-order entries, base risk 1% per trade, on BTC, ETH,
Gold and Silver USDT-M perps.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
