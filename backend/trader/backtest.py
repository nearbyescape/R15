"""Bar-by-bar backtest engine with realistic execution assumptions.

- Signals are read at bar t's close and filled at bar t+1's open (no look-ahead).
- Market fills pay taker fee + adverse slippage. Gaps through a stop fill at the open.
- If stop and target are both touched inside one bar, the stop is assumed hit (pessimistic).
- Funding is charged every bar a position is open.
- Position size = (equity * risk_per_trade) / stop distance, capped by max leverage.
- Trades whose round-trip fee + slippage exceeds max_cost_to_risk of the stop distance are skipped.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from trader import config


@dataclass
class Costs:
    fee: float = config.TAKER_FEE
    slippage_bps: float = 1.0
    funding_8h: float = config.FUNDING_RATE_8H


@dataclass
class Risk:
    equity: float = config.INITIAL_EQUITY
    risk_per_trade: float = config.RISK_PER_TRADE
    max_leverage: float = config.MAX_LEVERAGE
    # Skip trades whose round-trip costs would eat more than this fraction of the risk.
    # Stops that tiny (e.g. weekend gold with near-zero volatility) are fee donations.
    max_cost_to_risk: float = config.MAX_COST_TO_RISK


@dataclass
class Result:
    trades: pd.DataFrame
    equity: pd.Series


TRADE_COLS = ["entry_time", "exit_time", "side", "entry", "exit", "qty", "pnl",
              "fees", "funding", "r_multiple", "bars", "reason"]


def run(df: pd.DataFrame, sig: pd.DataFrame, costs: Costs = Costs(), risk: Risk = Risk(),
        max_bars: int = 0) -> Result:
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    entry = sig["entry"].to_numpy(int)
    ex_l, ex_s = sig["exit_long"].to_numpy(bool), sig["exit_short"].to_numpy(bool)
    stop_d, trail_d, tgt_d = (sig[k].to_numpy(float) for k in ("stop_dist", "trail_dist", "target_dist"))
    t = df.index
    n = len(df)
    slip = costs.slippage_bps / 1e4
    bar_hours = (t[1] - t[0]).total_seconds() / 3600 if n > 1 else 1
    fund_per_bar = costs.funding_8h * bar_hours / 8
    round_trip = 2 * (costs.fee + slip)

    cash = risk.equity
    eq = np.empty(n)
    trades = []
    pos = 0
    qty = px = stop = tgt = best = risk_amt = 0.0
    fees_acc = fund_acc = 0.0
    held = i_entry = 0

    def close(i, exit_px, reason):
        nonlocal cash, pos, fees_acc
        fee = qty * exit_px * costs.fee
        gross = pos * qty * (exit_px - px)
        cash += gross - fee
        fees_acc += fee
        pnl = gross - fees_acc - fund_acc
        trades.append((t[i_entry], t[i], pos, px, exit_px, qty, pnl, fees_acc, fund_acc,
                       pnl / risk_amt if risk_amt else 0.0, held, reason))
        pos = 0

    eq[0] = cash
    for i in range(1, n):
        # 1) orders decided at the previous close, filled at this open
        exited_side = 0
        if pos:
            reason = None
            if (pos == 1 and ex_l[i - 1]) or (pos == -1 and ex_s[i - 1]):
                reason = "exit_signal"
            elif entry[i - 1] == -pos:
                reason = "reverse"
            elif max_bars and held >= max_bars:
                reason = "time"
            if reason:
                exited_side = pos
                close(i, o[i] * (1 - pos * slip), reason)
        side = entry[i - 1]
        sd = stop_d[i - 1]
        if (not pos and side and side != exited_side and np.isfinite(sd) and sd > 0
                and round_trip * o[i] <= risk.max_cost_to_risk * sd):
            fill = o[i] * (1 + side * slip)
            q = cash * risk.risk_per_trade / sd
            q = min(q, cash * risk.max_leverage / fill)
            if q > 0 and cash > 0:
                pos, qty, px, held, i_entry = side, q, fill, 0, i
                stop = fill - side * sd
                tgt = fill + side * tgt_d[i - 1] if np.isfinite(tgt_d[i - 1]) else np.nan
                best = fill
                risk_amt = q * sd
                fees_acc = q * fill * costs.fee
                fund_acc = 0.0
                cash -= fees_acc

        # 2) intrabar stop / target checks (stop first = pessimistic)
        if pos == 1:
            if l[i] <= stop:
                close(i, min(stop, o[i]) * (1 - slip), "stop")
            elif np.isfinite(tgt) and h[i] >= tgt:
                close(i, max(tgt, o[i]), "target")
        elif pos == -1:
            if h[i] >= stop:
                close(i, max(stop, o[i]) * (1 + slip), "stop")
            elif np.isfinite(tgt) and l[i] <= tgt:
                close(i, min(tgt, o[i]), "target")

        # 3) trailing stop update (uses this bar, applies from the next bar), funding, mark-to-market
        if pos:
            held += 1
            if pos == 1:
                best = max(best, h[i])
                if np.isfinite(trail_d[i]):
                    stop = max(stop, best - trail_d[i])
            else:
                best = min(best, l[i])
                if np.isfinite(trail_d[i]):
                    stop = min(stop, best + trail_d[i])
            f = qty * c[i] * fund_per_bar
            cash -= f
            fund_acc += f
            eq[i] = cash + pos * qty * (c[i] - px)
        else:
            eq[i] = cash

    if pos:
        close(n - 1, c[-1], "end_of_data")
        eq[-1] = cash
    return Result(pd.DataFrame(trades, columns=TRADE_COLS), pd.Series(eq, index=t, name="equity"))
