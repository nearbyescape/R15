"""More trades without losing profitability or accuracy: four pre-registered ideas on the live system.

Baseline (B) is the live KorouX system: 4h Donchian ensemble 20/35/55/75/100, 200-EMA filter, midline ratchet
stop, implied-vol sizing, 10% vol target, maker entries, 1% base risk, on BTC/ETH/Gold/Silver perps.

Ideas (fixed before running; one variant each, plus one diagnostic control that is not a candidate):
  I1  Fast 10-bar breakout sleeve (1/5 weight) that only trades when a walk-forward meta-labeling model
      (trained on trades closed before each test year) rates the signal at or above its training median.
  I1c Control: the same fast sleeve without the gate (shows what the gate is worth; never adopted).
  I2a The same 5-level ensemble on 1h bars, at half weight, alongside the 4h system (signals round the clock).
  I2b The same on 2h bars, at half weight (fewer, more daytime-friendly signals).
  I3  Add to winners: once a trade is >= +1R and its stop is past entry, add one half-size unit with the same
      stop (one add per trade, closes with the base trade). Most of the add's risk is covered by locked profit.
  I4  Meta-labeling sizing on all five levels: size x clip(p / median p, 0.5, 1.5) (adopted in research earlier,
      never put live). Adds no trades; moves size from weak signals to strong ones.

Pass rules (fixed before running), each idea against B in every period it has data for
(P1 2020-23 BTC+ETH, P2 Jan 2024-May 2026 all four, P0 2017-19 BTC+ETH spot, never used for design):
  - Sharpe no more than 0.05 below B in every period, and
  - max drawdown no more than 2 points deeper than B in every period, and
  - average net R per trade not below B in P2 (the "accuracy" rule: profit per trade must not fall), and
  - profit factor no more than 0.1 below B in P2, and
  - trade ideas (I1, I2, I3): at least +25% trades per month in P2.
  - The deflated-Sharpe probability (P2, over every variant tried in this project) is reported.
  The Jun-Nov 2026 holdout was opened before, so it is reported and never used to decide.
Ideas that pass are combined once (no further tuning) and the combination must pass the same rules.
"""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from trader import backtest as bt
from trader import meta
from trader.config import INSTRUMENTS, REPORTS_DIR
from trader.data import load, resample
from trader.metrics import daily_returns, deflated_sharpe, summarize
from trader.recent import DESIGN, HOLDOUT_START, final
from trader.search import CRYPTO_WITH_FUNDING, Spec, _frame, _funding, _signals

LEVELS = (20, 35, 55, 75, 100)
P = {"ema_filter": 200, "midline_stop": True, "atr_stop": 6.0}
SLEEVES5 = [({**P, "n_entry": n}, 1 / 5) for n in LEVELS]
FAST = ({**P, "n_entry": 10}, 1 / 5)

BASE = replace(final(0.01), name="B live system (5 levels, 4h)", sleeves=SLEEVES5)
PERIODS = {"P1 2020-23 (BTC+ETH)": ("2020-01-01", "2023-12-31"),
           "P2 Jan 2024-May 2026": DESIGN,
           "Holdout Jun-Nov 2026 (seen)": (HOLDOUT_START, None)}
P0_LABEL = "P0 2017-19 (BTC+ETH spot)"
TIMING_WEIGHT, ADD_WEIGHT, ADD_TRIGGER_R = 0.5, 0.5, 1.0


