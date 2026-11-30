# Lower drawdown, more trades (2026-11-30)

Lower drawdown with more trades: profit streams that earn when trend-following loses.

Trend systems lose on failed breakouts and in choppy ranges. Three pre-registered strategies (literature rules,
no tuning) target exactly those conditions, plus one portfolio-level drawdown brake:

  S1 Failed-breakout reversal, 4h ("Turtle Soup", Raschke & Connors 1995): the bar breaks the prior 20-bar low
     (set at least 4 bars ago) but closes back above it -> long next open (mirror for highs). Stop 0.25 ATR beyond
     the bar's extreme, target the 20-bar midline, only if target >= stop distance; 12-bar time stop.
  S2 The same on 1h bars (24-bar time stop): more trades per day.
  S3 Pullback in trend, 1h (Connors RSI(2)): above the 800-bar EMA (~ the 4h 200 EMA), RSI(2) < 10 -> long;
     exit when the close is back above the 5-bar SMA; stop 3 ATR; 24-bar time stop (mirror for shorts).
  D1 Drawdown brake: new positions at half size while equity is > 8% below its peak, back to full within 4%.

Every run: maker (limit) entries 0.02%, taker exits + slippage, real Binance funding for crypto perps, and the
live risk budget (1% base risk, 10% vol target, open risk <= 6%, group <= 3%, leverage <= 3x). New strategies
join the live system's account at weight 0.5 per asset; the shared vol target keeps total risk the same.

Rules (fixed before running), periods P1 2020-23 (BTC+ETH), P2 Jan 2024-May 2026, P0 2017-19 (BTC+ETH spot):
  Stand-alone: profitable after costs (CAGR > 0, profit factor > 1) in every period with data, and daily-return
               correlation with the live system below 0.3 in P2.
  Added to the live system, in every period: max drawdown no deeper than B, Sharpe no lower than B, CAGR at most
               1 point below B; and at least 1.5x B's trades per day in P2.
  D1: drawdown at least 1.5 points shallower and CAGR at most 1 point lower, in every period.
  Passing ideas are combined once; the combination must pass the same "added" rules. The Jun-Nov 2026 holdout is
  reported only (it was opened before).

## Each new strategy on its own
### P1 2020-23 (BTC+ETH)
| strategy | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| S1 failed breakout 4h | -0.72 | -5.98 | -24.41 | 0.80 | -0.09 | 34.42 | 0.19 |
| S2 failed breakout 1h | -0.77 | -8.81 | -39.36 | 0.88 | -0.08 | 34.89 | 0.65 |
| S3 RSI(2) pullback 1h | -1.31 | -11.53 | -40.57 | 0.85 | -0.02 | 65.26 | 2.36 |

### P2 Jan 2024-May 2026
| strategy | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| S1 failed breakout 4h | -0.31 | -3.29 | -15.47 | 0.92 | -0.04 | 34.78 | 0.29 |
| S2 failed breakout 1h | -1.86 | -19.08 | -41.50 | 0.78 | -0.16 | 33.23 | 0.73 |
| S3 RSI(2) pullback 1h | -3.17 | -27.75 | -55.44 | 0.71 | -0.05 | 59.04 | 3.43 |

### Holdout Jun-Nov 2026 (seen)
| strategy | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| S1 failed breakout 4h | -2.07 | -14.89 | -7.72 | 0.58 | -0.36 | 28.57 | 0.23 |
| S2 failed breakout 1h | -6.12 | -50.54 | -29.68 | 0.41 | -0.51 | 22.54 | 0.78 |
| S3 RSI(2) pullback 1h | -2.52 | -22.98 | -16.37 | 0.78 | -0.04 | 61.77 | 3.85 |

### P0 2017-19 (BTC+ETH spot)
| strategy | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| S1 failed breakout 4h | -0.77 | -6.47 | -21.12 | 0.79 | -0.12 | 33.12 | 0.18 |
| S2 failed breakout 1h | -1.34 | -13.87 | -33.28 | 0.80 | -0.12 | 34.66 | 0.67 |
| S3 RSI(2) pullback 1h | 0.27 | 1.92 | -10.87 | 1.03 | 0.00 | 66.79 | 2.11 |

### Correlation
| strategy | correlation with live system (P2 daily) |
|---|---|
| S1 failed breakout 4h | -0.17 |
| S2 failed breakout 1h | -0.09 |
| S3 RSI(2) pullback 1h | 0.27 |

