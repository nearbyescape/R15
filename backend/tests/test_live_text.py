"""The website benchmark and the Telegram /start text follow the strategies that are live."""
from types import SimpleNamespace

from app.core.catalog import BOOK_BENCHMARK, STRATEGIES, book_benchmark, live_codes
from app.telegram import formatting as fmt


def states(**modes):
    return {code: SimpleNamespace(mode=modes.get(code.split("-")[0], "shadow")) for code in STRATEGIES}


def test_benchmark_follows_live_strategies():
    assert live_codes(states(MLS="live")) == {"MLS-4H"}
    d_only = book_benchmark({"MLS-4H"})
    assert d_only == BOOK_BENCHMARK and d_only["strategies"] == ["MLS-4H"]
    assert (d_only["signals"], d_only["max_dd_at_half_pct_risk"]) == (554, 0.117)
    every = book_benchmark(live_codes(states(RGP="live", RSR="live", MLR="live", MLS="live")))
    assert (every["signals"], every["win_rate"], every["max_dd_at_half_pct_risk"]) == (4262, 0.843, 0.179)
    assert book_benchmark({"MLR-4H", "MLS-4H"})["signals"] == 2524
    assert book_benchmark(set())["signals"] == 4262  # nothing live: the full book
    # every combination of the four strategies has figures
    import itertools
    for k in range(1, 5):
        for combo in itertools.combinations(STRATEGIES, k):
            assert book_benchmark(set(combo))["strategies"] == list(combo)


def test_welcome_follows_live_strategies():
    d_only = fmt.welcome("KorouX", None, False, "", ["MLS-4H"])
    assert "swing signals" in d_only and "1.5R or more" in d_only and "TP1/TP2/TP3" not in d_only
    every = fmt.welcome("KorouX", None, False, "", list(STRATEGIES))
    assert "Regime Pullback (A), Sweep Reversal (B), ML-Ranked (C), ML Swing (D)" in every
    assert "A/B/C: three targets (TP1/TP2/TP3)" in every and "D: risks 1R to aim for 1.5R or more" in every
    abc = fmt.welcome("KorouX", None, False, "", ["RGP-4H", "RSR-4H", "MLR-4H"])
    assert "A/B/C: three targets" in abc and "trailing stop" not in abc
    assert "none right now" in fmt.welcome("KorouX", None, False, "", [])
