import tempfile

import pytest

import pandas as pd

from trader.live.engine import Engine
from trader.live.store import Store


class _NoMarket:
    source = "test"


def _engine():
    return Engine(store=Store(tempfile.mktemp(suffix=".db")), market=_NoMarket())


def _pos(label, stop, side="LONG"):
    a, n = label.split(":")
    return {"label": label, "asset": a, "symbol": a + "USDT", "sleeve": int(n), "side": side, "entry": 100.0,
            "stop": stop, "mark": 105.0, "qty": 1.0, "notional": 105.0, "pnl": 5.0, "r": 1.0, "opened": 0,
            "bars_held": 3, "hold_median_h": 64.0, "hold_p90_h": 200.0}


def _order(label, price=100.0):
    a, n = label.split(":")
    return {"label": label, "asset": a, "symbol": a + "USDT", "sleeve": int(n), "side": "LONG", "price": price,
            "stop": 95.0, "qty": 1.0, "notional": price, "risk_usdt": 5.0, "stop_pct": 5.0, "expires": 1_800_000_000}


def test_diff_emits_orders_fills_stop_moves_and_closes():
    eng = _engine()
    trades = pd.DataFrame([{"label": "ETH:20", "exit": 98.0, "r_multiple": -0.4, "reason": "stop"}])
    old = {"positions": {"BTC:20": _pos("BTC:20", 95.0), "ETH:20": _pos("ETH:20", 97.0)},
           "pending": {"GOLD:55": _order("GOLD:55")}}
    new = {"positions": {"BTC:20": _pos("BTC:20", 99.0), "GOLD:55": _pos("GOLD:55", 95.0)},
           "pending": {"SILVER:35": _order("SILVER:35")}}
    types = {(e["type"], e["label"]) for e in eng._diff(old, new, trades, 1.0)}
    assert types == {("ORDER", "SILVER:35"), ("FILLED", "GOLD:55"), ("STOP_MOVE", "BTC:20"), ("CLOSED", "ETH:20")}


def test_first_cycle_only_announces_pending_orders():
    eng = _engine()
    new = {"positions": {"BTC:20": _pos("BTC:20", 95.0)}, "pending": {"ETH:35": _order("ETH:35")}}
    assert [(e["type"], e["label"]) for e in eng._diff({}, new, pd.DataFrame(), 1.0)] == [("ORDER", "ETH:35")]


def test_unchanged_state_emits_nothing():
    eng = _engine()
    s = {"positions": {"BTC:20": _pos("BTC:20", 95.0)}, "pending": {"ETH:35": _order("ETH:35")}}
    assert eng._diff(s, s, pd.DataFrame(), 1.0) == []


def test_store_settings_and_tokens():
    st = Store(tempfile.mktemp(suffix=".db"))
    assert st.settings()["risk_level"] == "standard"
    st.update_settings(equity=25_000.0)
    assert st.settings()["equity"] == 25_000.0
    st.add_token("ExponentPushToken[abc]", "ios", 1)
    assert st.tokens() == ["ExponentPushToken[abc]"]
    st.disable_token("ExponentPushToken[abc]")
    assert st.tokens() == []


def test_holding_stats_per_sleeve():
    trades = pd.DataFrame({"label": ["BTC:20"] * 6 + ["ETH:100"] * 5, "bars": [3, 5, 6, 9, 12, 30] + [20, 25, 30, 40, 60]})
    h = Engine._holding_stats(trades)
    assert h[20]["median"] == 7.5 * 4 and h[20]["count"] == 6
    assert h[100]["median"] == 30 * 4 and h[100]["p90"] > h[100]["median"]
    assert h["all"]["count"] == 11


