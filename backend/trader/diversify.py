"""Lower drawdown with more trades: profit streams that earn when trend-following loses.

Trend systems lose on failed breakouts and in choppy ranges. Three pre-registered strategies (literature rules,
no tuning) target exactly those conditions, plus one portfolio-level drawdown brake:

  S1 Failed-breakout reversal, 4h ("Turtle Soup", Raschke & Connors 1995): the bar breaks the prior 20-bar low
     (set at least 4 bars ago) but closes back above it -> long next open (mirror for highs). Stop 0.25 ATR beyond
     the bar's extreme, target the 20-bar midline, only if target >= stop distance; 12-bar time stop.
  S2 The same on 1h bars (24-bar time stop): more trades per day.
  S3 Pullback in trend, 1h (Connors RSI(2)): above the 800-bar EMA (~ the 4h 200 EMA), RSI(2) < 10 -> long;
     exit when the close is back above the 5-bar SMA; stop 3 ATR; 24-bar time stop (mirror for shorts).
  D1 Drawdown brake: new positions at half size while equity is > 8% below its peak, back to full within 4%.

Every run: maker (limit) entries 0.02%, taker exits + slippage, real Binance funding for crypto perps, and the
live risk budget (1% base risk, 10% vol target, open risk <= 6%, group <= 3%, leverage <= 3x). New strategies
join the live system's account at weight 0.5 per asset; the shared vol target keeps total risk the same.

Rules (fixed before running), periods P1 2020-23 (BTC+ETH), P2 Jan 2024-May 2026, P0 2017-19 (BTC+ETH spot):
  Stand-alone: profitable after costs (CAGR > 0, profit factor > 1) in every period with data, and daily-return
               correlation with the live system below 0.3 in P2.
  Added to the live system, in every period: max drawdown no deeper than B, Sharpe no lower than B, CAGR at most
               1 point below B; and at least 1.5x B's trades per day in P2.
  D1: drawdown at least 1.5 points shallower and CAGR at most 1 point lower, in every period.
  Passing ideas are combined once; the combination must pass the same "added" rules. The Jun-Nov 2026 holdout is
  reported only (it was opened before).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader import indicators as ta
from trader.config import INSTRUMENTS, REPORTS_DIR
from trader.data import load, resample
from trader.expand import BASE, P0_LABEL, PERIODS, _books, _costs, _md
from trader.meta import frames as meta_frames
from trader.metrics import daily_returns, summarize
from trader.search import CRYPTO_WITH_FUNDING, _frame, _funding
from trader.strategies import _frame as sig_frame

SLEEVE_WEIGHT = 0.5


# --------------------------------------------------------------------------------- strategies
def failed_breakout(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    hi, lo = ta.donchian(df, n)
    a = ta.atr(df, 14)
    c, h, l = df["close"], df["high"], df["low"]
    old_lo, old_hi = lo == lo.shift(3), hi == hi.shift(3)          # the extreme was set >= 4 bars ago
    mid = (hi + lo) / 2
    long_ = (l < lo) & (c > lo) & old_lo
    short = (h > hi) & (c < hi) & old_hi
    stop_l, stop_s = c - (l - 0.25 * a), (h + 0.25 * a) - c
    tgt_l, tgt_s = mid - c, c - mid
    long_ &= (tgt_l >= stop_l) & (stop_l > 0)
    short &= (tgt_s >= stop_s) & (stop_s > 0)
    entry = pd.Series(0, index=df.index)
    entry[long_] = 1
    entry[short & ~long_] = -1
    never = pd.Series(False, index=df.index)
    stop = pd.Series(np.where(entry > 0, stop_l, np.where(entry < 0, stop_s, np.nan)), index=df.index)
    tgt = pd.Series(np.where(entry > 0, tgt_l, np.where(entry < 0, tgt_s, np.nan)), index=df.index)
    return sig_frame(df, entry, never, never, stop=stop, target=tgt)


def rsi2_pullback(df: pd.DataFrame) -> pd.DataFrame:
    c = df["close"]
    r, trend, sma5, a = ta.rsi(c, 2), ta.ema(c, 800), c.rolling(5).mean(), ta.atr(df, 14)
    entry = pd.Series(0, index=df.index)
    entry[(r < 10) & (c > trend)] = 1
    entry[(r > 90) & (c < trend)] = -1
    return sig_frame(df, entry, exit_long=c > sma5, exit_short=c < sma5, stop=3 * a)


@dataclass
class Sleeve:
    name: str
    timeframe: str
    fn: object
    max_bars: int


SLEEVES = {
    "S1 failed breakout 4h": Sleeve("S1 failed breakout 4h", "4h", failed_breakout, 12),
    "S2 failed breakout 1h": Sleeve("S2 failed breakout 1h", "1h", failed_breakout, 24),
    "S3 RSI(2) pullback 1h": Sleeve("S3 RSI(2) pullback 1h", "1h", rsi2_pullback, 24),
}


def sleeve_books(sl: Sleeve, assets, start, end, frames=None, funding=True, weight=SLEEVE_WEIGHT):
    out = []
    n_crypto = sum(INSTRUMENTS[a].group == "crypto" for a in assets)
    for a in assets:
        full = frames[a] if frames else _frame(a, sl.timeframe)
        df = full[(full.index >= (start or full.index[0])) & (full.index <= (end or full.index[-1]))]
        if len(df) < 900:
            continue
        sig = sl.fn(full).loc[df.index]
        w = weight * (2.0 / n_crypto if INSTRUMENTS[a].group == "crypto" else 1.0)
        fund = _funding(a) if funding and a in CRYPTO_WITH_FUNDING else None
        out.append(bt.Book(df, sig, _costs(BASE, a), weight=w, max_bars=sl.max_bars, group=INSTRUMENTS[a].group,
                           label=f"{a}:{sl.name.split()[0]}", funding=fund))
    return out


# --------------------------------------------------------------------------------- drawdown brake (D1)
class BrakeAccount(bt.Account):
    def __init__(self, risk, cut=0.08, release=0.04):
        super().__init__(risk)
        self.cut, self.release, self.peak, self.braking = cut, release, risk.equity, False

    def snapshot(self, ts, equity):
        super().snapshot(ts, equity)
        self.peak = max(self.peak, equity)
        dd = 1 - equity / self.peak
        if dd > self.cut:
            self.braking = True
        elif dd < self.release:
            self.braking = False

    def risk_multiplier(self):
        return self._mult * (0.5 if self.braking else 1.0)


def run_books(books, brake=False):
    risk = bt.Risk(**BASE.caps, vol_target=BASE.vol_target)
    if not brake:
        return bt.run_portfolio(books, risk)
    acct = BrakeAccount(risk)
    acct.books = books
    idx = books[0].t
    for b in books[1:]:
        idx = idx.union(b.t)
    pos = np.array([b.t.get_indexer(idx) for b in books])
    eq = np.empty(len(idx))
    for k in range(len(idx)):
        active = [(b, int(i)) for b, i in zip(books, pos[:, k]) if i >= 0]
        for b, i in active:
            b.on_open(i, acct)
        for b, i in active:
            b.on_bar(i, acct)
        eq[k] = acct.equity()
        acct.snapshot(idx[k], eq[k])
    return bt._result(acct, pd.Series(eq, index=idx, name="equity"))


# --------------------------------------------------------------------------------- study
def _stats(res) -> dict:
    s = summarize(res)
    return {"Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"], "max DD %": s["max_dd_pct"], "PF": s["profit_factor"],
            "avg R": s["avg_r"], "win %": s["win_rate_pct"], "trades/day": s["trades_per_month"] / 30.44}


class Study:
    def __init__(self, log=print):
        self.log = log
        spot1h = {a: load("binance_spot", f"{a}USDT", "1h") for a in ("BTC", "ETH")}
        spot1h = {a: df[df.index <= "2019-12-31 23:59"] for a, df in spot1h.items()}
        self.p0 = {"4h": meta_frames("p0"), "1h": spot1h}
        self.base_p0 = {"4h": self.p0["4h"]}

    def periods(self):
        for lab, (s, e) in PERIODS.items():
            yield lab, s, e, (["BTC", "ETH"] if lab.startswith("P1") else list(BASE.assets)), None
        yield P0_LABEL, None, None, ["BTC", "ETH"], self.p0

    def _base_books(self, s, e, assets, frames):
        from dataclasses import replace
        spec = replace(BASE, assets=assets, **({"asset_size": {}} if frames else {}))
        return _books(spec, s, e, 1.0, False, frames["4h"] if frames else None, funding=frames is None)

    def run(self, sleeves=(), brake=False, base=True, lab=None):
        out = {}
        for per, s, e, assets, frames in self.periods():
            books = self._base_books(s, e, assets, frames) if base else []
            for sl in sleeves:
                books += sleeve_books(sl, assets, s, e, frames[sl.timeframe] if frames else None, frames is None)
            out[per] = run_books(books, brake) if books else None
        return out


def report(path: Path | None = None, log=print) -> Path:
    path = path or REPORTS_DIR / f"diversify-{pd.Timestamp.now():%Y-%m-%d}.md"
    st = Study(log)
    pers = [p for p, *_ in st.periods()]
    decide = [p for p in pers if not p.startswith("Holdout")]
    log("baseline ...")
    B = st.run()
    rows, alone, corr = [], [], {}

    def add(name, res):
        for per in pers:
            if res.get(per) is not None:
                rows.append({"variant": name, "period": per, **_stats(res[per])})

    add("B live system", B)
    verdicts = {}
    b2 = daily_returns(B["P2 Jan 2024-May 2026"].equity)
    for key, sl in SLEEVES.items():
        log(f"{key} alone ...")
        A = st.run([sl], base=False)
        for per in pers:
            if A.get(per) is not None:
                alone.append({"strategy": key, "period": per, **_stats(A[per])})
        a2 = daily_returns(A["P2 Jan 2024-May 2026"].equity)
        corr[key] = float(pd.concat([a2, b2], axis=1).dropna().corr().iloc[0, 1])
        log(f"{key} added ...")
        add(f"B + {key}", st.run([sl]))
    log("D1 drawdown brake ...")
    add("B with D1 drawdown brake", st.run(brake=True))
    df = pd.DataFrame(rows)
    al = pd.DataFrame(alone)

    def get(name, per, col):
        return float(df[(df.variant == name) & (df.period == per)][col].iloc[0])

    def added_ok(name, need_trades=True):
        why = []
        for per in decide:
            if get(name, per, "max DD %") < get("B live system", per, "max DD %"):
                why.append(f"drawdown {get(name, per, 'max DD %'):.1f}% vs {get('B live system', per, 'max DD %'):.1f}% in {per}")
            if get(name, per, "Sharpe") < get("B live system", per, "Sharpe"):
                why.append(f"Sharpe {get(name, per, 'Sharpe'):.2f} vs {get('B live system', per, 'Sharpe'):.2f} in {per}")
            if get(name, per, "CAGR %") < get("B live system", per, "CAGR %") - 1:
                why.append(f"CAGR {get(name, per, 'CAGR %'):.1f}% vs {get('B live system', per, 'CAGR %'):.1f}% in {per}")
        p2 = "P2 Jan 2024-May 2026"
        if need_trades and get(name, p2, "trades/day") < 1.5 * get("B live system", p2, "trades/day"):
            why.append(f"trades/day {get(name, p2, 'trades/day'):.1f} vs {get('B live system', p2, 'trades/day'):.1f} (< 1.5x) in P2")
        return not why, why

    for key in SLEEVES:
        why = []
        for per in decide:
            r = al[(al.strategy == key) & (al.period == per)]
            if len(r) and (r["CAGR %"].iloc[0] <= 0 or r.PF.iloc[0] <= 1):
                why.append(f"alone: CAGR {r['CAGR %'].iloc[0]:.1f}%, PF {r.PF.iloc[0]:.2f} in {per}")
        if corr[key] >= 0.3:
            why.append(f"correlation {corr[key]:.2f} >= 0.3")
        ok2, why2 = added_ok(f"B + {key}")
        verdicts[key] = (not why and ok2, why + why2)
    why = []
    for per in decide:
        if get("B with D1 drawdown brake", per, "max DD %") < get("B live system", per, "max DD %") + 1.5:
            why.append(f"drawdown {get('B with D1 drawdown brake', per, 'max DD %'):.1f}% vs {get('B live system', per, 'max DD %'):.1f}% in {per} (< 1.5 pt better)")
        if get("B with D1 drawdown brake", per, "CAGR %") < get("B live system", per, "CAGR %") - 1:
            why.append(f"CAGR {get('B with D1 drawdown brake', per, 'CAGR %'):.1f}% vs {get('B live system', per, 'CAGR %'):.1f}% in {per}")
    verdicts["D1 drawdown brake"] = (not why, why)
    passed = [k for k, (ok, _) in verdicts.items() if ok]
    if len(passed) >= 2:
        sls = [SLEEVES[k] for k in passed if k in SLEEVES]
        name = "Combined: " + " + ".join(k.split()[0] for k in passed)
        log(f"{name} ...")
        add(name, st.run(sls, brake="D1 drawdown brake" in passed))
        df = pd.DataFrame(rows)
        verdicts[name] = added_ok(name, need_trades=bool(sls))
    tables = "\n\n".join(f"### {per}\n" + _md(df[df.period == per].drop(columns=["period"])) for per in pers)
    alone_t = "\n\n".join(f"### {per}\n" + _md(al[al.period == per].drop(columns=["period"])) for per in pers
                          if len(al[al.period == per]))
    corr_t = _md(pd.DataFrame([{"strategy": k, "correlation with live system (P2 daily)": v} for k, v in corr.items()]))
    dec = _md(pd.DataFrame([{"idea": k, "verdict": "**PASS**" if ok else "fail", "why": "; ".join(w) or "meets every rule"}
                            for k, (ok, w) in verdicts.items()]))
    text = f"""# Lower drawdown, more trades ({pd.Timestamp.now():%Y-%m-%d})

{__doc__.strip()}

## Each new strategy on its own
{alone_t}

### Correlation
{corr_t}

## Added to the live system (same risk budget)
{tables}

## Decisions
{dec}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
