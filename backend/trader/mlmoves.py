"""Teach a model to capture profit moves: direct machine-learning trading, tested walk-forward.

Label ("profit move", triple-barrier method, Lopez de Prado ch. 3): from each bar's close, does price reach
+K x ATR before -K x ATR within H bars?  +1 up move, -1 down move, 0 neither (time out). If both barriers are
hit inside the same bar the outcome is unknown and labelled 0.
Features (all known at the bar's close): returns over 1-48 bars, realised volatility, ATR level and regime,
distance to the 50/200 EMAs, position in the 20/100-bar channels, RSI(2)/(14), volume z-score, hour and
weekday, bitcoin's own returns and trend (for every asset), and the 3-day funding rate for crypto.
Model: one gradient-boosted classifier pooled over BTC/ETH/Gold/Silver, retrained every calendar year on bars
whose label had resolved before that year (purged), predicting the year ahead. 2017-19 is predicted by a model
trained on 2020-2026 (reverse time).
Trading: long when P(up) - P(down) >= 0.10, short when P(down) - P(up) >= 0.10; stop K x ATR, target K x ATR,
time exit H bars (exactly what was learned). Limit entries (maker), taker exits + slippage, real funding.

Variants (fixed before running): M1 on 4h bars (K=2, H=12, ~2 days); M2 on 1h bars (K=2, H=24, ~1 day).
Rules: the same as the diversification study (stand-alone profitable in every period after costs; added to the
live system at weight 0.5 per asset under the same vol target: drawdown no deeper, Sharpe no lower, CAGR at most
1 point below, and >= 1.5x trades per day in P2). The Jun-Nov 2026 holdout is reported only.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

from trader import backtest as bt
from trader import indicators as ta
from trader.config import INSTRUMENTS, REPORTS_DIR
from trader.data import load, resample
from trader.diversify import _stats, run_books
from trader.expand import BASE, P0_LABEL, PERIODS, _books, _costs, _md
from trader.meta import frames as meta_frames
from trader.metrics import daily_returns
from trader.search import CORE4, CRYPTO_WITH_FUNDING, _frame, _funding
from trader.strategies import _frame as sig_frame

K, EDGE = 2.0, 0.10
VARIANTS = {"M1 ML profit moves, 4h": ("4h", 12), "M2 ML profit moves, 1h": ("1h", 24)}
PARAMS = dict(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.0,
              random_state=0)
FEATS = ["r1", "r3", "r6", "r12", "r24", "r48", "vol24", "vol96", "vol_ratio", "atr_pct", "atr_regime",
         "dist_ema50", "dist_ema200", "pos20", "pos100", "rsi2", "rsi14", "volume_z", "hour_sin", "hour_cos",
         "dow_sin", "dow_cos", "btc_r6", "btc_r24", "btc_trend", "is_crypto", "funding3d"]


def features(df: pd.DataFrame, btc: pd.DataFrame, asset: str, funding: pd.Series | None) -> pd.DataFrame:
    c = df["close"]
    lr = np.log(c).diff()
    a14, a100 = ta.atr(df, 14), ta.atr(df, 100)
    f = pd.DataFrame(index=df.index)
    for n in (1, 3, 6, 12, 24, 48):
        f[f"r{n}"] = np.log(c / c.shift(n)) / (a14 / c)               # in ATR units: comparable across assets
    f["vol24"], f["vol96"] = lr.rolling(24).std(), lr.rolling(96).std()
    f["vol_ratio"] = f.vol24 / f.vol96
    f["atr_pct"], f["atr_regime"] = a14 / c, a14 / a100
    f["dist_ema50"] = (c - ta.ema(c, 50)) / a14
    f["dist_ema200"] = (c - ta.ema(c, 200)) / a14
    for n in (20, 100):
        hi, lo = ta.donchian(df, n)
        f[f"pos{n}"] = (c - lo) / (hi - lo)
    f["rsi2"], f["rsi14"] = ta.rsi(c, 2), ta.rsi(c, 14)
    lv = np.log(df["volume"].replace(0, np.nan))
    f["volume_z"] = (lv - lv.rolling(120).mean()) / lv.rolling(120).std()
    h, d = df.index.hour + df.index.minute / 60, df.index.dayofweek
    f["hour_sin"], f["hour_cos"] = np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)
    f["dow_sin"], f["dow_cos"] = np.sin(2 * np.pi * d / 7), np.cos(2 * np.pi * d / 7)
    bc = btc["close"].reindex(df.index, method="ffill")
    f["btc_r6"], f["btc_r24"] = np.log(bc / bc.shift(6)), np.log(bc / bc.shift(24))
    f["btc_trend"] = np.sign(bc - ta.ema(bc, 200))
    f["is_crypto"] = float(INSTRUMENTS[asset].group == "crypto")
    if funding is not None and len(funding):
        f["funding3d"] = funding.rolling(9).mean().reindex(df.index, method="ffill")
    else:
        f["funding3d"] = np.nan
    return f


def labels(df: pd.DataFrame, H: int) -> tuple[pd.Series, pd.Series]:
    """Triple-barrier label and the time it resolved (for purging)."""
    c, h, l = df["close"].to_numpy(), df["high"].to_numpy(), df["low"].to_numpy()
    a = ta.atr(df, 14).to_numpy()
    n = len(c)
    up, dn = c + K * a, c - K * a
    lab = np.zeros(n)
    end = np.minimum(np.arange(n) + H, n - 1)
    done = np.zeros(n, bool)
    for j in range(1, H + 1):
        idx = np.arange(n - j)
        hh, ll = h[idx + j], l[idx + j]
        hit_u, hit_d = hh >= up[idx], ll <= dn[idx]
        new = ~done[idx] & (hit_u | hit_d)
        both = new & hit_u & hit_d
        lab[idx[new & hit_u & ~hit_d]] = 1
        lab[idx[new & hit_d & ~hit_u]] = -1
        lab[idx[both]] = 0
        end[idx[new]] = idx[new] + j
        done[idx[new]] = True
    valid = np.arange(n) + H < n
    lab = pd.Series(np.where(valid & np.isfinite(a), lab, np.nan), index=df.index)
    return lab, pd.Series(df.index[end], index=df.index)


def dataset(frames: dict, H: int, funding=True) -> pd.DataFrame:
    rows = []
    for a, df in frames.items():
        fund = _funding(a) if funding and a in CRYPTO_WITH_FUNDING else None
        f = features(df, frames["BTC"], a, fund)
        f["label"], f["resolved"] = labels(df, H)
        f["asset"] = a
        rows.append(f)
    return pd.concat(rows).sort_index()


def walk_forward(ds: pd.DataFrame, years=range(2021, 2027)) -> tuple[pd.DataFrame, list[dict]]:
    out, skill = [], []
    for y in years:
        lo, hi = pd.Timestamp(f"{y}-01-01", tz="UTC"), pd.Timestamp(f"{y + 1}-01-01", tz="UTC")
        tr = ds[ds.label.notna() & (ds.resolved < lo)]
        te = ds[(ds.index >= lo) & (ds.index < hi)]
        if len(tr) < 5000 or te.empty:
            continue
        assert tr.resolved.max() < lo                                  # purged: no label overlaps the test year
        m = HistGradientBoostingClassifier(**PARAMS).fit(tr[FEATS], tr.label.astype(int))
        out.append(_predict(m, te))
        skill.append(_skill(out[-1], str(y)))
    return pd.concat(out), skill


def _predict(m, te):
    p = pd.DataFrame(m.predict_proba(te[FEATS]), index=te.index, columns=m.classes_)
    return te.assign(p_up=p.get(1, 0.0).values, p_dn=p.get(-1, 0.0).values)


def _skill(p: pd.DataFrame, lab: str) -> dict:
    d = p[p.label.notna()]
    up = (d.label == 1).astype(int)
    edge = d.p_up - d.p_dn
    sel_l, sel_s = d[edge >= EDGE], d[edge <= -EDGE]
    return {"test": lab, "bars": len(d), "AUC (up move)": roc_auc_score(up, d.p_up) if up.nunique() > 1 else np.nan,
            "base rate up %": 100 * up.mean(), "signals": len(sel_l) + len(sel_s),
            "hit rate of longs %": 100 * (sel_l.label == 1).mean() if len(sel_l) else np.nan,
            "hit rate of shorts %": 100 * (sel_s.label == -1).mean() if len(sel_s) else np.nan}


def signal_frame(df: pd.DataFrame, pred: pd.DataFrame) -> pd.DataFrame:
    a = ta.atr(df, 14)
    edge = (pred.p_up - pred.p_dn).reindex(df.index)
    entry = pd.Series(0, index=df.index)
    entry[edge >= EDGE] = 1
    entry[edge <= -EDGE] = -1
    never = pd.Series(False, index=df.index)
    return sig_frame(df, entry, never, never, stop=K * a, target=K * a)


def ml_books(frames, preds, assets, start, end, H, funding=True, weight=0.5):
    out = []
    n_crypto = sum(INSTRUMENTS[x].group == "crypto" for x in assets)
    for a in assets:
        full = frames[a]
        df = full[(full.index >= (start or full.index[0])) & (full.index <= (end or full.index[-1]))]
        pa = preds[preds.asset == a]
        if len(df) < 200 or pa.empty:
            continue
        sig = signal_frame(full, pa).loc[df.index]
        w = weight * (2.0 / n_crypto if INSTRUMENTS[a].group == "crypto" else 1.0)
        fund = _funding(a) if funding and a in CRYPTO_WITH_FUNDING else None
        out.append(bt.Book(df, sig, _costs(BASE, a), weight=w, max_bars=H, group=INSTRUMENTS[a].group,
                           label=f"{a}:ML", funding=fund))
    return out


def report(path: Path | None = None, log=print) -> Path:
    from dataclasses import replace
    path = path or REPORTS_DIR / f"mlmoves-{pd.Timestamp.now():%Y-%m-%d}.md"
    spot1h = {a: load("binance_spot", f"{a}USDT", "1h") for a in ("BTC", "ETH")}
    spot1h = {a: df[df.index <= "2019-12-31 23:59"] for a, df in spot1h.items()}
    p0_frames = {"4h": meta_frames("p0"), "1h": spot1h}
    rows, alone, skill_rows, corr, verdicts = [], [], [], {}, {}
    pers = [*PERIODS, P0_LABEL]

    def base_books(per, s, e, assets):
        if per == P0_LABEL:
            return _books(replace(BASE, assets=assets, asset_size={}), None, None, 1.0, False, p0_frames["4h"], False)
        return _books(replace(BASE, assets=assets), s, e)

    def periods():
        for per, (s, e) in PERIODS.items():
            yield per, s, e, (["BTC", "ETH"] if per.startswith("P1") else list(CORE4))
        yield P0_LABEL, None, None, ["BTC", "ETH"]

    log("baseline ...")
    B = {per: run_books(base_books(per, s, e, assets)) for per, s, e, assets in periods()}
    for per in pers:
        rows.append({"variant": "B live system", "period": per, **_stats(B[per])})
    for name, (tf, H) in VARIANTS.items():
        log(f"{name}: features and labels ...")
        main = {a: _frame(a, tf) for a in CORE4}
        ds = dataset(main, H)
        pred, skill = walk_forward(ds)
        m = HistGradientBoostingClassifier(**PARAMS).fit(ds[ds.label.notna()][FEATS], ds[ds.label.notna()].label.astype(int))
        ds0 = dataset(p0_frames[tf], H, funding=False)
        pred0 = _predict(m, ds0)
        skill.append(_skill(pred0, "2017-19 (reverse)"))
        skill_rows += [{"model": name, **s} for s in skill]
        A, C = {}, {}
        for per, s, e, assets in periods():
            fr, pr = (p0_frames[tf], pred0) if per == P0_LABEL else (main, pred)
            mb = ml_books(fr, pr, assets, s, e, H, funding=per != P0_LABEL)
            A[per] = run_books(mb) if mb else None
            C[per] = run_books(base_books(per, s, e, assets) + mb)
        for per in pers:
            if A[per] is not None:
                alone.append({"strategy": name, "period": per, **_stats(A[per])})
            rows.append({"variant": f"B + {name}", "period": per, **_stats(C[per])})
        a2, b2 = daily_returns(A["P2 Jan 2024-May 2026"].equity), daily_returns(B["P2 Jan 2024-May 2026"].equity)
        corr[name] = float(pd.concat([a2, b2], axis=1).dropna().corr().iloc[0, 1])
        log(f"  done: {name}")
    df, al = pd.DataFrame(rows), pd.DataFrame(alone)
    decide = [p for p in pers if not p.startswith("Holdout")]

    def g(t, name, per, col, key="variant"):
        return float(t[(t[key] == name) & (t.period == per)][col].iloc[0])

    for name in VARIANTS:
        why = []
        for per in decide:
            if len(al[(al.strategy == name) & (al.period == per)]):
                c_, pf = g(al, name, per, "CAGR %", "strategy"), g(al, name, per, "PF", "strategy")
                if c_ <= 0 or pf <= 1:
                    why.append(f"alone: CAGR {c_:.1f}%, PF {pf:.2f} in {per}")
            v = f"B + {name}"
            if g(df, v, per, "max DD %") < g(df, "B live system", per, "max DD %"):
                why.append(f"drawdown {g(df, v, per, 'max DD %'):.1f}% vs {g(df, 'B live system', per, 'max DD %'):.1f}% in {per}")
            if g(df, v, per, "Sharpe") < g(df, "B live system", per, "Sharpe"):
                why.append(f"Sharpe {g(df, v, per, 'Sharpe'):.2f} vs {g(df, 'B live system', per, 'Sharpe'):.2f} in {per}")
            if g(df, v, per, "CAGR %") < g(df, "B live system", per, "CAGR %") - 1:
                why.append(f"CAGR {g(df, v, per, 'CAGR %'):.1f}% vs {g(df, 'B live system', per, 'CAGR %'):.1f}% in {per}")
        p2 = "P2 Jan 2024-May 2026"
        if g(df, f"B + {name}", p2, "trades/day") < 1.5 * g(df, "B live system", p2, "trades/day"):
            why.append("fewer than 1.5x trades per day in P2")
        verdicts[name] = (not why, why)
    tables = "\n\n".join(f"### {per}\n" + _md(df[df.period == per].drop(columns=["period"])) for per in pers)
    alone_t = "\n\n".join(f"### {per}\n" + _md(al[al.period == per].drop(columns=["period"])) for per in pers
                          if len(al[al.period == per]))
    dec = _md(pd.DataFrame([{"idea": k, "verdict": "**PASS**" if ok else "fail", "why": "; ".join(w) or "meets every rule"}
                            for k, (ok, w) in verdicts.items()]))
    text = f"""# Teaching a model to capture profit moves ({pd.Timestamp.now():%Y-%m-%d})

{__doc__.strip()}

Model: HistGradientBoostingClassifier {PARAMS}. Features: {", ".join(FEATS)}.

## How well the model predicts profit moves (out of sample)
AUC 0.50 = no skill, 1.00 = perfect. "Hit rate" = how often a taken signal reached its target before its stop.
With a symmetric 2-ATR target and stop, a hit rate above about 50% plus costs is needed to make money.
{_md(pd.DataFrame(skill_rows))}

## Trading it on its own
{alone_t}

Correlation with the live system (P2 daily returns): {", ".join(f"{k}: {v:.2f}" for k, v in corr.items())}

## Added to the live system (same risk budget)
{tables}

## Decisions
{dec}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
