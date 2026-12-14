"""Static description of the four validated strategies (docs/crypto-signal-strategy-research.md).

Parameters are the centre of the out-of-sample plateau. Do not tune them live: any change must
go through the research harness first.
"""

from __future__ import annotations

from dataclasses import dataclass, field

INTERVAL = "4h"
BAR_SECONDS = 4 * 3600

# Exit plan for every strategy (research/tp_ladder.py): TP1 / TP2 / TP3 at 0.5 / 1.0 / 1.5 x ATR close
# 50% / 30% / 20% of the position; after TP1 the stop moves to the entry price. TP1 is the validated
# target, so the win rate is unchanged: a signal that reaches TP1 ends at or above break-even.
# Benchmarks below: research/results/tp_ladder_1h.md (out-of-sample 2022 → Oct 2026, 1h paths).
TARGETS_ATR = (0.5, 1.0, 1.5)
TARGET_SIZES = (0.5, 0.3, 0.2)


@dataclass(frozen=True)
class StrategySpec:
    code: str
    letter: str
    name: str
    kind: str
    priority: int                 # lower wins when two strategies fire on the same coin/candle
    tp_atr: float                 # TP1 (the validated target)
    sl_atr: float
    max_bars: int
    params: dict = field(default_factory=dict)
    targets_atr: tuple[float, ...] = TARGETS_ATR
    target_sizes: tuple[float, ...] = TARGET_SIZES
    breakeven: bool = True        # stop to entry after TP1
    summary: str = ""
    rules: str = ""
    basis: str = ""               # one line for the signal message: what the setup is built on
    benchmark: dict = field(default_factory=dict)  # out-of-sample backtest, 10 coins, net of costs, TP1/2/3 plan
    # health limits that differ from the settings' defaults (a low-win-rate strategy needs its own):
    # kill_win_rate, kill_profit_factor, watch_win_rate, watch_win_rate_critical, tested_win_rate (%)
    health: dict = field(default_factory=dict)

    @property
    def single_target(self) -> bool:
        return len(self.targets_atr) == 1


RGP = StrategySpec(
    code="RGP-4H", letter="A", name="Regime Pullback", kind="rules", priority=1,
    tp_atr=0.5, sl_atr=4.0, max_bars=48,
    params={"rsi_n": 2, "rsi_lo": 5, "trend_n": 200, "slope": 24},
    basis="RSI(2) washout · EMA200 trend · ATR14 · completed 4H candle",
    summary=("Fades a 2-period RSI washout only in the direction of a trend shared by the coin "
             "and BTC: forced selling inside a trend, not the start of a reversal."),
    rules=("LONG  if coin trend UP and BTC trend UP and RSI(2) < 5\n"
           "SHORT if coin trend DOWN and BTC trend DOWN and RSI(2) > 95\n"
           "trend UP = close > EMA200 and EMA200 rising over 24 candles (DOWN mirrored)\n"
           "TP1 / TP2 / TP3 at 0.5 / 1.0 / 1.5 x ATR(14), closing 50 / 30 / 20%\n"
           "SL 4.0 x ATR(14), moved to entry after TP1 · time stop 48 candles (8 days)"),
    benchmark={"period": "2022-01 → 2026-10", "signals": 1798, "win_rate": 0.905,
               "breakeven_win_rate": 0.884, "profit_factor": 1.26, "net_pct": 0.20,
               "avg_win_pct": 1.10, "avg_loss_pct": 8.37, "tp1_rate": 0.905, "tp2_rate": 0.429, "tp3_rate": 0.279},
)

RSR = StrategySpec(
    code="RSR-4H", letter="B", name="Sweep Reversal", kind="rules", priority=2,
    tp_atr=0.5, sl_atr=3.0, max_bars=24,
    params={"lookback": 24, "loc": 0.5, "trend_n": 200, "slope": 24},
    basis="Liquidity sweep · EMA200 trend · ATR14 · completed 4H candle",
    summary=("A liquidity sweep: price runs the 4-day low (triggering resting stops) and closes "
             "back above it, while the coin and BTC trend the same way."),
    rules=("LONG  if low < lowest low of prior 24 candles, close back above it,\n"
           "close in the upper half of the candle, coin and BTC trend UP\n"
           "SHORT mirrored on the 24-candle high, coin and BTC trend DOWN\n"
           "TP1 / TP2 / TP3 at 0.5 / 1.0 / 1.5 x ATR(14), closing 50 / 30 / 20%\n"
           "SL 3.0 x ATR(14), moved to entry after TP1 · time stop 24 candles (4 days)"),
    benchmark={"period": "2022-01 → 2026-10", "signals": 943, "win_rate": 0.883,
               "breakeven_win_rate": 0.835, "profit_factor": 1.49, "net_pct": 0.33,
               "avg_win_pct": 1.14, "avg_loss_pct": 5.78, "tp1_rate": 0.883, "tp2_rate": 0.444, "tp3_rate": 0.321},
)