# --------------------------------------------------------------------------------- add-on units (I3)
class AddOnBook(bt.Book):
    """Half-size add to a base trade: entered at the open after the base trade is >= +1R at the close with its
    stop past entry; shares the base stop and exits with the base trade. One add per base trade."""

    def __init__(self, base: bt.Book, df: pd.DataFrame, costs: bt.Costs, weight: float, funding=None):
        n = len(df)
        sig = pd.DataFrame({"entry": np.zeros(n, int), "exit_long": np.zeros(n, bool), "exit_short": np.zeros(n, bool),
                            "stop_dist": np.full(n, np.nan), "trail_dist": np.full(n, np.nan),
                            "target_dist": np.full(n, np.nan)}, index=df.index)
        super().__init__(df, sig, costs, weight=weight, label=base.label + "+", group=base.group, funding=funding)
        self.base, self.used = base, -1

    def on_open(self, i, acct):
        if i == 0:
            return
        b = self.base
        if self.pos and b.pos != self.pos:                         # the base trade closed: close the add too
            self._close(acct, i, self.o[i] * (1 - self.pos * self.slip), "base_exit")
            return
        if self.pos or not b.pos or self.used == b.i_entry or not b.qty:
            return
        r_px = b.risk_amt / b.qty
        if b.pos * (self.c[i - 1] - b.px) < ADD_TRIGGER_R * r_px or b.pos * (b.stop - b.px) <= 0:
            return
        side, o = b.pos, self.o[i]
        e_slip = self.slip if self.costs.entry_slippage_bps is None else self.costs.entry_slippage_bps / 1e4
        fill = o * (1 + side * e_slip)
        sd = side * (fill - b.stop)
        if sd <= 0 or self.round_trip * o > acct.risk.max_cost_to_risk * sd:
            return
        eq = acct.equity()
        q = eq * acct.risk.risk_per_trade * self.weight * acct.risk_multiplier() / sd
        q = acct.allowed_qty(self, min(q, eq * acct.risk.max_leverage / fill), sd, fill, eq)
        if q <= 0:
            return
        self.pos, self.qty, self.px, self.held, self.i_entry = side, q, fill, 0, i
        self.stop, self.tgt, self.best, self.risk_amt, self.mark = b.stop, np.nan, fill, q * sd, o
        self.fees = q * fill * (self.costs.fee if self.costs.entry_fee is None else self.costs.entry_fee)
        self.funding = 0.0
        acct.cash -= self.fees
        self.used = b.i_entry

    def on_bar(self, i, acct):
        super().on_bar(i, acct)                                     # stop check against the shared level
        if self.pos:
            self.stop = self.base.stop                              # follow the base ratchet


# --------------------------------------------------------------------------------- runners
def _costs(spec: Spec, a: str) -> bt.Costs:
    inst = INSTRUMENTS[a]
    return bt.Costs(slippage_bps=inst.slippage_bps, entry_fee=0.0002 if spec.maker_entries else None,
                    entry_slippage_bps=0.0 if spec.maker_entries else None)


def _books(spec: Spec, start, end, wmult=1.0, addon=False, frames=None, funding=True):
    out = []
    for a in spec.assets:
        full = frames[a] if frames else _frame(a, spec.timeframe)
        df = full[(full.index >= (start or full.index[0])) & (full.index <= (end or full.index[-1]))]
        if len(df) < 200:
            continue
        costs = _costs(spec, a)
        fund = _funding(a) if funding and spec.real_funding and a in CRYPTO_WITH_FUNDING else None
        for params, w in spec.sleeves:
            sig = _signals(spec, a, params, full).loc[df.index]
            weight = w * spec.weight(a) * wmult
            book = bt.Book(df, sig, costs, weight=weight, group=INSTRUMENTS[a].group,
                           label=f"{a}:{params['n_entry']}", funding=fund)
            out.append(book)
            if addon:
                out.append(AddOnBook(book, df, costs, weight * ADD_WEIGHT, funding=fund))
    return out


def run_parts(parts, start, end, assets=None, frames=None, funding=True):
    """parts: list of (spec, weight multiplier, add-ons?) sharing one account, caps and vol target."""
    books = []
    for spec, wmult, addon in parts:
        s = replace(spec, assets=assets) if assets else spec
        books += _books(s, start, end, wmult, addon, frames.get(s.timeframe) if frames else None, funding)
    return bt.run_portfolio(books, bt.Risk(**BASE.caps, vol_target=BASE.vol_target))


