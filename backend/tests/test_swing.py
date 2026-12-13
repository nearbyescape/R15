"""Strategy D (MLS-4H, ML Swing): C-confirmed selection, direction cap, trailing stop, health, messages."""

from datetime import timedelta
from types import SimpleNamespace

import numpy as np
import pandas as pd

from app.config import Settings
from app.core.catalog import MLR, MLS, RGP, STRATEGIES
from app.core.evaluate import CoinSeries, select_candidates
from app.core.lifecycle import Bar, Costs, pnl, step
from app.core.replay import new_trade
from app.core.risk import at_risk
from app.engine.killswitch import kill_limits
from app.engine.runner import stop_move_due
from app.telegram import formatting as fmt

from .test_telegram import STYLE, signal

T = pd.Timestamp("2026-10-18 08:00", tz="UTC")
AGREE = MLS.params["c_agree"]


def model(threshold, tp=0.5, sl=3.0, bars=24, n=5):
    return SimpleNamespace(threshold=threshold, max_per_candle=n, tp_atr=tp, sl_atr=sl, max_bars=bars)


C_MODEL, D_MODEL = model(0.9), model(0.5, 3.0, 2.0, 48)


def rows(*symbols, rgp=()):
    return {s: (CoinSeries(ts=pd.Series([T]), close=np.array([100.0]), atr=np.array([2.0]),
                           coin_trend=np.array([1]), btc_trend=np.array([1]),
                           sides={RGP.code: np.array([1 if s in rgp else 0]), "RSR-4H": np.array([0])}), 0)
            for s in symbols}


def pick(r, c_scores, d_scores, enabled=None, open_pos=(), swing_open=None, swing=D_MODEL):
    return select_candidates(T, r, c_scores, list(r), set(open_pos), enabled or set(STRATEGIES), C_MODEL,
                             swing, d_scores, swing_open)


def test_swing_needs_its_threshold_and_c_agreement_after_the_other_strategies():
    r = rows("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", rgp=("BTCUSDT",))
    c_scores = [("ETHUSDT", 1, 0.95), ("SOLUSDT", -1, AGREE + 0.01), ("XRPUSDT", 1, AGREE - 0.01),
                ("ADAUSDT", 1, 0.89)]
    d_scores = [("BTCUSDT", 1, 0.60), ("ETHUSDT", -1, 0.70), ("SOLUSDT", -1, 0.55), ("SOLUSDT", 1, 0.52),
                ("XRPUSDT", 1, 0.58), ("ADAUSDT", 1, 0.45)]
    got = {(c.strategy, c.symbol, c.side) for c in pick(r, c_scores, d_scores)}
    # BTC taken by A, ETH by C; SOL short (C agrees); XRP: C below the agreement level; ADA: D below threshold
    assert got == {("RGP-4H", "BTCUSDT", 1), ("MLR-4H", "ETHUSDT", 1), ("MLS-4H", "SOLUSDT", -1)}
    d = next(c for c in pick(r, c_scores, d_scores) if c.strategy == MLS.code)
    assert (d.tp_atr, d.sl_atr, d.max_bars, d.model_prob) == (MLS.tp_atr, 2.0, 48, 0.55)
    # D off, without its model, or with its coin open: nothing from D
    assert all(c.strategy != MLS.code for c in pick(r, c_scores, d_scores, enabled={RGP.code, MLR.code}))
    assert all(c.strategy != MLS.code for c in pick(r, c_scores, d_scores, swing=None))
    assert all(c.strategy != MLS.code for c in pick(r, c_scores, d_scores, open_pos={(MLS.code, "SOLUSDT")}))
    # C off still confirms D (its model is scored for D)
    assert ("MLS-4H", "SOLUSDT", -1) in {(c.strategy, c.symbol, c.side)
                                         for c in pick(r, c_scores, d_scores, enabled={MLS.code})}


def test_swing_holds_at_most_three_per_direction():
    syms = ["S1", "S2", "S3", "S4", "S5"]
    r = rows(*syms)
    c_scores = [(s, 1, 0.95) for s in syms] + [(s, -1, 0.95) for s in syms]
    d_scores = [(s, 1, 0.6 + i / 100) for i, s in enumerate(syms)]
    longs = [c for c in pick(r, [], d_scores, enabled={MLS.code}) if c.strategy == MLS.code]
    assert longs == []  # no C scores at all: no confirmation
    longs = [c.symbol for c in pick(r, c_scores, d_scores, enabled={MLS.code})]
    assert longs == ["S5", "S4", "S3"]  # most confident first, three at most
    assert [c.symbol for c in pick(r, c_scores, d_scores, enabled={MLS.code}, swing_open={1: 2, -1: 0})] == ["S5"]
    shorts = [(s, -1, 0.6) for s in syms[:2]]
    assert len(pick(r, c_scores, shorts, enabled={MLS.code}, swing_open={1: 3, -1: 0})) == 2


def _trade(side=1):
    c = pick(rows("SOLUSDT"), [("SOLUSDT", side, 0.95)], [("SOLUSDT", side, 0.6)], enabled={MLS.code})[0]
    return new_trade(c, 100.0, (T + pd.Timedelta(hours=4)).to_pydatetime())


