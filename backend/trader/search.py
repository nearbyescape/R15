"""Strategy search with a strict protocol.

Rules
1. Only economically motivated ideas (diversification, crowding, volatility control).
2. An idea must beat the baseline in BOTH periods separately:
     P1 = 2020-2023 (crypto assets only; no long intraday history for TradFi proxies)
     P2 = Jul 2024 - Nov 2026 (all assets)
3. Every variant evaluated is logged, and the final pick is judged with the Deflated Sharpe
   Ratio over ALL variants tried since Phase 2.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader.config import INSTRUMENTS, REPORTS_DIR
from trader.data import load_funding, load_timeframe
from trader.metrics import daily_returns, deflated_sharpe, summarize
from trader.strategies import STRATEGIES

TREND = STRATEGIES["trend_breakout"]
P1 = (None, "2023-12-31")
P2 = ("2024-07-15", None)
CORE4 = ["BTC", "ETH", "GOLD", "SILVER"]
ALTS = ["SOL", "BNB", "XRP", "DOGE", "ADA", "LINK", "AVAX"]
TRADFI = ["BRENT", "NATGAS", "SP500", "NASDAQ"]
CRYPTO_WITH_FUNDING = {"BTC", "ETH", *ALTS}


def ensemble(ema=200, atr_stop=6.0, lookbacks=(20, 55, 100)):
    w = 1 / len(lookbacks)
    return [({"n_entry": n, "ema_filter": ema, "atr_stop": atr_stop}, w) for n in lookbacks]


@dataclass
class Spec:
    name: str
    assets: list[str]
    sleeves: list = field(default_factory=ensemble)
    crypto_budget: float = 2.0          # total weight shared by all crypto assets (BTC+ETH = 2 x 1.0)
    caps: dict = field(default_factory=lambda: dict(max_open_risk=0.06, max_group_risk=0.03,
                                                     max_total_leverage=3.0))
    real_funding: bool = True
    funding_filter: tuple | None = None  # (block longs above, block shorts below), 3-day avg per 8h
    vol_target: float | None = None
    delay_bars: int = 0                 # act this many bars after the signal (manual execution lag)
    cost_mult: float = 1.0              # stress test: multiply fees and slippage
    asset_weights: dict = field(default_factory=dict)  # optional per-asset size multiplier
    size_maps: dict | None = None       # {(asset, n_entry): Series of size multipliers by bar}
    group_sleeves: dict = field(default_factory=dict)  # {group: sleeves} overrides per asset group
    short_mult: float = 1.0             # size multiplier for short entries
    blackout: object = None             # callable(index) -> bool mask of bars whose signals are skipped
    asset_size: dict = field(default_factory=dict)     # {asset: Series multiplier by bar}
    timeframe: str = "4h"               # bar size for signals and execution
    maker_entries: bool = False         # enter with limit orders: maker fee 0.02%, no slippage

    def weight(self, asset: str) -> float:
        n_crypto = sum(INSTRUMENTS[a].group == "crypto" for a in self.assets)
        base = self.crypto_budget / n_crypto if INSTRUMENTS[asset].group == "crypto" else 1.0
        return base * self.asset_weights.get(asset, 1.0)


_cache: dict = {}


def _frame(asset: str, timeframe: str = "4h") -> pd.DataFrame:
    key = asset if timeframe == "4h" else (asset, timeframe)
    if key not in _cache:
        src = "yahoo" if INSTRUMENTS[asset].yahoo_proxy else "binance"
        _cache[key] = load_timeframe(asset, src, timeframe)
    return _cache[key]


def _funding(asset):
    key = ("funding", asset)
    if key not in _cache:
        _cache[key] = load_funding(asset)
    return _cache[key]


def _signals(spec: Spec, asset: str, params: dict, df: pd.DataFrame) -> pd.DataFrame:
    sig = TREND.signals(df, params)
    if spec.funding_filter and asset in CRYPTO_WITH_FUNDING:
        hi, lo = spec.funding_filter
        f = _funding(asset).rolling(9).mean()                         # 3 days of settlements
        step = df.index[1] - df.index[0]
        known = f.reindex(df.index + step, method="ffill").to_numpy()  # known at each bar's close
        sig.loc[(sig.entry == 1).to_numpy() & (known > hi), "entry"] = 0
        sig.loc[(sig.entry == -1).to_numpy() & (known < lo), "entry"] = 0
    if spec.size_maps is not None:
        m = spec.size_maps.get((asset, params["n_entry"]))
        sig["size"] = 1.0 if m is None else m.reindex(sig.index).fillna(1.0).to_numpy()
    if spec.short_mult != 1.0 or spec.asset_size.get(asset) is not None:
        size = sig["size"].to_numpy(float) if "size" in sig else np.ones(len(sig))
        size = np.where(sig["entry"].to_numpy() == -1, size * spec.short_mult, size)
        m = spec.asset_size.get(asset)
        if m is not None:
            size = size * m.reindex(sig.index, method="ffill").fillna(1.0).to_numpy()
        sig["size"] = size
    if spec.blackout is not None:
        sig.loc[spec.blackout(sig.index), "entry"] = 0
    if spec.delay_bars:
        sig = sig.shift(spec.delay_bars)
        sig["entry"] = sig["entry"].fillna(0).astype(int)
        sig[["exit_long", "exit_short"]] = sig[["exit_long", "exit_short"]].fillna(False).astype(bool)
    return sig


def run(spec: Spec, start=None, end=None) -> bt.Result | None:
    books = []
    for a in spec.assets:
        inst = INSTRUMENTS[a]
        full = _frame(a, spec.timeframe)
        df = full[(full.index >= (start or full.index[0])) & (full.index <= (end or full.index[-1]))]
        if len(df) < 200:
            continue                                                  # no history in this period
        costs = bt.Costs(fee=bt.Costs().fee * spec.cost_mult,
                         slippage_bps=inst.slippage_bps * spec.cost_mult,
                         entry_fee=0.0002 if spec.maker_entries else None,
                         entry_slippage_bps=0.0 if spec.maker_entries else None)
        fund = _funding(a) if spec.real_funding and a in CRYPTO_WITH_FUNDING else None
        for params, w in spec.group_sleeves.get(inst.group, spec.sleeves):
            sig = _signals(spec, a, params, full).loc[df.index]
            books.append(bt.Book(df, sig, costs, weight=w * spec.weight(a), group=inst.group,
                                 label=f"{a}:{params['n_entry']}", funding=fund))
    if not books:
        return None
    return bt.run_portfolio(books, bt.Risk(**spec.caps, vol_target=spec.vol_target))


@dataclass
class Trial:
    spec: Spec
    p1: dict
    p2: dict
    p2_result: bt.Result


class Search:
    def __init__(self):
        self.trials: list[Trial] = []
        self.prior_sharpes: list[float] = []      # variants tried in Phase 2

    def evaluate(self, spec: Spec, log=print) -> Trial:
        r1, r2 = run(spec, *P1), run(spec, *P2)
        s1, s2 = summarize(r1), summarize(r2)
        t = Trial(spec, s1, s2, r2)
        self.trials.append(t)
        log(f"{spec.name:44s} P1 sharpe {s1['sharpe']:5.2f} cagr {s1['cagr_pct']:5.1f}% dd {s1['max_dd_pct']:6.1f}% | "
            f"P2 sharpe {s2['sharpe']:5.2f} cagr {s2['cagr_pct']:5.1f}% dd {s2['max_dd_pct']:6.1f}% "
            f"PF {s2['profit_factor']:4.2f} tr/mo {s2['trades_per_month']:4.0f}")
        return t

    def all_sharpes(self) -> list[float]:
        return self.prior_sharpes + [s for t in self.trials for s in (t.p1["sharpe"], t.p2["sharpe"])]

    def dsr(self, trial: Trial) -> dict:
        return deflated_sharpe(daily_returns(trial.p2_result.equity), self.all_sharpes())

    def table(self) -> pd.DataFrame:
        return pd.DataFrame([{"variant": t.spec.name,
                              "P1 Sharpe": t.p1["sharpe"], "P1 CAGR %": t.p1["cagr_pct"],
                              "P1 max DD %": t.p1["max_dd_pct"],
                              "P2 Sharpe": t.p2["sharpe"], "P2 CAGR %": t.p2["cagr_pct"],
                              "P2 max DD %": t.p2["max_dd_pct"], "P2 PF": t.p2["profit_factor"],
                              "P2 trades/mo": t.p2["trades_per_month"]} for t in self.trials])


# ---------------------------------------------------------------------------------------------
# The search as it was run, in order. Each step: hypothesis, variants, and the decision rule.
# ---------------------------------------------------------------------------------------------
PIT_P1 = ["BCH", "ETC", "EOS", "LTC", "XRP", "TRX", "LINK"]     # top alt perps by volume, Jan 2020
PIT_P2 = ["SOL", "NOT", "PEPE", "PEOPLE", "BNB", "WIF", "ORDI"]  # top alt perps by volume, Jun 2024


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def run_search(log=print) -> tuple[Search, dict]:
    from trader.portfolio import screen
    S = Search()
    S.prior_sharpes = screen()["sharpe"].tolist()                 # 40 Phase 2 variants
    caps8 = dict(max_open_risk=0.08, max_group_risk=0.03, max_total_leverage=3.0)
    E = S.evaluate
    st: dict = {}
    st["baseline"] = [E(Spec("B0 Phase 2 pick, flat funding", CORE4, real_funding=False)),
                      E(Spec("B1 Phase 2 pick, real Binance funding", CORE4))]
    st["tradfi"] = [E(Spec("E1 + Brent, NatGas, S&P 500, Nasdaq", CORE4 + TRADFI, caps=caps8))]
    st["voltarget"] = [E(Spec(f"E2 + vol target {v}%", CORE4, vol_target=v / 100)) for v in (10, 15)]
    st["alts"] = [E(Spec("E3 + 7 large alts (crypto budget 2)", CORE4 + ALTS)),
                  E(Spec("E4 + 7 large alts (crypto budget 3)", CORE4 + ALTS, crypto_budget=3.0))]
    st["funding"] = [E(Spec("E5 + funding crowding filter", CORE4, funding_filter=(0.0003, -0.0001))),
                     E(Spec("E6 alts + funding crowding filter", CORE4 + ALTS, funding_filter=(0.0003, -0.0001)))]
    alts_vt = Spec("E7 alts + vol target 10%", CORE4 + ALTS, vol_target=0.10)
    st["alts_vt"] = [E(alts_vt), E(replace(alts_vt, name="E7b alts + vol target 15%", vol_target=0.15))]
    # Survivorship: same rules, alts = most-traded Binance alt perps at the START of each period
    pit = Trial(replace(alts_vt, name="E7 survivorship-free (alts picked by volume at period start)"),
                summarize(run(replace(alts_vt, assets=CORE4 + PIT_P1), *P1)), {}, None)
    r2 = run(replace(alts_vt, assets=CORE4 + PIT_P2), *P2)
    pit.p2, pit.p2_result = summarize(r2), r2
    S.trials.append(pit)
    log(f"{pit.spec.name:44s} P1 sharpe {pit.p1['sharpe']:5.2f} | P2 sharpe {pit.p2['sharpe']:5.2f}")
    st["survivorship"] = [pit]
    fast, slow = ensemble(), ensemble(lookbacks=(120, 330, 600))
    mix = [(p, w / 2) for p, w in fast] + [(p, w / 2) for p, w in slow]
    st["multispeed"] = [E(Spec("E8 multi-speed (4h + daily lookbacks) + vol 10%", CORE4, sleeves=mix, vol_target=0.10))]
    final = st["voltarget"][0]
    st["final"] = final
    st["stress"] = [E(replace(final.spec, name="stress: enter 4h late", delay_bars=1)),
                    E(replace(final.spec, name="stress: 2x fees + slippage", cost_mult=2.0))]
    st["loo"] = [E(replace(final.spec, name=f"leave out {a}", assets=[x for x in CORE4 if x != a]))
                 for a in CORE4]
    return S, st


def search_report(path: Path, log=print) -> Path:
    from trader.portfolio import monte_carlo, yearly, asset_breakdown
    S, st = run_search(log)
    b, final, vt15 = st["baseline"][1], st["final"], st["voltarget"][1]
    pit, alts = st["survivorship"][0], st["alts_vt"][0]
    dsr = S.dsr(final)
    years = pd.DataFrame({"Full history (BTC+ETH from 2020, Gold+Silver from Jul 2024)":
                          yearly(run(final.spec, None, None))})
    mc, n_days = monte_carlo(final.p2_result)
    loo = pd.DataFrame([{"left out": t.spec.name.replace("leave out ", ""), "P1 Sharpe": t.p1["sharpe"],
                         "P2 Sharpe": t.p2["sharpe"]} for t in st["loo"]])
    d = lambda t: f"{t.p1['sharpe']:.2f} / {t.p2['sharpe']:.2f}"
    text = f"""# Strategy search report ({pd.Timestamp.now():%Y-%m-%d})