# --------------------------------------------------------------------------------- meta-labeling maps
def _maps(pred: pd.DataFrame, cand: pd.DataFrame, gate_fast: bool, size_all: bool) -> dict:
    """{(asset, n_entry): Series by signal bar}. The fast sleeve defaults to 0 (skip) without a prediction;
    the five base levels default to 1.0."""
    maps = {}
    for (a, n), g in cand.groupby(["asset", "n_entry"]):
        p = pred[(pred.asset == a) & (pred.n_entry == n)]
        if n == FAST[0]["n_entry"]:
            if not gate_fast:
                continue
            m = pd.Series(0.0, index=g.index)
            ok = (p.p >= p.p_med).astype(float)
            if size_all:
                ok = ok * np.clip(p.p / p.p_med, 0.5, 1.5)
            m.loc[p.index] = ok.values
        elif size_all:
            m = pd.Series(1.0, index=g.index)
            m.loc[p.index] = np.clip(p.p / p.p_med, 0.5, 1.5).values
        else:
            continue
        maps[(a, n)] = m[~m.index.duplicated(keep="last")]
    return maps


class Study:
    def __init__(self, log=print):
        self.log = log
        log("meta-labeling candidates (main: 2020-2026) ...")
        self.cand = meta.candidates("main", SLEEVES5 + [FAST])
        log(f"  {len(self.cand)} signals, {int(self.cand.label.notna().sum())} with outcomes; walk-forward ...")
        self.pred = meta.walk_forward(self.cand)
        log("P0 candidates (2017-19 spot) and reverse-time predictions ...")
        self.cand0 = meta.candidates("p0", SLEEVES5 + [FAST])
        self.pred0 = meta.reverse_test(self.cand, self.cand0)
        self.p0_frames = {"4h": meta.frames("p0")}
        spot1h = {a: load("binance_spot", f"{a}USDT", "1h") for a in ("BTC", "ETH")}
        spot1h = {a: df[df.index <= "2019-12-31 23:59"] for a, df in spot1h.items()}
        self.p0_frames["1h"] = spot1h
        self.p0_frames["2h"] = {a: resample(df, "2h") for a, df in spot1h.items()}

    def variants(self) -> dict:
        gate = _maps(self.pred, self.cand, True, False)
        size = _maps(self.pred, self.cand, False, True)
        gate_size = _maps(self.pred, self.cand, True, True)
        fast = replace(BASE, sleeves=SLEEVES5 + [FAST])
        return {
            "B live system": ([(BASE, 1.0, False)], None),
            "I1 + fast 10-bar, model-gated": ([(replace(fast, size_maps=gate), 1.0, False)], "gate"),
            "I1c control: + fast 10-bar, no gate": ([(fast, 1.0, False)], None),
            "I2a + 1h ensemble at half weight": ([(BASE, 1.0, False), (replace(BASE, timeframe="1h"), TIMING_WEIGHT, False)], None),
            "I2b + 2h ensemble at half weight": ([(BASE, 1.0, False), (replace(BASE, timeframe="2h"), TIMING_WEIGHT, False)], None),
            "I3 + add to winners (half unit)": ([(BASE, 1.0, True)], None),
            "I4 model sizing": ([(replace(BASE, size_maps=size), 1.0, False)], "size"),
            "_gate_size": ([(replace(fast, size_maps=gate_size), 1.0, False)], "gate_size"),
        }

    def p0_parts(self, parts, kind):
        """Same parts on 2017-19 spot data: no implied-vol sizing (DVOL starts 2021), no perp funding, and the
        meta maps from a model trained on 2020-2026 predicting 2017-19 (reverse time)."""
        out = []
        for spec, wmult, addon in parts:
            maps = None
            if kind:
                maps = _maps(self.pred0, self.cand0, kind in ("gate", "gate_size"), kind in ("size", "gate_size"))
            out.append((replace(spec, asset_size={}, size_maps=maps if spec.size_maps is not None else None),
                        wmult, addon))
        return out

    def evaluate(self, name, parts, kind) -> list[dict]:
        rows = []
        for lab, (s, e) in PERIODS.items():
            assets = ["BTC", "ETH"] if lab.startswith("P1") else None
            res = run_parts(parts, s, e, assets)
            rows.append({"variant": name, "period": lab, **_stats(res), "_res": res})
        res0 = run_parts(self.p0_parts(parts, kind), None, None, ["BTC", "ETH"], self.p0_frames, funding=False)
        rows.append({"variant": name, "period": P0_LABEL, **_stats(res0), "_res": res0})
        for r in rows:
            self.log(f"  {name:38s} {r['period']:28s} Sharpe {r['Sharpe']:5.2f} CAGR {r['CAGR %']:6.1f}% "
                     f"DD {r['max DD %']:6.1f}% PF {r['PF']:4.2f} avgR {r['avg R']:5.2f} win {r['win %']:4.1f}% "
                     f"tr/mo {r['trades/mo']:5.1f}")
        return rows


