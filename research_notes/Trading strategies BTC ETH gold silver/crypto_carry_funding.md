# Crypto funding-rate carry and funding/OI signals for BTC and ETH perpetuals (Binance USDT-M focus)

Research date: 2026-11-29. Evidence is dated in each bullet. Where a figure comes only from a search-result snippet or a low-quality page, it is flagged.

---

## 1. Cash-and-carry (long spot / short perp) on BTC/ETH: mechanics, costs, yields and Sharpe by year, decay, and 2025-2026 profitability

### Takeaway
Long spot / short perp on Binance BTC/ETH paid very well in 2020-2021 (about 15-40% a year gross, with in-sample Sharpe ratios of 7-12). Yields fell sharply in 2022, partly recovered in 2024, then compressed to roughly zero to low single digits in 2025-2026. That compression is linked to ETF-era arbitrage capital, Ethena's scale-up, and the October 2025 deleveraging. Spring 2026 had the longest run of negative 30-day average BTC funding this decade. After fees, and after the opportunity cost of the cash, a retail Binance carry book has recently earned about 1-5% a year on capital, which is at or below the T-bill rate. It is no longer a standalone source of excess return unless it is run opportunistically when funding spikes.

### Cited Findings

**Binance funding mechanics (primary source)**
- USDT-M funding rate = average premium index + clamp(interest rate − premium index, −0.05%, +0.05%). For contracts with a non-8h interval, the result is divided by (8/N), where N is the funding interval in hours. The interest rate is 0.01% per 8h (0% for BNBUSDT and ETHBTC). The premium index is sampled every 5 seconds and time-weighted over the interval (5,760 points for 8h). Formula as updated in Binance's announcement of 2025-09-18 — [Binance announcement 2025-09-18](https://www.binance.com/en-AE/support/announcement/detail/c00588a7e8504b3eb28d02a2da00530b); [Binance FAQ: Introduction to Funding Rates](https://www.binance.com/en/support/faq/360033525031)
- The clamp means that when the perp trades close to spot, funding pins at the 0.01% per 8h baseline, about 10.95% a year. Practitioner sources treat 0.01%/8h as "neutral" and 0.05-0.1% per period as "extreme" — [RegimeRisk blog (vendor, educational)](https://regimerisk.com/blog/bitcoin-funding-rate-signal-regime-detection)
- Over 2020-2026 the median 8h funding on Binance BTC and ETH was exactly 1.0 bp, a point mass at the default rate. The mean was 1.13 bp (BTC) and 1.34 bp (ETH), which annualise to 12.3% and 14.7%. Funding was negative in 13.5% (BTC) and 13.1% (ETH) of 8h observations, with kurtosis of about 30-38 and skew of about 3.3 — [zwmjj/funding-rate-arb GitHub (independent backtest, Binance, 2020-01-01 to 2026-04-09)](https://github.com/zwmjj/funding-rate-arb)

**Costs**
- One retail cost build-up on Binance: spot 10 bp and perp 5 bp per fill, so 15 bp per entry or exit and 30 bp per round trip. The backtest adds 2 bp slippage per leg — [Ryad2/crypto-arbitrage-lab issue #7 (practitioner log, Nov 2026)](https://github.com/Ryad2/crypto-arbitrage-lab/issues/7)
- He, Manela, Ross & von Wachter model a "high-cost" tier of 0.0675% for spot and 0.0144% for futures (maker fees assumed). They estimate bid-ask spread plus impact at under 0.35 bp, so direct fees dominate — [He et al., "Fundamentals of Perpetual Futures", arXiv 2212.06888 v5](https://arxiv.org/html/2212.06888v5)
- The spot leg ties up 100% of notional, so returns should be measured against the USD cash rate. Against 4-5% cash in 2023-2025, excess returns were about half of gross, and the 2025 excess return was near zero — [zwmjj/funding-rate-arb](https://github.com/zwmjj/funding-rate-arb)

**Yields and Sharpe by period (oldest to newest)**
- **Christin, Routledge, Soska & Zetlin-Jones, "The Crypto Carry Trade" (CMU working paper, Aug 2022).** Binance, 2020-08-11 to 2022-06-20, 8h periods, frictionless (no fees or margin). The BTC USDT-margined carry earned 21.84% a year with 1.90% volatility, a Sharpe of 11.47. The coin-margined version earned 16.74% with a Sharpe of 6.41. Long BTC over the same period had a Sharpe of 0.41. By epoch (USDT contract): Aug 2020-Apr 2021, 39.0% (Sharpe 17.0); Apr-Jul 2021, 19.6% (8.5); Jul-Nov 2021, 14.7% (9.8); Nov 2021-mid 2022, 7.6% (6.6). When Binance cut maximum leverage from 125x to 50x in July 2021, funding and carry returns dropped materially — [Christin et al. 2022 PDF](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf)
- **He et al. (arXiv v5).** Binance hourly data, 2020-01-08 to 2024-03-11. Their rule is a deviation-based arbitrage: trade only when the perp-spot deviation exceeds the cost bound. Results at high trading costs: BTC Sharpe 1.80 (3.53 with no fees), 6.38% a year excess return (13.70% with no fees), 3.55% volatility, max drawdown −4.43%. ETH Sharpe 2.55 (4.83 with no fees), 9.59% a year, max drawdown −3.94%. BTC Sharpe by year: 2.26 (2020), 2.39 (2021), 0.70 (2022), 1.32 (2023), 11.52 (Jan to mid-March 2024, a short bull window). ETH: 3.08, 3.52, 1.29, 1.64, 10.70. Average absolute deviation shrinks about 11% a year — [He et al. arXiv 2212.06888 v5](https://arxiv.org/html/2212.06888v5)
- **Independent Binance backtest, per-year figures.** BTC: 17.2% (2020), 30.6% (2021), 4.2% (2022), 7.9% (2023), 11.9% (2024), 4.3% (2025 to Apr 2026). ETH: 27.4%, 37.5%, 0.8%, 8.3%, 13.0%, 3.9%. These are gross of the cash rate. The README calls them "annual returns by period", so it is unclear whether they are always-on carry or the threshold strategy. Under the threshold rule, 79-82% of PnL came from trades opened before 2022, and no trades were entered after December 2024 — [zwmjj/funding-rate-arb](https://github.com/zwmjj/funding-rate-arb)
- **"Cryptocurrency as an Investable Asset Class" (arXiv 2510.14435).** Binance BTC, 8h, 2020-08-01 to 2025-05-31. Full-sample carry Sharpe of 6.45, falling to 4.06 from 2024 onward, and the Sharpe "turns negative in 2025". Carry profitability "has compressed sharply since 2024"; "funding-rate premia are neither guaranteed nor permanent" — [arXiv 2510.14435 v4](https://arxiv.org/html/2510.14435v4)
- **Schmeling, Schrimpf & Todorov, "Crypto Carry" (BIS WP 1087, Apr 2023, revised Oct 2025; forthcoming in Management Science 2026).** The futures-spot carry averages above 10% a year (early version) and can exceed 40% a year (BIS highlights say up to 60%). After the US spot ETF launch, average carry fell by about 3 percentage points across exchanges, with an additional 5 points on CME — [BIS WP 1087 page](https://bis.org/publ/work1087.htm); [Management Science listing](https://pubsonline.informs.org/doi/10.1287/mnsc.2024.05069); ETF figures via search summary of the published version, not verified in the full text. One search snippet attributes an "approximately 7% p.a." average over April 2019 to July 2024 to this paper (secondary; not verified)
- **BitMEX "Evolution of Funding Rates" (May 2016 to May 2025, XBTUSD).** Extreme funding occurrences fell about 90% versus historical levels, which BitMEX attributes to ETF launches and Ethena-style arbitrage forcing a quick return to neutral funding. It also states that, on Binance funding data, each bull period since the January 2024 ETF launches produced progressively lower delta-neutral returns (from a search-result summary; the full report URL redirected) — [BitMEX press release via DL News](https://www.dlnews.com/external/bitmex-study-reveals-90-drop-in-extreme-bitcoin-perpetual-futures-funding-rates-since-2016-signalling-market-maturation); [BitMEX blog URL](https://blog.bitmex.com/2025q2-derivatives-report). A claim that $100k in 2016 became $8m appears only in a Chinese-language summary and is unverified.

**2025-2026 state**
- After the October 10-11, 2025 deleveraging (more than $19bn of positions force-closed), BTC and ETH funding stayed muted to negative. Ethena's dashboard showed negative funding across the majors — [FTI Consulting](https://www.fticonsulting.com/insights/articles/crypto-crash-october-2025-leverage-met-liquidity); funding state via search summary of [Blockworks "Yen pressures meet soft crypto carry"](https://blockworks.com/news/yen-pressures)
- February 2026: Binance BTC funding annualised at −0.68%, in the bottom 4.5% of 66 months on record. This is a third-party figure surfaced by search and not checked against a primary source — search summary, source page not identified (treat as weak)
- By early May 2026, K33 counted 67 consecutive days of negative 30-day average BTC funding, the longest this decade, beating the 2020 run of March 15 to May 16 — [The Block, 2026-05-06](https://www.theblock.co/news/markets/2026-05-06-bitcoin-longest-negative-funding-streak-this-decade-k33-flags-short-squeeze-risk-400182). Funding turned positive again after 84 days, per a later K33 note — [FXStreet, 2026-05-27](https://www.fxstreet.com/cryptocurrencies/news/bitcoin-funding-rate-flips-positive-following-record-negative-streak-signals-potential-breakout-k33-202605270222)
- April to August 2026: BTC traded between $63k and $77k, with funding often near zero or negative — [CryptoBriefing](https://cryptobriefing.com/bitcoin-funding-rate-negative-spot-buyers/)
- August 2026: CME BTC gross basis was about 7.89% annualised against a 4.19% two-year Treasury. The report cautions that funding, margin, fees and execution can erase the gross spread — [CryptoSlate](https://cryptoslate.com/bitcoin-futures-carry-treasury-yield-etf-flows/); [FXStreet "futures yield collapse" (403 on fetch; snippet only)](https://www.fxstreet.com/cryptocurrencies/news/the-bitcoin-futures-yield-collapse-once-over-20-now-less-than-treasury-notes-202608031149)
- Late Oct to early Nov 2026, live on Binance testnet/demo: funding at 9.3% APR on notional over about 11 days. Backtest net APR at 1x margin: 3.31% (entry/exit rule, ~3 years), 3.65% (buy-and-hold carry, ~3 years), 1.12% and 1.50% over the last year. With spot as collateral, roughly double: 6.63%, 7.31%, 2.25%, 2.99%. Worst 30 days was −0.15%. Funding was negative on 14-23% of settlements — [Ryad2 issue #7](https://github.com/Ryad2/crypto-arbitrage-lab/issues/7)
- Over Apr to Jul 2026, the BTC dated-futures basis on active Binance quarterlies (2026-03/06/09) averaged 4.3% annualised, against 12.3% for funding-implied carry over 2020-2026 — [zwmjj/funding-rate-arb](https://github.com/zwmjj/funding-rate-arb)
- November 2026: OKX's largest BTC perp printed funding of −0.0064% per 8h, the lowest since early August — [Dipprofit (blog; weak)](https://www.dipprofit.com/negative-funding-rate-crypto/)

**Ethena / USDe effect**
- Ethena's TVL fell from a peak of $16.6bn in September 2025 to about $5.6bn, and about 92% of reserves are now in stablecoins as it moves away from the basis trade. The sUSDe spread has been below three-month T-bill yields "since November" — search summary of [Blockworks Research "Ethena's Next Act"](https://blockworks-research.beehiiv.com/p/ethena-s-next-act) (date of the "since November" claim not pinned down)
- sUSDe APY topped 47% in the 2024 bull and fell from about 19% to about 4% within 11 days in August 2024. Most 2024-2025 readings were 8-18%. By Q3 2026 the 7-day APY was 3.8% (early July) to 5.0% (end of September), against an average of about 10.6% since 2024. These figures come from conflicting secondary or auto-generated pages and are weak — [CoinStats analysis Sept 2026](https://coinstats.app/ai/a/investment-analysis-ethena-staked-usde.md); [Aavescan sUSDe](https://aavescan.com/rates/ethena-susde); [CoinGecko](https://www.coingecko.com/learn/yield-bearing-stablecoins-rwa-shift)
- USDe's peg depends on a delta-neutral long-spot / short-perp book — [Coin Metrics SOTN #333](https://coinmetrics.substack.com/p/state-of-the-network-issue-333)

### Inferences
- The structural drift is clear across independent sources (Christin → He et al. → arXiv 2510.14435 → BIS ETF effect → 2025-26 data). Each additional block of arbitrage capital (2021 leverage cap, 2024 ETFs and CME basis desks, Ethena at $10-16bn) has pushed the average yield down toward the 10.95% clamp baseline or below, and the share of time above baseline is shrinking.
- At the Binance baseline of 0.01%/8h (10.95% a year gross), holding the carry beats T-bills by about 6-7% gross before fees. When funding is pinned at baseline the trade is close to riskless apart from venue risk. But 2025-26 shows long stretches below baseline or negative, so the realised average was about 1-5%.
- Rough fee break-even: a 30 bp retail round trip needs about 10 days at 10.95% a year, or about 22 days at 5% a year, to recover. This matches the Ryad2 days-to-payback figures of 22 days at 5%, 11 at 10%, 5.5 at 20% and 3.7 at 30%. Frequent switching is therefore costly.
- The very high Sharpe ratios (7-12) are artefacts of tiny hedged volatility and ignore venue, ADL and jump risk. The author of a cross-exchange backtest repo calls a +5.7 baseline Sharpe a "carry-trade optical illusion" — [algorathem/funding_rate_signal](https://github.com/algorathem/funding_rate_signal).

### Gaps
- I found no audited, venue-level net-of-fee calendar-year series for 2025 and 2026 YTD (for example from Kaiko, Glassnode or Coinbase). The best 2025-26 numbers are practitioner backtests and K33/BitMEX commentary.
- I could not open the BIS/Management Science full text or the full BitMEX Q2 2025 report (bot blocks or redirects). The year-by-year carry from those, the exact BIS sample, and BitMEX's per-bull-period Binance returns are unverified.
- I found no source quantifying the drawdown of a retail Binance carry book during October 10-11, 2025.

---

## 2. Academic and practitioner evidence that funding or basis predicts BTC/ETH returns (crowding/contrarian signal)

### Takeaway
The best-supported effects are asymmetric and low-frequency. (1) High carry predicts crash risk (BIS, peer-reviewed). (2) Extreme negative funding is followed by positive short-horizon BTC returns: about +0.5% over 24h on Binance 2019-2026. (3) Long stretches of negative 30-day average funding have historically marked bottoming regimes (K33, very small number of episodes). High positive funding by itself has not shown robust short-term contrarian predictability.

### Cited Findings
- **Crash prediction.** A high crypto carry predicts future price crashes, and rising carry coincides with more expensive crash insurance. Carry is driven by demand from smaller, trend-chasing leveraged investors and by scarce arbitrage capital; interest-rate differentials explain little — [BIS WP 1087](https://bis.org/publ/work1087.htm); [CEPR DP20719](https://cepr.org/publications/dp20719)
- **Gap and past returns.** The perp-spot gap is larger after higher trailing 120-day returns (R² 0.07-0.33). The paper does not test whether the gap predicts future returns — [He et al. arXiv v5](https://arxiv.org/html/2212.06888v5)
- **Extreme funding, intraday (Memon, Anklesaria-Dalal & Mishra, AIJMR Vol 4, Aug 2026).** Binance BTCUSDT perp funding and spot at 15-minute frequency, 2019-09-10 to 2026-08-10. Extremes are defined ex ante as the bottom or top decile of current funding within the trailing 180-day distribution, with horizons from 15 minutes to 24 hours. After extreme negative funding, the mean 24h BTC return was +0.506%, significant under t, Wilcoxon and directional tests, after FDR adjustment, and in non-overlapping subsamples. In HAC regressions controlling for the prior 4h return, it adds about 0.49 pp of 24h return. Extreme positive funding showed no comparable effect. No cost-adjusted trading backtest is given — [ScholarBro abstract page](https://mail.scholarbro.com/p/241808-extreme-perpetual-futures-funding-and-subsequent-bitcoin-returns-intr); [AIJMR](https://www.aijmr.com/papers/2026/4/1493.pdf). This is a low-tier journal and the result has not been replicated.
- **Funding quintiles.** BTC forward returns by funding quintile on Binance 2020-2026 show "no reversal signal from high funding" — [zwmjj/funding-rate-arb](https://github.com/zwmjj/funding-rate-arb)
- **Funding asymmetry (Fuli Yang, SSRN, Sept 2026).** A one-standard-deviation increase in positive funding is associated with small negative coefficients for BTC and ETH. The author warns this is an association, "not... a trading rule" — [SSRN 7397158](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7397158)
- **K33 negative-funding regimes.** Defined as days when the 30-day average BTC funding is below 0. Buying during these regimes gave win rates of 83-96% over 30-360 day holds, against 55-70% for random entry dates since October 2018. Median and average returns were 1.84x to 6.27x those of random entries, with lower average maximum drawdown. The number of regimes, sample sizes and exact dates are not disclosed, and there are only a handful of episodes (2020, late 2022, 2026) — [The Block, 2026-05-06](https://www.theblock.co/news/markets/2026-04-15-bitcoin-breakout-odds-rise-negative-funding-streak-mirrors-bottoming-regimes-k33-397531); [The Block, 2026-05-06 streak article](https://www.theblock.co/news/markets/2026-05-06-bitcoin-longest-negative-funding-streak-this-decade-k33-flags-short-squeeze-risk-400182)
- **Counter-evidence.** The 2026 negative-funding record was followed by both a squeeze and further declines: BTC slipped to $79k on May 8, 2026 as negative funding set a 10-year record, then traded $63-77k from April to August — [CoinDesk 2026-05-08](https://www.coindesk.com/markets/2026/05/08/bitcoin-slips-to-usd79-000-doge-leads-majors-losses-as-negative-funding-rates-set-10-year-record); [CryptoBriefing](https://cryptobriefing.com/bitcoin-funding-rate-negative-spot-buyers/)
- **Funding forecastability (Emre Inan, SSRN).** Funding rates themselves are predictable: DAR models beat a no-change forecast on error and direction. This bears on carry timing, not on spot returns — [SSRN 5576424](https://papers.ssrn.com/sol3/Delivery.cfm/fe1e91db-33b4-40b5-9564-38425a2495fc-MECA.pdf?abstractid=5576424&mirid=1)
- **Fees can flip rankings.** In a roughly four-month BTC funding-forecast trading study, the strategy won with fees modelled (6.26% vs 4.26% annualised) but lost without fees (10.12% vs 16.65%). The evaluation window is very short — [Securities.io](https://www.securities.io/bitcoin-funding-rates-forecasting-trading-costs/)

### Inferences
- The most defensible directional use for a trend-follower is as a risk or regime overlay rather than a standalone alpha. Examples: cut or hedge long trend exposure when carry is in its top decile (BIS crash link), or allow a contrarian long when the 30-day average funding has been negative for weeks.
- The +0.5% 24h effect after bottom-decile funding is economically sizeable against perp taker fees (about 10 bp round trip at 5 bp per side). But events cluster, the journal is low-tier, and over 7 years the result is plausibly the product of a specification search (180-day window, decile cut, 24h horizon). Treat it as a hypothesis to test out-of-sample, not a proven edge.

### Gaps
- I found no peer-reviewed out-of-sample test of a funding-based directional strategy on BTC/ETH net of costs.
- The BIS crash-prediction coefficients (magnitude, horizon, crash definition) could not be extracted.

---

## 3. Open interest, long/short ratio and liquidation data as predictive signals

### Takeaway
The credible evidence is thin. I found no peer-reviewed, out-of-sample study showing that OI, retail or top-trader long/short ratios, or liquidation data predict BTC/ETH returns net of costs. What exists is event studies of liquidation cascades, which find no stable early-warning variable, plus vendor and blog heuristics. Treat any OI or L/S rule as unproven and likely data-mined.

### Cited Findings
- **Liquidation cascades (arXiv 2607.27070, July 2026).** Across seven crypto-perp liquidation cascades, early-warning signals are event-heterogeneous and "no variable is event-invariant". An out-of-sample check on August 2024 did not reproduce the October 2025 pattern. The top-trader long/short ratio was the only variable positive in both of those events, and only weakly — [arXiv 2607.27070](https://arxiv.org/html/2607.27070)
- **Heuristics.** Aggregate BTC OI at the top of its 90-day range "has often" preceded pullbacks within weeks, most strongly when funding is also elevated. OI should be normalised to its own recent range. No statistical test is given — vendor/blog summary in search results ([CoinUnited OI divergence guide](https://coinunited.io/en/research/crypto/crypto-open-interest-divergence-signals-guide-2026); [Sharpe.ai OI explainer](https://www.sharpe.ai/learn/futures-open-interest)) — weak
- **OI x funding regimes.** One study of March 2019 to February 2026 puts 43.3% of days in "OI up, funding positive" and 9.0% in "OI down, funding negative" (capitulation). It offers no out-of-sample test — search-result summary (source page not identified; weak)
- **OI and returns.** A blog study finds OI relates to stop-loss survival rather than raw returns (Spearman +0.12 at 30 days) — [CryptoScores blog](https://www.cryptoscores.com/blog/asymmetry-skew-stop-loss-hidden-predictive-signals-crypto-scores) — weak, not peer-reviewed
- **Liquidations.** Liquidations are often defined relative to OI in academic work, but descriptively rather than as a return predictor — [arXiv 2102.04591](https://arxiv.org/pdf/2102.04591)
- **Scale.** The October 2025 wipeout and the late-2026 picture of futures OI near yearly lows with bears paying to short fit the OI-reset narrative, but neither is a test — [FXStreet 2026-09-28](https://www.fxstreet.com/cryptocurrencies/news/bitcoin-bears-pay-to-bet-on-further-declines-as-futures-positions-near-yearly-lows-202609281229) (snippet only)

### Inferences
- If OI is used at all, the least data-mined form is as a conditioning variable on funding: for example, only act on a funding-extreme signal when OI is in the top or bottom of its 90-day range. Even this has no rigorous support, so any test needs walk-forward or holdout evaluation and a sample reaching back to 2019-2020.
- Binance's retail "long/short account ratio" and "top trader" ratio series are only available for recent history through the API, which makes long backtests hard. That is an inference from general knowledge of the API and is not sourced here.

### Gaps
- I found no Glassnode, Kaiko, Amberdata or Coinbase Institutional research with documented out-of-sample backtests of OI, L/S or liquidation signals.
- No source reports the correlation of OI-based signals with trend-following returns.

---

## 4. Exact testable rules with literature parameters, after-cost performance, and correlation with trend-following

### Takeaway
Documented rules are simple funding or deviation thresholds. On Binance, a carry rule of "enter at about 1 bp per 8h or more, exit at 0-0.5 bp" or "enter when trailing 7-day funding is at least 5% APR, exit when it is below 0%" has captured most of the available carry. Buy-and-hold carry has beaten switching after fees. Carry P&L is largely uncorrelated with the sign of BTC trends, but its yield is procyclical, and its crash risk clusters at trend reversals.

### Cited Findings

**Carry rules**
- **He et al. (deviation arbitrage).** Enter when the annualised perp-spot deviation ρ moves outside the round-trip-cost no-arbitrage bound (about ±179% annualised for the high-cost tier). Exit when ρ first returns to 0. The position is active about 20% (BTC) and 23% (ETH) of the time, with Sharpe 1.80 and 2.55 after high costs (2020 to March 2024, Binance hourly). A long-spot-only variant, which needs no spot shorting, has Sharpe 1.62 (BTC) and 2.23 (ETH) — [arXiv 2212.06888 v5](https://arxiv.org/html/2212.06888v5)
- **Funding-threshold carry (zwmjj, Binance 2020-2026).**
  - Rule: enter long spot / short perp when 8h funding is above 1.0 bp; exit when it falls below 0.5 bp. Fees are 4 bp per side per leg (16 bp round trip).
  - BTC: 9.0% a year (gross of cash), 30% exposure, 18 trades, max drawdown −0.28%.
  - ETH: 11.4% a year, 35% exposure, 14 trades, max drawdown −1.80%.
  - Best settings were entry 1.0 bp / exit 0.0 bp: BTC 9.50%, ETH 11.90%.
  - Lowering entry to 0.5 bp hurt badly: BTC 5.06% with a −11.9% drawdown over 297 trades; ETH 7.14% with −16.6%.
  - The author warns the plateau at 1-3 bp is an artefact of the 1 bp default point mass, the sample is too small, and earlier published figures had a timestamp-join bug. The repo's title mentions walk-forward testing, but no walk-forward results are reported — [zwmjj/funding-rate-arb](https://github.com/zwmjj/funding-rate-arb)
- **Trailing-funding switch (Ryad2, Binance BTC).** Enter when trailing 7-day funding is at least 5% APR; exit when it is below 0%. Net at 1x margin: 3.31% over ~3 years (6 round trips) and 1.12% over the last year, against 3.65% and 1.50% for always-on carry. The switching penalty is about equal to the extra fees — [Ryad2 issue #7](https://github.com/Ryad2/crypto-arbitrage-lab/issues/7)
- **Theoretical bounds.** The perp price is proportional to spot, with a constant set by the ratio of the interest rate to the funding-rate parameter. "Random-maturity arbitrage" bounds apply under trading costs — [He et al. arXiv abs](https://arxiv.org/abs/2212.06888)

**Directional rules from the literature (as described, not validated)**
- **Extreme-negative-funding long.** Compute the percentile of current Binance BTCUSDT funding within the trailing 180 days. When it is in the bottom decile at a settlement, go long and hold 24h. Expected gross return is about +0.5% per event (2019-2026, in-sample) — [Memon et al. 2026](https://mail.scholarbro.com/p/241808-extreme-perpetual-futures-funding-and-subsequent-bitcoin-returns-intr)
- **Negative-regime long (K33).** Accumulate BTC while the 30-day average funding is below 0. Holding periods of 30-360 days gave 83-96% win rates against 55-70% unconditional. Few episodes, sizes undisclosed — [The Block](https://www.theblock.co/news/markets/2026-05-06-bitcoin-longest-negative-funding-streak-this-decade-k33-flags-short-squeeze-risk-400182)
- **High-carry crash overlay (BIS).** High carry predicts crashes. No published threshold was found — [BIS WP 1087](https://bis.org/publ/work1087.htm)

**Correlation with trend-following**
- The carry trade's Sharpe ratio "is largely decoupled from the trend movements in the underlying BTC price". Carry was large and positive in both rising and falling epochs: 19.6% in the Apr-Jul 2021 sell-off, when long BTC returned −263% annualised (log), and 7.6% in the late-2021 to 2022 bear market — [Christin et al. 2022](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf)
- Carry level is procyclical: the gap rises after strong trailing 120-day returns ([He et al.](https://arxiv.org/html/2212.06888v5)), and carry is driven by trend-chasing leveraged demand ([BIS WP 1087](https://bis.org/publ/work1087.htm)). High carry precedes crashes, which are also the episodes where 4h trend-followers give back gains.

### Inferences
Candidate rules to test, my synthesis of the sources above:
- **Rule A: opportunistic carry.**
  - Signal: Binance BTC or ETH 3-day average funding, annualised.
  - Entry: when the signal exceeds about 15% (above the 10.95% baseline, so the excess pays for 30 bp of fees within about 3 weeks). Enter long spot and short USDT-M perp at 1x notional.
  - Exit: when the 7-day average falls below about 5%, or when two consecutive settlements are negative.
  - Benchmark: compare against always-on carry and against T-bills.
  - The literature suggests always-on carry may beat this net of fees, so test both.
- **Rule B: negative-funding contrarian long.** Go long the perp, which collects funding while funding is negative, when funding is in the bottom decile of its trailing 180 days. Two horizons to test:
  - A 24h hold (Memon et al.).
  - A regime version: long while the 30-day average is below 0, exit when it turns positive (K33).
- **Rule C: crowding overlay on the existing trend system.** When funding is above about 0.03-0.05% per 8h (3-5x baseline, about 33-55% a year) and OI is in the top of its 90-day range, halve trend-long size or tighten stops. Basis: the BIS crash finding plus the OI heuristics. The thresholds here are not from any published test.
- **Expected correlation.** Market-neutral carry P&L should have a near-zero sign correlation with 4h trend P&L, and a positive correlation in magnitude, because yields are highest in strong up-trends. Directional Rules B and C are explicitly anti-trend or crowding-conditioned, so they should be negatively or weakly correlated with trend at the points where trend is most exposed.
- The evidence base for a monthly-scale Sharpe above 1 net of costs in 2025-26 is weak for every rule above. Funding-carry yields in 2025-26 have been close to the risk-free rate.

### Gaps
- No source reports a measured correlation between funding carry returns and a CTA or time-series momentum index for BTC/ETH.
- No published, validated threshold exists for the BIS high-carry crash overlay.

---

## 5. Risks: counterparty, funding flips, ADL, margin and operations (Indian tax not covered)

### Takeaway
The main risks are venue risk (custody and exchange solvency), auto-deleveraging (ADL) that breaks the hedge, collateral depegs, margin spikes during sharp rallies, and long negative-funding stretches. October 10-11, 2025 was a live test: hedged shorts were ADL'd and Binance itself had collateral depegs.

### Cited Findings
- **ADL breaking hedges.** On October 10, 2025, "some of the best-hedged shorts found their positions reduced or entirely closed" by auto-deleveraging so exchanges stayed solvent. More than $19bn of leveraged positions were force-closed over October 10-11, about $10bn of it on Hyperliquid — [FTI Consulting](https://www.fticonsulting.com/insights/articles/crypto-crash-october-2025-leverage-met-liquidity)
- **How Binance ADL works.** Profitable positions are ranked by unrealised PnL and leverage and force-closed as a last resort. In a crash, the short perp leg of a carry trade is the profitable leg, so it is exposed — [Forklog](https://forklog.com/en/whales-adl-and-the-end-of-the-bull-what-really-happened-on-cryptos-black-saturday/)
- **Collateral depegs on Binance.** Binance linked part of the liquidations to the temporary depeg of USDe, bnSOL and wBETH used as collateral. It announced about $283m in compensation on October 13, 2025 — [Yahoo Finance / Binance statement](https://finance.yahoo.com/news/binance-pins-cryptos-worst-ever-085054129.html)
- **Margin and liquidation risk.** Arbitrage is risky because margins spike and positions get liquidated during drawdowns. This limits arbitrage capital and is part of why carry exists — [BIS WP 1087](https://bis.org/publ/work1087.htm)
- **No set unwind date.** The arbitrage is not riskless even without margin and costs, because there is no fixed date when the position converges — [He et al. arXiv abs](https://arxiv.org/abs/2212.06888)
- **Funding flips.** Funding was negative on 13-14% of Binance 8h settlements over 2020-2026 ([zwmjj](https://github.com/zwmjj/funding-rate-arb)) and on 14-23% in recent backtests ([Ryad2](https://github.com/Ryad2/crypto-arbitrage-lab/issues/7)). There were 67 or more consecutive days of negative 30-day average funding in 2026 ([The Block](https://www.theblock.co/news/markets/2026-05-06-bitcoin-longest-negative-funding-streak-this-decade-k33-flags-short-squeeze-risk-400182)).
- **Leverage policy.** Exchange leverage policy changes funding economics. Binance's July 2021 cut from 125x to 50x lowered carry returns — [Christin et al.](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf)
- **Rule-change fragility.** Carry rules tuned to Binance's 1 bp default rate are fragile to exchange formula changes. Binance revised its funding formula and mark price in September 2025 — [zwmjj](https://github.com/zwmjj/funding-rate-arb); [Binance 2025-09-18](https://www.binance.com/en-AE/support/announcement/detail/c00588a7e8504b3eb28d02a2da00530b)

### Inferences
- For a manual trader, the practical failure modes are an unmonitored short leg during a sharp rally (margin call or liquidation while the spot leg sits elsewhere) and ADL during a crash (the short is closed and the trader is left naked long). Mitigations: low perp leverage (1-2x), spot held on the same venue as collateral where allowed, alerts on margin ratio and ADL indicator, and cross-checking funding at each settlement.
- Holding both legs on one centralised exchange concentrates FTX-style custody risk. Splitting legs across venues reduces it but raises margin-transfer risk. I found no source for this in this session; it is general knowledge.

### Gaps
- No sources on the Indian tax treatment of funding income or perp P&L came up in this research, so it is not covered.
- No quantified loss data was found for delta-neutral retail books from the October 2025 ADL events.