## Added to the live system (same risk budget)
### P1 2020-23 (BTC+ETH)
| variant | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| B live system | 1.35 | 23.01 | -15.23 | 1.96 | 0.24 | 35.98 | 0.87 |
| B + S1 failed breakout 4h | 1.18 | 19.28 | -18.39 | 1.44 | 0.18 | 35.70 | 1.06 |
| B + S2 failed breakout 1h | 0.65 | 9.53 | -25.28 | 1.12 | 0.10 | 35.51 | 1.52 |
| B + S3 RSI(2) pullback 1h | 0.69 | 10.25 | -21.83 | 1.14 | 0.05 | 57.36 | 3.23 |
| B with D1 drawdown brake | 1.30 | 20.56 | -13.14 | 1.93 | 0.24 | 35.98 | 0.87 |

### P2 Jan 2024-May 2026
| variant | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| B live system | 1.24 | 18.09 | -11.47 | 1.51 | 0.13 | 35.19 | 1.51 |
| B + S1 failed breakout 4h | 1.11 | 15.49 | -11.62 | 1.24 | 0.10 | 35.19 | 1.79 |
| B + S2 failed breakout 1h | -0.13 | -2.92 | -23.80 | 0.97 | 0.03 | 34.60 | 2.24 |
| B + S3 RSI(2) pullback 1h | -0.46 | -7.86 | -33.26 | 0.93 | 0.01 | 51.78 | 4.93 |
| B with D1 drawdown brake | 1.15 | 14.99 | -10.60 | 1.48 | 0.12 | 35.11 | 1.49 |

### Holdout Jun-Nov 2026 (seen)
| variant | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| B live system | 1.95 | 37.83 | -7.25 | 2.04 | 0.28 | 39.39 | 1.45 |
| B + S1 failed breakout 4h | 1.13 | 17.37 | -9.37 | 1.28 | 0.19 | 37.91 | 1.68 |
| B + S2 failed breakout 1h | -1.71 | -27.97 | -21.28 | 0.74 | 0.00 | 33.50 | 2.23 |
| B + S3 RSI(2) pullback 1h | 0.42 | 5.57 | -15.62 | 1.05 | 0.05 | 55.65 | 5.30 |
| B with D1 drawdown brake | 1.95 | 37.85 | -7.25 | 1.93 | 0.24 | 37.74 | 1.41 |

### P0 2017-19 (BTC+ETH spot)
| variant | Sharpe | CAGR % | max DD % | PF | avg R | win % | trades/day |
|---|---|---|---|---|---|---|---|
| B live system | 2.13 | 31.52 | -6.30 | 2.68 | 0.52 | 42.44 | 0.79 |
| B + S1 failed breakout 4h | 1.88 | 27.44 | -8.19 | 1.69 | 0.40 | 40.67 | 0.97 |
| B + S2 failed breakout 1h | 0.97 | 13.64 | -14.10 | 1.17 | 0.23 | 38.86 | 1.45 |
| B + S3 RSI(2) pullback 1h | 1.86 | 28.24 | -10.82 | 1.39 | 0.15 | 60.19 | 2.90 |
| B with D1 drawdown brake | 2.13 | 31.53 | -6.30 | 2.69 | 0.52 | 42.50 | 0.78 |