def _stats(res) -> dict:
    s = summarize(res)
    return {"Sharpe": s["sharpe"], "CAGR %": s["cagr_pct"], "max DD %": s["max_dd_pct"], "PF": s["profit_factor"],
            "avg R": s["avg_r"], "win %": s["win_rate_pct"], "trades/mo": s["trades_per_month"]}


def _prior_sharpes() -> list[float]:
    """Sharpes of the variants tried earlier on the SAME design window (Jan 2024-May 2026): the 18-config grid
    (recent report, section 1) and the more-trades variants. The deflated Sharpe assumes every trial is a variant
    on the same data, so Sharpes from other periods or single years must not be mixed in."""
    out = []
    rec = sorted(REPORTS_DIR.glob("recent-*.md"))
    if rec:
        sec = rec[-1].read_text().split("## 1.")[1].split("## 2.")[0]
        for line in sec.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 6 and cells[0] in ("1h", "4h"):
                out.append(float(cells[-5]))            # config spans several cells; Sharpe is 5th from the end
    mt = sorted(REPORTS_DIR.glob("moretrades-*.md"))
    if mt:
        for line in mt[-1].read_text().splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[1] == "Jan 2024-May 2026":
                out.append(float(cells[2]))
    return out


def verdict(rows: pd.DataFrame, name: str, trade_idea: bool) -> tuple[bool, list[str]]:
    base = rows[rows.variant == "B live system"].set_index("period")
    me = rows[rows.variant == name].set_index("period")
    why, ok = [], True
    for per in [*[p for p in PERIODS if not p.startswith("Holdout")], P0_LABEL]:
        b, m = base.loc[per], me.loc[per]
        if m.Sharpe < b.Sharpe - 0.05:
            ok = False; why.append(f"Sharpe {m.Sharpe:.2f} vs {b.Sharpe:.2f} in {per}")
        if m["max DD %"] < b["max DD %"] - 2.0:
            ok = False; why.append(f"drawdown {m['max DD %']:.1f}% vs {b['max DD %']:.1f}% in {per}")
    b2, m2 = base.loc["P2 Jan 2024-May 2026"], me.loc["P2 Jan 2024-May 2026"]
    if m2["avg R"] < b2["avg R"]:
        ok = False; why.append(f"avg R {m2['avg R']:.3f} vs {b2['avg R']:.3f} in P2")
    if m2.PF < b2.PF - 0.1:
        ok = False; why.append(f"profit factor {m2.PF:.2f} vs {b2.PF:.2f} in P2")
    if trade_idea and m2["trades/mo"] < 1.25 * b2["trades/mo"]:
        ok = False; why.append(f"trades {m2['trades/mo']:.0f}/mo vs {b2['trades/mo']:.0f}/mo in P2 (< +25%)")
    return ok, why


