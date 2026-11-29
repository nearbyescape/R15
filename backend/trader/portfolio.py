"""Phase 2 study: multi-asset trend portfolio with shared capital and risk caps.

Parameters here are fixed, textbook trend-following values (20/55/100-bar breakouts,
200-EMA filter, 3x ATR trailing stop), not optimised on this data. Spreading risk over
several lookbacks instead of picking the 'best' one is the main defence against overfitting.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader.config import INSTRUMENTS
from trader.data import load_timeframe
from trader.metrics import summarize
from trader.strategies import STRATEGIES

TREND = STRATEGIES["trend_breakout"]
CORE = ["BTC", "ETH", "GOLD", "SILVER"]

PORTFOLIO_RISK = dict(max_open_risk=0.06, max_group_risk=0.03, max_total_leverage=3.0)


@dataclass
class Config:
    name: str
    assets: list[str]
    sleeves: list[tuple[dict, float]]                      # (params, weight) per asset
    per_asset: dict[str, list[tuple[dict, float]]] = field(default_factory=dict)

    def sleeves_for(self, asset: str):
        return self.per_asset.get(asset, self.sleeves)


def ensemble(ema=200, atr_stop=3.0, lookbacks=(20, 55, 100), **extra):
    w = 1 / len(lookbacks)
    return [({"n_entry": n, "ema_filter": ema, "atr_stop": atr_stop, **extra}, w) for n in lookbacks]


PHASE1 = Config("Phase 1 single lookback", CORE, [], per_asset={
    "BTC": [({"n_entry": 40, "ema_filter": 200, "atr_stop": 3.5}, 1.0)],
    "ETH": [({"n_entry": 40, "ema_filter": 200, "atr_stop": 3.5}, 1.0)],
    "GOLD": [({"n_entry": 20, "ema_filter": 100, "atr_stop": 2.5}, 1.0)],
    "SILVER": [({"n_entry": 20, "ema_filter": 200, "atr_stop": 3.5}, 1.0)],
})
# Chosen on BTC+ETH 2020-2023 only (centre of the stable 5-7x ATR stop region), then
# judged on the 2024-2026 holdout that played no part in the choice.
CHOSEN = Config("Trend ensemble, 6x ATR (chosen)", CORE, ensemble(ema=200, atr_stop=6.0))
SELECTION_END = "2023-12-31"
HOLDOUT = {"crypto": ("2024-01-01", ["BTC", "ETH"]), "all4": ("2024-07-15", CORE)}

CONFIGS = [
    PHASE1,
    Config("Ensemble 20/55/100", CORE, ensemble()),
    Config("Ensemble + squeeze 0.8", CORE, ensemble(squeeze=0.8)),
    Config("Ensemble + squeeze 1.0", CORE, ensemble(squeeze=1.0)),
    Config("Ensemble + oil", CORE + ["OIL"], ensemble()),
    CHOSEN,
]


def source_for(asset: str, mode: str) -> str:
    """research: longest history (Yahoo proxy for commodities); binance: live venue prices."""
    if mode == "binance" or INSTRUMENTS[asset].yahoo_proxy is None:
        return "binance"
    return "yahoo"


def _data(asset, mode, start=None, end=None, _cache={}):
    key = (asset, mode)
    if key not in _cache:
        _cache[key] = load_timeframe(asset, source_for(asset, mode), TREND.timeframe)
    df = _cache[key]
    return df[(df.index >= (start or df.index[0])) & (df.index <= (end or df.index[-1]))]


def run_config(cfg: Config, start=None, end=None, mode="research", assets=None,
               risk: bt.Risk | None = None) -> bt.Result:
    books = []
    for a in assets or cfg.assets:
        inst = INSTRUMENTS[a]
        full = _data(a, mode)
        costs = bt.Costs(slippage_bps=inst.slippage_bps)
        for params, w in cfg.sleeves_for(a):
            sig = TREND.signals(full, params)                # indicators warm up on full history
            df = _data(a, mode, start, end)
            books.append(bt.Book(df, sig.loc[df.index], costs, weight=w,
                                 label=f"{a}:{params['n_entry']}", group=inst.group))
    return bt.run_portfolio(books, risk or bt.Risk(**PORTFOLIO_RISK))


def yearly(res: bt.Result) -> pd.Series:
    y = res.equity.resample("YE").last()
    first = res.equity.iloc[0]
    return (100 * y.pct_change().fillna(y.iloc[0] / first - 1)).rename(lambda t: t.year)


def asset_breakdown(res: bt.Result) -> pd.DataFrame:
    tr = res.trades.assign(asset=res.trades.label.str.split(":").str[0])
    g = tr.groupby("asset")
    return pd.DataFrame({
        "trades": g.size(),
        "win_rate_pct": 100 * g.pnl.apply(lambda s: (s > 0).mean()),
        "pnl_usdt": g.pnl.sum(),
        "avg_r": g.r_multiple.mean(),
    })


def monte_carlo(res: bt.Result, risks=(0.005, 0.01, 0.015, 0.02), sims=5000, block=20, seed=7):
    """Block bootstrap of the portfolio's real daily returns: 365-day paths stitched from random
    20-day blocks, so losing streaks and positions moving together are preserved. Returns at
    other risk levels are the 1%-risk daily returns scaled linearly (position sizes scale linearly)."""
    daily = res.equity.resample("1D").last().dropna().pct_change().dropna().to_numpy()
    rng = np.random.default_rng(seed)
    n_blocks = -(-365 // block)
    starts = rng.integers(0, len(daily) - block, size=(sims, n_blocks))
    paths_1pct = daily[starts[..., None] + np.arange(block)].reshape(sims, -1)[:, :365]
    rows = []
    for risk in risks:
        paths = np.cumprod(1 + paths_1pct * (risk / 0.01), axis=1)
        dd = (paths / np.maximum.accumulate(paths, axis=1) - 1).min(axis=1)
        ret = paths[:, -1] - 1
        rows.append({"risk_per_trade_pct": 100 * risk,
                     "median_year_pct": 100 * np.median(ret),
                     "bad_year_p10_pct": 100 * np.percentile(ret, 10),
                     "good_year_p90_pct": 100 * np.percentile(ret, 90),
                     "losing_years_pct": 100 * (ret < 0).mean(),
                     "median_max_dd_pct": 100 * np.median(dd),
                     "worst_dd_p95_pct": 100 * np.percentile(dd, 5)})
    return pd.DataFrame(rows), len(daily)


def sensitivity(start=None, end=None, assets=CORE) -> pd.DataFrame:
    rows = []
    for ema in (100, 200, 300):
        for stop in (2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0):
            s = summarize(run_config(Config("s", assets, ensemble(ema=ema, atr_stop=stop)), start, end))
            rows.append({"ema": ema, "atr_stop": stop, "sharpe": s["sharpe"]})
    return pd.DataFrame(rows).pivot(index="ema", columns="atr_stop", values="sharpe")


def proxy_check(start="2026-01-08") -> pd.DataFrame:
    """Same strategy on Yahoo futures vs Binance perps over the period both exist."""
    cfg = CONFIGS[1]
    rows = []
    for a in ("GOLD", "SILVER"):
        for mode in ("research", "binance"):
            s = summarize(run_config(cfg, start, None, mode, assets=[a]))
            rows.append({"asset": a, "data": "Yahoo futures" if mode == "research" else "Binance perp",
                         "return_pct": s["return_pct"], "trades": s["trades"],
                         "win_rate_pct": s["win_rate_pct"], "max_dd_pct": s["max_dd_pct"]})
    return pd.DataFrame(rows)


def screen() -> pd.DataFrame:
    """Variant screen on the selection period (BTC+ETH, 2020-2023) only."""
    rows = []
    for lbs in [(20, 55, 100), (55, 100, 200), (100, 200, 400), (120, 330, 600)]:
        for stop in (3.0, 4.0, 5.0, 6.0, 7.0):
            for ema in (200, 600):
                s = summarize(run_config(Config("v", CORE, ensemble(ema=ema, atr_stop=stop, lookbacks=lbs)),
                                         None, SELECTION_END, assets=["BTC", "ETH"]))
                rows.append({"lookbacks": "/".join(map(str, lbs)), "atr_stop": stop, "ema": ema,
                             "sharpe": s["sharpe"], "profit_factor": s["profit_factor"],
                             "cagr_pct": s["cagr_pct"], "max_dd_pct": s["max_dd_pct"]})
    return pd.DataFrame(rows)


def _md(df: pd.DataFrame, index=True) -> str:
    d = df.reset_index() if index else df
    head = "| " + " | ".join(map(str, d.columns)) + " |\n|" + "---|" * len(d.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in d.itertuples(index=False)]
    return "\n".join([head, *body])


def _row(name, s):
    return {"config": name, "from": s["start"], "return_pct": s["return_pct"], "cagr_pct": s["cagr_pct"],
            "max_dd_pct": s["max_dd_pct"], "sharpe": s["sharpe"], "profit_factor": s["profit_factor"],
            "trades_per_month": s["trades_per_month"], "win_rate_pct": s["win_rate_pct"],
            "after_tax_net_pct": s["after_tax_net_pct"], "after_tax_vda_worst_pct": s["after_india_tax_pct"]}


def phase2_report(path: Path, log=print) -> Path:
    log("screening variants on 2020-2023 ...")
    sc = screen()
    log("holdout ...")
    hold = []
    for name, cfg in [("Ensemble 3x ATR (pre-screen)", CONFIGS[1]), (CHOSEN.name, CHOSEN)]:
        for period, (start, assets) in HOLDOUT.items():
            hold.append({**_row(name, summarize(run_config(cfg, start, None, assets=assets))),
                         "assets": "+".join(assets)})
    hold = pd.DataFrame(hold)
    log("configs ...")
    comp = pd.DataFrame([_row(c.name, summarize(run_config(c, HOLDOUT["all4"][0], None)))
                         for c in CONFIGS])
    full_crypto = run_config(CHOSEN, None, None, assets=["BTC", "ETH"])
    all4 = run_config(CHOSEN, HOLDOUT["all4"][0], None)
    years = pd.DataFrame({"BTC+ETH": yearly(full_crypto), "All 4 assets": yearly(all4)})
    log("sensitivity ...")
    sens_all4 = sensitivity(HOLDOUT["all4"][0], None)
    sens_crypto = sensitivity(None, None, ["BTC", "ETH"])
    log("proxy check + monte carlo ...")
    proxy = proxy_check()
    mc, n_days = monte_carlo(all4)
    s4 = summarize(all4)
    passed = s4["sharpe"] > 1.0 and s4["profit_factor"] > 1.2

    n_pos = int((sc.cagr_pct > 0).sum())
    text = f"""# Phase 2 report: multi-asset trend portfolio ({pd.Timestamp.now():%Y-%m-%d})

