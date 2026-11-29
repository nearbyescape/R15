# Trading Platform: Plan

## Decisions so far

| Question | Decision |
|---|---|
| Instruments | BTC, ETH, Gold, Silver, US Oil |
| Venue | Binance USD-M perpetuals: BTCUSDT, ETHUSDT, XAUUSDT, XAGUSDT, CLUSDT |
| Users | Personal use only (own capital) |
| Style | Both swing and intraday; the research decides |
| Execution | **Manual.** The platform produces signals (entry, stop-loss, target, position size); you place the trades yourself |

Because execution is manual, the platform never needs a Binance API key that can trade.
At most it uses a **read-only** key to import your fills into the trade journal.

### Compliance checks to make (with a CA or lawyer)
- Binance is registered with FIU-IND, so crypto spot is accessible from India. Confirm which **futures**
  products your Indian Binance account can actually access.
- Gold, silver and oil perpetuals on an offshore exchange are commodity-linked derivatives. Their status
  under FEMA for Indian residents is unclear; get it confirmed before trading them with real money.
- Tax: the reports assume the strictest reading (30% on gains, no loss set-off, as for VDAs). Your CA
  should confirm how perpetual-futures P&L is treated.

## Architecture

```
Binance WebSocket ─▶ Signal service (Python) ─▶ Risk rules ─▶ Signal (entry / SL / TP / size)
        │                    │                                     │
   TimescaleDB         Strategy params ◀── Research engine     Telegram + push
        └──────────── FastAPI ─────────────────────────────────────┘
                          │
             Web (Next.js)   ·   Mobile (Expo / React Native)
```

The signal service must run on a server in a region Binance serves (e.g. AWS Mumbai or Singapore).
Binance blocks US IP addresses.

## Phases

| # | Phase | Status | Gate to move on |
|---|---|---|---|
| 1 | Research engine: data, backtester with real costs, walk-forward validation | **Done** | Engine tested |
| 2 | Strategy R&D: more strategies, portfolio combination, regime and session filters | **Done; gate not passed (see below)** | Portfolio out-of-sample Sharpe > 1, profit factor > 1.2, after costs and tax |
| 2b | Strategy search: new ideas under a strict protocol (both periods, survivorship-free, deflated Sharpe) | **Done; final strategy chosen** | Beats Phase 2 in both periods |
| 3 | Live signal service: WebSocket feed, bar-close signals, Telegram alerts | Next | Signals match a backtest of the same period |
| 4 | Paper-trading log: track every signal as if taken, for 4–8 weeks | | Live results within the expected range of the backtest |
| 5 | Web dashboard: signal feed, charts with levels, position-size calculator, trade journal, performance vs backtest | | |
| 6 | Mobile app: push alerts, signal cards, journal, P&L | | |

## Risk rules (apply to every signal)
- Risk at most 1% of equity per trade. Position size = risk ÷ stop distance. Max leverage 3x.
- Skip a trade when fees plus slippage exceed 25% of the risk; tiny stops only pay fees.
- Portfolio caps (built in Phase 2): at most 6% total open risk, 3% per correlated group
  (BTC+ETH, Gold+Silver), 3x total leverage.
- Metals and oil generate signals only while CME futures are open; Binance's weekend quotes are ignored.
- Planned for the signal service: a 3% daily loss limit, after which no new signals go out that day.

## Phase 1 findings (see `reports/`)
- **Trend breakout (4h swing) is the only strategy with an edge**, on BTC, ETH, gold and silver.
  The gains are modest (≈ +20–26% over 6 years on BTC/ETH at 1% risk) with small drawdowns
  (≈ 10%). Oil did not work.
- **The intraday strategies lose money after costs.** Bollinger mean reversion on BTC is profitable
  before fees (+70%) and loses heavily after them (−45% or worse). About 650–950 trades at 0.05%
  taker fees each way cost more than the edge was worth. More trades ≠ more profit.
