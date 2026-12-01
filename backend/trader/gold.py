"""Gold only: the trend system against Smart Money Concepts and session strategies, pre-registered.

Data (all available; Dukascopy's long intraday history refused automated downloads, so not used):
  daily COMEX gold 2000-2026; hourly COMEX gold Jul 2024-Nov 2026; Binance XAUUSDT 15m Dec 2025-Nov 2026.
Periods: hourly  DESIGN Jul 2024-Jun 2025, TEST Jul 2025-Nov 2026 (never used to build anything);
         daily   2000-2015, 2016-2023, 2024-2026; Binance XAUUSDT Dec 2025-Nov 2026 as an execution cross-check.

Strategies (standard definitions, fixed before running, no tuning). Swings are 2-bar fractals, known only
2 bars after they form. "Bias" = close vs the 800-bar EMA on 1h (about the 200 EMA on 4h); trades only with it.
  B  Live trend system on gold alone: 4h Donchian 20/35/55/75/100, 200 EMA, midline stop, vol target 10%.
  T2 Daily Donchian 20/55/100 with a 200-day EMA filter and midline stop (classic gold trend; 26 years).
  S1 SMC liquidity sweep + market-structure shift: low trades below the last swing low (sell-side liquidity
     taken); within 6 bars a close above the last swing high -> long at next open. Stop 0.1 ATR below the sweep
     low, target 2R, max 48 bars. Mirror for shorts. With bias. Also run on daily bars 2000-2026.
  S2 SMC fair value gap: bullish FVG (low[i] > high[i-2], gap >= 0.3 ATR) with bias -> limit at the gap midpoint,
     stop 0.1 ATR below candle 1's low, target 2R, order valid 12 bars, max hold 48 bars. Mirror for shorts.
  S3 SMC order block: a close breaks the last swing high with a range >= 1.5 ATR; the last down-candle in the
     5 bars before it is the order block -> limit at its high, stop 0.1 ATR below its low, target 2R, valid
     24 bars. Mirror for shorts. With bias.
  S4 London breakout: Asian range 00:00-06:59 UTC; first 1h close beyond it between 07:00 and 10:59 -> enter
     next open, stop at the other side of the range, target 1.5R, flat by 20:00 UTC. One trade a day.
  S5 SMC Judas swing: between 07:00 and 10:59 UTC price trades beyond the Asian high (low), then a 1h close
     back inside the range -> enter against the sweep, stop 0.1 ATR beyond the sweep extreme, target 2R,
     flat by 20:00 UTC.
Costs: limit entries 0.02% (maker), market entries 0.05% + 3 bps, exits 0.05% + 3 bps (taker); risk 1% of
equity per trade (compounded), leverage <= 3x, one position per strategy. Inside a bar that touches both the
stop and the target, the stop is assumed first. A limit fills only if price trades through it.
Rules: profit factor >= 1.2 and >= +0.10 R per trade after costs in DESIGN and TEST, >= 30 TEST trades, still
profitable at 2x costs in TEST; to join the system, adding it to B must raise TEST return and Sharpe with a
worst fall no more than 2 points deeper.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from trader import indicators as ta
from trader.config import REPORTS_DIR
from trader.data import load, resample

MAKER, TAKER, SLIP = 0.0002, 0.0005, 0.0003
RISK, MAX_LEV = 0.01, 3.0
DESIGN = ("2024-07-01", "2025-06-30")
TEST = ("2025-07-01", "2026-12-31")


@dataclass
class Setup:
    t: int              # bar index of the signal (decided at that bar's close)
    side: int
    kind: str           # "market" (fill at next open) or "limit"
    entry: float        # limit price (ignored for market)
    stop: float
    target: float
    valid: int = 1      # bars the limit order stays live
    max_hold: int = 48
    flat_hour: int | None = None   # close at the first bar at/after this UTC hour on the entry day


# --------------------------------------------------------------------------------- simulator
def simulate(df: pd.DataFrame, setups: list[Setup], cost_mult: float = 1.0, risk: float = RISK) -> pd.DataFrame:
    """One position at a time; returns one row per trade with net R and equity after the trade."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    hours, days = df.index.hour, df.index.normalize()
    n, eq, busy_until, rows = len(df), 1.0, -1, []
    fee_m, fee_t, slip = MAKER * cost_mult, TAKER * cost_mult, SLIP * cost_mult
    for s in sorted(setups, key=lambda x: x.t):
        if s.t <= busy_until or s.t + 1 >= n:
            continue
        # entry
        fill_i, fill = None, None
        if s.kind == "market":
            fill_i, fill = s.t + 1, o[s.t + 1] * (1 + s.side * slip)
            fee_in = fee_t
        else:
            for j in range(s.t + 1, min(s.t + 1 + s.valid, n)):
                if (s.side > 0 and l[j] <= s.entry) or (s.side < 0 and h[j] >= s.entry):
                    fill_i, fill = j, (min(s.entry, o[j]) if s.side > 0 else max(s.entry, o[j]))
                    break
            fee_in = fee_m
        if fill_i is None:
            continue
        risk_px = s.side * (fill - s.stop)
        if risk_px <= 0:
            continue
        qty_frac = min(risk / (risk_px / fill), MAX_LEV)          # notional / equity
        exit_i, exit_px, why = None, None, "time"
        for j in range(fill_i, min(fill_i + s.max_hold, n)):
            if s.flat_hour is not None and j > fill_i and (days[j] != days[fill_i] or hours[j] >= s.flat_hour):
                exit_i, exit_px, why = j, o[j], "session end"
                break
            hit_stop = (l[j] <= s.stop) if s.side > 0 else (h[j] >= s.stop)
            hit_tgt = (h[j] >= s.target) if s.side > 0 else (l[j] <= s.target)
            if hit_stop:                                            # stop first when both are touched
                px = s.stop if j > fill_i or s.kind == "market" else s.stop
                exit_i, exit_px, why = j, (min(px, o[j]) if s.side > 0 else max(px, o[j])) if j > fill_i else px, "stop"
                break
            if hit_tgt:
                exit_i, exit_px, why = j, s.target, "target"
                break
        if exit_i is None:
            exit_i = min(fill_i + s.max_hold, n - 1)
            exit_px = c[exit_i]
        exit_px = exit_px * (1 - s.side * slip) if why != "target" else exit_px
        gross = s.side * (exit_px - fill) / fill
        net = gross - fee_in - fee_t
        r = net / (risk_px / fill)
        eq *= 1 + qty_frac * net
        rows.append({"time": df.index[fill_i], "exit_time": df.index[exit_i], "side": s.side, "R": r, "eq": eq,
                     "why": why, "ret": qty_frac * net})
        busy_until = exit_i
    return pd.DataFrame(rows)