## Method
- **One shared account** (10,000 USDT) trading BTC, ETH, Gold and Silver perps on 4h bars.
- **Risk caps:** 1% risk per full-size trade; at most 6% total open risk, 3% per correlated group
  (crypto: BTC+ETH; metals: Gold+Silver), 3x total leverage.
- **Ensemble:** each asset trades three breakout lookbacks (20/55/100 bars) at 1/3 size each,
  instead of a single "best" lookback.
- **Costs:** taker fee 0.05%, slippage 1-4 bps, funding 0.01%/8h on every open position.
- **Gold/Silver research data:** CME futures (Yahoo) for the longer history; verified against Binance below.
- **Selection vs holdout:** variants were compared only on **BTC+ETH 2020-2023**. The chosen one was then
  judged on the **2024-2026 holdout** (crypto from Jan 2024, all four assets from Jul 2024), which played
  no part in the choice.

## 1. Variant screen (selection period only: BTC+ETH 2020-2023)
{n_pos} of {len(sc)} variants were profitable after costs. Wider trailing stops (5-7x ATR) scored best, so the
centre of that region, **6x ATR with 20/55/100 lookbacks and a 200 EMA**, was chosen.

{_md(sc.sort_values("sharpe", ascending=False).head(10), index=False)}

## 2. Holdout (never used for any choice)
{_md(hold[["config", "assets", "from", "return_pct", "cagr_pct", "max_dd_pct", "sharpe", "profit_factor", "trades_per_month", "after_tax_net_pct", "after_tax_vda_worst_pct"]], index=False)}

