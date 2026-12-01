"""What the system promised, and whether the live account is keeping it.

`python -m trader promise-build` measures the tested system exactly as it runs live (four markets, Standard risk,
stops moved in 0.25R steps, implied-vol sizing, 10% vol target, maker entries) over Jan 2024 - Nov 2026 and stores
the normal ranges (10th-90th percentile) of every rolling 4-week window in models/expected.json. The engine then
compares the live paper account since the fresh start with those ranges.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

PATH = Path(__file__).resolve().parent / "models" / "expected.json"


def build(path: Path = PATH, start="2024-01-01", log=print) -> Path:
    from dataclasses import replace

    from trader import backtest as bt
    from trader.config import INSTRUMENTS
    from trader.expand import BASE, _costs
    from trader.search import CRYPTO_WITH_FUNDING, _frame, _funding, _signals
    from trader.live.system import STOP_STEP_R
    books = []
    for a in BASE.assets:
        full = _frame(a)
        df = full[full.index >= start]
        fund = _funding(a) if a in CRYPTO_WITH_FUNDING else None
        for params, w in BASE.sleeves:
            sig = _signals(BASE, a, params, full).loc[df.index]
            books.append(bt.Book(df, sig, _costs(BASE, a), weight=w * BASE.weight(a), group=INSTRUMENTS[a].group,
                                 label=f"{a}:{params['n_entry']}", funding=fund, stop_step=STOP_STEP_R))
    res = bt.run_portfolio(books, bt.Risk(**BASE.caps, vol_target=BASE.vol_target))
    eq = res.equity.resample("1D").last().dropna()
    tr = res.trades.assign(entry=pd.to_datetime(res.trades.entry_time, utc=True), exit=pd.to_datetime(res.trades.exit_time, utc=True))
    weekly_trades = tr.set_index("entry").resample("W").size()
    ret4 = (eq / eq.shift(28) - 1).dropna() * 100
    dd4 = (eq.rolling(28).apply(lambda x: (x / np.maximum.accumulate(x) - 1).min()).dropna()) * 100
    win4 = [(g.pnl > 0).mean() * 100 for _, g in tr.set_index("exit").groupby(pd.Grouper(freq="28D")) if len(g) >= 10]
    pct = lambda s, q: float(np.nanpercentile(np.asarray(s, float), q))
    out = {"from": start, "to": str(eq.index[-1].date()), "risk": "standard",
           "trades_per_week": {"p10": pct(weekly_trades, 10), "median": pct(weekly_trades, 50), "p90": pct(weekly_trades, 90)},
           "return_4w_pct": {"p10": pct(ret4, 10), "median": pct(ret4, 50), "p90": pct(ret4, 90)},
           "worst_fall_4w_pct": {"p10": pct(dd4, 10), "median": pct(dd4, 50)},
           "win_rate_4w_pct": {"p10": pct(win4, 10), "median": pct(win4, 50), "p90": pct(win4, 90)},
           "max_dd_pct": float(100 * (eq / eq.cummax() - 1).min()),
           "cagr_pct": float(100 * ((eq.iloc[-1] / eq.iloc[0]) ** (365 / max((eq.index[-1] - eq.index[0]).days, 1)) - 1)),
           "win_rate_pct": float(100 * (tr.pnl > 0).mean()), "trades_per_week_avg": float(len(tr) / ((eq.index[-1] - eq.index[0]).days / 7))}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    log(json.dumps(out, indent=2))
    return path


def load() -> dict:
    try:
        return json.loads(PATH.read_text())
    except Exception:
        return {}


def live_vs_expected(res, since: pd.Timestamp) -> dict:
    """Live paper account since the fresh start vs the expected ranges (scaled to the elapsed time)."""
    exp = load()
    if not exp or res is None:
        return {"available": False}
    eq = res.equity[res.equity.index >= since]
    if eq.empty:
        return {"available": True, "days": 0, "expected": exp}
    days = max((eq.index[-1] - eq.index[0]).total_seconds() / 86400, 0.0)
    tr = res.trades
    tr = tr[pd.to_datetime(tr.entry_time, utc=True) >= since] if len(tr) else tr
    weeks = max(days / 7, 1e-9)
    live = {"days": days, "trades": int(len(tr)), "trades_per_week": len(tr) / weeks if days >= 7 else None,
            "return_pct": float(100 * (eq.iloc[-1] / eq.iloc[0] - 1)),
            "worst_fall_pct": float(100 * (eq / eq.cummax() - 1).min()),
            "win_rate_pct": float(100 * (tr.pnl > 0).mean()) if len(tr) else None}
    checks = []
    if days >= 14:
        lo, hi = exp["trades_per_week"]["p10"], exp["trades_per_week"]["p90"]
        checks.append({"what": "Trades per week", "live": live["trades_per_week"], "range": [lo, hi],
                       "ok": lo * 0.5 <= live["trades_per_week"] <= hi * 1.5})
    checks.append({"what": "Worst fall", "live": live["worst_fall_pct"], "range": [exp["max_dd_pct"], 0],
                   "ok": live["worst_fall_pct"] >= exp["max_dd_pct"] - 3})
    if live["trades"] >= 20:
        lo = exp["win_rate_4w_pct"]["p10"]
        checks.append({"what": "Win rate", "live": live["win_rate_pct"], "range": [lo, exp["win_rate_4w_pct"]["p90"]],
                       "ok": live["win_rate_pct"] >= lo - 5})
    return {"available": True, **live, "expected": exp, "checks": checks,
            "status": "ok" if all(c["ok"] for c in checks) else "watch"}
