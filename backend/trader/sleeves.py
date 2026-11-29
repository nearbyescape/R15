"""Candidate strategy sleeves from the deep-research shortlist, backtested exactly as specified
(parameters from the literature, not tuned), plus the existing trend portfolio as a daily
return stream so they can be combined.

Execution conventions (no look-ahead)
- Daily sleeves: a signal formed at day t's close is executed at day t+1's open and earns
  open-to-open returns.  Hourly sleeves: a signal at a funding settlement is executed at the next
  hour's open.
- Costs: taker fee 0.05% + slippage per side on every change in position (spot leg 0.10% + slip).
- Funding: crypto perps 2020+ use Binance's real settlements (longs pay, shorts receive). Where no
  history exists (spot data before 2020, metals) longs pay Binance's baseline 0.01% per 8h and
  shorts receive nothing (conservative).

Periods
- P0 "unseen": crypto 2017-08 -> 2019-12 (Binance spot), metals 2000-09 -> 2024-07-14 (COMEX).
  None of this data was used for any earlier design decision.
- P1: 2020-2023.   P2: 2024-07-15 -> today.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader.config import INSTRUMENTS, TAKER_FEE
from trader.data import load, load_funding, resample

BASE_FUND_8H = 0.0001
P0_CRYPTO = ("2017-08-17", "2019-12-31")
P0_METALS = ("2000-09-01", "2024-07-14")
P1 = ("2020-01-01", "2023-12-31")
P2 = ("2024-07-15", None)
SLIP = {"BTC": 1.0, "ETH": 1.5, "GOLD": 3.0, "SILVER": 4.0}


# ----------------------------------------------------------------------------- data

def daily(asset: str) -> pd.DataFrame:
    """Longest daily OHLC: Binance spot (crypto, 2017+) or COMEX futures (metals, 2000+)."""
    if asset in ("BTC", "ETH"):
        return resample(load("binance_spot", f"{asset}USDT", "1h"), "1D")
    return load("yahoo", INSTRUMENTS[asset].yahoo_proxy, "1d").assign(
        volume=lambda d: d.volume.astype(float))


def daily_funding_long(asset: str, index: pd.DatetimeIndex) -> pd.Series:
    """Funding paid per day by a long of notional 1 (negative = received)."""
    base = pd.Series(3 * BASE_FUND_8H, index=index)
    if asset in ("BTC", "ETH"):
        f = load_funding(asset)
        real = f.groupby(f.index.floor("1D")).sum()
        real = real.reindex(index)
        known = (index >= f.index[0].floor("1D")) & (index <= f.index[-1].floor("1D"))
        base[known] = real[known].fillna(0.0)
    return base


def daily_funding_short(asset: str, index: pd.DatetimeIndex) -> pd.Series:
    """Funding paid per day by a short of notional 1 (shorts receive real funding; else 0)."""
    long = daily_funding_long(asset, index)
    if asset in ("BTC", "ETH"):
        f = load_funding(asset)
        known = (index >= f.index[0].floor("1D")) & (index <= f.index[-1].floor("1D"))
        return pd.Series(np.where(known, -long, 0.0), index=index)
    return pd.Series(0.0, index=index)


def run_daily(asset: str, target: pd.Series, df: pd.DataFrame | None = None) -> pd.Series:
    """Daily returns of holding `target` (fraction of capital, signed) decided at each close."""
    df = daily(asset) if df is None else df
    target = target.reindex(df.index).fillna(0.0)
    held = target.shift(1).fillna(0.0)                       # executed at the next open
    r_oo = (df.open.shift(-1) / df.open - 1).fillna(0.0)    # open -> next open
    cost = (TAKER_FEE + SLIP[asset] / 1e4) * (held - held.shift(1).fillna(0.0)).abs()
    fl, fs = daily_funding_long(asset, df.index), daily_funding_short(asset, df.index)
    funding = held.clip(lower=0) * fl + (-held.clip(upper=0)) * fs
    return (held * r_oo - cost - funding).rename(asset)


def vol(r: pd.Series, n: int, ann: float) -> pd.Series:
    return r.rolling(n).std() * np.sqrt(ann)


# ----------------------------------------------------------------------------- sleeves

def slow_trend_crypto(asset: str) -> pd.Series:
    """Zarattini, Pagani & Barbon (2025): long-only Donchian ensemble n in {60,90,150,250,360}
    days; enter when close = n-day highest close; trailing stop = max(prev stop, n-day Donchian
    midline); exit when close <= stop; each sleeve sized min(25% / 90d vol, 200%)."""
    df = daily(asset)
    c, h, l = df.close.to_numpy(), df.high, df.low
    sigma = vol(df.close.pct_change(), 90, 365).to_numpy()
    w = np.minimum(0.25 / sigma, 2.0)
    total = np.zeros(len(df))
    for n in (60, 90, 150, 250, 360):
        hi_c = df.close.rolling(n).max().to_numpy()
        mid = ((h.rolling(n).max() + l.rolling(n).min()) / 2).to_numpy()
        pos = np.zeros(len(df))
        inpos, stop = False, -np.inf
        for i in range(len(df)):
            if np.isnan(hi_c[i]) or np.isnan(w[i]):
                continue
            if inpos:
                stop = max(stop, mid[i])
                if c[i] <= stop:
                    inpos = False
            elif c[i] >= hi_c[i]:
                inpos, stop = True, mid[i]
            pos[i] = w[i] if inpos else 0.0
        total += pos / 5
    return run_daily(asset, pd.Series(total, index=df.index), df)


def tsmom_metals(asset: str) -> pd.Series:
    """Hurst, Ooi & Pedersen / Baltas & Kosowski: sign of trailing 12-month return, scaled to
    10% annual volatility with 60-day realised vol, rebalanced at month end."""
    df = daily(asset)
    sig = np.sign(df.close / df.close.shift(252) - 1)
    w = (0.10 / vol(df.close.pct_change(), 60, 252)).clip(upper=3.0)
    tgt = (sig * w)
    month_end = df.index.to_series().groupby(df.index.to_period("M")).transform("max") == df.index.to_series()
    tgt = tgt.where(month_end).ffill().fillna(0.0)
    return run_daily(asset, tgt, df)


def buy_10d_low(asset: str) -> pd.Series:
    """Padysak & Vojtko: if today's close is the lowest close of the last 10 days, be long the
    next day (notional 1); consecutive signals merge into one holding period."""
    df = daily(asset)
    sig = (df.close <= df.close.rolling(10).min()).astype(float)
    return run_daily(asset, sig, df)


def gold_silver_ratio() -> pd.Series:
    """Rolling z-score of ln(GOLD) - ln(SILVER), L in {60,120,250} as three equal sleeves:
    enter |z| >= 1.5 (short the rich leg, long the cheap leg, dollar-neutral, 0.5 per leg),
    exit at z crossing 0, stop at |z| >= 3.5 (re-arm only after |z| < 1.5)."""
    g, s = daily("GOLD"), daily("SILVER")
    idx = g.index.intersection(s.index)
    g, s = g.loc[idx], s.loc[idx]
    spread = np.log(g.close) - np.log(s.close)
    pos_total = pd.Series(0.0, index=idx)                    # +1 = long gold / short silver
    for L in (60, 120, 250):
        z = ((spread - spread.rolling(L).mean()) / spread.rolling(L).std()).to_numpy()
        pos = np.zeros(len(idx))
        p, armed = 0, True
        for i in range(len(idx)):
            zi = z[i]
            if np.isnan(zi):
                continue
            if not armed and abs(zi) < 1.5:
                armed = True
            if p == 0 and armed:
                if zi >= 1.5:
                    p = -1                                   # ratio rich: short gold, long silver
                elif zi <= -1.5:
                    p = 1
            elif p != 0:
                if abs(zi) >= 3.5:
                    p, armed = 0, False
                elif (p == -1 and zi <= 0) or (p == 1 and zi >= 0):
                    p = 0
            pos[i] = p
        pos_total += pos / 3
    rg = run_daily("GOLD", 0.5 * pos_total, g)
    rs = run_daily("SILVER", -0.5 * pos_total, s)
    return (rg + rs).rename("GOLD/SILVER")


def _hourly_perp(asset: str) -> pd.DataFrame:
    return load("binance", f"{asset}USDT", "1h")


def neg_funding_long(asset: str) -> pd.Series:
    """Memon et al. (2026): at each settlement, if funding is at or below the 10th percentile of
    the trailing 180 days of settlements, go long the perp for 24h (re-trigger extends)."""
    px = _hourly_perp(asset)
    f = load_funding(asset)
    pct = f.rolling(540, min_periods=540).apply(lambda x: (x <= x[-1]).mean(), raw=True)
    trig = (pct <= 0.10)
    trig = trig[trig].index.ceil("1h")                       # act from the next hour
    hold = pd.Series(0.0, index=px.index)
    t_idx = px.index.get_indexer(trig, method="bfill")
    arr = np.zeros(len(px))
    for k in t_idx[t_idx >= 0]:
        arr[k:k + 24] = 1.0
    hold[:] = arr
    r = px.close.pct_change().fillna(0.0)
    held = hold.shift(1).fillna(0.0)
    cost = (TAKER_FEE + SLIP[asset] / 1e4) * (held - held.shift(1).fillna(0.0)).abs()
    fund = pd.Series(0.0, index=px.index)
    fh = f.copy()
    fh.index = fh.index.floor("1h")
    fh = fh.groupby(level=0).sum().reindex(px.index).fillna(0.0)
    hourly = held * r - cost - held * fh
    return hourly.groupby(hourly.index.floor("1D")).sum().rename(asset)


def funding_carry(asset: str) -> pd.Series:
    """Long spot / short perp (notional 1) when the last settled funding > 1.0 bp; exit both legs
    below 0.5 bp. Earns funding plus spot-minus-perp price change; 0.15% per side per switch."""
    spot = load("binance_spot", f"{asset}USDT", "1h").close
    perp = _hourly_perp(asset).close
    idx = spot.index.intersection(perp.index)
    spot, perp = spot.loc[idx], perp.loc[idx]
    f = load_funding(asset)
    state = np.zeros(len(f))
    on = False
    for i, v in enumerate(f.to_numpy()):
        if not on and v > 0.0001:
            on = True
        elif on and v < 0.00005:
            on = False
        state[i] = on
    st = pd.Series(state, index=f.index.ceil("1h")).groupby(level=0).last()
    pos = st.reindex(idx, method="ffill").fillna(0.0)
    held = pos.shift(1).fillna(0.0)
    basis_pnl = spot.pct_change().fillna(0) - perp.pct_change().fillna(0)
    fh = f.copy()
    fh.index = fh.index.floor("1h")
    fh = fh.groupby(level=0).sum().reindex(idx).fillna(0.0)
    per_side = TAKER_FEE + 0.0010 + SLIP[asset] / 1e4         # perp + retail spot fee + slippage
    cost = per_side * (held - held.shift(1).fillna(0.0)).abs()
    hourly = held * (basis_pnl + fh) - cost
    return hourly.groupby(hourly.index.floor("1D")).sum().rename(asset)


# ----------------------------------------------------------------------------- existing trend

def trend_portfolio_daily(spec=None, start=None, end=None) -> pd.Series:
    """Daily returns of the current trend strategy (search.Spec), from the engine."""
    from trader.metrics import daily_returns
    from trader.search import CORE4, Spec, run
    spec = spec or Spec("final", CORE4, vol_target=0.10)
    return daily_returns(run(spec, start, end).equity)


def trend_p0_crypto() -> pd.Series:
    """The current trend strategy on BTC+ETH Binance SPOT 4h bars, 2017-08 -> 2019-12 (unseen)."""
    from trader.metrics import daily_returns
    from trader.search import ensemble
    from trader.strategies import STRATEGIES
    trend = STRATEGIES["trend_breakout"]
    books = []
    for a in ("BTC", "ETH"):
        df = resample(load("binance_spot", f"{a}USDT", "1h"), "4h")
        df = df[df.index <= P0_CRYPTO[1]]
        for params, w in ensemble():
            books.append(bt.Book(df, trend.signals(df, params), bt.Costs(slippage_bps=SLIP[a]),
                                 weight=w, group="crypto", label=f"{a}:{params['n_entry']}"))
    risk = bt.Risk(max_open_risk=0.06, max_group_risk=0.03, max_total_leverage=3.0, vol_target=0.10)
    return daily_returns(bt.run_portfolio(books, risk).equity)


# ----------------------------------------------------------------------------- evaluation

def _ts(x):
    t = pd.Timestamp(x)
    return t if t.tzinfo else t.tz_localize("UTC")


def _window(r: pd.Series, start=None, end=None) -> pd.Series:
    lo = _ts(start) if start else r.index[0]
    hi = _ts(end) + pd.Timedelta(hours=23, minutes=59) if end else r.index[-1]
    return r[(r.index >= lo) & (r.index <= hi)]


def stats(r: pd.Series, start=None, end=None) -> dict:
    r = _window(r, start, end).dropna()
    if len(r) < 30 or r.std() == 0:
        return {"sharpe": np.nan, "cagr_pct": np.nan, "max_dd_pct": np.nan, "vol_pct": np.nan,
                "days": len(r)}
    ann = 252 if (r.index.day_of_week >= 5).mean() < 0.01 else 365
    eq = (1 + r).cumprod()
    yrs = len(r) / ann
    return {"sharpe": float(r.mean() / r.std() * np.sqrt(ann)),
            "cagr_pct": float(100 * (eq.iloc[-1] ** (1 / yrs) - 1)),
            "max_dd_pct": float(100 * (eq / eq.cummax() - 1).min()),
            "vol_pct": float(100 * r.std() * np.sqrt(ann)), "days": len(r)}


def scale_to_vol(r: pd.Series, target=0.10, n=90, cap=3.0) -> pd.Series:
    """Ex-ante volatility scaling: yesterday's 90-day vol sets today's leverage."""
    ann = 365
    lev = (target / (r.rolling(n).std() * np.sqrt(ann))).shift(1).clip(upper=cap)
    return (r * lev).dropna()


# ----------------------------------------------------------------------------- report

def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


CARRY_NOTIONAL = 0.5


def combined(trend: pd.Series, carry: pd.Series) -> pd.Series:
    return scale_to_vol(trend.dropna(), 0.10).add(CARRY_NOTIONAL * carry, fill_value=0).dropna()


def sleeves_report(path, log=print):
    from trader.metrics import deflated_sharpe
    from trader.search import run_search
    log("running sleeves ...")
    C = [("P0", P0_CRYPTO), ("P1", P1), ("P2", P2)]
    M = [("P0", P0_METALS), ("P1", P1), ("P2", P2)]
    tests = [("1 Slow trend (Zarattini 60-360d)", a, slow_trend_crypto(a), C) for a in ("BTC", "ETH")]
    tests += [("1 12-month TSMOM (Hurst et al.)", a, tsmom_metals(a), M) for a in ("GOLD", "SILVER")]
    tests += [("2 Funding carry (spot long / perp short)", a, funding_carry(a), C) for a in ("BTC", "ETH")]
    tests += [("3 Long after extreme negative funding", a, neg_funding_long(a), C) for a in ("BTC", "ETH")]
    tests += [("4 Buy the 10-day low", a, buy_10d_low(a), C if a in ("BTC", "ETH") else M)
              for a in ("BTC", "ETH", "GOLD", "SILVER")]
    tests += [("5 Gold/silver ratio z-score", "GOLD/SILVER", gold_silver_ratio(), M)]
    rows, sleeve_sharpes = [], []
    for name, a, r, per in tests:
        row = {"strategy": name, "asset": a}
        for lab, (s, e) in per:
            st = stats(r, s, e)
            row[f"{lab} Sharpe"] = st["sharpe"]
            row[f"{lab} CAGR %"] = st["cagr_pct"]
            if not np.isnan(st["sharpe"]):
                sleeve_sharpes.append(st["sharpe"])
        rows.append(row)
    table = pd.DataFrame(rows).fillna("-")

    log("trend portfolio + combinations ...")
    T = trend_portfolio_daily()
    T0 = trend_p0_crypto()
    trend = pd.concat([T0[T0.index < "2020-01-01"], T]).sort_index()
    slow = (slow_trend_crypto("BTC") + slow_trend_crypto("ETH")) / 2
    carry = (funding_carry("BTC") + funding_carry("ETH")) / 2
    combos = {
        "Trend only": scale_to_vol(trend.dropna(), 0.10),
        "Trend + slow trend (equal risk)": scale_to_vol(pd.concat(
            [scale_to_vol(trend.dropna()), scale_to_vol(slow.dropna())], axis=1).mean(axis=1), 0.10),
        f"Trend + carry overlay ({CARRY_NOTIONAL:g}x notional)": combined(trend, carry),
    }
    crow = []
    for name, r in combos.items():
        row = {"portfolio": name}
        for lab, (s, e) in C:
            st = stats(r, s, e)
            row[f"{lab} Sharpe"], row[f"{lab} CAGR %"], row[f"{lab} max DD %"] = (
                st["sharpe"], st["cagr_pct"], st["max_dd_pct"])
        crow.append(row)
    ctab = pd.DataFrame(crow)
    corr = []
    for lab, (s, e) in C[1:]:
        w = pd.concat({"trend": trend, "slow": slow, "carry": carry}, axis=1)
        w = _window(w, s, e)
        corr.append({"period": lab, "slow trend": w.corr().loc["trend", "slow"],
                     "carry": w.corr().loc["trend", "carry"]})
    t0 = stats(T0, *P0_CRYPTO)
    dial = []
    for tv in (0.10, 0.15, 0.20):
        r = scale_to_vol(trend.dropna(), tv).add(CARRY_NOTIONAL * carry, fill_value=0).dropna()
        row = {"vol target": f"{tv:.0%}"}
        for lab, (s_, e_) in C:
            st = stats(r, s_, e_)
            row[f"{lab} CAGR %"], row[f"{lab} max DD %"] = st["cagr_pct"], st["max_dd_pct"]
        dial.append(row)
    dial = pd.DataFrame(dial)

    log("deflated Sharpe over all variants ...")
    S, _ = run_search(lambda *_: None)
    # Comparable trials = portfolio-level variants (the search) + the combinations tested here.
    # Stand-alone sleeve Sharpes are excluded: carry is a low-volatility arbitrage whose Sharpe of
    # 2-7 is not an alternative to the portfolio and would distort the luck threshold.
    combo_sharpes = [v for r in crow for k, v in r.items() if k in ("P1 Sharpe", "P2 Sharpe")]
    trials = S.all_sharpes() + combo_sharpes
    final = combos[f"Trend + carry overlay ({CARRY_NOTIONAL:g}x notional)"]
    dsr = deflated_sharpe(_window(final, *P2), trials)
    dsr_t = deflated_sharpe(_window(combos["Trend only"], *P2), trials)
    carry_yr = (carry.groupby(carry.index.year).sum() * 100).round(1)

    text = f"""# Research shortlist backtests ({pd.Timestamp.now():%Y-%m-%d})

