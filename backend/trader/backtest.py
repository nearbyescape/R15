"""Bar-by-bar backtest engine with realistic execution assumptions.

- Signals are read at bar t's close and filled at bar t+1's open (no look-ahead).
- Market fills pay taker fee + adverse slippage. Gaps through a stop fill at the open.
- If stop and target are both touched inside one bar, the stop is assumed hit (pessimistic).
- Funding is charged every bar a position is open.
- Position size = (equity * risk_per_trade * weight) / stop distance, capped by max leverage.
- Trades whose round-trip fee + slippage exceeds max_cost_to_risk of the stop distance are skipped.

A `Book` is one strategy trading one instrument. An `Account` holds the shared cash and
portfolio-level risk caps. `run` backtests a single book; `run_portfolio` runs many books
against one account on a merged timeline.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from trader import config

INF = float("inf")


@dataclass
class Costs:
    fee: float = config.TAKER_FEE
    slippage_bps: float = 1.0
    funding_8h: float = config.FUNDING_RATE_8H
    # Optional cheaper entries: a resting limit order at the open pays the maker fee, no slippage.
    entry_fee: float | None = None
    entry_slippage_bps: float | None = None


@dataclass
class Risk:
    equity: float = config.INITIAL_EQUITY
    risk_per_trade: float = config.RISK_PER_TRADE
    max_leverage: float = config.MAX_LEVERAGE          # per position, x equity
    # Skip trades whose round-trip costs would eat more than this fraction of the risk.
    # Stops that tiny (e.g. weekend gold with near-zero volatility) are fee donations.
    max_cost_to_risk: float = config.MAX_COST_TO_RISK
    # Portfolio caps, as fractions of equity (open risk = loss vs entry if every stop is hit).
    max_open_risk: float = INF
    max_group_risk: float = INF
    max_total_leverage: float = INF
    # Volatility targeting: scale new positions by target / realised 60-day portfolio volatility
    # (annualised), clipped to [0.5, 2]. None = off.
    vol_target: float | None = None


@dataclass
class Result:
    trades: pd.DataFrame
    equity: pd.Series


TRADE_COLS = ["label", "entry_time", "exit_time", "side", "entry", "exit", "qty", "pnl",
              "fees", "funding", "r_multiple", "bars", "reason"]


class Account:
    def __init__(self, risk: Risk):
        self.risk = risk
        self.cash = risk.equity
        self.books: list[Book] = []
        self.trades: list[tuple] = []
        self.daily_eq: list[float] = []
        self._day = None
        self._mult = 1.0

    def snapshot(self, ts: pd.Timestamp, equity: float) -> None:
        """Record end-of-day equity and refresh the volatility-targeting multiplier once a day."""
        day = ts.normalize()
        if self._day is None or day != self._day:
            self.daily_eq.append(equity)
            self._day = day
            if self.risk.vol_target and len(self.daily_eq) > 61:
                e = np.asarray(self.daily_eq[-61:])
                vol = np.std(e[1:] / e[:-1] - 1) * np.sqrt(365)
                self._mult = float(np.clip(self.risk.vol_target / vol, 0.5, 2.0)) if vol > 0 else 2.0
        else:
            self.daily_eq[-1] = equity

    def risk_multiplier(self) -> float:
        return self._mult

    def equity(self) -> float:
        return self.cash + sum(b.open_pnl() for b in self.books)

    def allowed_qty(self, book: "Book", q: float, sd: float, fill: float, eq: float) -> float:
        """Shrink a new position to fit the portfolio caps; skip it if under 25% fits."""
        r = self.risk
        room = INF
        if r.max_open_risk < INF:
            used = sum(b.open_risk() for b in self.books)
            room = min(room, (r.max_open_risk * eq - used) / sd)
        if r.max_group_risk < INF and book.group:
            used = sum(b.open_risk() for b in self.books if b.group == book.group)
            room = min(room, (r.max_group_risk * eq - used) / sd)
        if r.max_total_leverage < INF:
            used = sum(b.notional() for b in self.books)
            room = min(room, (r.max_total_leverage * eq - used) / fill)
        allowed = min(q, max(room, 0.0))
        return allowed if allowed >= 0.25 * q else 0.0


class Book:
    """One strategy's signals on one instrument, with its own position state."""

    def __init__(self, df: pd.DataFrame, sig: pd.DataFrame, costs: Costs = Costs(), *,
                 weight: float = 1.0, max_bars: int = 0, label: str = "", group: str | None = None,
                 funding: pd.Series | None = None, stop_step: float = 0.0):
        self.o, self.h, self.l, self.c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.entry = sig["entry"].to_numpy(int)
        self.ex_l = sig["exit_long"].to_numpy(bool)
        self.ex_s = sig["exit_short"].to_numpy(bool)
        self.stop_d, self.trail_d, self.tgt_d = (
            sig[k].to_numpy(float) for k in ("stop_dist", "trail_dist", "target_dist"))
        # Optional per-signal size multiplier (e.g. from a meta-labeling model); 0 = skip the trade.
        self.size = sig["size"].to_numpy(float) if "size" in sig else None
        # Optional absolute stop level that the stop ratchets towards (e.g. Donchian midline).
        self.stop_lvl = sig["stop_level"].to_numpy(float) if "stop_level" in sig else None
        self.t = df.index
        self.costs, self.weight, self.max_bars = costs, weight, max_bars
        # Manual trading: the stop moves only when the new level is at least stop_step x R away from the current
        # one (0 = every bar). Mirrors a trader who updates the exchange stop on meaningful moves only.
        self.stop_step = stop_step
        self.label, self.group = label, group
        self.slip = costs.slippage_bps / 1e4
        bar_hours = (pd.Series(self.t).diff().median().total_seconds() / 3600) if len(df) > 1 else 1
        self.fund_per_bar = costs.funding_8h * bar_hours / 8
        # Real funding (optional): rate settled within each bar; longs pay positive rates, shorts receive.
        self.fund_rate = None
        if funding is not None:
            step = pd.Series(self.t).diff().median()
            per_bar = funding.groupby(funding.index.floor(step)).sum()
            rate = per_bar.reindex(self.t).fillna(0.0)
            rate[self.t > funding.index[-1]] = np.nan          # archive lag -> flat assumption
            self.fund_rate = rate.to_numpy(float)
        self.round_trip = 2 * (costs.fee + self.slip)
        self.pos = 0
        self.qty = self.px = self.stop = self.tgt = self.best = self.risk_amt = 0.0
        self.fees = self.funding = 0.0
        self.held = self.i_entry = 0
        self.mark = np.nan

    # --- state queries used by the account ---
    def open_pnl(self) -> float:
        return self.pos * self.qty * (self.mark - self.px) if self.pos else 0.0

    def open_risk(self) -> float:
        return self.qty * max(0.0, self.pos * (self.px - self.stop)) if self.pos else 0.0

    def notional(self) -> float:
        return self.qty * self.mark if self.pos else 0.0

    # --- execution ---
    def _close(self, acct: Account, i: int, exit_px: float, reason: str) -> None:
        fee = self.qty * exit_px * self.costs.fee
        gross = self.pos * self.qty * (exit_px - self.px)
        acct.cash += gross - fee
        self.fees += fee
        pnl = gross - self.fees - self.funding
        acct.trades.append((self.label, self.t[self.i_entry], self.t[i], self.pos, self.px, exit_px,
                            self.qty, pnl, self.fees, self.funding,
                            pnl / self.risk_amt if self.risk_amt else 0.0, self.held, reason))
        self.pos = 0

    def on_open(self, i: int, acct: Account) -> None:
        """Fill orders decided at the previous bar's close at this bar's open."""
        if i == 0:
            return
        o = self.o[i]
        exited_side = 0
        if self.pos:
            reason = None
            if (self.pos == 1 and self.ex_l[i - 1]) or (self.pos == -1 and self.ex_s[i - 1]):
                reason = "exit_signal"
            elif self.entry[i - 1] == -self.pos:
                reason = "reverse"
            elif self.max_bars and self.held >= self.max_bars:
                reason = "time"
            if reason:
                exited_side = self.pos
                self._close(acct, i, o * (1 - self.pos * self.slip), reason)
        side, sd = self.entry[i - 1], self.stop_d[i - 1]
        r = acct.risk
        if (self.pos or not side or side == exited_side or not np.isfinite(sd) or sd <= 0
                or self.round_trip * o > r.max_cost_to_risk * sd):
            return
        e_slip = self.slip if self.costs.entry_slippage_bps is None else self.costs.entry_slippage_bps / 1e4
        fill = o * (1 + side * e_slip)
        eq = acct.equity()
        if eq <= 0:
            return
        mult = 1.0 if self.size is None else self.size[i - 1]
        if not np.isfinite(mult) or mult <= 0:
            return
        q = eq * r.risk_per_trade * self.weight * acct.risk_multiplier() * mult / sd
        q = min(q, eq * r.max_leverage / fill)
        q = acct.allowed_qty(self, q, sd, fill, eq)
        if q <= 0:
            return
        self.pos, self.qty, self.px, self.held, self.i_entry = side, q, fill, 0, i
        self.stop = fill - side * sd
        if self.stop_lvl is not None and np.isfinite(self.stop_lvl[i - 1]) \
                and side * (fill - self.stop_lvl[i - 1]) > 0:
            self.stop = self.stop_lvl[i - 1]
        td = self.tgt_d[i - 1]
        self.tgt = fill + side * td if np.isfinite(td) else np.nan
        self.best = fill
        self.risk_amt = q * sd
        self.fees = q * fill * (self.costs.fee if self.costs.entry_fee is None else self.costs.entry_fee)
        self.funding = 0.0
        self.mark = o
        acct.cash -= self.fees

    def on_bar(self, i: int, acct: Account) -> None:
        """Intrabar stop/target checks, trailing-stop update, funding, mark-to-market."""
        h, l, c, o = self.h[i], self.l[i], self.c[i], self.o[i]
        if self.pos == 1:
            if l <= self.stop:
                self._close(acct, i, min(self.stop, o) * (1 - self.slip), "stop")
            elif np.isfinite(self.tgt) and h >= self.tgt:
                self._close(acct, i, max(self.tgt, o), "target")
        elif self.pos == -1:
            if h >= self.stop:
                self._close(acct, i, max(self.stop, o) * (1 + self.slip), "stop")
            elif np.isfinite(self.tgt) and l <= self.tgt:
                self._close(acct, i, min(self.tgt, o), "target")
        if self.pos:
            self.held += 1
            td = self.trail_d[i]
            lvl = self.stop_lvl[i] if self.stop_lvl is not None else np.nan
            new = self.stop
            if self.pos == 1:
                self.best = max(self.best, h)
                if np.isfinite(td):
                    new = max(new, self.best - td)
                if np.isfinite(lvl):
                    new = max(new, lvl)
            else:
                self.best = min(self.best, l)
                if np.isfinite(td):
                    new = min(new, self.best + td)
                if np.isfinite(lvl):
                    new = min(new, lvl)
            if self.stop_step <= 0 or abs(new - self.stop) >= self.stop_step * self.risk_amt / max(self.qty, 1e-300):
                self.stop = new
            if self.fund_rate is not None and not np.isnan(self.fund_rate[i]):
                f = self.pos * self.qty * c * self.fund_rate[i]
            else:
                f = self.qty * c * self.fund_per_bar
            acct.cash -= f
            self.funding += f
        self.mark = c

    def preview_entry(self, acct: Account, price: float) -> dict | None:
        """The order this book would place at the next bar's open, given the signal on the last
        closed bar and an expected fill near `price`. Mirrors on_open exactly; None if no order."""
        n = len(self.c)
        if n == 0 or self.pos:
            return None
        side, sd = int(self.entry[n - 1]), self.stop_d[n - 1]
        r = acct.risk
        if not side or not np.isfinite(sd) or sd <= 0 or self.round_trip * price > r.max_cost_to_risk * sd:
            return None
        mult = 1.0 if self.size is None else self.size[n - 1]
        if not np.isfinite(mult) or mult <= 0:
            return None
        e_slip = self.slip if self.costs.entry_slippage_bps is None else self.costs.entry_slippage_bps / 1e4
        fill = price * (1 + side * e_slip)
        eq = acct.equity()
        q = eq * r.risk_per_trade * self.weight * acct.risk_multiplier() * mult / sd
        q = min(q, eq * r.max_leverage / fill)
        q = acct.allowed_qty(self, q, sd, fill, eq)
        if q <= 0:
            return None
        stop = fill - side * sd
        if self.stop_lvl is not None and np.isfinite(self.stop_lvl[n - 1]) and side * (fill - self.stop_lvl[n - 1]) > 0:
            stop = self.stop_lvl[n - 1]
        return {"side": side, "qty": float(q), "price": float(fill), "stop": float(stop),
                "risk": float(q * abs(fill - stop)), "equity": float(eq)}

    def close_at_end(self, acct: Account) -> None:
        if self.pos:
            self._close(acct, len(self.c) - 1, self.c[-1], "end_of_data")


