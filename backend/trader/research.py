"""Walk-forward validation: optimise on a training window, trade the next unseen window.

Only out-of-sample (test-window) results are reported, so the numbers reflect how the
strategy would have done had you re-tuned it periodically without knowing the future.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import pandas as pd

from trader import backtest as bt
from trader.config import INSTRUMENTS
from trader.data import load_timeframe
from trader.metrics import summarize
from trader.strategies import STRATEGIES, Strategy


@dataclass
class WalkForward:
    result: bt.Result
    windows: list[dict]
    latest_params: dict


def _score(res: bt.Result, min_trades: int) -> float:
    if len(res.trades) < min_trades:
        return float("-inf")
    s = summarize(res)
    return s["sharpe"]


def walk_forward(df: pd.DataFrame, strat: Strategy, costs: bt.Costs, train_months: int,
                 test_months: int, min_trades: int = 8) -> WalkForward:
    params = strat.param_sets()
    sigs = [strat.signals(df, p) for p in params]          # indicators use past data only
    start, end = df.index[0], df.index[-1]
    windows, eq_parts, tr_parts = [], [], []
    equity = bt.Risk().equity
    t0 = start
    while True:
        train_end = t0 + pd.DateOffset(months=train_months)
        test_end = min(train_end + pd.DateOffset(months=test_months), end)
        if train_end >= end:
            break
        tr_mask = (df.index >= t0) & (df.index < train_end)
        te_mask = (df.index >= train_end) & (df.index < test_end)
        scores = [_score(bt.run(df[tr_mask], s[tr_mask], costs,
                                max_bars=p.get("max_bars", 0)), min_trades)
                  for p, s in zip(params, sigs)]
        best = max(range(len(params)), key=scores.__getitem__)
        p = params[best]
        if te_mask.sum() > 1:
            res = bt.run(df[te_mask], sigs[best][te_mask], costs, bt.Risk(equity=equity),
                         max_bars=p.get("max_bars", 0))
            equity = res.equity.iloc[-1]
            eq_parts.append(res.equity)
            tr_parts.append(res.trades)
            windows.append({"train": f"{t0:%Y-%m}..{train_end:%Y-%m}",
                            "test": f"{train_end:%Y-%m}..{test_end:%Y-%m}",
                            "params": p, "train_sharpe": round(scores[best], 2),
                            "test_return_pct": round(100 * (res.equity.iloc[-1] / res.equity.iloc[0] - 1), 2)})
        if test_end >= end:
            break
        t0 = t0 + pd.DateOffset(months=test_months)

    # Parameters to use from now on: best on the most recent training window.
    recent = df.index >= end - pd.DateOffset(months=train_months)
    scores = [_score(bt.run(df[recent], s[recent], costs, max_bars=p.get("max_bars", 0)), min_trades)
              for p, s in zip(params, sigs)]
    latest = params[max(range(len(params)), key=scores.__getitem__)]

    if not eq_parts:
        raise ValueError("Not enough data for a single walk-forward window")
    eq = pd.concat(eq_parts)
    eq = eq[~eq.index.duplicated(keep="last")]
    return WalkForward(bt.Result(pd.concat(tr_parts, ignore_index=True), eq), windows, latest)


def plan_for(instrument: str, strat: Strategy) -> tuple[str, int, int]:
    """Pick data source and window sizes given how much history each instrument has."""
    inst = INSTRUMENTS[instrument]
    if inst.yahoo_proxy is None:
        return "binance", 12, 3                      # BTC / ETH: ~7 years of perp data
    if strat.timeframe != "15m":
        return "yahoo", 9, 3                          # commodities: ~2.4 years of futures data
    return "binance", 3, 1                            # 15m commodities: Binance only (<1 year)


def research_all(log=print) -> tuple[pd.DataFrame, dict]:
    rows, chosen = [], {}
    for key, inst in INSTRUMENTS.items():
        costs = bt.Costs(slippage_bps=inst.slippage_bps)
        for name, strat in STRATEGIES.items():
            source, train, test = plan_for(key, strat)
            df = load_timeframe(key, source, strat.timeframe)
            wf = walk_forward(df, strat, costs, train, test)
            s = summarize(wf.result)
            rows.append({"instrument": key, "strategy": name, "style": strat.style,
                         "tf": strat.timeframe, "data": source, **s})
            chosen[f"{key}:{name}"] = {"params": wf.latest_params, "oos": s,
                                       "windows": wf.windows}
            log(f"{key:6s} {name:15s} OOS {s['start']}..{s['end']}  ret {s['return_pct']:7.1f}%  "
                f"dd {s['max_dd_pct']:6.1f}%  sharpe {s['sharpe']:5.2f}  trades {s['trades']:4d}  "
                f"PF {s['profit_factor']:4.2f}")
    return pd.DataFrame(rows), chosen


def save_params(chosen: dict, path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(chosen, indent=2, default=str))
