# New Systematic Predictors for BTC/ETH (published 2024 to late 2026), screened for a Binance USDT-M perp trader at 4h-1d horizons

Research date: 2026-11-29. Scope: about 19 search/fetch calls. SSRN and ResearchGate full texts returned HTTP 403 to the fetch tool, so most SSRN findings below rest on abstracts or search snippets, not full-paper reading. Coefficients quoted from snippets have not been checked against the PDFs.

Context: the trader already runs a 4h Donchian trend ensemble with meta-labeling, and has already rejected funding carry, long after extreme negative funding, buy-the-10-day-low, hour-of-day, day-of-week, slow 60-360d trend, and ETH/BTC ratio.

## Q1. What new predictors appeared in 2024-2026 academic and credible practitioner work?

### Takeaway
The main new academic topic in 2024-2026 is US spot Bitcoin ETF flows. The evidence on whether they predict returns is split, and the latest paper that aligns timestamps carefully (Sep 2026) finds flows mostly *follow* returns. Options-implied signals (risk reversal/skew, vol-of-vol) are the other active area. There, positive daily-horizon results come from working papers and a thesis, while a 2026 hourly Deribit study finds no robust directional signal. Out-of-sample evidence for on-chain cycle indicators (MVRV, Puell, Mayer), macro liquidity (M2, DXY), sentiment/Google Trends, and COT positioning is weak, unstable, or missing. A 2025 study of 141 variables found that fewer than half of the in-sample predictors survived out of sample.

### Cited Findings

