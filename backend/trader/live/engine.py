"""Live signal engine.

Each cycle (shortly after every 4h bar closes):
1. fetch closed bars and implied vol            4. preview the orders for the next bar (limit entries)
2. compute signals per asset and sleeve         5. diff against the previous cycle -> signal events
3. replay the paper account through the system  6. persist, broadcast, push

Signals therefore come from exactly the same code as the backtests. Sizes are reported for the paper
account and rescaled to the user's equity from the settings.
"""
from __future__ import annotations

import threading
import time

import numpy as np
import pandas as pd

import trader.search as srch
from trader import backtest as bt
from trader import indicators as ta
from trader.config import INSTRUMENTS
from trader.live.activity import ActivityLog, now_ms
from trader.live.provider import MarketData, finite
from trader.live.sizing import Sizer, label as size_label
from trader.live.promise import live_vs_expected
from trader.live.store import Store
from trader.live.system import BAR_HOURS, DISPLAY, LOOKBACKS, PAPER_START, STOP_STEP_R, SYMBOLS, final_spec


def _ts(t: pd.Timestamp) -> int:
    return int(t.timestamp())


class Engine:
    def __init__(self, store: Store | None = None, log: ActivityLog | None = None,
                 market: MarketData | None = None, notifier=None):
        self.log = log or ActivityLog()
        self.store = store or Store()
        self.market = market or MarketData(self.log)
        self.notifier = notifier                       # callable(list[event]) for push notifications
        self.state: dict = self.store.get("engine_state", {}) or {}
        self.charts: dict = {}
        self.performance: dict = {}
        self.overview: dict = {}
        self._hold: dict = {}
        self.lab: dict = {}
        self.promise: dict = {}
        self.sizer = Sizer()
        if not self.sizer.available:
            self.log.emit("sizing", f"model sizing unavailable ({self.sizer.error}); running without it", level="warn")
        self._lock = threading.Lock()

    # ------------------------------------------------------------------------------- paper account start
    def paper_start(self) -> pd.Timestamp:
        """Where the paper account begins: PAPER_START, or the moment of the last fresh start."""
        ts = self.store.get("paper_start")
        return pd.Timestamp(ts, unit="s", tz="UTC") if ts else pd.Timestamp(PAPER_START, tz="UTC")

    def fresh_start(self, by: str = "admin", now: pd.Timestamp | None = None) -> dict:
        """Close the book: no open trades, no pending orders, an empty signal feed, and a new paper account
        from the last closed 4h bar. From here only new breakouts open trades. Nothing is reported as closed."""
        with self._lock:
            now = now or pd.Timestamp.now(tz="UTC")
            start = now.floor(f"{BAR_HOURS}h") - pd.Timedelta(hours=BAR_HOURS)      # the last closed bar
            info = {"at": now_ms(), "by": by, "paper_start": _ts(start),
                    "closed_positions": len((self.state or {}).get("positions", {})),
                    "cancelled_orders": len((self.state or {}).get("pending", {}))}
            if self._hold:                                     # keep typical holding times from the old history
                self.store.put("hold_ref", self._hold)
            self.store.put("paper_start", _ts(start))
            self.store.put("fresh_start", info)
            info["cleared_signals"] = self.store.clear_events()
            self.state = {}
            self.store.put("engine_state", {})
            self.log.emit("fresh_start", f"fresh start by {by}: {info['closed_positions']} open trades and "
                          f"{info['cancelled_orders']} orders removed, paper account restarts "
                          f"{start + pd.Timedelta(hours=BAR_HOURS):%Y-%m-%d %H:%M} UTC", level="warn")
            return info

    def _hold_ref(self) -> dict:
        ref = self.store.get("hold_ref", {}) or {}
        return {int(k) if str(k).isdigit() else k: v for k, v in ref.items()}

    # ------------------------------------------------------------------------------- cycle
    def cycle(self) -> list[dict]:
        with self._lock:
            t0 = time.perf_counter()
            settings = self.store.settings()
            self.log.emit("cycle.start", f"cycle started (risk level {settings['risk_level']})")
            bars = self.market.all_bars()
            with self.log.step("iv.size", "implied-vol size multipliers") as s:
                ivm = self.market.iv_multipliers()
                s["message"] = "implied-vol size multipliers: " + ", ".join(
                    f"{a} {m.iloc[-1]:.2f}x" for a, m in ivm.items() if len(m))
            spec = final_spec(settings["risk_level"], ivm)
            start = self.paper_start()
            mode = settings.get("sizing", "shadow") if self.sizer.available else "off"
            maps, scored = {}, None
            if self.sizer.available:
                with self.log.step("sizing", "model scores for every breakout signal") as s:
                    scored = self.sizer.scores(bars)
                    maps = Sizer.maps(scored)
                    s["message"] = (f"model sizing ({mode}): {len(scored)} signals scored, "
                                    f"average multiplier {scored.mult.mean():.2f}x" if len(scored) else
                                    f"model sizing ({mode}): no signals to score")
            books, sigs, shadow = [], {}, []
            for a in spec.assets:
                full = bars[a]
                with self.log.step("signals", f"{a}: Donchian {'/'.join(map(str, LOOKBACKS))}, EMA200, midline stops",
                                   a) as s:
                    df = full[full.index >= start]
                    if df.empty:                       # e.g. metals over a weekend right after a fresh start
                        df = full.tail(1)
                    inst = INSTRUMENTS[a]
                    costs = bt.Costs(slippage_bps=inst.slippage_bps, entry_fee=0.0002, entry_slippage_bps=0.0)
                    fired = []
                    for params, w in spec.sleeves:
                        sig = srch._signals(spec, a, params, full)
                        sigs[(a, params["n_entry"])] = sig
                        if sig["entry"].iloc[-1] != 0:
                            fired.append(f"{'L' if sig['entry'].iloc[-1] > 0 else 'S'}{params['n_entry']}")
                        sized = sig.copy()
                        m = maps.get((a, params["n_entry"]))
                        if m is not None:
                            sized["size"] = sized["size"].to_numpy(float) * m.reindex(sig.index).fillna(1.0).to_numpy()
                        plain_b = bt.Book(df, sig.loc[df.index], costs, weight=w, group=inst.group,
                                          label=f"{a}:{params['n_entry']}", stop_step=STOP_STEP_R)
                        sized_b = bt.Book(df, sized.loc[df.index], costs, weight=w, group=inst.group,
                                          label=f"{a}:{params['n_entry']}", stop_step=STOP_STEP_R)
                        live_b, other_b = (sized_b, plain_b) if mode == "live" else (plain_b, sized_b)
                        books.append(live_b)
                        shadow.append(other_b)
                    s["message"] += f" — breakouts on last bar: {', '.join(fired) if fired else 'none'}"
            with self.log.step("portfolio", "paper account replayed through the system") as s:
                acct_out: list = []
                caps = spec.caps
                risk = bt.Risk(**caps, vol_target=spec.vol_target)
                res = bt.run_portfolio(books, risk, close_at_end=False, account_out=acct_out)
                acct = acct_out[0]
                s["message"] = (f"paper account replayed: equity {acct.equity():,.2f} USDT, "
                                f"{sum(1 for b in books if b.pos)} open sleeves, vol-target multiplier "
                                f"{acct.risk_multiplier():.2f}x")
            other = None
            if mode != "off":                                     # the other sizing, for the Lab comparison
                other = bt.run_portfolio(shadow, risk, close_at_end=False)
            with self.log.step("risk", "risk caps") as s:
                eq = acct.equity()
                open_risk = sum(b.open_risk() for b in books)
                s["message"] = (f"open risk {100 * open_risk / eq:.2f}% of equity (cap {100 * caps['max_open_risk']:.0f}%), "
                                f"exposure {sum(b.notional() for b in books) / eq:.2f}x (cap {caps['max_total_leverage']:.0f}x)")
            with self.log.step("orders", "order preview") as s:
                pending = self._preview(books, acct)
                for o in pending:                                 # the model's rating of each new order
                    m = maps.get((o["asset"], o["sleeve"]))
                    last = bars[o["asset"]].index[-1]
                    if m is not None and last in m.index:
                        o["model_mult"] = float(m.loc[last])
                        o["model_rating"] = size_label(o["model_mult"])
                        o["model_applied"] = mode == "live"
                s["message"] = f"order preview: {len(pending)} limit orders for the next bar"
            scale = 1.0                                   # paper units; the API rescales to each user's capital
            self._hold = self._holding_stats(res.trades)
            hold = {**self._hold_ref(), **self._hold}            # own history once it has enough trades
            nxt = _ts(pd.Timestamp.now(tz="UTC").floor(f"{BAR_HOURS}h") + pd.Timedelta(hours=BAR_HOURS))
            positions = [{**self._position(b, scale), **self._guidance(b, hold, nxt)} for b in books if b.pos]
            new_state = {
                "positions": {p["label"]: p for p in positions},
                "pending": {p["label"]: {**self._order(p, scale), "expires": nxt} for p in pending},
                "last_bar": {a: _ts(bars[a].index[-1] + pd.Timedelta(hours=BAR_HOURS)) for a in bars},
                "equity_paper": acct.equity(), "scale": scale,
            }
            with self.log.step("diff", "compare with previous cycle") as s:
                events = self._diff(self.state, new_state, res.trades, scale)
                s["message"] = f"{len(events)} new signal events" + (
                    ": " + ", ".join(f"{e['type']} {e['label']}" for e in events) if events else "")
            stored = [self.store.add_event(e) for e in events]
            self.state = new_state
            self.store.put("engine_state", new_state)
            self._build_charts(bars, sigs, books, res.trades, new_state)
            self._build_performance(res, acct)
            self._build_overview(bars, settings, acct, new_state)
            self._build_lab(mode, start, res, other, scored)
            self.promise = live_vs_expected(res, start + pd.Timedelta(hours=BAR_HOURS))
            if stored and self.notifier:
                try:
                    self.notifier(stored)
                except Exception as e:
                    self.log.emit("notify", f"push failed: {e}", level="error")
            self.log.emit("cycle.done", f"cycle complete — {len(stored)} signals, data source "
                          f"{self.market.source}", duration_ms=(time.perf_counter() - t0) * 1000)
            return stored

    # ------------------------------------------------------------------------------- helpers
    def _preview(self, books, acct) -> list[dict]:
        """Previews applied in sequence (virtually opened) so portfolio caps see earlier orders."""
        saved, out = [], []
        try:
            for b in books:
                if b.pos or not len(b.c):
                    continue
                o = b.preview_entry(acct, float(b.c[-1]))
                if not o:
                    continue
                saved.append((b, b.pos, b.qty, b.px, b.stop, b.mark))
                b.pos, b.qty, b.px, b.stop, b.mark = o["side"], o["qty"], o["price"], o["stop"], o["price"]
                a, n = b.label.split(":")
                out.append({**o, "label": b.label, "asset": a, "sleeve": int(n)})
        finally:
            for b, pos, qty, px, stop, mark in saved:
                b.pos, b.qty, b.px, b.stop, b.mark = pos, qty, px, stop, mark
        return out

    @staticmethod
    def _holding_stats(trades: pd.DataFrame) -> dict:
        """Holding time (hours) per sleeve from the paper account's closed trades."""
        out = {}
        if trades.empty:
            return out
        n = trades.label.str.split(":").str[1].astype(int)
        hours = trades.bars * BAR_HOURS
        for k in sorted(set(n)) + ["all"]:
            h = hours if k == "all" else hours[n == k]
            if len(h) >= 5:
                out[k] = {"median": float(h.median()), "p75": float(h.quantile(0.75)),
                          "p90": float(h.quantile(0.9)), "count": int(len(h))}
        return out

    @staticmethod
    def _guidance(b: bt.Book, hold: dict, next_close: int) -> dict:
        n = int(b.label.split(":")[1])
        h = hold.get(n) or hold.get("all") or {"median": 72.0, "p75": 120.0, "p90": 200.0, "count": 0}
        opened = _ts(b.t[b.i_entry])
        risk_now = b.qty * max(0.0, b.pos * (b.px - b.stop))     # realised loss vs entry if the stop is hit
        return {"hold_median_h": h["median"], "hold_p75_h": h["p75"], "hold_p90_h": h["p90"], "hold_sample": h["count"],
                "typical_exit": opened + int(h["median"] * 3600), "review_by": opened + int(h["p90"] * 3600),
                "next_stop_update": next_close, "risk_to_stop": float(risk_now),
                "locked_in": bool(b.pos * (b.stop - b.px) > 0)}

    @staticmethod
    def _order(o: dict, scale: float) -> dict:
        qty = o["qty"] * scale
        notional = qty * o["price"]
        model = {k: o[k] for k in ("model_mult", "model_rating", "model_applied") if k in o}
        return {**model, "label": o["label"], "asset": o["asset"], "symbol": SYMBOLS[o["asset"]], "sleeve": o["sleeve"],
                "side": "LONG" if o["side"] > 0 else "SHORT", "price": o["price"], "stop": o["stop"],
                "qty": qty, "notional": notional, "risk_usdt": o["risk"] * scale,
                "stop_pct": 100 * abs(o["price"] - o["stop"]) / o["price"]}

    @staticmethod
    def _position(b: bt.Book, scale: float) -> dict:
        a, n = b.label.split(":")
        qty = b.qty * scale
        pnl = b.pos * qty * (b.mark - b.px)
        risk0 = b.risk_amt * scale
        return {"label": b.label, "asset": a, "symbol": SYMBOLS[a], "sleeve": int(n),
                "side": "LONG" if b.pos > 0 else "SHORT", "entry": b.px, "stop": b.stop, "mark": b.mark,
                "qty": qty, "notional": qty * b.mark, "pnl": pnl, "r": pnl / risk0 if risk0 else 0.0,
                "risk0": risk0, "opened": _ts(b.t[b.i_entry]), "bars_held": b.held}

    def _diff(self, old: dict, new: dict, trades: pd.DataFrame, scale: float) -> list[dict]:
        ts = now_ms()
        ev = []
        first = not old
        oldpos, newpos = old.get("positions", {}), new["positions"]
        oldpend = old.get("pending", {})
        for label, o in new["pending"].items():
            if first or label not in oldpend or abs(oldpend[label]["price"] - o["price"]) > 1e-9:
                ev.append({"ts": ts, "type": "ORDER", "asset": o["asset"], "label": label, **o,
                           "title": f"{o['side']} {DISPLAY[o['asset']]} · limit {o['price']:,.2f}",
                           "body": f"Stop {o['stop']:,.2f} ({o['stop_pct']:.2f}%) · {o['sleeve']}-bar "
                                   f"{'breakout' if o['side'] == 'LONG' else 'breakdown'} · cancel if not filled by "
                                   f"{pd.Timestamp(o['expires'], unit='s', tz='UTC'):%H:%M} UTC"})
        if first:
            return ev
        reopened = {label for label, p in newpos.items()
                    if label in oldpos and oldpos[label].get("opened") not in (None, p.get("opened"))}
        for label, p in newpos.items():
            if label not in oldpos or label in reopened:
                ev.append({"ts": ts, "type": "FILLED", "asset": p["asset"], "label": label, **p,
                           "title": f"{p['side']} {DISPLAY[p['asset']]} filled at {p['entry']:,.2f}",
                           "body": f"Stop {p['stop']:,.2f} · typical hold {p['hold_median_h'] / 24:.1f} days · "
                                   f"keep until the stop is hit"})
            elif abs(oldpos[label]["stop"] - p["stop"]) > 1e-9 * max(1.0, abs(p["stop"])):
                ev.append({"ts": ts, "type": "STOP_MOVE", "asset": p["asset"], "label": label, **p,
                           "prev_stop": oldpos[label]["stop"],
                           "title": f"Move stop · {DISPLAY[p['asset']]} {p['side'].lower()} ({p['sleeve']})",
                           "body": f"New stop {p['stop']:,.2f} (was {oldpos[label]['stop']:,.2f}) · "
                                   f"open P&L {p['r']:+.2f}R"})
        for label, p in oldpos.items():
            if label in newpos and label not in reopened:
                continue
            t = trades[trades.label == label]
            if "opened" in p and len(t) and "entry_time" in t:   # the trade that was open at the previous cycle
                same = t[t.entry_time.map(_ts) == p["opened"]]
                t = same if len(same) else t
            t = t.tail(1)
            ex = float(t.exit.iloc[0]) if len(t) else p["mark"]
            r = float(t.r_multiple.iloc[0]) if len(t) else 0.0
            reason = str(t.reason.iloc[0]) if len(t) else "closed"
            ev.append({"ts": ts, "type": "CLOSED", "asset": p["asset"], "label": label, **p, "exit": ex,
                       "r": r, "reason": reason,
                       "title": f"{DISPLAY[p['asset']]} {p['side'].lower()} closed · {r:+.2f}R",
                       "body": f"Exit {ex:,.2f} ({reason}) · entry {p['entry']:,.2f}"})
        order = {"CLOSED": 0, "STOP_MOVE": 1, "FILLED": 2, "ORDER": 3}
        return sorted(ev, key=lambda e: order.get(e["type"], 9))

    # ------------------------------------------------------------------------------- model-sizing lab
    @staticmethod
    def _lab_stats(res, since: pd.Timestamp) -> dict:
        """Results from `since` on: equity rebased to 100, trades opened since then."""
        eq = res.equity[res.equity.index >= since]
        if eq.empty:
            eq = res.equity.tail(1)
        base = float(eq.iloc[0])
        tr = res.trades[pd.to_datetime(res.trades.entry_time, utc=True) >= since] if len(res.trades) else res.trades
        wins, losses = tr.pnl[tr.pnl > 0].sum(), -tr.pnl[tr.pnl <= 0].sum()
        daily = eq.resample("1D").last().dropna()
        return {"return_pct": float(100 * (eq.iloc[-1] / base - 1)), "max_dd_pct": float(100 * (eq / eq.cummax() - 1).min()),
                "trades": int(len(tr)), "open": None, "win_rate_pct": float(100 * (tr.pnl > 0).mean()) if len(tr) else 0.0,
                "profit_factor": float(wins / losses) if losses > 0 else None,
                "avg_r": float(tr.r_multiple.mean()) if len(tr) else 0.0,
                "curve": [{"time": _ts(t), "value": float(100 * v / base)} for t, v in daily.items()]}

    def _build_lab(self, mode, start, res, other, scored):
        if mode == "off" or other is None:
            self.lab = {"mode": "off", "available": False, "error": self.sizer.error}
            return
        live, model = (res, other) if mode == "shadow" else (other, res)
        # Only out-of-sample results count: never before the model's own training cut-off.
        trained = pd.Timestamp(self.sizer.info["trained_through"])
        trained = trained.tz_localize("UTC") if trained.tzinfo is None else trained
        since = max(start + pd.Timedelta(hours=BAR_HOURS), trained.ceil(f"{BAR_HOURS}h"))
        recent = []
        if scored is not None and len(scored):
            for t, r in scored.sort_index().tail(30).iloc[::-1].iterrows():
                recent.append({"time": _ts(t), "asset": r.asset, "sleeve": int(r.n_entry), "side": "LONG" if r.side > 0 else "SHORT",
                               "p": float(r.p), "mult": float(r.mult), "rating": size_label(float(r.mult)),
                               "outcome_r": None if pd.isna(r.r) else float(r.r)})
        self.lab = {"mode": mode, "available": True, "since": _ts(since), "model": self.sizer.info,
                    "current": self._lab_stats(live, since), "model_sized": self._lab_stats(model, since),
                    "recent_scores": recent, "updated": now_ms()}

    # ------------------------------------------------------------------------------- views
    def _build_charts(self, bars, sigs, books, trades, state, n=300):
        charts = {}
        for a, df in bars.items():
            d = df.tail(n + 200)
            ema = ta.ema(df["close"], 200).reindex(d.index)
            ch = {}
            for k in (20, 100):
                hi, lo = ta.donchian(df, k)
                ch[k] = (hi.reindex(d.index), lo.reindex(d.index))
            d = d.tail(n)
            t0 = d.index[0]
            mk = []
            tr = trades[trades.label.str.startswith(f"{a}:") & (trades.exit_time >= t0)]
            for r in tr.itertuples():
                if r.entry_time >= t0:
                    mk.append({"time": _ts(r.entry_time), "kind": "entry", "side": int(r.side), "price": float(r.entry),
                               "label": r.label})
                mk.append({"time": _ts(r.exit_time), "kind": "exit", "side": int(r.side), "price": float(r.exit),
                           "r": float(r.r_multiple), "label": r.label})
            for p in state["positions"].values():
                if p["asset"] == a and p["opened"] >= _ts(t0):
                    mk.append({"time": p["opened"], "kind": "entry", "side": 1 if p["side"] == "LONG" else -1,
                               "price": p["entry"], "label": p["label"]})
            line = lambda s: [{"time": _ts(t), "value": float(v)} for t, v in s.loc[d.index].items() if np.isfinite(v)]
            charts[a] = {
                "asset": a, "symbol": SYMBOLS[a], "name": DISPLAY[a], "interval": "4h",
                "candles": [{"time": _ts(t), "open": float(r.open), "high": float(r.high), "low": float(r.low),
                             "close": float(r.close)} for t, r in d.iterrows()],
                "ema200": line(ema),
                "upper20": line(ch[20][0]), "lower20": line(ch[20][1]),
                "upper100": line(ch[100][0]), "lower100": line(ch[100][1]),
                "markers": sorted(mk, key=lambda m: m["time"]),
                "positions": [p for p in state["positions"].values() if p["asset"] == a],
                "orders": [o for o in state["pending"].values() if o["asset"] == a],
                "levels": {"upper": {str(k): finite(ta.donchian(df, k)[0].iloc[-1]) for k in LOOKBACKS},
                           "lower": {str(k): finite(ta.donchian(df, k)[1].iloc[-1]) for k in LOOKBACKS},
                           "ema200": finite(ta.ema(df["close"], 200).iloc[-1])},
            }
        self.charts = charts

    def _build_performance(self, res: bt.Result, acct: bt.Account):
        eq = res.equity.resample("1D").last().dropna()
        daily = eq.pct_change().dropna()
        tr = res.trades
        wins = tr[tr.pnl > 0]
        self.performance = {
            "equity": [{"time": _ts(t), "value": float(v)} for t, v in eq.items()],
            "start": _ts(eq.index[0]), "start_equity": float(eq.iloc[0]), "equity_now": float(acct.equity()),
            "return_pct": float(100 * (acct.equity() / eq.iloc[0] - 1)),
            "max_dd_pct": float(100 * (eq / eq.cummax() - 1).min()),
            "sharpe": float(daily.mean() / daily.std() * np.sqrt(365)) if daily.std() > 0 else 0.0,
            "trades": int(len(tr)), "win_rate_pct": float(100 * len(wins) / len(tr)) if len(tr) else 0.0,
            "profit_factor": float(wins.pnl.sum() / -tr[tr.pnl <= 0].pnl.sum()) if (tr.pnl <= 0).any() else 0.0,
            "recent_trades": [{"label": r.label, "asset": r.label.split(":")[0], "side": int(r.side),
                               "entry_time": _ts(r.entry_time), "exit_time": _ts(r.exit_time),
                               "entry": float(r.entry), "exit": float(r.exit), "r": float(r.r_multiple),
                               "reason": r.reason} for r in tr.tail(40).iloc[::-1].itertuples()],
        }

    def _build_overview(self, bars, settings, acct, state):
        markets = []
        for a, df in bars.items():
            last, prev = df.close.iloc[-1], df.close.iloc[-7] if len(df) > 7 else df.close.iloc[0]
            markets.append({"asset": a, "symbol": SYMBOLS[a], "name": DISPLAY[a], "price": float(last),
                            "change_24h_pct": float(100 * (last / prev - 1)),
                            "trend": "up" if last > ta.ema(df.close, 200).iloc[-1] else "down",
                            "open_sleeves": sum(1 for p in state["positions"].values() if p["asset"] == a),
                            "spark": [float(x) for x in df.close.tail(42)]})
        self.overview = {"settings": settings, "source": self.market.source, "last_cycle": now_ms(),
                         "paper_start": _ts(self.paper_start() + pd.Timedelta(hours=BAR_HOURS)),   # first close it trades on
                         "fresh_start": self.store.get("fresh_start"),
                         "equity_paper": float(acct.equity()), "positions": len(state["positions"]),
                         "orders": len(state["pending"]), "markets": markets}