def stats(tr: pd.DataFrame, start=None, end=None, years=None) -> dict:
    if len(tr):
        t = tr[(tr.time >= pd.Timestamp(start, tz="UTC")) if start else slice(None)]
        t = t[(t.time <= pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1))] if end else t
    else:
        t = tr
    if len(t) == 0:
        return {"trades": 0, "win %": np.nan, "PF": np.nan, "avg R": np.nan, "return %": 0.0, "CAGR %": np.nan,
                "max DD %": 0.0, "Sharpe": np.nan, "trades/mo": 0.0}
    eq = (1 + t.ret).cumprod()
    span_days = max((pd.Timestamp(end or t.time.iloc[-1], tz="UTC") - pd.Timestamp(start or t.time.iloc[0], tz="UTC")).days, 30) \
        if start or end else max((t.time.iloc[-1] - t.time.iloc[0]).days, 30)
    daily = pd.Series(t.ret.values, index=t.exit_time).groupby(lambda x: x.normalize()).sum()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D"), fill_value=0.0)
    wins, losses = t.R[t.R > 0].sum(), -t.R[t.R <= 0].sum()
    return {"trades": len(t), "win %": 100 * (t.R > 0).mean(), "PF": wins / losses if losses > 0 else np.inf,
            "avg R": t.R.mean(), "return %": 100 * (eq.iloc[-1] - 1),
            "CAGR %": 100 * (eq.iloc[-1] ** (365 / span_days) - 1), "max DD %": 100 * (eq / eq.cummax() - 1).min(),
            "Sharpe": daily.mean() / daily.std() * np.sqrt(365) if daily.std() > 0 else np.nan,
            "trades/mo": len(t) / (span_days / 30.44)}