## Decisions
| idea | verdict | why |
|---|---|---|
| S1 failed breakout 4h | fail | alone: CAGR -6.0%, PF 0.80 in P1 2020-23 (BTC+ETH); alone: CAGR -3.3%, PF 0.92 in P2 Jan 2024-May 2026; alone: CAGR -6.5%, PF 0.79 in P0 2017-19 (BTC+ETH spot); drawdown -18.4% vs -15.2% in P1 2020-23 (BTC+ETH); Sharpe 1.18 vs 1.35 in P1 2020-23 (BTC+ETH); CAGR 19.3% vs 23.0% in P1 2020-23 (BTC+ETH); drawdown -11.6% vs -11.5% in P2 Jan 2024-May 2026; Sharpe 1.11 vs 1.24 in P2 Jan 2024-May 2026; CAGR 15.5% vs 18.1% in P2 Jan 2024-May 2026; drawdown -8.2% vs -6.3% in P0 2017-19 (BTC+ETH spot); Sharpe 1.88 vs 2.13 in P0 2017-19 (BTC+ETH spot); CAGR 27.4% vs 31.5% in P0 2017-19 (BTC+ETH spot); trades/day 1.8 vs 1.5 (< 1.5x) in P2 |
| S2 failed breakout 1h | fail | alone: CAGR -8.8%, PF 0.88 in P1 2020-23 (BTC+ETH); alone: CAGR -19.1%, PF 0.78 in P2 Jan 2024-May 2026; alone: CAGR -13.9%, PF 0.80 in P0 2017-19 (BTC+ETH spot); drawdown -25.3% vs -15.2% in P1 2020-23 (BTC+ETH); Sharpe 0.65 vs 1.35 in P1 2020-23 (BTC+ETH); CAGR 9.5% vs 23.0% in P1 2020-23 (BTC+ETH); drawdown -23.8% vs -11.5% in P2 Jan 2024-May 2026; Sharpe -0.13 vs 1.24 in P2 Jan 2024-May 2026; CAGR -2.9% vs 18.1% in P2 Jan 2024-May 2026; drawdown -14.1% vs -6.3% in P0 2017-19 (BTC+ETH spot); Sharpe 0.97 vs 2.13 in P0 2017-19 (BTC+ETH spot); CAGR 13.6% vs 31.5% in P0 2017-19 (BTC+ETH spot); trades/day 2.2 vs 1.5 (< 1.5x) in P2 |
| S3 RSI(2) pullback 1h | fail | alone: CAGR -11.5%, PF 0.85 in P1 2020-23 (BTC+ETH); alone: CAGR -27.8%, PF 0.71 in P2 Jan 2024-May 2026; drawdown -21.8% vs -15.2% in P1 2020-23 (BTC+ETH); Sharpe 0.69 vs 1.35 in P1 2020-23 (BTC+ETH); CAGR 10.3% vs 23.0% in P1 2020-23 (BTC+ETH); drawdown -33.3% vs -11.5% in P2 Jan 2024-May 2026; Sharpe -0.46 vs 1.24 in P2 Jan 2024-May 2026; CAGR -7.9% vs 18.1% in P2 Jan 2024-May 2026; drawdown -10.8% vs -6.3% in P0 2017-19 (BTC+ETH spot); Sharpe 1.86 vs 2.13 in P0 2017-19 (BTC+ETH spot); CAGR 28.2% vs 31.5% in P0 2017-19 (BTC+ETH spot) |
| D1 drawdown brake | fail | CAGR 20.6% vs 23.0% in P1 2020-23 (BTC+ETH); drawdown -10.6% vs -11.5% in P2 Jan 2024-May 2026 (< 1.5 pt better); CAGR 15.0% vs 18.1% in P2 Jan 2024-May 2026; drawdown -6.3% vs -6.3% in P0 2017-19 (BTC+ETH spot) (< 1.5 pt better) |

## Diagnostic: the same strategies with zero costs (not a candidate)
| strategy | 2020-23 CAGR / PF | 2024-26 CAGR / PF | 2017-19 CAGR / PF | win rate |
|---|---|---|---|---|
| S1 failed breakout 4h | -4.6% / 0.84 | 1.1% / 1.02 | -4.4% / 0.85 | 34% |
| S2 failed breakout 1h | -5.3% / 0.93 | -1.0% / 0.99 | -8.8% / 0.89 | 33% |
| S3 RSI(2) pullback 1h | 5.8% / 1.08 | 0.9% / 1.01 | 16.7% / 1.22 | 65-70% |

Failed breakouts have no edge on these markets even before costs: here, failed breakouts do not reliably reverse.
The RSI(2) pullback wins 65-70% of trades but its edge before costs is tiny, and fees (3-4 trades a day) turn it
into a loss. A high win rate is not the same as profit.

## Reading the results
- **None of the four ideas passed.** Every new strategy lost money on its own after costs, so adding it raised
  the drawdown instead of cutting it. The drawdown brake cut the worst fall by 1-2 points but cost 2.5-3 points of
  return a year.
- **What does lower drawdown at the same profit: model sizing at a lower base risk** (from the frontier study, a
  risk choice, not a new rule). At 0.85% base risk:

| period | current system, 1% risk: CAGR / max DD | model sizing, 0.85% risk: CAGR / max DD |
|---|---|---|
| 2020-23 | 23.0% / -15.2% | 21.0% / -13.3% |
| Jan 2024-May 2026 | 18.1% / -11.5% | 21.2% / -10.8% |
| Jun-Nov 2026 (holdout) | 37.8% / -7.3% | 43.7% / -7.0% |
| 2017-19 | 31.5% / -6.3% | 30.7% / -6.1% |

  The drawdown is shallower in all four periods, return is higher in the two recent ones and slightly lower in the
  two older ones. The model's edge is recent, so it should be confirmed in shadow testing before going live.