def _result(acct: Account, eq: pd.Series) -> Result:
    return Result(pd.DataFrame(acct.trades, columns=TRADE_COLS), eq)


def run(df: pd.DataFrame, sig: pd.DataFrame, costs: Costs = Costs(), risk: Risk = Risk(),
        max_bars: int = 0) -> Result:
    acct = Account(risk)
    book = Book(df, sig, costs, max_bars=max_bars)
    acct.books = [book]
    eq = np.empty(len(df))
    for i in range(len(df)):
        book.on_open(i, acct)
        book.on_bar(i, acct)
        eq[i] = acct.equity()
    book.close_at_end(acct)
    if len(df):
        eq[-1] = acct.cash
    return _result(acct, pd.Series(eq, index=df.index, name="equity"))


def run_portfolio(books: list[Book], risk: Risk = Risk(), close_at_end: bool = True,
                  account_out: list | None = None) -> Result:
    """Run several books against one shared account on the union of their timestamps.
    close_at_end=False leaves positions open (live engine); account_out receives the Account."""
    acct = Account(risk)
    acct.books = books
    idx = books[0].t
    for b in books[1:]:
        idx = idx.union(b.t)
    pos = np.array([b.t.get_indexer(idx) for b in books])     # -1 where a book has no bar
    eq = np.empty(len(idx))
    for k in range(len(idx)):
        active = [(b, int(i)) for b, i in zip(books, pos[:, k]) if i >= 0]
        for b, i in active:
            b.on_open(i, acct)
        for b, i in active:
            b.on_bar(i, acct)
        eq[k] = acct.equity()
        acct.snapshot(idx[k], eq[k])
    if account_out is not None:
        account_out.append(acct)
    if close_at_end:
        for b in books:
            b.close_at_end(acct)
        eq[-1] = acct.cash
    return _result(acct, pd.Series(eq, index=idx, name="equity"))