## Protocol
1. Only economically motivated ideas: diversification, crowding (funding rates), volatility control,
   multiple trend speeds.
2. An idea is kept only if it beats the baseline in **both** periods separately:
   **P1 = 2020-2023** (crypto only; there is no long intraday history for TradFi)
   **P2 = Jul 2024 - Nov 2026** (all assets).
3. Every variant is logged. The final pick is judged with the **Deflated Sharpe Ratio** over all
   {len(S.all_sharpes())} Sharpe estimates produced since Phase 2, which corrects for lucky finds.
4. Cost model: funding now uses Binance's real historical rates (longs pay, shorts receive).

## Every variant tried (Sharpe, CAGR, drawdown per period)
{_md(S.table())}

## Decisions (Sharpe P1 / P2)
| Idea | Result | Kept? |
|---|---|---|
| Real Binance funding | {d(st['baseline'][0])} -> {d(b)}. Cost-model correction | Yes |
| Add Brent, NatGas, S&P 500, Nasdaq | {d(st['tradfi'][0])}. Equity indices lose (they mean-revert over short horizons); energy proxy data has 16-22% roll jumps | **No** |
| **Volatility targeting (10%)** | **{d(final)}**. Better in both periods | **Yes** |
| 7 large alts | {d(st['alts'][0])}, and {d(alts)} with vol target. Looked strong... | ... |
| ...same, survivorship-free | **{d(pit)}**. With alts picked by volume at the time (Jan 2020: {", ".join(PIT_P1)}; Jun 2024: {", ".join(PIT_P2)}), the gain disappears. It came from hindsight about which coins would succeed | **No** |
| Funding crowding filter | {d(st['funding'][0])}. P1 gain only | **No** |
| Multi-speed trend | {d(st['multispeed'][0])}. P2 gain only | **No** |