# --------------------------------------------------------------------------------- structure helpers
def swings(df: pd.DataFrame, k: int = 2):
    """Last confirmed swing high / low at each bar (a fractal is known k bars after its bar)."""
    h, l = df["high"], df["low"]
    is_h = (h == h.rolling(2 * k + 1, center=True).max())
    is_l = (l == l.rolling(2 * k + 1, center=True).min())
    sh = h.where(is_h).shift(k).ffill()           # shift: available only k bars later
    sl = l.where(is_l).shift(k).ffill()
    return sh, sl


def bias(df: pd.DataFrame, n: int = 800) -> pd.Series:
    return np.sign(df["close"] - ta.ema(df["close"], n))


# --------------------------------------------------------------------------------- strategies
def s1_sweep_mss(df: pd.DataFrame, use_bias=True, window=6, max_hold=48, bias_n=800) -> list[Setup]:
    a, sh, sl = ta.atr(df, 14).to_numpy(), *[x.to_numpy() for x in swings(df)]
    h, l, c = (df[k].to_numpy() for k in ("high", "low", "close"))
    b = bias(df, bias_n).to_numpy() if use_bias else np.ones(len(df))
    out, sweep_l, sweep_h = [], None, None             # (bar, extreme, swing-high-to-break)
    for i in range(len(df)):
        if not np.isfinite(a[i]) or not np.isfinite(sh[i]) or not np.isfinite(sl[i]):
            continue
        if l[i] < sl[i] and (not use_bias or b[i] > 0):
            sweep_l = (i, l[i] if sweep_l is None or i - sweep_l[0] > window else min(l[i], sweep_l[1]), sh[i])
        if h[i] > sh[i] and (not use_bias or b[i] < 0):
            sweep_h = (i, h[i] if sweep_h is None or i - sweep_h[0] > window else max(h[i], sweep_h[1]), sl[i])
        if sweep_l and i - sweep_l[0] <= window and i > sweep_l[0] and c[i] > sweep_l[2]:
            stop = sweep_l[1] - 0.1 * a[i]
            r = c[i] - stop
            out.append(Setup(i, 1, "market", 0, stop, c[i] + 2 * r, max_hold=max_hold))
            sweep_l = None
        if sweep_h and i - sweep_h[0] <= window and i > sweep_h[0] and c[i] < sweep_h[2]:
            stop = sweep_h[1] + 0.1 * a[i]
            r = stop - c[i]
            out.append(Setup(i, -1, "market", 0, stop, c[i] - 2 * r, max_hold=max_hold))
            sweep_h = None
    return out


def s2_fvg(df: pd.DataFrame) -> list[Setup]:
    a = ta.atr(df, 14).to_numpy()
    h, l = df["high"].to_numpy(), df["low"].to_numpy()
    b = bias(df).to_numpy()
    out = []
    for i in range(2, len(df)):
        if not np.isfinite(a[i]):
            continue
        if b[i] > 0 and l[i] > h[i - 2] and l[i] - h[i - 2] >= 0.3 * a[i]:
            e = (l[i] + h[i - 2]) / 2
            stop = l[i - 2] - 0.1 * a[i]
            out.append(Setup(i, 1, "limit", e, stop, e + 2 * (e - stop), valid=12))
        if b[i] < 0 and h[i] < l[i - 2] and l[i - 2] - h[i] >= 0.3 * a[i]:
            e = (h[i] + l[i - 2]) / 2
            stop = h[i - 2] + 0.1 * a[i]
            out.append(Setup(i, -1, "limit", e, stop, e - 2 * (stop - e), valid=12))
    return out


