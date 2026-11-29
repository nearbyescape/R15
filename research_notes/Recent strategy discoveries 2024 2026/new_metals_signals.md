# New systematic signals for gold and silver (2024 to late 2026), for 4h to 1d XAUUSDT/XAGUSDT trading

Scope note: the research budget was about 16 tool calls, made on 2026-11-29. Overall, published, peer-reviewed, out-of-sample-tested 2024-2026 trading rules for gold and silver at 4h-1d horizons are scarce. Most 2024-2026 material is one of three things: (a) mechanism and post-mortem work, such as the BIS March 2026 analysis of the January 2026 crash; (b) volatility forecasting rather than return forecasting; or (c) vendor or Substack backtests with no holdout. The notes below separate these clearly. Already rejected ideas are not re-covered, except where new evidence appeared (real yields, under Q3).

---

## Q1. Positioning and flow signals (CFTC COT, ETF flows, central banks, Shanghai premium, India imports)

### Takeaway
I found no 2024-2026 peer-reviewed study with out-of-sample results showing that COT managed-money extremes or changes, ETF flows, or the Shanghai premium predict gold or silver returns at tradable horizons. The best recent evidence (Deutsche Bank and an academic holdings study) says ETF flows mostly follow price. The one 2026 COT "trend" backtest is in-sample and cost-free. Positioning looks more useful as a crash-risk and crowding indicator, especially retail/non-reportable longs, ETF premiums to NAV and leveraged-ETF rebalancing (BIS 2026), than as a directional timing rule.

