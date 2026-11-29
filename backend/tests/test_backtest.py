import numpy as np
import pandas as pd
import pytest

from trader import backtest as bt
from trader.strategies import STRATEGIES

NO_COST = bt.Costs(fee=0.0, slippage_bps=0.0, funding_8h=0.0)


def bars(rows):
    idx = pd.date_range("2024-01-01", periods=len(rows), freq="1h", tz="UTC")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx).assign(volume=1.0)


def signals(df, entries, stop=5.0, target=np.nan, trail=np.nan, exit_long=None):
    n = len(df)
    return pd.DataFrame({
        "entry": entries,
        "exit_long": exit_long or [False] * n,
        "exit_short": [False] * n,
        "stop_dist": [stop] * n,
        "trail_dist": [trail] * n,
        "target_dist": [target] * n,
    }, index=df.index)


def test_fills_at_next_open_and_sizes_by_risk():
    df = bars([(100, 101, 99, 100), (102, 103, 101, 102), (102, 110, 101, 109)])
    res = bt.run(df, signals(df, [1, 0, 0]), NO_COST)
    tr = res.trades.iloc[0]
    assert tr.entry == 102                       # next bar's open, not the signal bar's close
    assert tr.qty == pytest.approx(10_000 * 0.01 / 5)  # 1% risk / 5 stop distance = 20
    assert tr.reason == "end_of_data"
    assert res.equity.iloc[-1] == pytest.approx(10_000 + 20 * (109 - 102))


def test_stop_loses_exactly_one_r_without_costs():
    df = bars([(100, 100, 100, 100), (100, 101, 99, 100), (100, 100, 94, 95)])
    tr = bt.run(df, signals(df, [1, 0, 0]), NO_COST).trades.iloc[0]
    assert tr.reason == "stop" and tr.exit == 95
    assert tr.r_multiple == pytest.approx(-1.0)


def test_gap_through_stop_fills_at_open():
    df = bars([(100, 100, 100, 100), (100, 101, 99, 100), (90, 91, 88, 89)])
    tr = bt.run(df, signals(df, [1, 0, 0]), NO_COST).trades.iloc[0]
    assert tr.exit == 90 and tr.r_multiple == pytest.approx(-2.0)


def test_stop_wins_when_stop_and_target_touch_same_bar():
    df = bars([(100, 100, 100, 100), (100, 100, 100, 100), (100, 120, 80, 100)])
    tr = bt.run(df, signals(df, [1, 0, 0], target=10.0), NO_COST).trades.iloc[0]
    assert tr.reason == "stop"


def test_fees_and_slippage_are_charged_both_sides():
    df = bars([(100, 100, 100, 100)] * 4)
    costs = bt.Costs(fee=0.001, slippage_bps=10, funding_8h=0.0)
    tr = bt.run(df, signals(df, [1, 0, 0, 0], exit_long=[False, True, False, False]), costs).trades.iloc[0]
    assert tr.entry == pytest.approx(100.1) and tr.exit == pytest.approx(99.9)
    assert tr.pnl < 0 and tr.fees == pytest.approx(tr.qty * (100.1 + 99.9) * 0.001)


def test_leverage_cap_limits_position():
    df = bars([(100, 100, 100, 100)] * 3)
    tr = bt.run(df, signals(df, [1, 0, 0], stop=0.01), NO_COST, bt.Risk(max_leverage=2)).trades.iloc[0]
    assert tr.qty * tr.entry == pytest.approx(20_000)


def test_skips_trades_where_costs_dwarf_the_stop():
    df = bars([(100, 100, 100, 100)] * 3)
    costs = bt.Costs(fee=0.0005, slippage_bps=1, funding_8h=0.0)  # round trip 0.12 per 100
    assert bt.run(df, signals(df, [1, 0, 0], stop=0.2), costs).trades.empty
    assert len(bt.run(df, signals(df, [1, 0, 0], stop=1.0), costs).trades) == 1


def test_trailing_stop_ratchets_up_only():
    df = bars([(100, 100, 100, 100), (100, 101, 99, 100), (100, 120, 100, 119), (119, 119, 109, 110)])
    tr = bt.run(df, signals(df, [1, 0, 0, 0], stop=5.0, trail=5.0), NO_COST).trades.iloc[0]
    assert tr.reason == "stop" and tr.exit == pytest.approx(115)