def s3_order_block(df: pd.DataFrame) -> list[Setup]:
    a = ta.atr(df, 14).to_numpy()
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    sh, sl = (x.to_numpy() for x in swings(df))
    b = bias(df).to_numpy()
    out = []
    for i in range(6, len(df)):
        if not np.isfinite(a[i]) or not np.isfinite(sh[i]):
            continue
        rng = h[i] - l[i]
        if b[i] > 0 and c[i] > sh[i] and c[i - 1] <= sh[i] and rng >= 1.5 * a[i]:
            for j in range(i - 1, i - 6, -1):
                if c[j] < o[j]:
                    stop = l[j] - 0.1 * a[i]
                    out.append(Setup(i, 1, "limit", h[j], stop, h[j] + 2 * (h[j] - stop), valid=24))
                    break
        if b[i] < 0 and c[i] < sl[i] and c[i - 1] >= sl[i] and rng >= 1.5 * a[i]:
            for j in range(i - 1, i - 6, -1):
                if c[j] > o[j]:
                    stop = h[j] + 0.1 * a[i]
                    out.append(Setup(i, -1, "limit", l[j], stop, l[j] - 2 * (stop - l[j]), valid=24))
                    break
    return out


def _asian(df: pd.DataFrame):
    d = df.index.normalize()
    asia = df[df.index.hour < 7]
    rh = asia["high"].groupby(asia.index.normalize()).max()
    rl = asia["low"].groupby(asia.index.normalize()).min()
    return rh.reindex(d).to_numpy(), rl.reindex(d).to_numpy()


def s4_london_breakout(df: pd.DataFrame) -> list[Setup]:
    rh, rl = _asian(df)
    c, hrs, day = df["close"].to_numpy(), df.index.hour, df.index.normalize()
    out, done = [], set()
    for i in range(len(df)):
        if not (7 <= hrs[i] <= 10) or day[i] in done or not np.isfinite(rh[i]):
            continue
        if c[i] > rh[i]:
            r = c[i] - rl[i]
            out.append(Setup(i, 1, "market", 0, rl[i], c[i] + 1.5 * r, max_hold=24, flat_hour=20)); done.add(day[i])
        elif c[i] < rl[i]:
            r = rh[i] - c[i]
            out.append(Setup(i, -1, "market", 0, rh[i], c[i] - 1.5 * r, max_hold=24, flat_hour=20)); done.add(day[i])
    return out


def s5_judas(df: pd.DataFrame) -> list[Setup]:
    rh, rl = _asian(df)
    a = ta.atr(df, 14).to_numpy()
    h, l, c, hrs, day = df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(), df.index.hour, df.index.normalize()
    out, done, ext_h, ext_l = [], set(), {}, {}
    for i in range(len(df)):
        if not (7 <= hrs[i] <= 10) or day[i] in done or not np.isfinite(rh[i]) or not np.isfinite(a[i]):
            continue
        dd = day[i]
        if h[i] > rh[i]:
            ext_h[dd] = max(ext_h.get(dd, h[i]), h[i])
        if l[i] < rl[i]:
            ext_l[dd] = min(ext_l.get(dd, l[i]), l[i])
        if dd in ext_h and c[i] < rh[i]:
            stop = ext_h[dd] + 0.1 * a[i]
            out.append(Setup(i, -1, "market", 0, stop, c[i] - 2 * (stop - c[i]), max_hold=24, flat_hour=20)); done.add(dd)
        elif dd in ext_l and c[i] > rl[i]:
            stop = ext_l[dd] - 0.1 * a[i]
            out.append(Setup(i, 1, "market", 0, stop, c[i] + 2 * (c[i] - stop), max_hold=24, flat_hour=20)); done.add(dd)
    return out