**Spot BTC ETF flows (US ETFs launched Jan 2024)**
- Lim, "The Price Impact of Spot Bitcoin ETF Flows" (SSRN 6592830). Sample: Jan 2024 to Apr 2025, five largest US spot BTC ETFs. Flows predict next-day returns and the relation runs both ways. A $100M net inflow is associated with a 53 bp *same-day* BTC return. Unconditionally there is no post-flow reversal, but after controlling for future flows, individual flow shocks reverse significantly. — [SSRN 6592830](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830) (abstract via search snippet; full text 403)
- Fabus, Vartiak, Stalmasekova, Kicova, "Spot Bitcoin ETF Flows and Bitcoin Returns: Timestamp Alignment and Asymmetric Feedback" (SSRN 7545019, posted 30 Sep 2026). The paper corrects the mismatch between ETF trading hours and BTC's 24/7 market. The prior 24h BTC return, ending before the ETF trading day, predicts same-day flows. Lagged flows predict returns "only marginally". — [SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019)
- Conflicting snippet: the ML-Quant summary of the same Fabus et al. paper says "same-day flows predict next-day returns at 1.67 percentage points per billion of inflow". The two summaries disagree on how strong flow-to-return predictability is, so the PDF needs checking. — [ML-Quant summary](https://www.ml-quant.com/papers/ssrn/7545019/)
- Concordia University thesis, VAR on 494 trading days: once past returns are accounted for, ETF flows carry no incremental predictive information for future BTC returns. — [Concordia Spectrum](https://spectrum.library.concordia.ca/id/eprint/997714/)
- Oefele, "One year of Bitcoin spot ETPs" (Economics Letters, 2025): daily BTC price changes are the main driver of daily net fund flows, so causality runs from returns to flows. — [SSRN 5114273](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5114273)
- Mazur & Polyzos, "Spot Bitcoin ETFs: The Effect of Fund Flows on Bitcoin Price Formation" (SSRN 5452994; dated May 2024 in one listing, posted Sep 2025 in another): net ETF flows are a strong positive predictor of BTC price *levels*, not returns. That is a weaker claim and prone to spurious-regression problems. — [SSRN 5452994](https://papers.ssrn.com/sol3/Delivery.cfm/5452994.pdf?abstractid=5452994&mirid=1&type=2); [ResearchGate](https://www.researchgate.net/publication/395815410_Spot_Bitcoin_ETFs_The_Effect_of_Fund_Flows_on_Bitcoin_Price_Formation)
- No ETH-ETF-flow return-predictability paper turned up in this session.

**Stablecoin supply/issuance**
- The core reference is still pre-2024. Ante, Fiedler & Strehle (SSRN 3626969, 2020) ran an event study of 565 issuances of $1M or more across 7 stablecoins, Apr 2019 to Mar 2020. Returns dipped in the week before issuance, and positive abnormal returns appeared in the 24h around it. Issuance size was not significant. — [SSRN 3626969](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3626969)
- Griffin & Shams link Tether issuance to BTC price rises, framed as manipulation. Wei found no causal impact of Tether issuance on BTC returns. — [ResearchGate (Ante et al.)](https://www.researchgate.net/publication/347235109_The_Influence_of_Stablecoin_Issuances_on_Cryptocurrency_Markets); [arXiv 2507.13883 review](https://arxiv.org/pdf/2507.13883)
- Zhang (2025) is a newer VAR paper on BTC returns vs USDT/USDC *peg deviations*, daily 2020-2025. It is a different signal from issuance, and I could not access its results. — [ResearchGate](https://www.researchgate.net/publication/399220796_The_Impact_of_Stablecoins_on_Bitcoin_Returns_An_Empirical_Analysis_Based_on_VAR_Model)

**Options-implied signals (Deribit IV, skew/risk reversal, VoV, VRP)**
- SMU thesis, "Bitcoin options risk-reversal predictability": the risk-reversal spread (implied-vol skew) significantly forecasts daily BTC returns, with a positive sign (bullish skew precedes positive returns), after controls. The fetch returned an empty page, so the sample, tenor/delta definition, OOS R² and Sharpe are all unverified. — [SMU INK](https://ink.library.smu.edu.sg/cgi/viewcontent.cgi?article=1885&context=etd_coll)
- Atanasova, Miao, Segarra, Willeboordse, "What Do Crypto Options Tell Us? Risk Premia Implied by BTC Option Prices" (SSRN 6771170 / 6410838, 2025-2026): option-implied factors, especially vol-of-vol (VoV), predict BTC excess returns and outperform common sentiment and equity-style predictors. Variance alone does not explain expected returns in crypto, so higher risk-neutral moments add information. — [SSRN 6771170](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6771170); [SSRN 6410838 PDF](https://papers.ssrn.com/sol3/Delivery.cfm/6410838.pdf?abstractid=6410838&mirid=1)
- Counter-evidence, "Do hourly Bitcoin options forecast risk beyond a HAR benchmark?" (Finance Research Letters, 2026; hourly Deribit, 2020-2026): no signal robustly predicts return *direction*. The horizon-matched VRP proxy and 25-delta skew add little beyond IV for forecasting realized volatility. — [ScienceDirect S1544612326013814](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
- Related work: "Predicting Realized Variance Out of Sample: Can Anything Beat The Benchmark?" (arXiv 2506.07928) concerns volatility forecasting, not direction. — [arXiv 2506.07928](https://arxiv.org/pdf/2506.07928)

**On-chain cycle indicators (MVRV, Puell, Mayer, Pi Cycle, 200-week MA)**
- Molnar, "Bitcoin Runs on a Clock" (arXiv 2607.26188, Jul 2026, independent author): top-calling thresholds decay "precise, then early, then silent". MVRV peaks per cycle fell from 5.88 to 4.72 to 3.96 to 2.74. Every top-caller (MVRV>3.7, Mayer>2.4, Puell>4, Pi Cycle) was silent at the Oct 2025 top. RSI-14's 30-day rank IC went from +0.28 to -0.02. Only the halving "phase" keeps a meaningful t-stat; M2 and 10y-2y IC signs flip across epochs. — [arXiv 2607.26188](https://arxiv.org/html/2607.26188)
- Red flags in the same paper: three cycles only, ex-post dating, no cell in its 36-cell grid survives FDR control, HAC tests over-reject (empirical size 0.17-0.33 at nominal 0.05), one 526-day holdout, and the author runs a media channel promoting the framework. Its pre-registered BTC bottom window is 5 Oct to 16 Nov 2026, which is now testable. — [arXiv 2607.26188](https://arxiv.org/html/2607.26188)
- JRFM (2024), "Bitcoin Return Prediction: Is It Possible via Stock-to-Flow, Metcalfe's Law, Technical Analysis, or Market Sentiment?": S2F and Metcalfe explain returns in-sample but have little or no OOS predictive power. None of 15 variables beat a naive model OOS. — [JRFM 17(10):443](https://doi.org/10.3390/jrfm17100443)
- A 2025 attention-network study reportedly ranks the NVT Signal and MVRV Z-score as the most influential non-return predictors. This comes from a secondary source and I could not verify the original. — [search result summary; source unverified](https://arxiv.org/html/2505.20508)
- No out-of-sample academic test of SOPR, exchange netflows, miner flows or whale transfers was found in 2024-2026.

**Perp derivatives: OI, funding, liquidations**
- Inan, "Predictability of Funding Rates" (SSRN 5576424): double-autoregressive models forecast *next-period funding rates* for BTC perps on Binance and Bybit, out of sample, better than a no-change benchmark. This predicts funding, not price. — [SSRN 5576424](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5576424)
- Gornall et al. (Jan 2025), "Funding Payments Crisis-Proofed Bitcoin's Perpetual Futures": covers the funding-to-basis-to-OI mechanics, with no return-forecasting test. — [ResearchGate](https://www.researchgate.net/publication/388019725_Funding_Payments_Crisis-Proofed_Bitcoin's_Perpetual_Futures)
- "Perpetual Futures and Basis Risk: Evidence from Cryptocurrency" (AEA 2026 program, preliminary, May 2025): perps show frequent liquidations throughout, while quarterlies showed fewer after perps were introduced. This is microstructure, not prediction. — [AEA 2026](https://www.aeaweb.org/conference/2026/program/paper/ByyFEfr4)
- Christin et al., "The Crypto Carry Trade": perp returns split into funding and basis-change components, with funding driving most of the mean return. This is carry, which the trader has already rejected. — [CMU PDF](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf)
- Glassnode (Week 30, 2024) is descriptive practitioner work: sharp OI drops coincide with liquidation flushes, and funding is used to spot pivots. It has no tested rule. — [Glassnode](https://insights.glassnode.com/the-week-onchain-week-30-2024)
- An exchange explainer (Gate, Dec 2025) claims IV, skew, OI and funding have "significant predictive capabilities" but cites no studies. This is marketing-grade. — [Gate](https://web3.gate.com/en/crypto-wiki/article/how-do-crypto-derivatives-market-signals-like-funding-rates-and-open-interest-impact-bitcoin-price-predictions-in-2025-20251216)
- No 2024-2026 academic paper testing OI+funding combinations or liquidation-cascade rules for directional BTC/ETH returns with OOS evidence turned up.

**CME basis / COT positioning**
- After the ETF launch, CFTC "leveraged funds" shorts are largely the short leg of the cash-and-carry trade (long ETF, short CME), so they are not a directional bet. Both legs shrinking together marks a carry unwind. — [IA Journal](https://www.iajournal.net/bitcoin-basis-trade-smaller-largest-position/); [Oak Research](https://oakresearch.io/en/reports/markets/bitcoin-cot-futures-unwind-expiry-etfs-shed-1bn)
- TFF report for 17 Nov 2026: 19,257 CME BTC contracts open, leveraged funds net short 1,211, asset managers net long 2,285. Other sources report figures that conflict. — [TFTC](https://www.tftc.io/bitcoin-futures-leveraged-funds-short-cftc-fed-basis-trade)
- No study found that tests COT positioning as a BTC return predictor in 2024-2026.

**Macro lead-lag (global M2, DXY, Nasdaq)**
- arXiv 2512.22326 (Dec 2025), TimeXer transformer with global liquidity: reports a lead of about one quarter (a 12-week shift) from global M2 to BTC. The held-out test ran only 22 Jan to 21 May 2025 and was scored on MSE, with no trading test. — [arXiv 2512.22326](https://arxiv.org/html/2512.22326v1)
- Onramp (data through Jan 2026): month-to-month correlation between M2 growth and BTC returns is weak, though median returns are better in expanding-liquidity regimes. — [Onramp](https://onrampbitcoin.com/research/bitcoins-macro-liquidity-cycle)
- CryptoSlate: the best lags are about 6 weeks for M2 and about 1 month for DXY, with small correlations (0.16 and -0.20). — [CryptoSlate](https://cryptoslate.com/the-truth-about-when-m2-money-supply-and-the-dollar-move-bitcoin-price-what-influencers-arent-telling-you/)
- A Substack replication finds no full-sample result beats chance and the best lag shifts each cycle. Molnar 2026 likewise finds M2 IC signs flip across epochs. — [Substack](https://watchbmtv.substack.com/p/examining-the-relationship-between); [arXiv 2607.26188](https://arxiv.org/pdf/2607.26188)
- No Nasdaq-to-BTC lead-lag OOS study was found.

**Attention / Google Trends / social sentiment**
- "A Comprehensive Look at Bitcoin Return Predictability" (2025 preprint; daily data Sep 2014 to Apr 2025; 141 variables including Google Trends): 67 variables are predictive in-sample, but only 29 give significant OOS gains at one horizon or more. The identity of the survivors could not be retrieved (403). — [ResearchGate 396908181](https://www.researchgate.net/publication/396908181_A_Comprehensive_Look_at_Bitcoin_Return_Predictability)
- Earlier work: StockTwits sentiment is significant at 15-minute frequency but not at lower frequencies (Guégan & Renault 2021). There is no causality from social sentiment or Google Trends to returns for ten coins. Google Trends helps forecast *volatility*. — [ResearchGate FRL 2020](https://researchgate.net/publication/340026329_Does_investor_sentiment_on_social_media_provide_robust_information_for_Bitcoin_returns_predictability); [arXiv 2210.00883](https://arxiv.org/pdf/2210.00883); [ResearchGate GT vol](https://www.researchgate.net/publication/388137616_Google_Trends_and_Bitcoin_volatility_forecast_Google_Trends_v_prognoze_volatilnosti_bitkoina)

**Weekend / CME gap after the ETF launch**
- CME moved crypto futures to 24/7 trading on 29 May 2026, which removes the structural cause of the weekend CME gap. — [CryptoSlate](https://cryptoslate.com/cme-bitcoins-weekend-gap-dead-clearing-monday/); [ChartDojo](https://blog.chartdojo.io/cme-bitcoin-futures-24-7-weekend-gap-may-29-2026/)
- A claim that 86% of gaps filled in the first session when OI exceeded 25k contracts (2024-2025) is uncited and should be treated as unreliable. — [CryptoSlate](https://cryptoslate.com/bitcoin-starts-its-first-gapless-cme-week-as-the-market-searches-for-a-new-signal/)
- ETF-era BTC has deeper weekday liquidity and thinner weekends. — [CryptoSlate](https://cryptoslate.com/cme-bitcoins-weekend-gap-dead-clearing-monday/)
- No academic study of weekend returns before and after the ETF launch was found.

**Trend/TSMOM and ML (relevant to the existing system)**
- Bysik & Ślepaczuk (arXiv 2606.00060, May 2026): about 70k hourly BTCUSDT observations 2018-2026, XGBoost/LSTM/iTransformer, 27-fold walk-forward, 10 bp per trade. Naive sign-based strategies fail after costs. A cost-aware filter that trades only when the forecast magnitude exceeds a cost threshold restores profitability in some configurations; the best long-only XGBoost shows more than 65% annualised return and Sharpe above 1, though it is unclear whether this is net of costs. Bootstrap tests do not confirm model dominance. — [arXiv 2606.00060](https://arxiv.org/abs/2606.00060)
- Price-to-moving-average ratios forecast daily BTC returns in and out of sample, with Sharpe gains over buy-and-hold. This is older work found via search snippet. — [ResearchGate (BTC intraday TSMOM)](https://www.researchgate.net/publication/355603160_Bitcoin_intraday_time_series_momentum)
- Survey: Baquero (arXiv 2606.00071, May 2026) finds no peer-reviewed study shows robust superiority over the naive baseline across regimes at 1-6 month horizons. Daily predictability is "real" but may not survive costs. S2F failed formal OOS tests. — [arXiv 2606.00071](https://arxiv.org/abs/2606.00071)

### Inferences
- The newest and best-identified ETF-flow paper (Fabus et al., 2026) points to the return-to-flow direction. Any next-day flow effect is likely small and partly absorbed by the trader's existing 1-month momentum and breakout features. The conflicting summaries (marginal vs 1.67 pp per $1B) mean the PDF must be read before backtesting.
- The options-implied directional signals (RR skew, VoV) are the most plausible genuinely new 2024-2026 predictors, but the support comes from working papers and a thesis, and a 2026 FRL paper contradicts it at the hourly horizon. Daily horizon is where the positive claims sit.
- Most on-chain "cycle" indicators are low-frequency (weeks to months) and in decay. They fit the trader's rejected slow-trend bucket more than a 4h-1d system.

### Gaps
- Full texts of the SSRN papers (Lim, Fabus et al., Atanasova et al., Inan) were not readable (403). Sample splits, OOS R², and net-of-cost Sharpe are therefore unverified for all of them.
- No 2024-2026 ETH-specific predictor study was found. That covers ETH ETF flows, ETH options skew, and ETH on-chain data.
- No OOS academic tests were found for exchange netflows, SOPR, miner flows, whale transfers, OI+funding combos, or liquidation cascades.
- Not covered in this session: practitioner backtests from Kaiko, K33, Coinbase Institutional, Galaxy, CF Benchmarks, Amberdata or QuantPedia (budget limits).
- Nothing new was found on the trader's previously rejected funding-based or calendar signals beyond Inan (which forecasts funding, not price).

## Q2. Per-signal detail: rule, data, sample, IS vs OOS, net Sharpe, horizon, post-publication survival

### Takeaway
Almost none of the 2024-2026 studies found report a tradeable rule with net-of-cost Sharpe on perps. Most are predictive regressions or VARs. The only cost-aware trading result (Bysik & Ślepaczuk) is a generic ML-on-technicals study. Survival after publication is generally untested because the samples end in 2025. The one explicit decay study (Molnar 2026) shows on-chain thresholds dying.

### Cited Findings
| Signal | Rule/model reported | Sample | IS/OOS | Net-of-cost performance | Horizon | Post-pub survival / flags |
|---|---|---|---|---|---|---|
| US spot BTC ETF net flows | Regression of next-day BTC return on day-t flows; $100M inflow ≈ +53 bp same day — [SSRN 6592830](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6592830) | Jan 2024-Apr 2025 | In-sample regressions; no OOS reported in abstract | None reported | 1 day | Contradicted by timestamp-aligned study: lagged flows predict "only marginally" — [SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019); no incremental info in VAR — [Concordia](https://spectrum.library.concordia.ca/id/eprint/997714/) |
| ETF flows (timestamp-aligned) | Prior 24h return predicts flows; flows→next-day return 1.67 pp per $1B (per summary) — [ML-Quant](https://www.ml-quant.com/papers/ssrn/7545019/) | Not stated | Not stated | None reported | 1 day | Posted Sep 2026; summaries conflict |
| Stablecoin issuance events | Event study, ≥$1M mints — [SSRN 3626969](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3626969) | Apr 2019-Mar 2020 | IS event study | None | ±24h | Pre-2024; contested (Wei: no causality) — [arXiv 2507.13883](https://arxiv.org/pdf/2507.13883) |
| BTC options risk reversal | RR spread predicts daily returns, positive sign — [SMU](https://ink.library.smu.edu.sg/cgi/viewcontent.cgi?article=1885&context=etd_coll) | Unverified | Unverified | Unverified | 1 day | Thesis; hourly 25d skew adds nothing for direction — [FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814) |
| Option-implied VoV / higher moments | VoV predicts BTC excess returns — [SSRN 6771170](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6771170) | Unverified | Unverified | Unverified | Unverified | Working paper |
| MVRV / Puell / Mayer / Pi thresholds | MVRV>3.7 top, <1.0 bottom, etc. — [arXiv 2607.26188](https://arxiv.org/html/2607.26188) | Multi-cycle to 2026 | Expanding window; 2025-26 holdout | Power-law exposure Sharpe edge vs B&H −0.99→+0.12 across epochs | Weeks-months | All silent at Oct 2025 top; heavy data-mining flags |
| Global M2 lead | 12-week lead in transformer — [arXiv 2512.22326](https://arxiv.org/html/2512.22326v1) | Test Jan-May 2025 | OOS MSE only | None | ~1 quarter | Lag unstable across cycles — [Substack](https://watchbmtv.substack.com/p/examining-the-relationship-between) |
| Funding-rate forecasting | DAR model forecasts next funding — [SSRN 5576424](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5576424) | Binance/Bybit BTC | OOS | N/A (not a price signal) | 8h | Useful only for funding-cost estimation |
| 141-variable horse race (incl. Google Trends) | Predictive regressions — [ResearchGate](https://www.researchgate.net/publication/396908181_A_Comprehensive_Look_at_Bitcoin_Return_Predictability) | Sep 2014-Apr 2025 | 67 IS → 29 OOS-significant | Unverified | Multiple | Survivors not identified here |
| ML on hourly technicals + cost filter | XGBoost, trade only if forecast exceeds cost threshold — [arXiv 2606.00060](https://arxiv.org/abs/2606.00060) | 2018-2026 hourly | 27-fold walk-forward | Sharpe >1, >65% p.a. (net-of-cost status unclear); naive sign trading fails at 10 bp | 1h | Bootstrap: no formal model dominance |

### Inferences
- The flow-shock reversal in Lim (reversal once future flows are controlled for) is not directly tradeable, because it conditions on future flows.
- The cost-threshold execution filter in Bysik & Ślepaczuk applies directly to the trader's meta-labeling layer: skip trades whose predicted edge is below about 2×0.05% plus slippage. That is a sizing/filter improvement rather than a new alpha.

### Gaps
- Exact rules, OOS windows, and cost-adjusted Sharpe for the ETF-flow and options papers are unavailable without full texts.
- None of the studies test on Binance USDT-M perps specifically (funding drag included), except Inan, which forecasts funding.

## Q3. Which are implementable with free data and Binance perps at 4h-1d?

### Takeaway
Three candidates are worth a backtest, each implementable at a daily horizon. In priority order: (1) Deribit options-implied skew/risk reversal and VoV as daily directional or sizing features, (2) US spot ETF daily net flows as a meta-label feature, (3) the cost-threshold trade filter. Macro M2, on-chain cycle thresholds, COT, Google Trends, and the CME gap are poor fits, either because they are too slow, unstable, untested, or structurally dead (the CME gap since 29 May 2026).

### Cited Findings
- Options signals have support at the daily horizon ([SMU thesis](https://ink.library.smu.edu.sg/cgi/viewcontent.cgi?article=1885&context=etd_coll); [SSRN 6771170](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6771170)) and none at the hourly horizon ([FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)).
- The ETF-flow effect is at most a 1-day signal and is contested ([SSRN 7545019](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7545019); [Concordia](https://spectrum.library.concordia.ca/id/eprint/997714/)).
- The CME weekend gap has been structurally removed since 29 May 2026 ([ChartDojo](https://blog.chartdojo.io/cme-bitcoin-futures-24-7-weekend-gap-may-29-2026/)).
- After the ETF launch, COT leveraged-fund shorts mostly reflect basis-trade hedges, not directional views ([IA Journal](https://www.iajournal.net/bitcoin-basis-trade-smaller-largest-position/)).
- On-chain cycle thresholds have decayed and work only at month-to-cycle horizons ([arXiv 2607.26188](https://arxiv.org/html/2607.26188)).
- Naive daily or hourly sign trading is eaten by costs, while cost-threshold filters help ([arXiv 2606.00060](https://arxiv.org/abs/2606.00060)).

### Inferences
Data availability below is from general knowledge, not verified in this session; confirm before building.
- **Deribit options (RR25, DVOL, VoV)**: Deribit's public REST API offers free option chains, the DVOL index, and historical DVOL candles. Full historical per-strike IV usually requires Tardis.dev (paid) or storing your own snapshots. Suggested backtest: daily 25d RR (1-month tenor) z-score as an long/flat/short tilt or a meta-label feature on BTC and ETH perps. Deribit has ETH options, so the signal ports to ETH. Implementability: high at 1d.
- **ETF flows**: Farside Investors publishes free daily US BTC and ETH ETF flow tables (scrape). Flows become known after the US close (about 00:00-01:00 UTC), so align features to the next 4h/1d bar to avoid look-ahead. Fabus et al.'s timestamp critique is exactly this issue. Suggested test: the flow z-score as a meta-label feature, not a standalone rule. Implementability: medium. The likely edge is small and correlated with momentum.
- **Stablecoin supply**: DefiLlama has free stablecoin-supply endpoints, and Tether/Circle transparency pages are free. 2024-2026 OOS evidence is absent, so this is low priority. Test the 7-day change in USDT+USDC supply as a regime feature.
- **Funding/OI/liquidations**: Binance's free API covers fundingRate history, openInterestHist (limited lookback of about 30 days on the futures data endpoint; longer history via Binance Vision data dumps or Coinalyze free tier), and the liquidation stream (no historical archive). No new OOS academic support was found. Possibly useful as meta-label features (OI change × price change), but treat this as exploratory.
- **On-chain (MVRV, netflows, SOPR)**: Glassnode/CryptoQuant free tiers are daily and partly delayed, with higher resolution paywalled. Evidence is decaying and slow, so skip for a 4h-1d system.
- **Macro (M2, DXY)**: FRED is free, but the lag is unstable and the horizon is quarterly. Skip as a timing signal.
- **COT**: CFTC TFF is free and weekly with a Friday release (Tuesday data). It is contaminated by the basis trade. Skip.
- **Google Trends**: free via pytrends, but unstable and rate-limited, with weak OOS evidence. Skip.
- **Overlap**: anything momentum-like (price-to-MA, ETF flows that follow returns) is likely redundant with the existing Donchian + 1M momentum stack. Options-implied skew/VoV is the most orthogonal new information.

### Gaps
- No verified free source of long-history Deribit 25d RR at daily resolution was confirmed in this session.
- No source here quantified ETF-flow or options-signal performance net of Binance perp funding and 0.05% taker fees.
- ETH-specific evidence is missing for all signals.
