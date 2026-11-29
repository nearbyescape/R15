"""Strategy definitions.

A strategy turns OHLCV bars into a signal frame evaluated at each bar's CLOSE:
  entry       +1 open long / -1 open short / 0 nothing   (filled at the NEXT bar's open)
  exit_long   True -> close an open long at the next open
  exit_short  True -> close an open short at the next open
  stop_dist   initial stop-loss distance in price units (also sets position size)
  trail_dist  trailing-stop distance (NaN = no trailing)
  target_dist take-profit distance (NaN = no fixed target)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from typing import Callable

import numpy as np
import pandas as pd

from trader import indicators as ta


@dataclass
class Strategy:
    name: str
    style: str                     # "swing" | "intraday"
    timeframe: str                 # "15m" | "1h" | "4h"
    description: str
    fn: Callable[[pd.DataFrame, dict], pd.DataFrame]
    defaults: dict
    grid: dict = field(default_factory=dict)

    def signals(self, df: pd.DataFrame, params: dict | None = None) -> pd.DataFrame:
        return self.fn(df, {**self.defaults, **(params or {})})

    def param_sets(self) -> list[dict]:
        if not self.grid:
            return [dict(self.defaults)]
        keys = list(self.grid)
        return [{**self.defaults, **dict(zip(keys, vals))}
                for vals in product(*(self.grid[k] for k in keys))]


def _frame(df, entry, exit_long, exit_short, stop, trail=None, target=None):
    nan = pd.Series(np.nan, index=df.index)
    return pd.DataFrame({
        "entry": entry.fillna(0).astype(int),
        "exit_long": exit_long.fillna(False).astype(bool),
        "exit_short": exit_short.fillna(False).astype(bool),
        "stop_dist": stop,
        "trail_dist": nan if trail is None else trail,
        "target_dist": nan if target is None else target,
    }, index=df.index)


def trend_breakout(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Donchian channel breakout in the direction of the long-term EMA, ATR trailing stop.
    Optional squeeze filter: only take breakouts after volatility contracted, i.e. when
    ATR(14)/ATR(100) on the previous bar was below `squeeze`."""
    hi, lo = ta.donchian(df, p["n_entry"])
    trend = ta.ema(df["close"], p["ema_filter"])
    a = ta.atr(df, 14)
    c = df["close"]
    ok = pd.Series(True, index=df.index)
    if p.get("squeeze"):
        ok = (a / ta.atr(df, 100)).shift(1) < p["squeeze"]
    entry = pd.Series(0, index=df.index)
    entry[(c > hi) & (c > trend) & ok] = 1
    entry[(c < lo) & (c < trend) & ok] = -1
    never = pd.Series(False, index=df.index)
    if p.get("midline_stop"):
        # Zarattini et al. (2025): stop ratchets towards the n-bar Donchian midline, never loosens
        mid = (hi + lo) / 2
        out = _frame(df, entry, never, never, stop=(c - mid).abs())
        out["stop_level"] = mid
        return out
    return _frame(df, entry, never, never, stop=p["atr_stop"] * a, trail=p["atr_stop"] * a)


def ema_momentum(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Fast/slow EMA crossover confirmed by ADX trend strength; exit on the opposite cross."""
    fast, slow = ta.ema(df["close"], p["fast"]), ta.ema(df["close"], p["slow"])
    strength = ta.adx(df, 14)
    a = ta.atr(df, 14)
    above = fast > slow
    cross_up = above & ~above.shift(1, fill_value=False)
    cross_dn = ~above & above.shift(1, fill_value=False)
    strong = strength > p["adx_min"]
    entry = pd.Series(0, index=df.index)
    entry[cross_up & strong] = 1
    entry[cross_dn & strong] = -1
    return _frame(df, entry, exit_long=cross_dn, exit_short=cross_up,
                  stop=p["atr_stop"] * a, trail=p["atr_trail"] * a)


def bb_reversion(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    """Buy sharp dips below the lower Bollinger band in an uptrend (mirror for shorts);
    exit back at the middle band, at the stop, or after max_bars."""
    c = df["close"]
    lower, mid, upper = ta.bollinger(c, 20, p["bb_k"])
    r = ta.rsi(c, 3)
    trend = ta.ema(c, 200)
    a = ta.atr(df, 14)
    entry = pd.Series(0, index=df.index)
    entry[(c < lower) & (r < p["rsi_lo"]) & (c > trend)] = 1
    entry[(c > upper) & (r > 100 - p["rsi_lo"]) & (c < trend)] = -1
    return _frame(df, entry, exit_long=c >= mid, exit_short=c <= mid,
                  stop=p["atr_stop"] * a)


STRATEGIES: dict[str, Strategy] = {s.name: s for s in [
    Strategy("trend_breakout", "swing", "4h",
             "Donchian breakout with EMA trend filter and ATR trailing stop",
             trend_breakout,
             defaults={"n_entry": 40, "ema_filter": 200, "atr_stop": 3.0},
             grid={"n_entry": [20, 40, 60], "ema_filter": [100, 200], "atr_stop": [2.5, 3.5]}),
    Strategy("ema_momentum", "swing", "1h",
             "EMA crossover with ADX filter, ATR stop and trailing stop",
             ema_momentum,
             defaults={"fast": 20, "slow": 50, "adx_min": 20, "atr_stop": 2.0, "atr_trail": 3.0},
             grid={"fast": [12, 20], "slow": [50, 100], "adx_min": [15, 25]}),
    Strategy("bb_reversion", "intraday", "15m",
             "Bollinger band + RSI(3) dip-buying with trend, exit at the mean, 6h time stop",
             bb_reversion,
             defaults={"bb_k": 2.5, "rsi_lo": 10, "atr_stop": 2.0, "max_bars": 24},
             grid={"bb_k": [2.0, 2.5], "rsi_lo": [10, 20], "atr_stop": [1.5, 2.5]}),
]}