INTRADAY = {"S1 SMC sweep + structure shift": s1_sweep_mss, "S2 SMC fair value gap": s2_fvg,
            "S3 SMC order block": s3_order_block, "S4 London breakout": s4_london_breakout, "S5 SMC Judas swing": s5_judas}


# --------------------------------------------------------------------------------- trend systems as trade lists
def trend_trades(df: pd.DataFrame, lookbacks, ema: int, start=None, end=None) -> pd.DataFrame:
    """The live trend logic (Donchian ensemble, EMA filter, midline stop, vol target) via the portfolio engine,
    returned as daily equity returns."""
    from trader import backtest as bt
    from trader.strategies import STRATEGIES
    trend = STRATEGIES["trend_breakout"]
    d = df[(df.index >= (start or df.index[0])) & (df.index <= (end or df.index[-1]))]
    books = []
    for n in lookbacks:
        sig = trend.signals(df, {"n_entry": n, "ema_filter": ema, "midline_stop": True, "atr_stop": 6.0}).loc[d.index]
        books.append(bt.Book(d, sig, bt.Costs(slippage_bps=3.0, entry_fee=0.0002, entry_slippage_bps=0.0),
                             weight=1 / len(lookbacks), group="metals", label=f"GOLD:{n}"))
    res = bt.run_portfolio(books, bt.Risk(max_open_risk=0.06, max_group_risk=0.06, max_total_leverage=3.0,
                                         risk_per_trade=RISK, vol_target=0.10))
    return res