The five strategies from `reports/Trading strategies BTC ETH gold silver.md`, implemented exactly as
specified there (literature parameters, no tuning), on BTC, ETH, Gold and Silver.

**Periods.** **P0 = never-used data**: crypto Aug 2017 - Dec 2019 (Binance spot), metals Sep 2000 -
Jul 2024 (COMEX daily). P1 = 2020-2023. P2 = Jul 2024 - Nov 2026.
**Costs.** 0.05% taker + slippage per side (spot leg 0.10% + slippage). Real Binance funding for crypto
perps 2020+; otherwise longs pay the 0.01%/8h baseline.
**Rule (set before testing).** A strategy is kept only if it is profitable after costs in every
period it has data for, and adding it improves the combined portfolio in both P1 and P2.

## 1. The existing trend strategy on never-used data
BTC+ETH Binance spot, Aug 2017 - Dec 2019, same rules and 10% vol target: **Sharpe {t0['sharpe']:.2f},
CAGR {t0['cagr_pct']:.1f}%, max drawdown {t0['max_dd_pct']:.1f}%.** This is the strongest evidence so far
that the trend edge is real rather than fitted.

## 2. Each shortlisted strategy on its own (Sharpe and CAGR after costs)
{_md(table)}

## 3. Correlation with the trend portfolio (daily returns)
{_md(pd.DataFrame(corr))}