- **Tax can erase the edge.** BTC trend breakout makes +19.8% before tax, +13.8% if 30% is charged on net
  profit, and about −24% if 30% is charged on every winning trade with no loss set-off. Fewer, larger
  winning trades lose less to the worst-case rule, which is one more reason to favour swing over intraday.
  Getting the tax treatment confirmed is a business decision, not a coding one.
- None of the 15 combinations passes the gate for real money yet. Phase 2 starts from trend-following
  and makes it stronger before anything goes live.

## Phase 2 findings (see `reports/phase2-*.md`)
**The strategy chosen for paper trading** is a trend-breakout ensemble on 4h bars for BTC, ETH, Gold and Silver.
Each asset trades 20-, 55- and 100-bar breakouts at 1/3 size each, with a 200-EMA trend filter and a 6x ATR
trailing stop. All four assets share one account with portfolio risk caps.

**Method:** variants were compared only on BTC+ETH 2020-2023; the chosen one was then tested on 2024-2026 data
that played no part in choosing it.

**Holdout result (all four assets, Jul 2024 to Nov 2026, after all costs):**
+23.8% total, 9.4% a year, max drawdown -10.9%, Sharpe 0.79, profit factor 1.40, about 21 trades a month.

What we learned:
- **Trend-following is real but modest.** It was profitable in all 40 variants on 2020-2023 and again on the
  unseen 2024-2026 data, on crypto and on metals.
- **Tuning doesn't help.** The wider stop that looked best on 2020-2023 was no better than the original on
  new data. Further optimisation on this history would mostly fit noise.
- **Diversification helps.** Gold made the most money of the four since Jul 2024; BTC made the least.
- **Dropped:** oil (made the portfolio worse) and the volatility-squeeze filter (fewer trades, no improvement).
- **Binance check:** on gold and silver, Binance perps and CME futures gave similar results over the 11 months
  both exist.
- **Risk level (block-bootstrap Monte Carlo):** at 1% risk per trade, a typical year is about +8%, roughly
  1 year in 4 loses money, and a 1-in-20 bad drawdown is about -16%. At 2% risk the typical year is about
  +15%, but that drawdown deepens to about -30%. More profit only comes with proportionally more pain.

**Gate (Sharpe > 1, profit factor > 1.2): not passed** (Sharpe 0.79).

**Recommendation:** stop tuning on historical data. Build the live signal service (Phase 3) and paper-trade
the chosen config at 0.5-1% risk for 2-3 months (Phase 4). Paper trading is the only remaining unbiased test.
In parallel, look for genuinely new, uncorrelated return sources rather than re-tuning this one, e.g. more
Binance markets or a funding-rate signal.

## Strategy search findings (see `reports/search-*.md`)
**Protocol:** only ideas with an economic reason; an idea is kept only if it beats the baseline in both periods
separately (2020-2023 and Jul 2024-Nov 2026); every variant is logged (78 Sharpe estimates in total); the
final pick is judged with the Deflated Sharpe Ratio.

**Final strategy:** the Phase 2 trend ensemble on BTC, ETH, Gold and Silver plus a **10% volatility target**.
Each day, new position sizes are scaled by 10% / the portfolio's realised 60-day volatility (0.5x-2x).

| | Phase 2 pick | Final (vol 10%) | Final (vol 15%) |
|---|---|---|---|
| Sharpe 2020-23 / Jul 2024- | 1.04 / 0.89 | **1.21 / 0.99** | 1.17 / 1.04 |
| CAGR Jul 2024- | 10.8% | **12.7%** | 16.3% |
| Max drawdown Jul 2024- | -10.3% | **-10.8%** | -12.9% |
| Profit factor Jul 2024- | 1.46 | **1.59** | 1.64 |

Every calendar year from 2020 to 2026 was positive. Deflated Sharpe: about a 76% probability the edge is
real after 78 variants (the usual bar for certainty is 95%; paper trading should settle the rest).