def _eq_stats(eq: pd.Series, trades: pd.DataFrame | None = None) -> dict:
    eq = eq.resample("1D").last().dropna()
    r = eq.pct_change().dropna()
    yrs = max((eq.index[-1] - eq.index[0]).days / 365, 0.1)
    out = {"return %": 100 * (eq.iloc[-1] / eq.iloc[0] - 1), "CAGR %": 100 * ((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1),
           "max DD %": 100 * (eq / eq.cummax() - 1).min(), "Sharpe": r.mean() / r.std() * np.sqrt(365) if r.std() > 0 else np.nan}
    if trades is not None and len(trades):
        w, ls = trades.r_multiple[trades.r_multiple > 0].sum(), -trades.r_multiple[trades.r_multiple <= 0].sum()
        out.update({"trades": len(trades), "win %": 100 * (trades.r_multiple > 0).mean(), "PF": w / ls if ls else np.inf,
                    "avg R": trades.r_multiple.mean(), "trades/mo": len(trades) / (yrs * 12.17)})
    return out


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def report(path: Path | None = None, log=print) -> Path:
    path = path or REPORTS_DIR / f"gold-{pd.Timestamp.now():%Y-%m-%d}.md"
    h1 = load("yahoo", "GC=F", "1h")
    d1 = load("yahoo", "GC=F", "1d")
    bn = resample(load("binance", "XAUUSDT", "15m"), "1h")
    rows, verdict = [], {}

    def per(name, tr, tag=""):
        for lab, (s, e) in (("DESIGN Jul 2024-Jun 2025", DESIGN), ("TEST Jul 2025-Nov 2026", TEST)):
            rows.append({"strategy": name + tag, "period": lab, **stats(tr, s, e)})

    log("intraday SMC and session strategies ...")
    trades = {}
    for name, fn in INTRADAY.items():
        setups = fn(h1)
        tr = simulate(h1, setups)
        trades[name] = tr
        per(name, tr)
        tr2 = simulate(h1, setups, cost_mult=2.0)
        rows.append({"strategy": name + " (2x costs)", "period": "TEST Jul 2025-Nov 2026", **stats(tr2, *TEST)})
        trb = simulate(bn, fn(bn))
        rows.append({"strategy": name + " (Binance XAUUSDT)", "period": "Dec 2025-Nov 2026", **stats(trb)})
        log(f"  {name}: {len(tr)} trades")
    tab = pd.DataFrame(rows)

    log("trend systems ...")
    h4 = resample(h1, "4h")
    trend_rows = []
    for lab, (s, e) in (("DESIGN Jul 2024-Jun 2025", DESIGN), ("TEST Jul 2025-Nov 2026", TEST)):
        res = trend_trades(h4, (20, 35, 55, 75, 100), 200, s, e)
        trend_rows.append({"system": "B live trend system, gold only (4h)", "period": lab, **_eq_stats(res.equity, res.trades)})
    daily_rows = []
    for lab, (s, e) in (("2000-2015", ("2000-08-30", "2015-12-31")), ("2016-2023", ("2016-01-01", "2023-12-31")),
                        ("2024-2026", ("2024-01-01", "2026-12-31"))):
        res = trend_trades(d1, (20, 55, 100), 200, s, e)
        daily_rows.append({"system": "T2 daily Donchian 20/55/100", "period": lab, **_eq_stats(res.equity, res.trades)})
        trd = simulate(d1, s1_sweep_mss(d1, bias_n=200, max_hold=20))
        daily_rows.append({"system": "S1 sweep + structure shift, daily bars", "period": lab, **stats(trd, s, e)})

    # decisions
    def g(name, lab, col):
        return float(tab[(tab.strategy == name) & (tab.period.str.startswith(lab))][col].iloc[0])
    for name in INTRADAY:
        why = []
        for lab in ("DESIGN", "TEST"):
            pf, ar = g(name, lab, "PF"), g(name, lab, "avg R")
            if not (pf >= 1.2) or not (ar >= 0.10):
                why.append(f"{lab}: PF {pf:.2f}, {ar:+.2f}R per trade")
        if g(name, "TEST", "trades") < 30:
            why.append(f"only {g(name, 'TEST', 'trades'):.0f} TEST trades")
        if not (g(name + " (2x costs)", "TEST", "return %") > 0):
            why.append("loses at 2x costs")
        verdict[name] = (not why, why)
    passed = [k for k, (ok, _) in verdict.items() if ok]

    combo_rows = []
    if passed:
        b = trend_trades(h4, (20, 35, 55, 75, 100), 200, *TEST)
        beq = b.equity.resample("1D").last().dropna()
        br = beq.pct_change().fillna(0.0)
        for name in passed:
            t = trades[name]
            sr = pd.Series(t.ret.values, index=t.exit_time.dt.normalize()).groupby(level=0).sum().reindex(br.index, fill_value=0.0)
            comb = (1 + br + sr).cumprod()
            st_b, st_c = _eq_stats(beq), _eq_stats(comb)
            ok = st_c["return %"] > st_b["return %"] and st_c["Sharpe"] > st_b["Sharpe"] and st_c["max DD %"] >= st_b["max DD %"] - 2
            combo_rows += [{"system": "B alone", **st_b}, {"system": f"B + {name}", **st_c}]
            verdict[name] = (ok, verdict[name][1] + ([] if ok else ["does not improve the trend system in TEST"]))

    dec = pd.DataFrame([{"strategy": k, "verdict": "**PASS**" if ok else "fail", "why": "; ".join(w) or "meets every rule"}
                        for k, (ok, w) in verdict.items()])
    text = f"""# Gold only: trend vs Smart Money Concepts ({pd.Timestamp.now():%Y-%m-%d})

{__doc__.strip()}

## Intraday SMC and session strategies (1h)
{_md(tab)}

## Trend systems
{_md(pd.DataFrame(trend_rows))}

### 26 years of daily gold (trend, and the SMC sweep pattern on daily bars)
{_md(pd.DataFrame(daily_rows))}

{"## Added to the trend system (TEST)" + chr(10) + _md(pd.DataFrame(combo_rows)) if combo_rows else ""}

## Decisions
{_md(dec)}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
