# More trades, more profit (2026-11-29)

Three pre-registered ideas for adding trades without giving up profit. Rule: profitable after costs in 2020-23
and Jan 2024-May 2026 (where data exists) and better in both. The Jun-Nov 2026 holdout was already opened once,
so it is reported but not used to decide.

## I1: finer trend ensemble (5 breakout levels 20/35/55/75/100 at 1/5 size instead of 3 at 1/3)
| system | period | Sharpe | CAGR % | max DD % | trades/mo |
|---|---|---|---|---|---|
| FINAL, base risk 1.0% | 2020-23 (BTC+ETH) | 1.45 | 25.45 | -15.27 | 16.76 |
| FINAL, base risk 1.0% | Jan 2024-May 2026 | 1.12 | 15.96 | -11.53 | 28.89 |
| FINAL, base risk 1.0% | Jun-Nov 2026 (holdout, seen) | 1.99 | 36.68 | -7.20 | 28.28 |
| I1 finer ensemble (20/35/55/75/100) | 2020-23 (BTC+ETH) | 1.35 | 23.01 | -15.23 | 26.54 |
| I1 finer ensemble (20/35/55/75/100) | Jan 2024-May 2026 | 1.24 | 18.09 | -11.47 | 45.85 |
| I1 finer ensemble (20/35/55/75/100) | Jun-Nov 2026 (holdout, seen) | 1.96 | 38.15 | -7.25 | 44.44 |

### Year by year in the recent regime
| period | 3-level return % | 3-level trades | 5-level return % | 5-level trades | 3-level Sharpe | 5-level Sharpe |
|---|---|---|---|---|---|---|
| 2024 | 19.81 | 278 | 24.45 | 443 | 1.35 | 1.56 |
| 2025 | 20.02 | 383 | 20.45 | 610 | 1.37 | 1.40 |
| 2026 to May | 4.62 | 175 | 5.26 | 274 | 0.72 | 0.80 |
| Jun-Nov 2026 (holdout, seen) | 16.74 | 168 | 17.36 | 264 | 1.99 | 1.96 |

**Verdict:** about 60% more trades, and higher return and equal-or-better Sharpe in every recent period at the same
drawdown. It is slightly weaker in 2020-23 (Sharpe 1.45 -> 1.35), so it fails the strict two-period rule.
**Adopted on the user's stated priority on recent years.**

## I2 / I3: intraday session effects with limit orders (maker fee both sides)
| strategy | 2020-23 Sharpe | 2020-23 CAGR % | Jan 2024-May 2026 Sharpe | Jan 2024-May 2026 CAGR % | Jun-Nov 2026 Sharpe | Jun-Nov 2026 CAGR % |
|---|---|---|---|---|---|---|
| I2 BTC 21-23 UTC, maker | 0.73 | 12.15 | 1.13 | 15.00 | -2.51 | -22.84 |
| I2 BTC 21-23 UTC, taker | -0.89 | -16.25 | -1.09 | -14.12 | -5.40 | -42.40 |
| I2 ETH 21-23 UTC, maker | 0.57 | 11.40 | 1.68 | 35.67 | -2.21 | -30.90 |
| I3 Gold 00-07 UTC weekdays, maker | - | - | -0.22 | -3.33 | -0.72 | -9.58 |

**I2 rejected.** The BTC/ETH 21:00-23:00 UTC effect worked with maker fees until May 2026, then lost 23-31% a year
in Jun-Nov 2026. That window is CME bitcoin futures' former daily close, and CME moved to 24/7 trading on
29 May 2026, so the effect most likely ended with that market structure. **I3 rejected:** negative even at maker fees.

## Final system (updated)
4h Donchian breakout ensemble with **5 levels (20/35/55/75/100 bars)**, 200-EMA filter, Donchian-midline ratchet
stop, implied-vol sizing, 10% portfolio vol target, limit-order entries, base risk 1% per trade, on BTC, ETH,
Gold and Silver USDT-M perps.