def bars(start, prices):
    """1h bars from (open, high, low, close) tuples."""
    return [Bar(start + timedelta(hours=i), start + timedelta(hours=i + 1), *p) for i, p in enumerate(prices)]


def test_trailing_stop_locks_then_follows_4h_closes():
    st = _trade()
    assert st.stop_loss == 96.0 and st.targets == (124.0,) and not st.breakeven  # 1R = 2 ATR = 4, stretch 6R
    t0 = st.entry_at
    # first 4H: a 1h close above +1R inside the candle does not count; the 4H close (104.5) does
    step_all = lambda bs: [step(st, b) for b in bs]  # noqa: E731
    step_all(bars(t0, [(100, 101, 99, 100.5), (100.5, 105, 100, 104.8), (104.8, 105, 103, 103.5),
                       (103.5, 105, 103, 104.5)]))
    assert st.trail.on and st.stop_loss == 100.4  # entry + 0.1R (104.5 - 2 ATR is under 0.5R further)
    # next 4H closes at 110: stop 2 ATR (4) behind -> 106
    step_all(bars(t0 + timedelta(hours=4), [(104.5, 108, 104, 107), (107, 111, 106, 110), (110, 111, 109, 110),
                                            (110, 110.5, 109, 110)]))
    assert st.stop_loss == 106.0 and st.trail.best == 110
    # a lower 4H close never moves it back
    step_all(bars(t0 + timedelta(hours=8), [(110, 110, 107, 108)] + [(108, 109, 107, 108)] * 3))
    assert st.stop_loss == 106.0
    # then the trailed stop is hit
    assert step(st, Bar(t0 + timedelta(hours=12), t0 + timedelta(hours=13), 108, 108, 105, 105.5))
    assert st.exit_reason == "TRAIL" and st.exit_price == 106.0
    assert round(pnl(st, Costs(0, 0, 0))["r"], 2) == 1.5


def test_short_trail_and_plain_stop():
    st = _trade(side=-1)
    assert st.stop_loss == 104.0 and st.trail.trigger == 96.0
    assert step(st, Bar(st.entry_at, st.entry_at + timedelta(hours=1), 100, 104.5, 99, 104))
    assert st.exit_reason == "SL"  # before the trail starts it is an ordinary stop


def test_trail_moves_in_steps_and_every_move_is_posted():
    st = _trade()
    assert st.trail.step == 2.0  # 0.5R
    st.trail.on, st.stop_loss = True, 100.4
    assert stop_move_due(st)            # nothing posted yet
    st.trail.sent = 100.4
    assert not stop_move_due(st)        # members hold the recorded stop
    st.trail.best = 105.0
    st.stop_loss = 101.0                # any recorded change must be posted
    assert stop_move_due(st)


def test_stop_announcements_and_open_risk():
    open_sig = SimpleNamespace(status="ACTIVE", side=1, entry_price=100.0, stop_current=96.0, targets_hit=0,
                               breakeven=False)
    assert at_risk(open_sig)
    open_sig.stop_current = 100.4
    assert not at_risk(open_sig)   # trailed past the entry: it can no longer lose


def test_health_limits_per_strategy():
    s = Settings(environment="test")
    assert kill_limits("RGP-4H", s) == (s.kill_switch_min_win_rate, s.kill_switch_min_profit_factor)
    assert kill_limits("MLS-4H", s) == (0.40, 0.80)  # a ~50% strategy must not be paused for its win rate


def test_swing_messages():
    trail = {"dist": 4.0, "trigger": 104.0, "lock": 100.4, "best": None, "on": False, "sent": None}
    sig = signal(strategy="MLS-4H", uid="MLS-4H:SOLUSDT:x", entry_price=100.0, take_profit=124.0, stop_loss=96.0,
                 targets=[[124.0, 1.0]], breakeven=False, tp_atr=12.0, sl_atr=2.0, max_bars=48, model_prob=0.553,
                 trail=trail, stop_current=96.0)
    text = fmt.new_signal(sig, STYLE)
    assert "ML Swing · Swing score 55% (top 5%) · confirmed by C" in text
    assert "Stretch target (6R): 124" in text and "Trailing stop: after a 4H close at 104" in text
    assert "Reward : risk" not in text and "TP2" not in text
    sig.stop_current = 102.0
    assert "🔒 Stop to profit · SOLUSDT LONG\nMove stop to 102" in fmt.stop_update(sig, first=True)
    assert "(+0.5R)" in fmt.stop_update(sig, first=True)
    sig.status, sig.exit_reason, sig.exit_price, sig.pnl_net = "CLOSED", "TRAIL", 106.0, 0.06
    sig.exit_at = sig.entry_at + timedelta(days=2)
    assert fmt.close_signal(sig).startswith("🔒 Trailing stop hit · SOLUSDT LONG · 106")


def test_carried_swing_signal_keeps_its_trail():
    from app.engine.carry import _trail
    night = SimpleNamespace(trail={"dist": 4.0}, strategy=MLS.code, side=1, atr=2.0, stop_loss=96.0)
    t = _trail(night, 98.0)  # morning entry 98, night stop 96: 1R = 2
    assert (t["dist"], t["trigger"], t["lock"], t["step"], t["on"]) == (4.0, 100.0, 98.2, 1.0, False)
    assert _trail(SimpleNamespace(trail=None, strategy="RGP-4H"), 98.0) is None