### Cited Findings
- **COT managed-money change as a trend signal (Substack, published 2026-10-27).** Rule: at Friday's close, go long if net managed money (long minus short) rose versus the prior report and short if it fell. Markets were limited to commodities where price correlates at least 50% with net managed money, using the average of the 13-, 26- and 52-week correlations. The sample is 2021-2026, 18 commodities and 751 trades, with gold as the worked example. No aggregate return or Sharpe is given, there is no holdout or walk-forward test, the correlation filter is chosen on the same data it is evaluated on, and costs and slippage are not discussed. The author's conclusion: "when a trend exists, trade the trend… otherwise avoid the market." — [Just_The_Data Substack](https://justthedata001.substack.com/p/cot-research-does-managed-money-predict). **Flag: in-sample only, selection bias, no costs. Weak.**
- **COT extremes as a contrarian signal (vendor table).** When gold managed-money positioning sat at the bottom of its 52-week range, average next-4-week return was -0.6% and next-12-week return -0.9%, against +1.6% and +5.5% across all weeks. There were zero observations at the top of the range (index ≥ 90) in that sample. Over this period, low positioning was followed by weak returns, which is the opposite of a contrarian buy signal. — [cot-reports.com via search summary](https://cot-reports.com/cot-report-smart-money/gold/). **Flag: commercial site, small sample, no significance testing.** The same vendor ecosystem says positioning does not predict gold and silver prices "on its own" — [search summary of COT vendor pages](https://www.getarcresearch.com/commodities/gold/cot).
- **Academic COT evidence is older or indirect.** An AEA 2019 conference paper finds that managed-money positions in commodity futures (CFTC disaggregated data) help predict S&P 500 returns. It does not test gold returns. — [AEA 2019 paper](https://www.aeaweb.org/conference/2019/preliminary/paper/KkfN9BAN). A Journal of Futures Markets paper (Wang, Yau and Baptiste) on extreme positions preceding reversals is cited by vendors, but I could not verify it this session.
- **COT timing constraint.** Positions are recorded as of Tuesday's close and published Friday afternoon, so each report is about 3 days stale on release — [search summary, COT vendor guide](https://vertdata.com/public/blog/cot-report-institutional-investors-guide).
- **Latest COT level (example of available data).** COT report for 2026-10-27: gold net +105,562 and silver +3,321 contracts (aggregator) — [The Vault Report](https://thevaultreport.com/cot).
- **ETF flows mostly follow price.** Deutsche Bank analysis, as summarised secondhand, says gold price changes lead ETF flows rather than the reverse — [Tickmill summary of Deutsche Bank](https://www.tickmill.com/blog/institutional-insights-deutsche-bank-who-drives-gold-prices). A ResearchGate study of ETF holdings finds that changes in ETF positions are not the main cause of gold price changes, although ETF *size* Granger-causes gold prices — [ResearchGate: Gold ETF Holdings and Gold Price Dynamics](https://www.researchgate.net/publication/396998882_The_Relationship_Between_Gold_ETF_Holdings_and_Gold_Price_Dynamics). A Granger mediation study finds that the effect of global economic policy uncertainty on gold disappears once ETF demand is controlled for, so ETFs act as the transmission channel — [HRMARS paper](https://hrmars.com/papers_submitted/25860/impact-of-global-economic-policy-uncertainty-on-gold-prices-a-granger-mediation-analysis-of-gold-demand.pdf).
- **Retail flows and ETF premiums as crash precursors (BIS Quarterly Review, March 2026).** Retail investors were the main source of inflows to gold and silver funds before the January 2026 correction, while institutional investors held steady or cut exposure. Non-reportables (small speculators) were long silver futures going into the sell-off. Managed money (CTAs and institutions) cut longs, and dealers reduced shorts. Gold and silver ETFs traded at **sustained premiums to NAV** (one-sided buying). In late January these premiums compressed quickly, and silver ETFs moved to pronounced discounts. The "leverage rebalancing multiplier" for leveraged-ETF rebalancing flows doubled over 2025. BIS describes mechanisms only and does not claim these indicators reliably predict reversals. — [BIS QR March 2026, "Boom and bust of the recent silver and gold rush"](https://bis.org/publ/qtrpdf/r_qt2603w.htm).
- **Shanghai premium: conflicting evidence.** LBMA Alchemist (undated) tested daily LBMA price changes against SGE premiums and found an asymmetry. Within a 10-day window, gold fell on average only $1 after days with an SGE premium of 1% or more, but fell $14 after discounts larger than 0.2% — [LBMA Alchemist issue 83](https://www.lbma.org.uk/alchemist/issue-83/links-between-the-chinese-and-international-gold-prices). Goldman Sachs (August 2025, as summarised) argues that a Shanghai-London premium does not produce sustained moves in the global price because emerging-market buyers do not set global direction. In its view the premium reflects import quotas, for example above $120/oz on 2023-09-14 when quotas tightened — [search summary of GS note, via cfsrating primer](https://www.cfsrating.com/media/surgcf1z/precious-analyst_-gold-market-primer.pdf). **Flag: the LBMA test is old, the sample is unclear, the effect is small in dollar terms, and I found no out-of-sample test.**
- **Central bank buying is structural, not a timing signal.** Central banks bought more than 1,000 t a year for three straight years, double the 2010-2021 average of 473 t a year — [RBC Wealth Management, June 2025](https://www.rbcwealthmanagement.com/en-eu/?p=17994). Total gold demand exceeded 5,000 t for the first time in 2025, with central banks about 17% of it (WGC data cited by the Central Bank of Malta) — [Central Bank of Malta Staff Insight 15-26](https://www.centralbankmalta.org/site/Publications/Staff-Insights/15-26.pdf).

### Inferences
- COT is weekly and about 3 days stale, so at best it works as a **regime or size modifier** on a 4h Donchian system, not as an entry trigger. A testable form: reduce the long size multiplier when silver non-reportable net long is in the top decile of its 3-year range **and** managed money has been cutting for 2 or more weeks. That is the divergence BIS documented before the January 2026 crash. This is one historical episode, so treat it as a hypothesis.
- **ETF premium/discount to NAV** (for example SLV and GLD premium, or Asian silver ETF premiums) is the most promising new crowding gauge from 2026. It is daily, and it showed one-sided buying before the crash and a fast collapse at the top. None of the sources test it, so it needs its own backtest.
- ETF flows, central bank purchases and India imports are monthly or quarterly and lag price. I found no evidence of 4h-1d predictive value, so they are best treated as long-horizon context only.
- Free data (from prior knowledge; URLs not re-verified this session): CFTC disaggregated COT history at cftc.gov (free, weekly); WGC Goldhub ETF holdings and flows (free with registration, monthly, with some daily series); GLD and SLV daily holdings on the issuer sites (free); SGE premium on WGC Goldhub China pages (free, daily-ish); India imports from the Ministry of Commerce (monthly, revised).

### Gaps
- I found no peer-reviewed 2024-2026 out-of-sample COT study for gold or silver. The Wang/Yau/Baptiste JFM citation is unverified.
- India import data: I found no recent predictive study.
- SGE withdrawal data: I found no recent predictive test.
- The BIS "leverage rebalancing multiplier" construction and data are not public in the summary.

---

## Q2. Options-implied signals (GVZ, skew, risk reversals)

### Takeaway
The 2024-2026 literature uses GVZ almost entirely to forecast **volatility**, not returns. Evidence that GVZ predicts gold returns is old (a volatility risk premium paper from about 2017) or paywalled. The most practical use for a trend trader is volatility-targeted sizing and risk control, not direction.

### Cited Findings
- **QuantSeeker (2026-01-29), "GVZ and Gold Returns."** Uses daily GVZ and GLD returns with "straightforward portfolio tests" and outlines a "possible risk-control application." Rules and results are behind a paywall and could not be verified — [QuantSeeker](https://www.quantseeker.com/p/gvz-and-gold-returns). **Flag: unverifiable.**
- **Gold volatility risk premium (implied minus realised, built from GVZ).** Published around 2017, this paper finds the gold VRP predicts future returns of precious metals, other commodities, currencies and equities, with a positive relationship — [ScienceDirect: Volatility risk premia and future commodity returns](https://www.sciencedirect.com/science/article/abs/pii/S0261560617301298). **Flag: pre-2024, sample ends before the current regime.**
- **GVZ forecasts gold volatility well.** GVZ beats jumps in forecasting Shanghai gold futures volatility (Luo, Qin and Ye 2016) — [Finance Research Letters](https://www.sciencedirect.com/science/article/abs/pii/S154461231630112X). CBOE gold and silver implied volatility help forecast Chinese gold futures volatility (HAR and Ridge models) — [ScienceDirect 2020](https://www.sciencedirect.com/science/article/abs/pii/S1544612319305793).
- **2025 thesis (Lund University)** forecasts GVZ itself (persistence and cross-market information), not gold returns — [Lund thesis](https://lup.lub.lu.se/student-papers/record/9231832/file/9231839.pdf).

### Inferences
- For the trader's ML sizing layer, **GVZ level and GVZ minus 20-day realised volatility (VRP)** are cheap, free daily features. The expected benefit is better volatility targeting and drawdown control, not direction. Note that GVZ is computed on GLD options, which trade during US hours only, so it is a daily-close feature for a 24/7 perpetual.
- Silver has no liquid free implied-vol index (the CBOE silver VIX VXSLV was discontinued, from prior knowledge, not re-verified), so GVZ would have to serve as a proxy for XAG.
- Free data: GVZ daily close is on FRED (series GVZCLS) and Cboe (from prior knowledge). CME skew and risk-reversal data are generally not free (CME DataMine and CVOL are paid).

### Gaps
- I found no 2024-2026 study on CME gold option skew or risk reversals predicting returns or trend persistence.
- I found no out-of-sample test of GVZ-based return timing after 2020.

---

## Q3. Macro lead-lag in the 2024-2026 regime (USD, 10y yield, Fed expectations, GPR, BTC)

### Takeaway
The macro linkages proved unstable over 2022-2026. Real yields decoupled from gold from 2022 to 2025 (correlation fell from about 84% to single digits), though Heraeus reports the link has partly reasserted itself after the 2026 correction. USD remains a modest same-day co-mover rather than a lead indicator. The GPR index has out-of-sample value for gold **volatility and tails**, but negligible directional value. I found no robust simple timing rule with 2024-2026 out-of-sample evidence.

### Cited Findings
- **Gold and real yields.** The correlation was about 84% over 2005-2021, about 3% over 2022-2023 and about 7% from 2024 onward (RBC, June 2025). RBC attributes the shift to central bank buying, geopolitics and diversification — [RBC Wealth Management, "Gold's regime change?"](https://www.rbcwealthmanagement.com/en-ca/?p=28896). This is consistent with the earlier rejection of real-yield timing.
- **New evidence (November 2026).** Heraeus says the gold-real yield relationship broke down during the 2022-2025 rally but "has reasserted itself" after the recent correction. It puts the daily gold-DXY correlation at -0.31 since 1990 and -0.43 in 2026 to date. Its framing: "gold follows the dollar short-term, real yields over the long haul" — [Kitco, 2026-11-18](https://www.kitco.com/news/article/2026-11-18/gold-price-follows-dollar-short-term-real-yields-over-long-haul-heraeus). **Flag: secondhand summary, contemporaneous correlation, not a lead-lag test.**
- **CME Group (2025)** argues that central bank diversification away from dollar reserves supports gold regardless of the dollar, and that the correlation could stay fluid — [CME OpenMarkets](https://www.cmegroup.com/openmarkets/metals/2025/Gold-and-the-US-Dollar-An-Evolving-Relationship.html).
- **GPR and gold returns.** A preprint with data through December 2025 runs quantile regressions on the Caldara-Iacoviello news GPR. The GPR slope is near zero at low quantiles and more positive toward upper-middle quantiles. Its rolling out-of-sample evaluation covers quantile and VaR forecasts, not point returns — [Research Square preprint rs-8756636](https://www.researchsquare.com/article/rs-8756636/v1). **Flag: not peer-reviewed.** A small independent study (about 94 monthly observations, 2018-2026) finds GPR conditions the gold return distribution but its "directional predictive power is negligible" — [rahulsp.com](https://rahulsp.com/papers/gpr-gold). **Flag: non-peer-reviewed, tiny sample.** GPR indices improve gold *volatility* forecasts (Research in International Business and Finance, 2023) — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0275531922002434).
- **Policy-surprise asymmetry (Fed expectations channel).** A 2024 International Review of Financial Analysis paper finds gold reacts more strongly to looser-than-expected FOMC decisions than to tighter ones. Gold price and volatility keep adjusting for more than 5 minutes after the shock, "suggesting potential short-term inefficiencies" — [ScienceDirect S1057521924004186](https://www.sciencedirect.com/science/article/abs/pii/S1057521924004186).

### Inferences
- A defensible use is a **regime feature** in the ML sizing layer, not a stand-alone rule. One candidate is the rolling 60-day correlation of gold returns with DXY and with 10y TIPS yields. When gold is trading "macro-driven" (correlation strongly negative), trend signals in the dollar may transfer; when it is decoupled, rely on own-price trend. This is untested.
- GPR is monthly (with a daily version), free at matteoiacoviello.com (prior knowledge). Its evidence supports **vol scaling** (widen stops or cut size when GPR spikes), not direction.
- BTC-gold: I found no 2024-2026 study with a tradable lead-lag rule.

### Gaps
- BTC-gold relationship: no relevant 2024-2026 study found within the budget.
- Fed funds futures and expectations as a gold timing rule: no out-of-sample study found.
- No lead-lag (as opposed to contemporaneous) test of DXY or 10y yield on gold at 4h-1d for 2024-2026 was found.

---

## Q4. Volatility and regime: silver's 2025-2026 boom and bust, gold's run to about $5,600

### Takeaway
The January 2026 top and crash in gold and silver was driven by leverage and flows: retail and leveraged-ETF crowding, margin hikes and a forced-liquidation loop. Formal bubble tests (GSADF) up to April 2025 found no significant bubbles and only identify them after the fact. The usable lessons are crowding and margin-based **risk filters** for a trend system, not a reversal-timing model.

### Cited Findings
- **Peak and crash timeline (Reuters, 2026-02-02).** Records on Thursday 2026-01-29: gold at $5,594.82/oz and silver at $121.64/oz (platinum hit $2,918.80 on 01-26). On Friday 2026-01-30, spot gold fell more than 9% (its sharpest one-day drop since 1983) and silver fell 27% (worst daily fall on record), triggered by the Warsh Fed nomination. On Saturday CME raised COMEX gold margins from 6% to 8% and silver (SI) from 11% to 15%, effective after Monday's 02-02 close. On Monday at 05:04 GMT, spot gold was at $4,686.51 and silver at $78.96 (down a further 6.7%). Analyst Tim Waterer said Warsh was the trigger but forced liquidations and margin hikes explained the scale — [Reuters via Investing.com](https://www.investing.com/news/economy-news/gold-silver-selloff-deepens-after-cme-hikes-margins-4477801).
- **Further margin hike.** A third hike in under two weeks took silver to 18%, announced 2026-02-06 — [GoldSilver.com](https://goldsilver.com/industry-news/article/what-are-margin-requirements-why-cmes-hike-triggered-a-silver-crash/). **Flag: dealer blog. Drawdown figures across sources range from about 31% to about 46% from the peak, and the trough from about $57 to the low $70s, so they conflict.**
- **December 2025 precursor.** CME margin hikes in late December 2025 coincided with a silver flash crash to $73.72 (2025-12-29) — [MarketMinute/FinancialContent](https://markets.financialcontent.com/stocks/article/marketminute-2025-12-29-the-silver-squeeze-of-2025-cme-margin-hikes-trigger-flash-crash-to-7372-amid-silver-thursday-fears). **Flag: syndicated content.**
- **BIS mechanism.** Silver roughly doubled over 2025, then rose more than 50% in January 2026 before an about 30% one-day drop. Amplifiers were daily leveraged-ETF rebalancing and margin-triggered liquidations, especially in silver. Rising variation margin plus initial margin hikes created a "self-reinforcing loop of lower prices and further margin calls." Retail drove the inflows while institutions and managed money de-risked — [BIS QR March 2026](https://bis.org/publ/qtrpdf/r_qt2603w.htm).
- **Bubble tests.** RTADF, SADF and GSADF found no statistically significant bubbles in gold, silver, platinum or palladium over 2023-05-05 to 2025-04-15 — [Journal of Research in Business (Dergipark)](https://dergipark.org.tr/en/pub/jrb/article/1724820). Lower news-based economic sentiment raises the probability of bubbles in gold and platinum (not silver). Gold and silver bubble episodes correlate at about 0.5 — [Financial Innovation 2022](https://link.springer.com/article/10.1186/s40854-022-00341-w).
- **Later drawdown claim.** A promotional piece claims a correction of about 32% in gold and about 60% in silver from their peaks — [GoldInvest](https://goldinvest.de/en/gold-price-poised-for-another-mega-rally-ai-crash-could-mark-the-turning-point). **Flag: promotional, unverified.**

### Inferences
- The candidate regime filters below are derived from the BIS mechanism and are **untested hypotheses with a sample of one or two episodes**.
  1. **Parabolic-extension filter:** cut new long size or tighten trailing stops when the 20-day return exceeds a high threshold (silver rose more than 50% in January 2026) **and** realised volatility is rising.
  2. **Crowding filter:** ETF premium to NAV persistently positive, plus non-reportable net long at an extreme, plus managed money cutting.
  3. **Margin-hike event filter (see Q5).**
- A 4h Donchian breakout system would likely have been long into 2026-01-29. A one-day 27% silver gap-like move would blow through ordinary stops, especially on a perp with 24/7 trading and its own liquidation engine. Position caps per unit of realised volatility matter more than entry timing.
- Because GSADF is retrospective, it is unsuitable as a live filter unless run strictly in real time with a fixed critical-value rule.

### Gaps
- I found no peer-reviewed 2025-2026 study on trend persistence versus reversal in gold and silver after the 2026 crash.
- No verified post-crash price path for silver after February 2026 was obtained in this session.

---

## Q5. Event effects (FOMC, CPI, NFP, month-end, CME margin changes, rolls)

### Takeaway
2024 academic work confirms that gold reacts sharply and asymmetrically to FOMC and to US macro surprises (NFP, CPI, GDP), with post-announcement adjustment lasting minutes. I found no 2024-2026 evidence of a tradable pre-FOMC drift in gold. The pre-FOMC equity drift itself has decayed recently. CME margin hikes during extended rallies are the most important documented 2025-2026 event risk. Month-end, quarter-end and roll effects lacked 2024-2026 evidence in this search.

### Cited Findings
- **FOMC.** Gold responds more to dovish than hawkish surprises, with price and volatility adjustment continuing for more than 5 minutes (2024) — [IRFA, ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1057521924004186). Lucca-Moench find no pre-FOMC drift in Treasuries or money-market futures (only equities) — [JF 2015 PDF](https://www.emanuelmoench.com/documents/Lucca_Moench(JF2015).pdf). A 2024 Applied Economics paper shows "a diminishing effect of the pre-FOMC announcement drift in the more recent time frame" — [Taylor & Francis](https://www.tandfonline.com/doi/full/10.1080/00036846.2024.2322573).
- **NFP and CPI.** An EFMA 2024 paper finds negative intraday gold jumps are linked to NFP, GDP and FOMC surprises. News with greater dispersion of forecasts drives jumps more strongly — [EFMA 2024 paper](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2024-Lisbon/papers/EFMA_COMPLETEMANU_NSOBTI.pdf). A conference paper finds CPI has the largest gold impact at 5- and 30-minute windows, while most other indicators had little effect over the day — [Atlantis Press](https://www.atlantis-press.com/article/126008582.pdf). Practitioner data: the median H4 candle containing an NFP release spanned $69.0 against $35.5 for a normal candle in that slot (about 1.9x), while CPI candles were about 1.5x — [Golden Viper EA blog](https://goldenviperea.com/blog/gold-trading/gold-trading-news-events). **Flag: vendor blog, no methodology.**
- **CME margin changes.** Hikes from 6% to 8% (gold) and 11% to 15% (silver), announced 2026-01-31, plus a further silver hike to 18% announced 2026-02-06, accompanied the deepening sell-off — [Reuters via Investing.com](https://www.investing.com/news/economy-news/gold-silver-selloff-deepens-after-cme-hikes-margins-4477801); [GoldSilver.com](https://goldsilver.com/industry-news/article/what-are-margin-requirements-why-cmes-hike-triggered-a-silver-crash/). BIS identifies initial-margin hikes as part of the deleveraging loop — [BIS](https://bis.org/publ/qtrpdf/r_qt2603w.htm).

### Inferences
- With about 0.05% taker per side (about 0.10% round trip) and manual execution, minute-scale FOMC or CPI reaction trades are not realistic. Event dates are better used as **filters**: avoid opening new breakout entries in the 4h bar containing NFP, CPI or FOMC, or size down. NFP 4h ranges are roughly double normal, so false breakouts and stop-outs are costlier. Expected value is untested.
- **Margin-hike rule to backtest:** after a CME initial-margin increase in gold or silver that is announced while price is near its 20-day high, cut long exposure or tighten stops for N days. CME publishes margin advisories free (cmegroup.com clearing notices; prior knowledge). The episodes are few (2011, 2020, late 2025, early 2026), so overfitting risk is high.
- Roll periods: XAUUSDT/XAGUSDT perps have no roll, but COMEX-based history has roll gaps. Back-adjust the continuous series before backtesting Donchian channels on COMEX history.

### Gaps
- I found no 2024-2026 study on month-end or quarter-end rebalancing effects in gold or silver.
- No 2024-2026 roll-period study was found.
- I found no cost-inclusive Sharpe for any event rule.

---

## Q6. Signal inventory summary (rule, data, sample, out-of-sample status, costs, data-mining risk)

### Takeaway
None of the candidate signals has 2024-2026 out-of-sample, after-cost evidence at 4h-1d. The strongest-supported *uses* are risk and sizing overlays (GVZ and VRP, GPR spikes, margin-hike and crowding filters), not new directional alphas. All rules below need the trader's own walk-forward test.

### Cited Findings
- COT managed-money change trend rule: 2021-2026, in-sample, no costs — [Just_The_Data](https://justthedata001.substack.com/p/cot-research-does-managed-money-predict).
- COT bottom-of-range: negative forward returns, vendor sample — [cot-reports.com](https://cot-reports.com/cot-report-smart-money/gold/).
- ETF flows lag price — [Tickmill/Deutsche Bank](https://www.tickmill.com/blog/institutional-insights-deutsche-bank-who-drives-gold-prices).
- SGE premium asymmetry, small dollar effect — [LBMA Alchemist](https://www.lbma.org.uk/alchemist/issue-83/links-between-the-chinese-and-international-gold-prices).
- GVZ: volatility forecasting with strong evidence; return forecasting old or paywalled — [ScienceDirect VRP](https://www.sciencedirect.com/science/article/abs/pii/S0261560617301298), [QuantSeeker](https://www.quantseeker.com/p/gvz-and-gold-returns).
- GPR: volatility and tails yes, direction no — [Research Square](https://www.researchsquare.com/article/rs-8756636/v1), [rahulsp](https://rahulsp.com/papers/gpr-gold).
- Crowding, leverage and margin mechanism behind the January 2026 crash — [BIS QR March 2026](https://bis.org/publ/qtrpdf/r_qt2603w.htm).

### Inferences
| Signal | Proposed rule (my construction) | Free data | Evidence quality | Data-mining risk |
|---|---|---|---|---|
| COT MM weekly change | Long-bias only if ΔnetMM > 0 and price above 20-week MA; size modifier only | CFTC (free, weekly, 3-day lag) | In-sample blog, no costs | High |
| Silver crowding | Size down if non-reportable net long in top decile and MM net falling 2+ weeks and SLV premium > 0 for 5+ days | CFTC; ETF NAV/price (free) | One episode (BIS 2026), mechanism only | High |
| GVZ / VRP | Volatility-target position size using GVZ; reduce size when GVZ jumps more than X% day over day | FRED GVZCLS (free, daily) | Volatility forecasting: good; return: weak | Low (as sizing) |
| GPR spike | Widen stops or cut size when daily GPR is above its 95th percentile | Iacoviello site (free) | Volatility/tail out-of-sample in preprint | Medium |
| Event blackout | No new entries in the 4h bar spanning NFP, CPI or FOMC | Econ calendars (free) | Volatility effect documented; P&L untested | Low |
| CME margin hike | After a hike near 20-day highs, tighten trailing stops or halve size for 5 days | CME notices (free) | Very few episodes | High |
| SGE premium | Avoid shorts when SGE premium ≥ 1%; avoid longs after discount > 0.2% (10-day window) | WGC Goldhub (free) | Old, in-sample, small effect | Medium-high |
| DXY/real-yield correlation regime | Feature: rolling 60-day correlation fed to the ML sizer | FRED DTWEXBGS, DFII10 (free) | Correlations unstable 2022-2026 | Medium |

### Gaps
- I could not obtain any after-cost Sharpe ratios for gold or silver signals from 2024-2026 sources. Journal of Futures Markets, Resources Policy and Journal of Commodity Markets papers from 2024-2026 were not reached within the budget. A targeted Google Scholar/SSRN pass is recommended ("gold futures return predictability 2025", "speculative positioning silver 2025", "gold implied volatility return predictability").
- WGC research on ETF flows and price elasticity (the Gold Return Attribution Model, GRAM) was not reviewed in this session.
