import tempfile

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
