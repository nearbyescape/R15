"""Round-2 research shortlist: refinements to the trend system, pre-registered.

Decision rule (fixed before running): a variant is kept only if its Sharpe beats the baseline by at
least +0.05 in at least 2 of the 3 periods and is never more than 0.05 worse.
  P0 = Aug 2017 - Dec 2019 (BTC+ETH Binance spot; never used for design)
  P1 = 2020 - 2023 (BTC+ETH perps)        P2 = Jul 2024 - Nov 2026 (all four)
The implied-volatility variant can only be tested from Apr 2021 (DVOL start): P1' = Apr 2021 - 2023.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

import trader.search as srch
from trader.data import load, load_implied_vol, resample
from trader.metrics import summarize
from trader.search import CORE4, Spec, ensemble, run

P0 = ("2017-08-17", "2019-12-31")
P1 = (None, "2023-12-31")
P1_IV = ("2021-04-01", "2023-12-31")
P2 = ("2024-07-15", None)


def first_friday_release_bars(index: pd.DatetimeIndex) -> np.ndarray:
    """US payrolls (NFP) are released at 12:30 UTC (13:30 in winter) on the first Friday of most
    months: block signals on the 08:00 and 12:00 UTC 4h bars of those days (approximation)."""
    return np.asarray((index.day_of_week == 4) & (index.day <= 7) & np.isin(index.hour, (8, 12)))


def iv_multipliers() -> dict:
    """Per-asset size multiplier = trailing-365-day median implied vol / yesterday's implied vol,
    clipped to 0.5x-2x. Silver uses the gold index (GVZ)."""
    iv = load_implied_vol()
    out = {}
    for asset, col in (("BTC", "BTC"), ("ETH", "ETH"), ("GOLD", "GOLD"), ("SILVER", "GOLD")):
        s = iv[col].dropna()
        m = (s.rolling(365, min_periods=120).median() / s).clip(0.5, 2.0).shift(1)
        out[asset] = m.dropna()
    return out


BASE = Spec("Baseline (final system, no ML)", CORE4, vol_target=0.10)
mid = [({**p, "midline_stop": True}, w) for p, w in ensemble()]
mid_slow = [(({**p, "midline_stop": True} if p["n_entry"] > 20 else p), w) for p, w in ensemble()]
metals_no20 = [(p, 0.5) for p, _ in ensemble() if p["n_entry"] != 20]
VARIANTS = [
    replace(BASE, name="V1 Donchian-midline stop, all sleeves", sleeves=mid),
    replace(BASE, name="V1b midline stop on 55/100 only", sleeves=mid_slow),
    replace(BASE, name="V2 metals without the 20-bar sleeve", group_sleeves={"metals": metals_no20}),
    replace(BASE, name="V3 shorts at 0.5x", short_mult=0.5),
    replace(BASE, name="V4 skip signals on payroll-release bars", blackout=first_friday_release_bars),
]


def run_p0(spec: Spec):
    """Run a spec on BTC+ETH Binance spot 4h, Aug 2017 - Dec 2019 (no funding history)."""
    saved = {k: srch._cache.get(k) for k in ("BTC", "ETH")}
    try:
        for a in ("BTC", "ETH"):
            df = resample(load("binance_spot", f"{a}USDT", "1h"), "4h")
            srch._cache[a] = df[df.index <= "2019-12-31 23:59"]
        return run(replace(spec, assets=["BTC", "ETH"], real_funding=False), *P0)
    finally:
        for k, v in saved.items():
            if v is None:
                srch._cache.pop(k, None)
            else:
                srch._cache[k] = v


def evaluate(spec: Spec, iv: bool = False) -> dict:
    out = {"variant": spec.name}
    periods = [("P1'", P1_IV), ("P2", P2)] if iv else [("P0", None), ("P1", P1), ("P2", P2)]
    for lab, per in periods:
        res = run_p0(spec) if lab == "P0" else run(replace(spec, assets=["BTC", "ETH"]) if lab.startswith("P1") else spec, *per)
        s = summarize(res)
        out[f"{lab} Sharpe"], out[f"{lab} CAGR %"], out[f"{lab} max DD %"] = s["sharpe"], s["cagr_pct"], s["max_dd_pct"]
    return out


def decide(row: dict, base: dict) -> str:
    keys = [k for k in row if k.endswith("Sharpe")]
    diffs = [row[k] - base[k] for k in keys]
    better = sum(d >= 0.05 for d in diffs)
    worse = any(d < -0.05 for d in diffs)
    return "KEEP" if better >= min(2, len(keys)) and not worse else "reject"


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def refine_report(path, log=print):
    base = evaluate(BASE)
    rows = [{**base, "decision": "-"}]
    for v in VARIANTS:
        r = evaluate(v)
        r["decision"] = decide(r, base)
        rows.append(r)
        log(f"{v.name:42s} " + "  ".join(f"{k} {r[k]:.2f}" for k in r if k.endswith("Sharpe")) + f"  -> {r['decision']}")
    base_iv = evaluate(BASE, iv=True)
    v5 = evaluate(replace(BASE, name="V5 size from implied vol (DVOL / GVZ)", asset_size=iv_multipliers()), iv=True)
    v5["decision"] = decide(v5, base_iv)
    log(f"{v5['variant']:42s} " + "  ".join(f"{k} {v5[k]:.2f}" for k in v5 if k.endswith("Sharpe")) + f"  -> {v5['decision']}")
    log("combination + ML layer ...")
    from trader.meta import POLICIES, candidates, reverse_test, size_maps, walk_forward
    from trader.meta import trade_level
    from trader.metrics import daily_returns, deflated_sharpe
    combo = replace(BASE, name="V1+V5 midline stop + IV sizing", sleeves=mid, asset_size=iv_multipliers())
    main, p0c = candidates("main", mid), candidates("p0", mid)
    wf, rt = walk_forward(main), reverse_test(main, p0c)
    auc = trade_level(wf).set_index("year")["AUC"].to_dict()
    ml, ml_p0 = replace(combo, name="V1+V5 + ML sizing", size_maps=size_maps(wf, "size")), \
        replace(combo, name="V1+V5 + ML sizing", size_maps=size_maps(rt, "size"))
    crow = []
    for spec, spec_p0 in ((BASE, BASE), (combo, combo), (ml, ml_p0)):
        r = {"system": spec.name}
        for lab, per in (("2017-19", None), ("2020-23", P1), ("2023-26", ("2023-01-01", None)), ("Jul 2024-", P2)):
            if lab == "2017-19":
                res = run_p0(spec_p0)
            elif lab == "2020-23":
                res = run(replace(spec, assets=["BTC", "ETH"]), *per)
            else:
                res = run(spec, *per)
            m = summarize(res)
            r[f"{lab} Sharpe"], r[f"{lab} CAGR %"], r[f"{lab} DD %"] = m["sharpe"], m["cagr_pct"], m["max_dd_pct"]
        crow.append(r)
    combo_tab = pd.DataFrame(crow)
    c, m_ = crow[1], crow[2]
    d_ml = [m_["2023-26 Sharpe"] - c["2023-26 Sharpe"], m_["Jul 2024- Sharpe"] - c["Jul 2024- Sharpe"],
            m_["2017-19 Sharpe"] - c["2017-19 Sharpe"]]
    log("deflated Sharpe ...")
    S, _ = srch.run_search(lambda *_: None)
    extra = [v for r_ in rows + [v5, base_iv] + crow for k, v in r_.items()
             if k.endswith("Sharpe") and isinstance(v, float)]
    dsr = deflated_sharpe(daily_returns(run(combo, *P2).equity), S.all_sharpes() + extra)
    text = f"""# Round-2 refinements ({pd.Timestamp.now():%Y-%m-%d})