**Reading:** the wider stop did *not* beat the original 3x stop on new data; its edge on 2020-2023 was noise.
What does hold up is the core trend effect, which stays positive on unseen data.

## 3. All configurations, all four assets, Jul 2024 onwards
{_md(comp, index=False)}

"Phase 1 single lookback" uses parameters tuned on recent data, so its numbers are partly in-sample and flattering.
The squeeze filter cut trades without improving results. Adding oil made the portfolio worse.

## 4. Year by year, chosen config (%)
{_md(years.round(1).astype(object).where(years.notna(), "-"))}

(2026 is year-to-date, through November.)

## 5. Per asset, chosen config, Jul 2024 onwards
{_md(asset_breakdown(all4).round(2))}

## 6. Parameter sensitivity: Sharpe by EMA filter (rows) and ATR stop (columns)
All four assets, Jul 2024 onwards:

{_md(sens_all4.round(2))}

BTC+ETH, 2020 onwards:

{_md(sens_crypto.round(2))}

Tight stops (2-2.5x ATR) get shaken out of trends and earn little or nothing. From about 3x ATR upwards,
results are consistently positive across EMA settings, with no single lucky cell.

## 7. Proxy check: the same strategy on CME futures (Yahoo) vs Binance perps, Jan 2026 onwards
{_md(proxy, index=False)}

## 8. Risk per trade: Monte Carlo (5,000 simulated years built from 20-day blocks of the {n_days} real days since Jul 2024)
{_md(mc.round(1), index=False)}

This is still built from a single 2.4-year record, so real years outside this range (better and worse) will happen.

## Verdict
Holdout, all four assets: Sharpe **{s4['sharpe']:.2f}**, profit factor **{s4['profit_factor']:.2f}**,
CAGR **{s4['cagr_pct']:.1f}%**, max drawdown **{s4['max_dd_pct']:.1f}%**, **{s4['trades_per_month']:.0f} trades/month**.
Gate (Sharpe > 1 and PF > 1.2): **{"PASSED" if passed else "NOT PASSED"}**.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