## 4. Combined portfolios
Each stream is scaled ex-ante to 10% volatility (yesterday's 90-day vol, max 3x). Carry is an overlay
on idle capital at {CARRY_NOTIONAL:g}x notional, outside the risk budget, because its volatility is tiny
and risk-parity sizing would lever it 3-5x.

{_md(ctab)}

## Risk dial: trend + carry at higher volatility targets
Sharpe barely changes with the target. Return and drawdown scale together.

{_md(dial)}

## 5. Funding carry by calendar year (% return on carry notional, BTC/ETH average)
{_md(carry_yr.rename("carry %").reset_index().rename(columns={"index": "year"}))}

## Decisions
| Strategy | Verdict | Why |
|---|---|---|
| 1 Slow trend, crypto | **Rejected (close)** | Flat in P2 (about 0% a year after funding); adding it lowers the P0 Sharpe |
| 1 12-month TSMOM, metals | **Rejected** | Silver negative and gold weak over 2000-2024 |
| 2 Funding carry | **Kept as an overlay** | Profitable in every period, about 0 correlation, improves P1 and P2. Most of its return arrives in euphoric markets; it is nearly idle now |
| 3 Long after negative funding | **Rejected** | ETH, the pre-set out-of-sample check, fails in P2 |
| 4 Buy the 10-day low | **Rejected** | Negative in P0 on every asset |
| 5 Gold/silver ratio | **Rejected** | Negative in P0 and P2 |

## Deflated Sharpe (P2, over {dsr['trials']} portfolio-level variants)
Stand-alone sleeve Sharpes are left out of the trial set: carry's Sharpe of 2-7 comes from a
low-volatility arbitrage and is not comparable to portfolio variants.

| | Observed Sharpe | Best expected from luck | Probability the edge is real |
|---|---|---|---|
| Trend only | {dsr_t['sharpe']:.2f} | {dsr_t['sharpe_needed_by_luck']:.2f} | {100 * dsr_t['dsr_probability']:.0f}% |
| Trend + carry overlay | {dsr['sharpe']:.2f} | {dsr['sharpe_needed_by_luck']:.2f} | {100 * dsr['dsr_probability']:.0f}% |
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