MLR = StrategySpec(
    code="MLR-4H", letter="C", name="ML-Ranked", kind="model", priority=3,
    tp_atr=0.5, sl_atr=3.0, max_bars=24,
    params={"max_per_candle": 5},
    basis="LightGBM model · 48 features · ATR14 · completed 4H candle",
    summary=("A LightGBM model scores every coin, both directions, at every 4h close for the "
             "probability that a 0.5 ATR target is hit before a 3 ATR stop. Only its most "
             "confident calls (top 7% of its training-period scores) are published."),
    rules=("score = P(TP1 before SL within 24 candles | 48 features)\n"
           "signal if score >= model threshold (≈0.88–0.91), best 5 per candle\n"
           "TP1 / TP2 / TP3 at 0.5 / 1.0 / 1.5 x ATR(14), closing 50 / 30 / 20%\n"
           "SL 3.0 x ATR(14), moved to entry after TP1 · time stop 24 candles (4 days)\n"
           "retrained quarterly on an expanding window"),
    benchmark={"period": "2022-01 → 2026-10 (walk-forward)", "signals": 4168, "win_rate": 0.879,
               "breakeven_win_rate": 0.831, "profit_factor": 1.47, "net_pct": 0.38,
               "avg_win_pct": 1.34, "avg_loss_pct": 6.62, "tp1_rate": 0.879, "tp2_rate": 0.456, "tp3_rate": 0.305},
)

MLS = StrategySpec(
    code="MLS-4H", letter="D", name="ML Swing", kind="model", priority=4,
    tp_atr=12.0, sl_atr=2.0, max_bars=48,
    # c_agree: strategy C's model must score the same direction at least this high (the median C score
    # of D's candidates in 2022-23); max_same_direction: open D signals in one direction
    params={"max_per_candle": 5, "c_agree": 0.8628, "max_same_direction": 3,
            "trail_after_r": 1.0, "trail_lock_r": 0.1, "trail_atr": 2.0, "trail_step_r": 0.5},
    targets_atr=(12.0,), target_sizes=(1.0,), breakeven=False,
    basis="LightGBM swing model, confirmed by the C model · trailing stop · completed 4H candle",
    summary=("A second LightGBM model, trained for swings (3 ATR in favour before 2 ATR against), "
             "taken only when strategy C's model agrees on the direction. The stop is 2 ATR (1R); "
             "after a 4H close 1R in profit it moves past the entry and then trails 2 ATR behind the "
             "best 4H close, so winners run. About half the signals win."),
    rules=("score = P(+3 ATR before -2 ATR within 48 candles | 48 features), top 5%\n"
           "and the C model's score for the same direction >= 0.863\n"
           "best 5 per candle · at most 3 open D signals in one direction\n"
           "SL 2.0 x ATR(14) = 1R · after a 4H close at +1R: stop to entry + 0.1R,\n"
           "then trailed 2 ATR behind the best 4H close, in steps of 0.5R (never moved back)\n"
           "stretch target 6R · time stop 48 candles (8 days)"),
    benchmark={"period": "2022-01 → 2026-10 (walk-forward, published hours)", "signals": 554, "win_rate": 0.511,
               "breakeven_win_rate": 0.427, "profit_factor": 1.40, "net_pct": 0.97,
               "avg_win_pct": 6.58, "avg_loss_pct": 4.89, "reward_risk": 1.38,
               "cagr_at_half_pct_risk": 0.131, "max_dd_at_half_pct_risk": 0.117},
    # testing: worst 30-signal win rate 17%, lowest 150-signal profit factor 0.82 and win rate 43%
    health={"kill_win_rate": 0.40, "kill_profit_factor": 0.80, "watch_win_rate": 0.27,
            "watch_win_rate_critical": 0.16, "tested_win_rate": 17},
)