@pytest.mark.parametrize("name", list(STRATEGIES))
def test_strategies_have_no_lookahead(name):
    rng = np.random.default_rng(0)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 1500)))
    df = bars([(c, c * 1.005, c * 0.995, c) for c in close])
    strat = STRATEGIES[name]
    full = strat.signals(df)
    cut = 1200
    altered = df.copy()
    altered.iloc[cut:] *= 1.5                    # change the future...
    part = strat.signals(altered)
    pd.testing.assert_frame_equal(full.iloc[:cut], part.iloc[:cut])  # ...past signals unchanged


# ---------- portfolio engine ----------

def _rand_df(seed, n=600):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    return bars([(c, c * 1.006, c * 0.994, c) for c in close])


def test_single_book_portfolio_matches_single_run():
    df = _rand_df(1)
    strat = STRATEGIES["trend_breakout"]
    sig = strat.signals(df, {"n_entry": 20, "ema_filter": 50})
    costs = bt.Costs(slippage_bps=2)
    a = bt.run(df, sig, costs)
    b = bt.run_portfolio([bt.Book(df, sig, costs)])
    pd.testing.assert_series_equal(a.equity, b.equity)
    assert len(a.trades) == len(b.trades) > 0


def test_open_risk_cap_blocks_extra_positions():
    df = bars([(100, 100, 100, 100)] * 4)
    sig = signals(df, [1, 0, 0, 0])
    books = [bt.Book(df, sig, NO_COST, label=f"b{k}") for k in range(3)]
    res = bt.run_portfolio(books, bt.Risk(max_open_risk=0.02))   # room for two 1% trades
    assert len(res.trades) == 2


def test_group_cap_applies_per_group_only():
    df = bars([(100, 100, 100, 100)] * 4)
    sig = signals(df, [1, 0, 0, 0])
    books = [bt.Book(df, sig, NO_COST, group="crypto"), bt.Book(df, sig, NO_COST, group="crypto"),
             bt.Book(df, sig, NO_COST, group="metals")]
    res = bt.run_portfolio(books, bt.Risk(max_group_risk=0.01))
    assert len(res.trades) == 2                                   # one crypto + one metals


def test_weight_scales_position_size():
    df = bars([(100, 100, 100, 100)] * 3)
    sig = signals(df, [1, 0, 0])
    res = bt.run_portfolio([bt.Book(df, sig, NO_COST, weight=1 / 3)])
    assert res.trades.qty.iloc[0] == pytest.approx(10_000 * 0.01 / 3 / 5)


def test_cme_session_mask():
    from trader.data import cme_open
    idx = pd.DatetimeIndex(["2026-11-27 20:00", "2026-11-27 21:00", "2026-11-28 12:00",
                            "2026-11-29 22:00", "2026-11-29 23:00", "2026-11-30 10:00"], tz="UTC")
    assert list(cme_open(idx)) == [True, False, False, False, True, True]  # Fri, Fri close, Sat, Sun, Sun open, Mon


def test_real_funding_long_pays_short_receives():
    df = bars([(100, 100, 100, 100)] * 4)
    funding = pd.Series([0.001] * 4, index=df.index)                # 0.1% settled every bar
    for side, sign in ((1, -1), (-1, 1)):
        res = bt.run_portfolio([bt.Book(df, signals(df, [side, 0, 0, 0]), NO_COST, funding=funding)])
        tr = res.trades.iloc[0]
        assert np.sign(-tr.funding) == sign and tr.pnl == pytest.approx(-tr.funding)


def test_deflated_sharpe_penalises_many_trials():
    from trader.metrics import deflated_sharpe
    rng = np.random.default_rng(3)
    r = pd.Series(rng.normal(0.0005, 0.01, 900))
    few = deflated_sharpe(r, [0.8, 0.9])["dsr_probability"]
    many = deflated_sharpe(r, list(rng.normal(0.5, 0.4, 200)))["dsr_probability"]
    assert many < few


