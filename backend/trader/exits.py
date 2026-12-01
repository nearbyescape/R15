"""Higher win rate and lower risk through exits, on the live four-market system (pre-registered).

  X1 Half off at +1R: each entry is split into two halves; one has a +1R target, the other runs as today.
  X2 X1, and the running half's stop moves to entry once price has reached +1R.
  X3 No split: the whole position's stop moves to entry once price has reached +1R.
Win rate is counted per position (both halves together). Everything else is the live system: 5-level 4h
breakouts, midline stop, implied-vol sizing, 10% vol target, 1% base risk, maker entries, real funding.
Rules (fixed before running), in every period (2020-23 BTC+ETH, Jan 2024-May 2026, 2017-19 BTC+ETH spot):
win rate at least 8 points higher, max drawdown no deeper, CAGR at most 2 points lower, Sharpe at most 0.05 lower.
The Jun-Nov 2026 holdout is reported only.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader.config import INSTRUMENTS, REPORTS_DIR
from trader.expand import BASE, P0_LABEL, PERIODS, _costs, _md
from trader.meta import frames as meta_frames
from trader.metrics import summarize
from trader.search import CRYPTO_WITH_FUNDING, _frame, _funding, _signals


class BreakevenBook(bt.Book):
    """Stop moves to the entry price once the best price has reached +trigger R."""

    def __init__(self, *a, trigger=1.0, **k):
        super().__init__(*a, **k)
        self.trigger = trigger

    def on_bar(self, i, acct):
        super().on_bar(i, acct)
        if self.pos and self.qty:
            r_px = self.risk_amt / self.qty
            if self.pos * (self.best - self.px) >= self.trigger * r_px:
                self.stop = max(self.stop, self.px) if self.pos > 0 else min(self.stop, self.px)


def books(variant: str, spec, start, end, frames=None, funding=True):
    out = []
    for a in spec.assets:
        full = frames[a] if frames else _frame(a, spec.timeframe)
        df = full[(full.index >= (start or full.index[0])) & (full.index <= (end or full.index[-1]))]
        if len(df) < 200:
            continue
        costs, fund, grp = _costs(spec, a), (_funding(a) if funding and a in CRYPTO_WITH_FUNDING else None), INSTRUMENTS[a].group
        for params, w in spec.sleeves:
            sig = _signals(spec, a, params, full).loc[df.index]
            wt, lab = w * spec.weight(a), f"{a}:{params['n_entry']}"
            if variant == "B":
                out.append(bt.Book(df, sig, costs, weight=wt, group=grp, label=lab, funding=fund))
            elif variant == "X3":
                out.append(BreakevenBook(df, sig, costs, weight=wt, group=grp, label=lab, funding=fund))
            else:
                tgt = sig.copy()
                tgt["target_dist"] = tgt["stop_dist"]                      # +1R take-profit half
                out.append(bt.Book(df, tgt, costs, weight=wt / 2, group=grp, label=lab + "|t", funding=fund))
                cls = BreakevenBook if variant == "X2" else bt.Book
                out.append(cls(df, sig, costs, weight=wt / 2, group=grp, label=lab + "|r", funding=fund))
    return out


def position_win_rate(trades: pd.DataFrame) -> float:
    if trades.empty:
        return float("nan")
    key = trades.label.str.split("|").str[0] + "@" + trades.entry_time.astype(str)
    return float(100 * (trades.groupby(key).pnl.sum() > 0).mean())


def run(variant, per, s, e, assets, p0):
    spec = replace(BASE, assets=assets, **({"asset_size": {}} if p0 else {}))
    res = bt.run_portfolio(books(variant, spec, s, e, p0, funding=not p0), bt.Risk(**BASE.caps, vol_target=BASE.vol_target))
    st = summarize(res)
    return {"variant": variant, "period": per, "CAGR %": st["cagr_pct"], "max DD %": st["max_dd_pct"], "Sharpe": st["sharpe"],
            "win % (positions)": position_win_rate(res.trades), "PF": st["profit_factor"],
            "positions/mo": (res.trades.label.str.split("|").str[0] + res.trades.entry_time.astype(str)).nunique()
            / max((res.equity.index[-1] - res.equity.index[0]).days / 30.44, 1)}


NAMES = {"B": "B live system", "X1": "X1 half off at +1R", "X2": "X2 half off at +1R, rest to breakeven",
         "X3": "X3 stop to breakeven at +1R"}


def report(path: Path | None = None, log=print) -> Path:
    path = path or REPORTS_DIR / f"exits-{pd.Timestamp.now():%Y-%m-%d}.md"
    p0 = meta_frames("p0")
    rows = []
    for v in NAMES:
        for per, (s, e) in PERIODS.items():
            rows.append(run(v, per, s, e, ["BTC", "ETH"] if per.startswith("P1") else list(BASE.assets), None))
        rows.append(run(v, P0_LABEL, None, None, ["BTC", "ETH"], p0))
        log(f"  {v} done")
    df = pd.DataFrame(rows)
    df["variant"] = df.variant.map(NAMES)
    dec = []
    for v in ("X1", "X2", "X3"):
        why = []
        for per in [p for p in df.period.unique() if not p.startswith("Holdout")]:
            b = df[(df.variant == NAMES["B"]) & (df.period == per)].iloc[0]
            m = df[(df.variant == NAMES[v]) & (df.period == per)].iloc[0]
            if m["win % (positions)"] < b["win % (positions)"] + 8:
                why.append(f"win rate {m['win % (positions)']:.0f}% vs {b['win % (positions)']:.0f}% in {per}")
            if m["max DD %"] < b["max DD %"]:
                why.append(f"drawdown {m['max DD %']:.1f}% vs {b['max DD %']:.1f}% in {per}")
            if m["CAGR %"] < b["CAGR %"] - 2:
                why.append(f"CAGR {m['CAGR %']:.1f}% vs {b['CAGR %']:.1f}% in {per}")
            if m.Sharpe < b.Sharpe - 0.05:
                why.append(f"Sharpe {m.Sharpe:.2f} vs {b.Sharpe:.2f} in {per}")
        dec.append({"idea": NAMES[v], "verdict": "fail" if why else "**PASS**", "why": "; ".join(why) or "meets every rule"})
    tables = "\n\n".join(f"### {per}\n" + _md(df[df.period == per].drop(columns=["period"])) for per in df.period.unique())
    text = f"""# Higher win rate through exits ({pd.Timestamp.now():%Y-%m-%d})

{__doc__.strip()}

{tables}

## Decisions
{_md(pd.DataFrame(dec))}
"""
    path.write_text(text)
    return path