## Final strategy: trend ensemble on BTC, ETH, Gold, Silver with a 10% volatility target
Same signals as Phase 2: 20/55/100-bar breakouts on 4h bars, a 200-EMA trend filter, a 6x ATR trailing stop.
New: each day, the size of new positions is scaled by 10% / the portfolio's realised 60-day volatility,
clipped to 0.5x-2x. Trade smaller when markets are turbulent, larger when trends are calm.

| | Phase 2 pick | **Final (vol 10%)** | Final, more aggressive (vol 15%) |
|---|---|---|---|
| P1 Sharpe (2020-23, BTC+ETH) | {b.p1['sharpe']:.2f} | **{final.p1['sharpe']:.2f}** | {vt15.p1['sharpe']:.2f} |
| P1 CAGR / max DD | {b.p1['cagr_pct']:.1f}% / {b.p1['max_dd_pct']:.1f}% | **{final.p1['cagr_pct']:.1f}% / {final.p1['max_dd_pct']:.1f}%** | {vt15.p1['cagr_pct']:.1f}% / {vt15.p1['max_dd_pct']:.1f}% |
| P2 Sharpe (Jul 2024-, all 4) | {b.p2['sharpe']:.2f} | **{final.p2['sharpe']:.2f}** | {vt15.p2['sharpe']:.2f} |
| P2 CAGR / max DD | {b.p2['cagr_pct']:.1f}% / {b.p2['max_dd_pct']:.1f}% | **{final.p2['cagr_pct']:.1f}% / {final.p2['max_dd_pct']:.1f}%** | {vt15.p2['cagr_pct']:.1f}% / {vt15.p2['max_dd_pct']:.1f}% |
| P2 profit factor | {b.p2['profit_factor']:.2f} | **{final.p2['profit_factor']:.2f}** | {vt15.p2['profit_factor']:.2f} |
| P2 after tax: net / VDA worst | {b.p2['after_tax_net_pct']:.1f}% / {b.p2['after_india_tax_pct']:.1f}% | {final.p2['after_tax_net_pct']:.1f}% / {final.p2['after_india_tax_pct']:.1f}% | {vt15.p2['after_tax_net_pct']:.1f}% / {vt15.p2['after_india_tax_pct']:.1f}% |
| Trades per month | {b.p2['trades_per_month']:.0f} | {final.p2['trades_per_month']:.0f} | {vt15.p2['trades_per_month']:.0f} |

### Year by year (%; 2026 to date)
{_md(years.round(1).astype(object).where(years.notna(), "-").reset_index().rename(columns={"time": "year"}))}

## Robustness of the final strategy
- **Enter 4h late** (manual execution): Sharpe {d(st['stress'][0])}.
- **Double fees and slippage:** {d(st['stress'][1])}.

### Leave one asset out
{_md(loo)}

### Deflated Sharpe Ratio (P2, after {dsr['trials']} variants)
Observed Sharpe **{dsr['sharpe']:.2f}**. The best Sharpe expected from pure luck across this many tries is
**{dsr['sharpe_needed_by_luck']:.2f}**. Probability the edge is real: **{100 * dsr['dsr_probability']:.0f}%**.

### Risk per trade (block-bootstrap Monte Carlo of P2 daily returns, {n_days} days)
Returns at other base-risk levels are scaled from the 1% base.

{_md(mc.round(1))}

### Per asset, P2
{_md(asset_breakdown(final.p2_result).round(2).reset_index())}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