def test_vol_target_multiplier_clips_and_scales():
    acct = bt.Account(bt.Risk(vol_target=0.10))
    days = pd.date_range("2024-01-01", periods=70, freq="1D", tz="UTC")
    eq = 10_000.0
    for k, d in enumerate(days):                       # +-5% daily swings = very high volatility
        eq *= 1.05 if k % 2 else 0.95
        acct.snapshot(d, eq)
    assert acct.risk_multiplier() == pytest.approx(0.5)  # clipped at the minimum
    calm = bt.Account(bt.Risk(vol_target=0.10))
    for k, d in enumerate(days):                       # tiny swings = low volatility
        calm.snapshot(d, 10_000 * (1.0005 if k % 2 else 1.0))
    assert calm.risk_multiplier() == pytest.approx(2.0)  # clipped at the maximum


def test_delay_shifts_signals_one_bar():
    from trader.search import Spec, _signals
    df = _rand_df(5, 400)
    base = _signals(Spec("a", ["BTC"], real_funding=False), "BTC",
                    {"n_entry": 20, "ema_filter": 50, "atr_stop": 3.0}, df)
    late = _signals(Spec("b", ["BTC"], real_funding=False, delay_bars=1), "BTC",
                    {"n_entry": 20, "ema_filter": 50, "atr_stop": 3.0}, df)
    assert (late.entry.iloc[1:].to_numpy() == base.entry.iloc[:-1].to_numpy()).all()


def test_daily_sleeve_executes_next_open_no_lookahead():
    from trader import sleeves
    idx = pd.date_range("2024-01-01", periods=6, freq="1D", tz="UTC")
    df = pd.DataFrame({"open": [100, 100, 110, 121, 121, 121], "high": 130, "low": 90,
                       "close": [100, 110, 121, 121, 121, 121], "volume": 1.0}, index=idx)
    sig = pd.Series([0, 1, 0, 0, 0, 0], index=idx, dtype=float)   # decided at day-1 close
    sleeves.SLIP["TEST"] = 0.0
    orig = sleeves.daily_funding_long, sleeves.daily_funding_short
    sleeves.daily_funding_long = sleeves.daily_funding_short = lambda a, i: pd.Series(0.0, index=i)
    try:
        r = sleeves.run_daily("TEST", sig, df)
    finally:
        sleeves.daily_funding_long, sleeves.daily_funding_short = orig
    # held on day 2 only: earns open(day2)->open(day3) = 110 -> 121, not the day-1 close move
    assert r.iloc[1] == 0.0
    assert r.iloc[2] == pytest.approx(0.10 - 0.0005)
    assert r.iloc[3] == pytest.approx(-0.0005)                       # exit cost


def test_size_multiplier_scales_and_skips():
    df = bars([(100, 100, 100, 100)] * 3)
    sig = signals(df, [1, 0, 0])
    half = bt.run_portfolio([bt.Book(df, sig.assign(size=0.5), NO_COST)]).trades
    assert half.qty.iloc[0] == pytest.approx(10_000 * 0.01 / 5 * 0.5)
    assert bt.run_portfolio([bt.Book(df, sig.assign(size=0.0), NO_COST)]).trades.empty


def test_stop_level_ratchets_and_never_loosens():
    df = bars([(100, 100, 100, 100), (100, 101, 99, 100), (100, 110, 100, 109),
               (109, 109, 103, 104), (104, 104, 104, 104)])
    sig = signals(df, [1, 0, 0, 0, 0], stop=5.0)
    sig["stop_level"] = [95.0, 95.0, 104.5, 90.0, 90.0]   # midline jumps up, then (wrongly) drops
    tr = bt.run_portfolio([bt.Book(df, sig, NO_COST)]).trades.iloc[0]
    assert tr.reason == "stop" and tr.exit == pytest.approx(104.5)   # ratcheted level held


def test_maker_entry_fee_and_no_entry_slippage():
    df = bars([(100, 100, 100, 100)] * 4)
    costs = bt.Costs(fee=0.0005, slippage_bps=10, funding_8h=0.0, entry_fee=0.0002, entry_slippage_bps=0.0)
    sig = signals(df, [1, 0, 0, 0], exit_long=[False, True, False, False])
    tr = bt.run(df, sig, costs).trades.iloc[0]
    assert tr.entry == pytest.approx(100.0) and tr.exit == pytest.approx(99.9)
    assert tr.fees == pytest.approx(tr.qty * (100.0 * 0.0002 + 99.9 * 0.0005))
