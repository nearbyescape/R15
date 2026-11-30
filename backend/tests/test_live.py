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
