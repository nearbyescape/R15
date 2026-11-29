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
| 1 | Research engine: data, backtester with real costs, walk-forward validation | **v0.1 done** | Engine tested (11 tests) |
| 2 | Strategy R&D: more strategies, portfolio combination, regime and session filters | Next | Portfolio out-of-sample Sharpe > 1, profit factor > 1.2, after costs and tax |
| 3 | Live signal service: WebSocket feed, bar-close signals, Telegram alerts | | Signals match a backtest of the same period |
| 4 | Paper-trading log: track every signal as if taken, for 4–8 weeks | | Live results within the expected range of the backtest |
| 5 | Web dashboard: signal feed, charts with levels, position-size calculator, trade journal, performance vs backtest | | |
| 6 | Mobile app: push alerts, signal cards, journal, P&L | | |

## Risk rules (apply to every signal)
- Risk at most 1% of equity per trade. Position size = risk ÷ stop distance. Max leverage 3x.
- Skip a trade when fees plus slippage exceed 25% of the risk; tiny stops only pay fees.
- Planned: a 3% daily loss limit, no signals for the rest of the day once it's hit, a cap of about 4%
  on total open risk, and treating BTC/ETH and gold/silver as correlated pairs.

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
