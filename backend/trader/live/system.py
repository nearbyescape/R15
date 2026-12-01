"""The production trading system: one place that defines what the live engine trades."""
from __future__ import annotations

from dataclasses import replace

from trader.search import CORE4, Spec

PRODUCT_NAME = "KorouX"
ASSETS = CORE4                                    # BTC, ETH, GOLD, SILVER
SYMBOLS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "GOLD": "XAUUSDT", "SILVER": "XAGUSDT"}
DISPLAY = {"BTC": "Bitcoin", "ETH": "Ethereum", "GOLD": "Gold", "SILVER": "Silver"}
LOOKBACKS = (20, 35, 55, 75, 100)
TIMEFRAME = "4h"
BAR_HOURS = 4
RISK_LEVELS = {"standard": 0.01, "growth": 0.015, "aggressive": 0.02}
PAPER_START = "2025-06-01"
STOP_STEP_R = 0.25       # stops move in >= 0.25R steps (manual trading); tested: same results, ~10 stop alerts a week
# Expected ranges for the live account (from the tested system, Jan 2024 - Nov 2026, Standard risk); see promise.py                        # paper-account history (gives the vol target its warm-up)


def final_spec(risk_level: str = "standard", asset_size: dict | None = None) -> Spec:
    """5-level 4h Donchian ensemble, 200-EMA filter, midline ratchet stop, implied-vol sizing,
    10% portfolio vol target, limit-order entries. See reports/moretrades-*.md."""
    rp = RISK_LEVELS[risk_level]
    sleeves = [({"n_entry": n, "ema_filter": 200, "midline_stop": True, "atr_stop": 6.0}, 1 / len(LOOKBACKS))
               for n in LOOKBACKS]
    return replace(Spec("FINAL", ASSETS, sleeves=sleeves, vol_target=0.10, maker_entries=True,
                        real_funding=False, asset_size=asset_size or {}),
                   caps=dict(max_open_risk=0.06 * rp / 0.01, max_group_risk=0.03 * rp / 0.01,
                             max_total_leverage=3.0, risk_per_trade=rp))
