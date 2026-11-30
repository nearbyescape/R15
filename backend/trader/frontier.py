"""Profit vs risk: what each base-risk level would have earned and lost, with and without model sizing.

This is not a search for a new edge (no new rules are fitted): the signals are the live system's, and only the
amount risked per trade changes. Open-risk and group-risk caps scale with base risk, as in the live engine;
total leverage stays capped at 3x and the 10% vol target stays on.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader.config import REPORTS_DIR
from trader.expand import BASE, P0_LABEL, PERIODS, Study, _books, _maps
from trader.metrics import summarize

RISKS = (0.01, 0.015, 0.02, 0.025, 0.03)


def caps(risk: float) -> dict:
    return dict(max_open_risk=0.06 * risk / 0.01, max_group_risk=0.03 * risk / 0.01, max_total_leverage=3.0,
                risk_per_trade=risk)


def run(spec, risk, start, end, assets=None, frames=None, funding=True):
    s = replace(spec, assets=assets) if assets else spec
    books = _books(s, start, end, 1.0, False, frames.get(s.timeframe) if frames else None, funding)
    return bt.run_portfolio(books, bt.Risk(**caps(risk), vol_target=BASE.vol_target))


def stats(res) -> dict:
    s = summarize(res)
    eq = res.equity.resample("1D").last().dropna()
    monthly = eq.resample("ME").last().pct_change().dropna()
    under = eq < eq.cummax()
    longest, cur = 0, 0
    for u in under:                                              # longest stretch below the previous high (days)
        cur = cur + 1 if u else 0
        longest = max(longest, cur)
    return {"CAGR %": s["cagr_pct"], "max DD %": s["max_dd_pct"], "Sharpe": s["sharpe"],
            "worst month %": float(100 * monthly.min()) if len(monthly) else np.nan,
            "losing months %": float(100 * (monthly < 0).mean()) if len(monthly) else np.nan,
            "longest underwater days": longest, "return % on 10k": s["return_pct"]}


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.1f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def frontier_report(path: Path | None = None, log=print) -> Path:
    path = path or REPORTS_DIR / f"frontier-{pd.Timestamp.now():%Y-%m-%d}.md"
    st = Study(log)
    sized = replace(BASE, size_maps=_maps(st.pred, st.cand, False, True))
    sized0 = replace(BASE, asset_size={}, size_maps=_maps(st.pred0, st.cand0, False, True))
    base0 = replace(BASE, asset_size={})
    rows = []
    for label, spec, spec0 in (("current signals", BASE, base0), ("with model sizing", sized, sized0)):
        for risk in RISKS:
            for per, (s, e) in PERIODS.items():
                assets = ["BTC", "ETH"] if per.startswith("P1") else None
                rows.append({"system": label, "base risk %": 100 * risk, "period": per, **stats(run(spec, risk, s, e, assets))})
            rows.append({"system": label, "base risk %": 100 * risk, "period": P0_LABEL,
                         **stats(run(spec0, risk, None, None, ["BTC", "ETH"], st.p0_frames, False))})
            log(f"  {label:18s} risk {risk:.1%} done")
    df = pd.DataFrame(rows)
    blocks = "\n\n".join(f"### {per}\n" + _md(df[df.period == per].drop(columns=["period"]))
                         for per in [*PERIODS, P0_LABEL])
    text = f"""# Profit vs risk ({pd.Timestamp.now():%Y-%m-%d})

{__doc__.strip()}

Columns: yearly return (CAGR), worst peak-to-trough fall (max DD), Sharpe, worst calendar month, share of losing
months, the longest time spent below a previous equity high, and the total return over the period on 10,000 USDT.

{blocks}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