STRATEGIES: dict[str, StrategySpec] = {s.code: s for s in (RGP, RSR, MLR, MLS)}
MODEL_STRATEGIES = (MLR, MLS)
# The published channel (09:00-23:00 IST) for every set of live strategies: 2022-01 → 2026-10, 1h paths,
# 0.5% risk per signal, the other strategies running unpublished (shadow keeps their priority on a coin).
# reward_risk = average win ÷ average loss in R.
BOOK_PERIOD = "2022-01 → 2026-10 · published hours"
_BOOK_FIELDS = ("signals", "win_rate", "breakeven_win_rate", "profit_factor", "net_pct", "avg_win_pct",
                "avg_loss_pct", "reward_risk", "signals_per_day", "cagr_at_half_pct_risk", "max_dd_at_half_pct_risk")
_BOOK_ROWS = {  # live letters: the fields above
    "A": (1172, 0.897, 0.88, 1.18, 0.15, 1.08, 7.99, 0.12, 0.67, 0.002, 0.09),
    "B": (566, 0.873, 0.835, 1.36, 0.26, 1.12, 5.68, 0.16, 0.32, 0.006, 0.067),
    "C": (1970, 0.895, 0.832, 1.72, 0.52, 1.4, 6.94, 0.18, 1.13, 0.103, 0.066),
    "D": (554, 0.511, 0.427, 1.4, 0.97, 6.58, 4.89, 1.38, 0.32, 0.129, 0.117),
    "AB": (1738, 0.889, 0.867, 1.23, 0.18, 1.1, 7.13, 0.13, 0.99, 0.008, 0.136),
    "AC": (3142, 0.896, 0.851, 1.5, 0.38, 1.28, 7.33, 0.15, 1.79, 0.105, 0.065),
    "AD": (1726, 0.773, 0.722, 1.31, 0.41, 2.25, 5.85, 0.39, 0.99, 0.131, 0.149),
    "BC": (2536, 0.89, 0.832, 1.64, 0.46, 1.34, 6.61, 0.17, 1.45, 0.109, 0.073),
    "BD": (1120, 0.694, 0.619, 1.39, 0.61, 3.11, 5.06, 0.6, 0.64, 0.136, 0.162),
    "CD": (2524, 0.811, 0.732, 1.57, 0.62, 2.12, 5.78, 0.34, 1.44, 0.245, 0.102),
    "ABC": (3708, 0.892, 0.848, 1.48, 0.36, 1.26, 7.03, 0.15, 2.12, 0.111, 0.085),
    "ABD": (2292, 0.798, 0.75, 1.32, 0.37, 1.95, 5.82, 0.33, 1.31, 0.138, 0.193),
    "ACD": (3696, 0.838, 0.779, 1.47, 0.47, 1.77, 6.23, 0.27, 2.11, 0.248, 0.135),
    "BCD": (3090, 0.822, 0.75, 1.54, 0.55, 1.92, 5.76, 0.31, 1.76, 0.252, 0.148),
    "ABCD": (4262, 0.843, 0.786, 1.46, 0.44, 1.68, 6.17, 0.25, 2.43, 0.255, 0.179),
}
_BOOKS: dict[frozenset, dict] = {
    frozenset(c for c in STRATEGIES if STRATEGIES[c].letter in k): dict(zip(_BOOK_FIELDS, v, strict=True))
    for k, v in _BOOK_ROWS.items()
}


def live_codes(states: dict, defaults: dict[str, str] | None = None) -> set[str]:
    """Strategies set to publish (mode live) in the admin console; a kill-switch pause is temporary.
    Before the engine has stored any modes, `defaults` (STRATEGY_MODES) decide."""
    if not states and defaults:
        return {code for code, mode in defaults.items() if mode == "live" and code in STRATEGIES}
    return {code for code, st in states.items() if getattr(st, "mode", None) == "live"}


def book_benchmark(live) -> dict:
    """Backtest of the published channel for the strategies in `live` (all four when none is live)."""
    key = frozenset(c for c in live if c in STRATEGIES) or frozenset(STRATEGIES)
    return {"period": BOOK_PERIOD, "strategies": [c for c in STRATEGIES if c in key], **_BOOKS[key]}


BOOK_BENCHMARK = book_benchmark({MLS.code})  # as shipped: D live, A, B, C in shadow