def test_reopened_sleeve_is_closed_plus_filled_not_stop_move():
    eng = _engine()
    old_p = {**_pos("BTC:20", 95.0), "opened": 1000}
    new_p = {**_pos("BTC:20", 120.0, side="SHORT"), "opened": 9000}
    trades = pd.DataFrame([{"label": "BTC:20", "entry_time": pd.Timestamp(1000, unit="s", tz="UTC"),
                            "exit": 94.0, "r_multiple": -1.0, "reason": "stop"}])
    ev = eng._diff({"positions": {"BTC:20": old_p}, "pending": {}}, {"positions": {"BTC:20": new_p}, "pending": {}}, trades, 1.0)
    assert [e["type"] for e in ev] == ["CLOSED", "FILLED"]
    assert ev[0]["exit"] == 94.0 and ev[0]["r"] == -1.0


def test_loss_if_stopped_is_measured_from_entry():
    from trader import backtest as bt
    idx = pd.date_range("2024-01-01", periods=4, freq="4h", tz="UTC")
    df = pd.DataFrame({"open": [100, 100, 100, 100], "high": [100, 101, 99, 98], "low": [100, 99, 96, 96],
                       "close": [100, 100, 97, 97], "volume": 1.0}, index=idx)
    sig = pd.DataFrame({"entry": [1, 0, 0, 0], "exit_long": False, "exit_short": False, "stop_dist": 5.0,
                        "trail_dist": float("nan"), "target_dist": float("nan")}, index=idx)
    book = bt.Book(df, sig, bt.Costs(fee=0, slippage_bps=0, funding_8h=0), label="BTC:20")
    bt.run_portfolio([book], close_at_end=False)
    g = Engine._guidance(book, {}, 0)
    assert book.pos == 1 and book.mark == 97
    assert g["risk_to_stop"] == pytest.approx(book.qty * 5)      # entry 100 - stop 95, not mark 97 - stop 95


class _TrendMarket:
    """Synthetic trending 4h bars for all four markets, so the paper replay holds open trades."""
    source = "test"

    def __init__(self, now):
        import numpy as np
        idx = pd.date_range(pd.Timestamp("2025-03-01", tz="UTC"), now.floor("4h") - pd.Timedelta(hours=4), freq="4h")
        rng = np.random.default_rng(7)
        self._bars = {}
        for k, a in enumerate(("BTC", "ETH", "GOLD", "SILVER")):
            close = 100 * np.exp(np.cumsum(0.004 + 0.01 * rng.standard_normal(len(idx))) + k)
            self._bars[a] = pd.DataFrame({"open": close / 1.002, "high": close * 1.006, "low": close / 1.008,
                                          "close": close, "volume": 1.0}, index=idx)

    def all_bars(self):
        return self._bars

    def iv_multipliers(self):
        return {a: pd.Series(1.0, index=b.index) for a, b in self._bars.items()}


def test_fresh_start_clears_trades_orders_and_feed_without_close_alerts():
    now = pd.Timestamp.now(tz="UTC")
    eng = Engine(store=Store(tempfile.mktemp(suffix=".db")), market=_TrendMarket(now))
    eng.cycle()
    assert eng.state["positions"], "the long replay should be holding trades"
    eng.store.add_event({"ts": 1, "type": "ORDER", "asset": "BTC", "label": "BTC:20"})
    last_id = eng.store.events(1)[0]["id"]

    info = eng.fresh_start("boss", now=now)
    assert info["closed_positions"] > 0 and info["cleared_signals"] >= 1
    assert eng.store.events(50) == [] and eng.state == {}
    assert eng.paper_start() == now.floor("4h") - pd.Timedelta(hours=4)

    events = eng.cycle()
    assert eng.state["positions"] == {}                                 # nothing carried over
    assert all(e["type"] == "ORDER" for e in events)                   # no CLOSED alerts for the removed trades
    assert all(e["id"] > last_id for e in eng.store.events(50))         # ids keep rising for the phones
    assert eng.overview["paper_start"] == int(eng.paper_start().timestamp()) + 4 * 3600   # shown as the bar's close
    assert eng.overview["fresh_start"]["by"] == "boss"
    assert eng.performance["trades"] == 0
    assert eng.performance["equity_now"] == eng.performance["start_equity"]
    assert eng._hold_ref(), "typical holding times survive from the old history"


