"""Performance statistics."""
import numpy as np
import pandas as pd

from trader.backtest import Result
from trader.config import INDIA_VDA_TAX


def summarize(res: Result) -> dict:
    eq, tr = res.equity, res.trades
    start, end = eq.iloc[0], eq.iloc[-1]
    days = max((eq.index[-1] - eq.index[0]).total_seconds() / 86400, 1)
    daily = eq.resample("1D").last().dropna().pct_change().dropna()
    dd = eq / eq.cummax() - 1
    wins, losses = tr.pnl[tr.pnl > 0], tr.pnl[tr.pnl <= 0]
    gross_win, gross_loss = wins.sum(), -losses.sum()
    tax = INDIA_VDA_TAX * gross_win           # 30% on every winning trade, no loss set-off
    total = end / start - 1
    return {
        "start": eq.index[0].strftime("%Y-%m-%d"),
        "end": eq.index[-1].strftime("%Y-%m-%d"),
        "return_pct": 100 * total,
        "cagr_pct": 100 * ((end / start) ** (365 / days) - 1) if end > 0 else -100.0,
        "max_dd_pct": 100 * dd.min(),
        "sharpe": float(daily.mean() / daily.std() * np.sqrt(365)) if daily.std() > 0 else 0.0,
        "trades": len(tr),
        "trades_per_month": len(tr) / (days / 30.44),
        "win_rate_pct": 100 * len(wins) / len(tr) if len(tr) else 0.0,
        "profit_factor": gross_win / gross_loss if gross_loss > 0 else float("inf") if gross_win else 0.0,
        "avg_r": float(tr.r_multiple.mean()) if len(tr) else 0.0,
        "fees_pct_of_start": 100 * tr.fees.sum() / start,
        "after_tax_net_pct": 100 * (total - INDIA_VDA_TAX * max(total, 0)),
        # rough estimate (tax on gross winners vs. starting equity), floored at total loss
        "after_india_tax_pct": max(100 * (total - tax / start), -100.0),
    }