def _md(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([head, *body])


def expand_report(path: Path | None = None, log=print) -> Path:
    path = path or REPORTS_DIR / f"expand-{pd.Timestamp.now():%Y-%m-%d}.md"
    st = Study(log)
    V = st.variants()
    rows = []
    for name, (parts, kind) in V.items():
        if not name.startswith("_"):
            rows += st.evaluate(name, parts, kind)
    df = pd.DataFrame(rows)
    ideas = {"I1 + fast 10-bar, model-gated": True, "I2a + 1h ensemble at half weight": True,
             "I2b + 2h ensemble at half weight": True, "I3 + add to winners (half unit)": True, "I4 model sizing": False}
    decisions = {n: verdict(df, n, t) for n, t in ideas.items()}
    passed = [n for n, (ok, _) in decisions.items() if ok]
    combo_name = None
    if len(passed) >= 2:                                             # combine the passing ideas once, no tuning
        gate = "I1 + fast 10-bar, model-gated" in passed
        size = "I4 model sizing" in passed
        sleeves = SLEEVES5 + ([FAST] if gate else [])
        kind = "gate_size" if gate and size else "gate" if gate else "size" if size else None
        maps = _maps(st.pred, st.cand, gate, size) if kind else None
        core = replace(BASE, sleeves=sleeves, size_maps=maps)
        addon = "I3 + add to winners (half unit)" in passed
        parts = [(core, 1.0, addon)]
        timing = [t for t in ("I2b + 2h ensemble at half weight", "I2a + 1h ensemble at half weight") if t in passed]
        if timing:                                                   # prefer 2h (daytime-friendly) if both pass
            tf = "2h" if timing[0].startswith("I2b") else "1h"
            parts.append((replace(BASE, timeframe=tf), TIMING_WEIGHT, False))
        combo_name = "Combined: " + " + ".join(p.split(" ")[0] for p in passed)
        rows += st.evaluate(combo_name, parts, kind)
        df = pd.DataFrame(rows)
        decisions[combo_name] = verdict(df, combo_name, True)
    # deflated Sharpe over every variant tried (earlier reports + this study)
    trials = _prior_sharpes() + [float(x) for x in df[df.period == "P2 Jan 2024-May 2026"].Sharpe]
    dsr = []
    for name in df.variant.unique():
        r = df[(df.variant == name) & (df.period == "P2 Jan 2024-May 2026")]["_res"].iloc[0]
        d = deflated_sharpe(daily_returns(r.equity), trials)
        dsr.append({"variant": name, "P2 Sharpe": d["sharpe"], "luck threshold": d["sharpe_needed_by_luck"],
                    "probability real": d["dsr_probability"]})
    table = df.drop(columns=["_res"])
    by_period = "\n\n".join(f"### {per}\n" + _md(table[table.period == per].drop(columns=["period"]))
                            for per in [*PERIODS, P0_LABEL])
    dec = pd.DataFrame([{"idea": n, "verdict": "**PASS**" if ok else "fail", "why": "; ".join(w) or "meets every rule"}
                        for n, (ok, w) in decisions.items()])
    text = f"""# More trades without losing profit or accuracy ({pd.Timestamp.now():%Y-%m-%d})

{__doc__.strip()}

All runs: full fees (maker entries, taker stops), slippage, real Binance funding (perps), implied-vol sizing where
the data exists, and the same risk budget for every variant: 1% base risk, 10% vol target, open risk <= 6%,
group risk <= 3%, total leverage <= 3x. Meta-labeling model: {meta.MODEL_PARAMS}.
Signals: {len(st.cand)} (2020-2026, walk-forward predictions for {len(st.pred)}), {len(st.cand0)} in 2017-19.

## Results by period
{by_period}

## Deflated Sharpe (P2, over {len(trials)} variants tried on this same window)
{_md(pd.DataFrame(dsr))}

## Decisions
{_md(dec)}
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path
