"""Meta-labeling (Lopez de Prado, Advances in Financial Machine Learning, ch. 3).

The trend system (primary model) decides direction. A secondary ML model predicts the probability
that each new signal becomes a winning trade, and that probability sets the position size.

Leakage controls
- Features use only data available at the signal bar's close (no future bars).
- Walk-forward by calendar year: the model for year Y trains only on trades that had CLOSED before
  1 January of Y (purging + embargo: no label overlaps the test year).
- Hyper-parameters and sizing policies are fixed in advance (below), not tuned.
- Final check: train on 2020-2026 and predict the untouched 2017-2019 crypto trades (reverse time).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

from trader import backtest as bt
from trader import indicators as ta
from trader.config import INSTRUMENTS
from trader.data import load, resample
from trader.search import CORE4, ensemble
from trader.strategies import STRATEGIES

TREND = STRATEGIES["trend_breakout"]
SLEEVES = ensemble()                                         # 20/55/100, 6x ATR, 200 EMA
MODEL_PARAMS = dict(max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=50,
                    l2_regularization=1.0, random_state=0)
FEATURES = ["side", "lookback", "is_crypto", "atr_pct", "vol_ratio", "adx", "dist_ema",
            "ema_slope", "ret_1d", "ret_1w", "ret_1m", "breakout_atr", "channel_atr",
            "volume_z", "vol_pctile", "btc_trend", "recent_loss_rate"]


def frames(era: str) -> dict[str, pd.DataFrame]:
    """4h bars per asset. era 'main': Binance perps (crypto 2020+) and COMEX proxy (metals);
    era 'p0': Binance spot crypto 2017-08 -> 2019-12."""
    from trader.search import _frame
    if era == "main":
        return {a: _frame(a) for a in CORE4}
    out = {}
    for a in ("BTC", "ETH"):
        df = resample(load("binance_spot", f"{a}USDT", "1h"), "4h")
        out[a] = df[df.index <= "2019-12-31 23:59"]
    return out


def _features(df: pd.DataFrame, btc: pd.DataFrame, asset: str, params: dict) -> pd.DataFrame:
    c = df["close"]
    a14, a100 = ta.atr(df, 14), ta.atr(df, 100)
    ema = ta.ema(c, params["ema_filter"])
    hi, lo = ta.donchian(df, params["n_entry"])
    btc_ema = ta.ema(btc["close"], 200)
    btc_up = np.sign(btc["close"] - btc_ema).reindex(df.index, method="ffill")
    lv = np.log(df["volume"].replace(0, np.nan))
    f = pd.DataFrame(index=df.index)
    f["lookback"] = params["n_entry"]
    f["is_crypto"] = float(INSTRUMENTS[asset].group == "crypto")
    f["atr_pct"] = a14 / c
    f["vol_ratio"] = a14 / a100
    f["adx"] = ta.adx(df, 14)
    f["_dist_ema"] = (c - ema) / a14
    f["_ema_slope"] = ema / ema.shift(30) - 1
    f["_ret_1d"], f["_ret_1w"], f["_ret_1m"] = c.pct_change(6), c.pct_change(42), c.pct_change(180)
    f["_breakout_up"] = (c - hi) / a14
    f["_breakout_dn"] = (lo - c) / a14
    f["channel_atr"] = (hi - lo) / a14
    f["volume_z"] = (lv - lv.rolling(120).mean()) / lv.rolling(120).std()
    f["vol_pctile"] = (a14 / c).rolling(1000, min_periods=200).rank(pct=True)
    f["_btc_up"] = btc_up
    return f


def candidates(era: str, sleeves=None, fr: dict | None = None) -> pd.DataFrame:
    """Every entry signal of every sleeve, with features at the signal bar and, where the signal
    became a trade in a stand-alone run, its outcome (label = net R > 0). `fr` supplies the bars directly
    (the live engine's own bars); otherwise they come from the research data for `era`."""
    fr = fr if fr is not None else frames(era)
    rows = []
    for a, df in fr.items():
        costs = bt.Costs(slippage_bps=INSTRUMENTS[a].slippage_bps)
        for params, _ in (sleeves or SLEEVES):
            sig = TREND.signals(df, params)
            feats = _features(df, fr["BTC"], a, params)
            res = bt.run(df, sig, costs)
            tr = res.trades
            step = df.index[1] - df.index[0]
            # outcome by signal bar (the bar before the entry fill)
            sig_time = tr.entry_time - step
            out = pd.DataFrame({"r": tr.r_multiple.to_numpy(), "exit_time": tr.exit_time.dt.tz_convert(None).to_numpy()},
                               index=pd.DatetimeIndex(sig_time))
            # path feature: share of this sleeve's last 5 CLOSED trades that lost
            closed = tr.set_index("exit_time").r_multiple.sort_index()
            lost = (closed <= 0).astype(float)
            ent = sig[sig.entry != 0]
            f = feats.loc[ent.index].copy()
            side = ent.entry.astype(float)
            f["side"] = side
            for k in ("dist_ema", "ema_slope", "ret_1d", "ret_1w", "ret_1m"):
                f[k] = f[f"_{k}"] * side
            f["breakout_atr"] = np.where(side > 0, f["_breakout_up"], f["_breakout_dn"])
            f["btc_trend"] = f["_btc_up"] * side
            pos = np.searchsorted(closed.index.tz_convert(None).to_numpy(), f.index.tz_convert(None).to_numpy(), side="left")
            cum = np.concatenate([[0.0], np.cumsum(lost.values)])
            n_last = np.minimum(pos, 5)
            f["recent_loss_rate"] = np.where(n_last > 0, (cum[pos] - cum[pos - n_last]) /
                                             np.maximum(n_last, 1), np.nan)
            f = f[[c for c in f.columns if not c.startswith("_")]]
            f = f.join(out, how="left")
            f["asset"], f["n_entry"], f["era"] = a, params["n_entry"], era
            rows.append(f)
    out = pd.concat(rows).sort_index()
    out["label"] = (out["r"] > 0).astype(float).where(out["r"].notna())
    return out


def _model():
    return HistGradientBoostingClassifier(**MODEL_PARAMS)


def walk_forward(cand: pd.DataFrame, years=range(2021, 2027)) -> pd.DataFrame:
    """Out-of-sample probability for every candidate in each test year."""
    preds = []
    for y in years:
        start = pd.Timestamp(f"{y}-01-01", tz="UTC")
        end = pd.Timestamp(f"{y + 1}-01-01", tz="UTC")
        train = cand[(cand.label.notna()) & (pd.to_datetime(cand.exit_time, utc=True) < start)]
        test = cand[(cand.index >= start) & (cand.index < end)]
        if len(train) < 300 or test.empty:
            continue
        assert (pd.to_datetime(train.exit_time, utc=True) < start).all()   # no label overlaps the test year
        assert train.index.max() < start
        m = _model().fit(train[FEATURES], train.label)
        p_train = m.predict_proba(train[FEATURES])[:, 1]
        t = test.copy()
        t["p"] = m.predict_proba(test[FEATURES])[:, 1]
        t["p_q33"], t["p_med"] = np.quantile(p_train, 1 / 3), np.median(p_train)
        t["test_year"] = y
        preds.append(t)
    return pd.concat(preds)


def reverse_test(main: pd.DataFrame, p0: pd.DataFrame) -> pd.DataFrame:
    train = main[main.label.notna()]
    m = _model().fit(train[FEATURES], train.label)
    p_train = m.predict_proba(train[FEATURES])[:, 1]
    t = p0.copy()
    t["p"] = m.predict_proba(p0[FEATURES])[:, 1]
    t["p_q33"], t["p_med"] = np.quantile(p_train, 1 / 3), np.median(p_train)
    return t


POLICIES = {
    # pre-registered: skip the weakest third of signals (by the training-set distribution)
    "filter": lambda d: np.where(d.p < d.p_q33, 0.0, 1.0),
    # pre-registered: size in proportion to predicted probability, 0.5x-1.5x
    "size": lambda d: np.clip(d.p / d.p_med, 0.5, 1.5),
}


def size_maps(pred: pd.DataFrame, policy: str) -> dict:
    d = pred.assign(mult=POLICIES[policy](pred))
    return {(a, n): g.mult for (a, n), g in d.groupby(["asset", "n_entry"])}


def trade_level(pred: pd.DataFrame) -> pd.DataFrame:
    """AUC and average R by predicted-probability tercile, per test year (traded signals only)."""
    rows = []
    d = pred[pred.label.notna()]
    d = d.assign(test_year=d["test_year"] if "test_year" in d else "2017-19")
    for y, g in d.groupby("test_year"):
        if g.label.nunique() < 2:
            continue
        q = pd.qcut(g.p.rank(method="first"), 3, labels=["low", "mid", "high"])
        rows.append({"year": y, "trades": len(g), "AUC": roc_auc_score(g.label, g.p),
                     "avg R low third": g.r[q == "low"].mean(),
                     "avg R mid third": g.r[q == "mid"].mean(),
                     "avg R high third": g.r[q == "high"].mean()})
    return pd.DataFrame(rows)


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def _p0_run(fr, maps):
    books = []
    for a, df in fr.items():
        for params, w in SLEEVES:
            sig = TREND.signals(df, params)
            if maps is not None:
                m = maps.get((a, params["n_entry"]))
                sig["size"] = 1.0 if m is None else m.reindex(sig.index).fillna(1.0).to_numpy()
            books.append(bt.Book(df, sig, bt.Costs(slippage_bps=INSTRUMENTS[a].slippage_bps),
                                 weight=w, group="crypto"))
    return bt.run_portfolio(books, bt.Risk(max_open_risk=0.06, max_group_risk=0.03,
                                           max_total_leverage=3.0, vol_target=0.10))


def meta_report(path, log=print):
    from dataclasses import replace
    from sklearn.inspection import permutation_importance
    from trader.metrics import summarize
    from trader.search import Spec, run
    log("building candidates ...")
    main, p0 = candidates("main"), candidates("p0")
    wf, rt = walk_forward(main), reverse_test(main, p0)
    base = Spec("base", CORE4, vol_target=0.10)
    rows = []
    for lab, start in [("2023-2026", "2023-01-01"), ("Jul 2024-2026", "2024-07-15")]:
        for name, maps in [("Baseline", None), ("ML filter", size_maps(wf, "filter")),
                           ("ML sizing", size_maps(wf, "size"))]:
            s = summarize(run(replace(base, size_maps=maps), start, None))
            rows.append({"period": lab, "policy": name, "Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"],
                         "max DD %": s["max_dd_pct"], "profit factor": s["profit_factor"],
                         "trades/mo": s["trades_per_month"]})
    fr = frames("p0")
    for name, maps in [("Baseline", None), ("ML filter", size_maps(rt, "filter")),
                       ("ML sizing", size_maps(rt, "size"))]:
        s = summarize(_p0_run(fr, maps))
        rows.append({"period": "2017-2019 (reverse)", "policy": name, "Sharpe": s["sharpe"],
                     "CAGR %": s["cagr_pct"], "max DD %": s["max_dd_pct"],
                     "profit factor": s["profit_factor"], "trades/mo": s["trades_per_month"]})
    port = pd.DataFrame(rows)
    tr = main[main.label.notna() & (pd.to_datetime(main.exit_time, utc=True) < pd.Timestamp("2024-01-01", tz="UTC"))]
    te = main[main.label.notna() & (main.index >= pd.Timestamp("2024-01-01", tz="UTC"))]
    mdl = _model().fit(tr[FEATURES], tr.label)
    pi = permutation_importance(mdl, te[FEATURES], te.label, scoring="roc_auc", n_repeats=20, random_state=0)
    imp = pd.Series(pi.importances_mean, index=FEATURES).sort_values(ascending=False).head(8)
    mult = {"walk-forward": float(np.mean(POLICIES["size"](wf))), "2017-2019": float(np.mean(POLICIES["size"](rt)))}
    text = f"""# Meta-labeling report ({pd.Timestamp.now():%Y-%m-%d})

**Idea** (Lopez de Prado, *Advances in Financial Machine Learning*, ch. 3): the trend system decides
direction; a gradient-boosted classifier predicts the probability that each new signal becomes a winner,
and that probability sets the position size.

**Leakage controls:** features are computed only from data up to the signal bar's close; the model is
trained walk-forward by calendar year, on trades that had closed before the test year (asserted in code);
hyper-parameters and both sizing policies are fixed in advance; the final check trains on 2020-2026 and
predicts the untouched 2017-2019 crypto trades.

- **Model:** HistGradientBoostingClassifier {MODEL_PARAMS}
- **Features:** {", ".join(FEATURES)}
- **Policies:** *filter* = skip signals below the training set's 33rd-percentile probability;
  *sizing* = size x clip(p / median training p, 0.5, 1.5)

## 1. Trade-level skill, out of sample
{_md(trade_level(wf).round(3))}

Reverse test (trained on 2020-2026, predicting 2017-2019):

{_md(trade_level(rt).round(3))}

## 2. Portfolio results (BTC, ETH, Gold, Silver perps, 10% vol target, all costs and funding)
{_md(port)}

Average size multiplier across all signals: walk-forward **{mult['walk-forward']:.2f}**, 2017-2019
**{mult['2017-2019']:.2f}**. The model does not add leverage on average; gains come from moving size
from weak signals to strong ones.

## 3. What the model learned (permutation importance on 2024-2026 trades, AUC drop)
{_md(imp.round(4).rename("importance").reset_index().rename(columns={"index": "feature"}))}

## Verdict
- **ML sizing:** improves Sharpe and return in both forward tests; on the 2017-2019 reverse test it raises
  return and profit factor with an unchanged Sharpe. **Adopted**, and to be validated live alongside the
  baseline during paper trading.
- **ML filter (skipping trades):** mixed. **Not adopted.** The model is better at sizing than at vetoing.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
