"""Strategy D (MLS-4H, ML Swing 1:1.5): selection next to C, its own health limits, its message."""

from types import SimpleNamespace

import numpy as np
import pandas as pd

from app.config import Settings
from app.core.catalog import MLR, MLS, RGP, STRATEGIES
from app.core.evaluate import CoinSeries, select_candidates
from app.core.replay import new_trade
from app.engine.killswitch import kill_limits
from app.telegram import formatting as fmt

from .test_telegram import STYLE, signal

T = pd.Timestamp("2026-10-18 08:00", tz="UTC")


def model(threshold, tp, sl, bars, n=5):
    return SimpleNamespace(threshold=threshold, max_per_candle=n, tp_atr=tp, sl_atr=sl, max_bars=bars)


def rows(*symbols, rgp=()):
    out = {}
    for s in symbols:
        out[s] = (CoinSeries(ts=pd.Series([T]), close=np.array([100.0]), atr=np.array([2.0]),
                             coin_trend=np.array([1]), btc_trend=np.array([1]),
                             sides={RGP.code: np.array([1 if s in rgp else 0]), "RSR-4H": np.array([0])}), 0)
    return out


def test_swing_picks_above_its_threshold_after_the_other_strategies():
    r = rows("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", rgp=("BTCUSDT",))
    c_scores = [("ETHUSDT", 1, 0.95)]
    d_scores = [("BTCUSDT", 1, 0.60), ("ETHUSDT", -1, 0.70), ("SOLUSDT", -1, 0.55), ("SOLUSDT", 1, 0.52),
                ("XRPUSDT", 1, 0.40)]
    out = select_candidates(T, r, c_scores, list(r), set(), set(STRATEGIES), model(0.9, 0.5, 3.0, 24),
                            model(0.5, 3.0, 2.0, 48), d_scores)
    got = {(c.strategy, c.symbol, c.side) for c in out}
    # BTC taken by A, ETH by C; SOL short (the more confident side); XRP below the threshold
    assert got == {("RGP-4H", "BTCUSDT", 1), ("MLR-4H", "ETHUSDT", 1), ("MLS-4H", "SOLUSDT", -1)}
    d = next(c for c in out if c.strategy == MLS.code)
    assert (d.tp_atr, d.sl_atr, d.max_bars, d.model_prob) == (3.0, 2.0, 48, 0.55)
    # D off or without its model: nothing from D
    c_model, d_model = model(0.9, 0.5, 3.0, 24), model(0.5, 3.0, 2.0, 48)
    assert all(c.strategy != MLS.code for c in select_candidates(
        T, r, c_scores, list(r), set(), {RGP.code, MLR.code}, c_model, d_model, d_scores))
    assert all(c.strategy != MLS.code for c in select_candidates(
        T, r, c_scores, list(r), set(), set(STRATEGIES), model(0.9, 0.5, 3.0, 24), None, d_scores))
    # one open D position per coin
    assert all(c.symbol != "SOLUSDT" or c.strategy != MLS.code for c in select_candidates(
        T, r, c_scores, list(r), {(MLS.code, "SOLUSDT")}, set(STRATEGIES), None, model(0.5, 3.0, 2.0, 48), d_scores))


def test_swing_trade_is_one_target_at_1_5r_without_breakeven():
    r = rows("SOLUSDT")
    c = select_candidates(T, r, [], ["SOLUSDT"], set(), {MLS.code}, None, model(0.5, 3.0, 2.0, 48),
                          [("SOLUSDT", 1, 0.6)])[0]
    st = new_trade(c, 100.0, T + pd.Timedelta(hours=4))
    assert st.targets == (106.0,) and st.sizes == (1.0,) and st.stop_loss == 96.0 and not st.breakeven
    assert (st.targets[0] - 100) / (100 - st.stop_loss) == 1.5
    assert st.expires_at == T + pd.Timedelta(hours=4 + 4 * 48)


def test_health_limits_per_strategy():
    s = Settings(environment="test")
    assert kill_limits("RGP-4H", s) == (s.kill_switch_min_win_rate, s.kill_switch_min_profit_factor)
    assert kill_limits("MLS-4H", s) == (0.30, 0.70)  # a 46% strategy must not be paused for its win rate


def test_swing_signal_message():
    sig = signal(strategy="MLS-4H", uid="MLS-4H:SOLUSDT:x", entry_price=100.0, take_profit=106.0, stop_loss=96.0,
                 targets=[[106.0, 1.0]], breakeven=False, tp_atr=3.0, sl_atr=2.0, max_bars=48, model_prob=0.553)
    text = fmt.new_signal(sig, STYLE)
    assert "ML Swing 1:1.5 · Swing score 55% (top 5%)" in text
    assert "Take profit: 106" in text and "Reward : risk = 1.5 : 1" in text and "TP2" not in text