**Rejected, with reasons:**
- **TradFi markets (S&P 500, Nasdaq, Brent, NatGas):** equity indices lose with 4h breakouts; the energy
  proxy data is unreliable.
- **More crypto coins:** looked like the biggest win (Sharpe 1.35 / 1.25), but with coins picked by what was
  known at the time, it fell to 0.77 / 0.88. The gain was hindsight. This was the most important check.
- **Funding crowding filter and multi-speed trend:** each improved only one period.

**Why the search stops here:** each extra variant raises the Sharpe that luck alone can produce (now 0.55),
so further backtest tuning would make the result less trustworthy, not more. The next real evidence has
to come from live paper trading.

**Real funding:** the backtester now uses Binance's actual historical funding rates (longs pay, shorts
receive) instead of a flat charge.

## Deep research + shortlist backtests (see `reports/Trading strategies BTC ETH gold silver.md`, `reports/sleeves-*.md`)
Instruments are fixed to **BTC, ETH, Gold, Silver** (oil dropped at the user's request).

- **Deep research:** four research tracks (crypto carry/funding, crypto price anomalies, gold/silver, volatility and
  portfolio construction) produced a ranked shortlist of five literature-backed strategies, with parameters from
  the sources.
- **Untouched data:** crypto Aug 2017 - Dec 2019 (Binance spot) and metals Sep 2000 - Jul 2024 (COMEX daily) were
  held back for this test.
- **The existing trend strategy on untouched 2017-2019 crypto: Sharpe 1.78, CAGR 21%, max DD -5%.** This is the
  strongest independent confirmation so far.

| Candidate | Verdict |
|---|---|
| Slow trend (60-360 day breakouts, crypto) | Rejected (close): flat in 2024-26 and lowers the untouched-period Sharpe |
| 12-month trend on metals | Rejected: weak or negative on 2000-2024 |
| **Funding carry (long spot / short perp when funding > 1 bp, exit < 0.5 bp)** | **Kept as an overlay on idle capital (0.5x notional).** Profitable in every period, about 0 correlation with trend; pays mostly in euphoric markets (2021: +31%), idle in 2025-26 |
| Long after extreme negative funding | Rejected: fails its ETH out-of-sample check |
| Buy the 10-day low | Rejected: negative on untouched data |
| Gold/silver ratio mean reversion | Rejected: negative |

**Final strategy for Phase 3:** the 4h trend ensemble on BTC/ETH/Gold/Silver with a volatility target, plus the
BTC/ETH funding-carry overlay. The deflated Sharpe probability is about 84% over 84 portfolio-level variants.

**Risk dial (trend + carry, backtest):**

| Vol target | CAGR 2024-26 | Max DD 2024-26 | CAGR 2020-23 | Max DD 2020-23 |
|---|---|---|---|---|
| 10% | 13% | -8% | 21% | -17% |
| 15% | 20% | -12% | 28% | -24% |
| 20% | 26% | -17% | 36% | -27% |

The research evidence suggests planning on roughly half the backtested Sharpe live.

## Decision: futures only (no spot)
The platform trades **Binance USDT-M perpetual futures only**, so the funding-carry overlay (which needs a spot
long) is **dropped**. Final strategy: the 4h trend ensemble on BTC, ETH, Gold and Silver perps with a portfolio
volatility target. The 2020-2026 tests already used perp prices with real funding. The 2017-2019 check used spot
prices as a proxy (perps did not exist yet), with longs charged the baseline funding.

**Risk dial, futures only (backtest):**

| Vol target | CAGR 2017-19 (crypto) | Max DD | CAGR 2020-23 | Max DD | CAGR Jul 2024-26 | Max DD |
|---|---|---|---|---|---|---|
| 10% | 24% | -6% | 13% | -17% | 13% | -9% |
| 15% | 38% | -9% | 19% | -24% | 19% | -13% |
| 20% | 53% | -12% | 28% | -27% | 26% | -18% |

## ML layer: meta-labeling (see `reports/meta-*.md`)
A gradient-boosted classifier scores every new trend signal, using only information available at the signal,
and the score sets the position size: 0.5x-1.5x, averaging below 1x. It is trained walk-forward by year on
trades that closed before the test year, and checked in reverse on the untouched 2017-2019 data.

| Period | Baseline Sharpe / CAGR / DD | With ML sizing |
|---|---|---|
| 2023-2026 | 1.12 / 14.4% / -12.7% | **1.23 / 17.4% / -13.0%** |
| Jul 2024-2026 | 0.99 / 12.7% / -10.8% | **1.08 / 14.5% / -8.5%** |
| 2017-2019 (reverse) | 1.78 / 21.2% / -5.3% | 1.76 / 23.8% / -7.6% |

**What it learned:** it favours breakouts aligned with the past month's momentum, on unusually high volume, and
not overstretched from the 200 EMA. Skipping trades outright (the filter policy) did not help.

**Final system for Phase 3:** 4h trend ensemble on BTC/ETH/Gold/Silver perps + volatility target + ML sizing.
The signal service will log baseline and ML-sized results side by side during paper trading, so the ML layer is
validated live before it is trusted.

Engine-based risk dial with ML sizing (portfolio risk caps limit how far returns scale):

| Vol target | CAGR 2023-26 / max DD | CAGR Jul 2024-26 / max DD |
|---|---|---|
| 10% | 17.4% / -13.0% | 14.5% / -8.5% |
| 15% | 20.7% / -13.7% | 19.5% / -9.6% |
| 20% | 23.2% / -14.0% | 22.5% / -11.4% |

## Deep research round 2 (2024-2026 discoveries) + refinements (see `reports/Recent strategy discoveries 2024 2026.md`, `reports/refine-*.md`)
**Research verdict:** almost nothing published in 2024-2026 for these assets has clean out-of-sample, after-cost
evidence.
- **LLM agents:** lost to buy-and-hold after costs in 44 of 55 comparisons.
- **Time-series foundation models:** beat a no-change forecast in 0 of 160 tests.
- **ETF flows:** follow price rather than lead it.
- **On-chain indicators:** missed the Oct 2025 top.

The actionable items were refinements to the existing system, tested under a pre-registered rule (Sharpe +0.05 in
2 of 3 periods, never -0.05):

| Variant | Verdict |
|---|---|
| **Donchian-midline ratchet stop** (Zarattini et al. 2025) | **Kept** (2017-19 Sharpe 1.78 -> 2.07, 2020-23 1.21 -> 1.32, 2024-26 0.99 -> 0.96) |
| **Implied-volatility sizing** (DVOL / GVZ; size x median IV / current IV, 0.5-2x) | **Kept** (Apr 2021-23 1.17 -> 1.27, 2024-26 0.99 -> 1.08); average multiplier about 1.02-1.10 |
| Midline stop on slow sleeves only, metals without 20-bar sleeve, shorts at 0.5x, payroll-bar blackout | Rejected |
| ML meta-labeling on top of the new stop | **Removed**: AUC below 0.5 in 2 of 5 years, gain in only one period. It runs in shadow mode during paper trading |

**Final system:** 4h trend ensemble on BTC/ETH/Gold/Silver perps + midline ratchet stop + implied-vol sizing +
10% portfolio vol target + risk caps.

| Period | Sharpe | CAGR | Max DD |
|---|---|---|---|
| 2017-19 (BTC+ETH) | 2.07 | 30.5% | -6.8% |
| 2020-23 (BTC+ETH) | 1.41 | 24.6% | -15.7% |
| Jul 2024-Nov 2026 (all four) | 1.09 | 16.2% | -11.8% |

**Caveats:** the deflated Sharpe probability fell to 69% with 112 variants tried. The 2017-19 period has now been
used for selection too, so **no untouched historical data remains**. Paper trading is the only remaining
independent test.

## Recent-regime study (see `reports/recent-*.md`)
Designed on **Jan 2024 - May 2026** only. **Jun - Nov 2026 was locked** as a holdout and opened once, after the
final system was fixed.
- **18-config grid (4h/1h x 3 lookback sets x 3 stops):** the current 4h / 20-55-100 / midline system is at
  the top (Sharpe 1.03). The midline stop beats ATR stops in every combination; 1h bars with tight stops lose to fees.
- **Quarterly adaptive re-selection:** worse (Sharpe 0.51 vs 0.87 for the fixed system). Not adopted.
- **Limit-order (maker) entries:** Sharpe 1.03 -> 1.12, CAGR 14.4% -> 16.0%, fees down by about a third. **Adopted.**
- **Return dial:** base risk per trade (1% / 1.5% / 2% gives 16% / 21% / 25% CAGR on the design window). Raising the
  vol target adds little.
- **Locked holdout, Jun-Nov 2026:** FINAL at 1% risk returned +16.7% in about 6 months, max DD -7.2%, Sharpe 1.99.
  At 1.5% it returned +18.9% (DD -10.5%); at 2% it returned +19.7% (DD -13.7%).

**FINAL SYSTEM:** 4h trend ensemble on BTC/ETH/Gold/Silver perps + midline ratchet stop + implied-vol sizing +
10% vol target + limit-order entries, at base risk 1% (Standard), 1.5% (Growth) or 2% (Aggressive).

## More trades, more profit (see `reports/moretrades-*.md`)
- **Adopted: a finer 5-level ensemble (20/35/55/75/100 bars)**, about 60% more trades. Recent returns improve in every
  slice: 2024 +19.8% -> +24.5%, 2025 +20.0% -> +20.4%, Jan-May 2026 +4.6% -> +5.3%, Jun-Nov 2026 +16.7% -> +17.4%,
  all at the same drawdown. 2020-23 is slightly weaker (Sharpe 1.45 -> 1.35).
- **Rejected: BTC/ETH 21:00-23:00 UTC session** (with maker fees). It worked until May 2026, then lost 23-31% a year
  after CME bitcoin futures moved to 24/7 trading on 29 May 2026, which removed the daily close behind the effect.
- **Rejected: gold Asian-session long.** Negative even at maker fees.

**FINAL SYSTEM:** 5-level 4h trend ensemble on BTC/ETH/Gold/Silver perps + midline ratchet stop + implied-vol sizing +
10% vol target + limit-order entries, at 1% base risk. About 45 trades a month.

## Phase 3: KorouX platform (built)
- **Live engine** (`backend/trader/live/`):
  - Runs the final system 20 s after every 4h close.
  - Replays the paper account, previews limit orders, and emits ORDER / FILLED / STOP_MOVE / CLOSED signals.
  - Keeps a millisecond-stamped log of every step.
- **Private access:**
  - Super admin + one-time invite codes; user ID/password; self-hosted PNG captcha.
  - "Are you ready for the trade?" checkbox that reveals the login button.
  - 7-day sliding sessions (HttpOnly cookie on web, keychain token on mobile); login rate limiting.
- **Web dashboard:**
  - Live Binance tick stream with latency in ms, and a 4h chart with every engine line explained.
  - Machine-activity feed (engine steps + live watch) with a glossary; animated signals and positions.
  - Holding guidance with countdowns; step-by-step rulebook; admin page for invites, users and risk level.
- **Mobile app (Expo):**
  - Same features; notifications requested only on tap.
  - Bundled KorouX notification sound on a high-priority channel; Android bundle verified.

**Next:** deploy the API in a region Binance serves (e.g. Mumbai), create the super admin, invite users, and
paper-trade for 2-3 months, comparing live signals with the backtest before using real money.
