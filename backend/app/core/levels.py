"""Support and resistance levels from swing highs and lows.

A swing high is a candle whose high is the highest of the K candles on each side (a swing low the same
for lows). Swings within LEVEL_TOLERANCE x ATR(14) of each other are merged into one level; a level's
strength is how many swings touched it. Per timeframe the nearest strong levels above the price are
resistance and below it support.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import indicators as ta

K = 3
LEVEL_TOLERANCE = 0.6
PER_SIDE = 2


def swing_points(df: pd.DataFrame, k: int = K) -> list[tuple[float, int, str]]:
    h, lo = df["high"].to_numpy(), df["low"].to_numpy()
    out = []
    for i in range(k, len(df) - k):
        if h[i] == h[i - k:i + k + 1].max():
            out.append((float(h[i]), i, "high"))
        if lo[i] == lo[i - k:i + k + 1].min():
            out.append((float(lo[i]), i, "low"))
    return out


def levels(df: pd.DataFrame, per_side: int = PER_SIDE) -> dict:
    """{'price', 'support': [...], 'resistance': [...]} with each level {'price', 'touches', 'last'}."""
    if len(df) < 2 * K + 15:
        return {"price": float(df["close"].iloc[-1]) if len(df) else None, "support": [], "resistance": []}
    atr = float(ta.atr(df["high"], df["low"], df["close"], 14).iloc[-1])
    price = float(df["close"].iloc[-1])
    tol = LEVEL_TOLERANCE * atr if np.isfinite(atr) and atr > 0 else price * 0.002
    clusters: list[list[tuple[float, int]]] = []
    for p, i, _ in sorted(swing_points(df), key=lambda x: x[0]):
        if clusters and p - np.mean([q for q, _ in clusters[-1]]) <= tol:
            clusters[-1].append((p, i))
        else:
            clusters.append([(p, i)])
    ts = df["ts"]
    out = [{"price": round(float(np.mean([p for p, _ in c])), 10), "touches": len(c),
            "last": int(pd.Timestamp(ts.iloc[max(i for _, i in c)]).timestamp())} for c in clusters]

    def pick(side):
        cand = [lv for lv in out if (lv["price"] > price if side == "resistance" else lv["price"] < price)]
        cand.sort(key=lambda lv: abs(lv["price"] - price))
        strong = [lv for lv in cand if lv["touches"] >= 2] or cand
        return strong[:per_side]

    return {"price": price, "support": pick("support"), "resistance": pick("resistance")}