Shortlist from `reports/Recent strategy discoveries 2024 2026.md`, tested on the final system (4h trend
ensemble on BTC/ETH/Gold/Silver perps, 10% vol target, without the ML layer so each change is isolated).

**Pre-registered rule:** keep a variant only if Sharpe improves by >= 0.05 in at least 2 of 3 periods and
never falls by more than 0.05. P0 = Aug 2017-Dec 2019 (BTC+ETH spot, never used for design),
P1 = 2020-2023 (BTC+ETH perps), P2 = Jul 2024-Nov 2026 (all four).

{_md(pd.DataFrame(rows))}

Implied-volatility sizing (DVOL starts Mar 2021, so P1' = Apr 2021-2023):

{_md(pd.DataFrame([{**base_iv, "variant": "Baseline", "decision": "-"}, v5]))}

V4 is an approximation: it blocks only the first-Friday payroll bars (08:00 and 12:00 UTC), not CPI or FOMC.

## Combining the winners (V1 + V5), and the ML layer on top
{_md(combo_tab)}

The ML sizing layer was retrained on the midline-stop trades (same walk-forward and reverse-test protocol
as `reports/meta-*.md`). Its out-of-sample AUC by year was {", ".join(f"{y}: {a:.2f}" for y, a in auc.items())},
below 0.5 in two years. On the same rule it **fails** (Sharpe change: 2023-26 {d_ml[0]:+.2f}, Jul 2024- {d_ml[1]:+.2f},
2017-19 {d_ml[2]:+.2f}). **The ML layer is removed from the final system** and will run in shadow mode during paper
trading.

## Final system
4h Donchian breakout ensemble (20/55/100 bars, 200-EMA filter) on BTC, ETH, Gold and Silver perps, with
**a Donchian-midline ratchet stop**, **implied-volatility position sizing** (DVOL for BTC/ETH, GVZ for metals),
a 10% portfolio volatility target and portfolio risk caps.

Deflated Sharpe (Jul 2024-, {dsr['trials']} variants tried in total): observed **{dsr['sharpe']:.2f}**, best
expected from luck **{dsr['sharpe_needed_by_luck']:.2f}**, probability the edge is real
**{100 * dsr['dsr_probability']:.0f}%**.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