def test_store_survives_concurrent_reads_and_writes():
    import threading
    st = Store(tempfile.mktemp(suffix=".db"))
    errors = []

    def work(k):
        try:
            for i in range(200):
                st.put(f"k{k}", i)
                st.get(f"k{k}")
                st.events(5)
                if i % 20 == 0:
                    st.add_event({"ts": i, "type": "TEST", "asset": "BTC", "label": f"t{k}"})
        except Exception as e:                                   # sqlite3.InterfaceError before the fix
            errors.append(e)

    threads = [threading.Thread(target=work, args=(k,)) for k in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert errors == [] and len(st.events(500)) == 80


def test_model_sizer_scores_signals_within_bounds():
    from trader.live.sizing import Sizer
    sz = Sizer()
    assert sz.available, sz.error
    bars = _TrendMarket(pd.Timestamp.now(tz="UTC")).all_bars()
    scored = sz.scores(bars)
    assert len(scored) and scored.mult.between(0.5, 1.5).all()
    maps = Sizer.maps(scored)
    assert set(n for _, n in maps) <= {20, 35, 55, 75, 100}


def test_engine_runs_model_sizing_in_shadow_and_live():
    now = pd.Timestamp.now(tz="UTC")
    eng = Engine(store=Store(tempfile.mktemp(suffix=".db")), market=_TrendMarket(now))
    eng.cycle()
    assert eng.lab["mode"] == "shadow" and eng.lab["available"]
    assert eng.lab["since"] >= int(pd.Timestamp(eng.sizer.info["trained_through"]).timestamp())   # out of sample only
    plain_eq = eng.state["equity_paper"]
    eng.store.update_settings(sizing="live")
    eng.cycle()
    assert eng.lab["mode"] == "live"
    assert eng.state["equity_paper"] != plain_eq                       # live: the model-sized account drives signals
    eng.store.update_settings(sizing="shadow")
    eng.cycle()
    assert eng.state["equity_paper"] == plain_eq                       # and back: the live account is unchanged


def test_live_system_is_the_tested_system():
    """The live engine's specification must equal the configuration every report tested."""
    from trader.expand import BASE
    from trader.live.system import final_spec
    live = final_spec("standard", {})
    assert [p for p, _ in live.sleeves] == [p for p, _ in BASE.sleeves]
    assert [w for _, w in live.sleeves] == [w for _, w in BASE.sleeves]
    assert live.caps == BASE.caps and live.vol_target == BASE.vol_target
    assert live.maker_entries and BASE.maker_entries and live.assets == BASE.assets


def test_stop_step_cuts_stop_alerts_but_keeps_trades():
    from trader import backtest as bt
    from trader.live.system import STOP_STEP_R
    from trader.strategies import STRATEGIES
    df = _TrendMarket(pd.Timestamp.now(tz="UTC")).all_bars()["BTC"]
    sig = STRATEGIES["trend_breakout"].signals(df, {"n_entry": 20, "ema_filter": 200, "midline_stop": True, "atr_stop": 6.0})
    moves = {}
    for step in (0.0, STOP_STEP_R):
        b = bt.Book(df, sig, bt.Costs(), stop_step=step)
        acct = bt.Account(bt.Risk()); acct.books = [b]
        n, last = 0, None
        for i in range(len(df)):
            b.on_open(i, acct); b.on_bar(i, acct)
            if b.pos and last is not None and last[0] == b.i_entry and b.stop != last[1]:
                n += 1
            last = (b.i_entry, b.stop) if b.pos else None
        moves[step] = (n, len(acct.trades))
    assert moves[STOP_STEP_R][0] < 0.75 * moves[0.0][0]              # fewer stop changes to act on
    assert moves[STOP_STEP_R][1] > 0
