# Recent (2024-2026) CTA / Quant Innovations Relevant to a 4h Donchian Trend Ensemble on BTC, ETH, Gold, Silver (Binance USDT-M perps, ~5 bps taker)

Context for the reader: the target system is a 4h Donchian breakout ensemble (20/55/100 bars), 200-EMA filter, 6x ATR trailing stop, portfolio vol target, ML meta-label sizing. Earlier work found that vol targeting adds little Sharpe, slow 60-360d sleeves were flat recently, and live Sharpe is about half of backtest. Research date: 2026-11-29. About 19 tool calls were used. Several primary sources (SSRN pages, Aspect PDFs, Advisor Perspectives) returned 403 or binary data. Where text was recovered locally (the Concretum crypto paper, via pdftotext), numbers are quoted from it directly.

## 1. Trend-following design advances 2024-2026 (signal shape, speed mix, crowding and crash risk)

### Takeaway
The best recent evidence is about **which speeds to hold**, not about new signal families. Short (about 20d) and very long (250-500d) sleeves look complementary. The medium band (about 125d) looks redundant. In traditional futures, the edge of fast trend (5-20d) has collapsed since about 2009. In crypto, fast Donchian lookbacks (5-30d) were the strongest through March 2025. The 2024-25 CTA drawdown (SG Trend about -20%) is described by managers as whipsaw from policy reversals, not crowding. Nothing found in 2024-26 gives rigorous out-of-sample support for "trend + reversal" blends, acceleration/curvature signals or sigmoid mapping in crypto or metals.

### Cited Findings
**The 2024-25 drawdown and what managers concluded**
- The SG Trend Index fell 20.4% from May 2024 to May 2025, its second-largest drawdown since 2000 (Cambridge Associates, 2025). — [Cambridge Associates](https://www.cambridgeassociates.com/insight/does-trend-followings-recent-struggle-signal-that-the-strategy-is-structurally-broken/)
- Man AHL (Korgaonkar, "Trend Following and Drawdowns: Is This Time Different?", about June 2025) puts the rolling 12-month trend return at -18.6% to 30 Apr 2025. Only two earlier rolling-12m windows were worse than -15%, the worst being -16.0% in Jan 2019. After past rolling-12m drawdowns of more than 10%, the next 12 months averaged +9.8%. — [Man Group](https://www.man.com/insights/is-this-time-different)
- Same Man paper: it blames "on/off US policy dynamics" whipsaws. It finds no crowding signal: CTA AUM share and CTA share of futures volume are not elevated, and the flow-to-performance correlation is -0.1. A 20%-drawdown cut-out rule cost an average of 2.2% per year across 10,000 simulations. In a 0.5-Sharpe, 10%-vol strategy, the chance of a 20%+ drawdown somewhere in 25 years is about 4 in 5. **Caveat:** this is advocacy from a trend manager, and the simulations assume iid normal returns. — [Man Group](https://www.man.com/insights/is-this-time-different)
- Man also states that a short-term trend system (peak weight at about 2 days) "has lost its edge since 1960… We shouldn't expect this anomaly to return." — [Man Group](https://www.man.com/insights/is-this-time-different)
- In April 2025 the SG Trend Index fell about 4% after about -2.5% in Q1. It was down more than 8% YTD by late May 2025, while the SG Short-Term Traders Index was roughly flat in May. — [Alternatives Watch, 2 Jun 2025](https://www.alternativeswatch.com/2025/06/02/trend-following-hedge-funds-endure-more-pain-societe-generale-indices/)
- The HFRX Macro/CTA Index fell 3.01% in April 2025, attributed to systematic trend managers. — [HFR](https://www.hfr.com/?p=39180)
- The 90-day tariff pause and the month-end equity rebound reversed April's moves. Trend books were positioned correctly for the selloff and were then hurt by the policy U-turn. Sources disagree on how to read this: Advisor Analyst argues there is no crowding; Cambridge says research and technology have limited crowding. — [HedgeNordic](https://hedgenordic.com/?p=44399); [Advisor Analyst](https://advisoranalyst.com/?p=167586); [Cambridge Associates](https://publishedresearch.cambridgeassociates.com/?p=19140)
- AQR's trend strategy (Helix) reportedly gained 7.4% in H1 2025 while peers lost. Coverage credits a signal mix that includes fundamental as well as price trends. **This is press coverage; no AQR methodology document was found.** — [Alternatives Watch, 7 Jul 2025](https://www.alternativeswatch.com/2025/07/07/aqr-management-beats-trend-following-benchmark-h1-surge/); [AQR Trend Total Return Fund page](https://funds.aqr.com/funds/aqr-trend-total-return-fund)
- Aspect Capital's "Living with Trend Following, Part I" (July 2025) is a historical narrative of 1999-2003 meant to reassure investors after H1 2025. It describes "multi-period signals from days to weeks to months" and offers no new design rules. **Marketing-style.** — [Aspect Capital PDF](https://aspectcapital.s3.amazonaws.com/documents/Aspect_Capital_Insight_SeriesLiving_With_Trend_Following_SOCGEN_CTA_PART_I.pdf)
- Man AHL's 2025-26 research output is mostly about AI tooling for trend-signal research ("Alpha Assistant", Oct 2025; "AlphaTrend" agentic workflow, Feb 2026), new markets and intraday risk measures. No specific new signal rules were published. — [Man: AlphaTrend](https://www.man.com/insights/alphatrend-agentic-research-workflows); [Man: Innovation imperative](https://www.man.com/insights/the-big-innovation-imperative)

**Speed and horizon mix (the strongest recent evidence)**
- Kurth, Eisler, Rej and Bouchaud (CFM), "Is Trend Still Your Friend? A Microstructural Account of the Demise of Short-Term Trend-Following", arXiv 2607.01550, July/Aug 2026. The data are about 100 futures, 1995-2025. The signal is EWMA(τ) minus EWMA(4τ), normalised by a 16τ EWM standard deviation and clipped at ±2. Sharpe by speed, 1995-2009 vs 2009-2025:
  - τ=5: 0.84 → 0.12
  - τ=10: 0.83 → 0.22
  - τ=20: 0.79 → 0.27
  - τ=50: 0.70 → 0.40

  Small-tick contracts fell to about 0 Sharpe. Large-tick contracts stayed around 1.0-1.2. The authors reject capacity and electronification as causes. They favour HFT liquidity withdrawal against predictable CTA flow, with the tick-size-to-volatility ratio as the key discriminator. **The paper does not test crypto, 4h bars or metals separately.** — [arXiv 2607.01550](https://arxiv.org/html/2607.01550v1)
- Etienne, Ohana, Benhamou et al. (Ai For Alpha), "Revisiting the Structure of Trend Premia: When Diversification Hides Redundancy", arXiv 2510.23150v2, Oct 2025. Futures across four asset classes, with 2 bps round-turn costs plus roll costs plus a 50 bps fee, 2015-Aug 2025. Sharpe by horizon:

  | Horizon | Sharpe | Max DD |
  |---|---|---|
  | 20d | 0.20 | 17.3% |
  | 60d | 0.21 | 15.6% |
  | 125d | 0.21 | 23.8% |
  | 250d | 0.42 | — |
  | 500d | 0.47 | 14.5% |
  | All horizons | 0.36 | — |
  | NEIXCTAT benchmark | 0.05 | — |

  Correlations are 125d vs 60d 81% and 125d vs 250d 84%, while 20d vs 250d and 20d vs 500d are only 44%. Recommendation: a **barbell** that drops the 125d sleeve and equally weights 20/60/250/500d. The 20d sleeve "limited drawdowns in early 2022 and late 2023", and 500d held up in the "choppy markets of 2024-2025". **Some internal numbers are inconsistent; the 20d-500d correlation is given as both 44% and 35%.** — [arXiv 2510.23150](https://arxiv.org/html/2510.23150v2)
- A Bayesian CTA-replication paper (arXiv 2507.15876, July 2025) identifies the short-term trend factor as the main source of convexity and crisis protection. Its correlation with long-term trend is about 0.50. — [arXiv 2507.15876](https://arxiv.org/pdf/2507.15876)
- Valeyre, "Breaking the Trend: How to Avoid Cherry-Picked Signals" (arXiv 2504.10914, revised to v11, about Nov 2025). It models average-CTA trend as a single-timescale mean-reverting process and reports **no evidence of trend reversal at 12-month horizons** once the signal is properly renormalised. — [arXiv 2504.10914](https://arxiv.org/html/2504.10914v11)
- Shi and Lian, "Trend Following Strategies: A Practical Guide" (SSRN 5140633, Feb 2025). Chinese futures 1999-2019. The choice of time scale is "paramount". — [SSRN 5140633](https://papers.ssrn.com/abstract=5140633)

**Nonlinear signal mapping and cross-asset confirmation**
- "Network momentum" (arXiv 2501.07135, Jan 2025) uses a reverting-sigmoid response that damps reactions to extreme trends, and propagates trend signals across linked assets. The sigmoid shape comes from earlier work (arXiv 2101.01006, 2021): capping the response reduces positive skew, and a reverting shape reduces it further, yet the reverting sigmoid performed better on average. — [arXiv 2501.07135](https://arxiv.org/html/2501.07135v1); [arXiv 2101.01006](https://arxiv.org/html/2101.01006.pdf)
- Overlays (2025, Taylor & Francis): a trend-following overlay combined with a tail-risk hedge almost eliminated the negative skew of global equities. A July 2026 arXiv paper (2607.00883) builds a CVaR framework that combines puts with trend for crash and drawdown control. **Only titles and abstracts were seen.** — [T&F 2025](https://www.tandfonline.com/doi/full/10.1080/10293523.2025.2553254); [arXiv 2607.00883](https://arxiv.org/pdf/2607.00883)
- Risk.net (2025) reported a "novel risk-off CTA strategy" that "passed the tariff test". **Paywalled; only the headline was seen.** — [Risk.net](https://www.risk.net/node/7961483)

### Inferences
- **Speed mix for this book.** Traditional-futures evidence now points to a short-plus-very-long barbell and to dropping the medium band. The 20/55/100-bar 4h set covers roughly 3.3 / 9 / 17 days, so it sits entirely in the "fast" zone. That zone collapsed to Sharpe 0.1-0.3 in traditional futures after 2009 (CFM), but was the best zone in crypto through March 2025 (Concretum, Section 5).
  - Gold and silver are small-tick-relative-to-vol futures in the CFM framing. Fast 4h trend on them is therefore at high risk of being the decayed kind. Test the metals sleeve separately before trusting the pooled backtest.
  - For crypto, test adding one very slow sleeve (250-360d). The Concretum BTC table shows 360d Sharpe 1.28 versus 150d at 0.99. This conflicts with the earlier finding that 60-360d sleeves were flat recently, so reconcile using the same sample window.
- **Testable nonlinear-mapping rule** (not crypto-validated). Convert the breakout ensemble to a continuous score s ∈ [-1, 1], sized as f(s) = s·exp(-s²/4) / max, a reverting sigmoid. Compare it with the binary ensemble on 4h data. Expect skew to fall, with an uncertain effect on Sharpe.
- **Drawdown cut-outs.** A discretionary "stop trading after X% drawdown" rule is costly in expectation according to Man's simulations. Use pre-defined risk-reduction rules, not ad-hoc pauses.

### Gaps
- No 2024-26 primary research notes were retrieved from Lynx, Quantica, Graham or Winton, and no SG CTA monthly commentary. Fetches were not attempted or failed within the time budget.
- No rigorous 2024-26 source was found for "trend + short-term reversal" blends, acceleration/curvature signals, or skewness-conditioned trend in crypto or metals. Such claims should be treated as unverified.
- The ablation tables in arXiv 2510.23150 were not read, because the text was truncated at 100k characters.
- No figures were found on CTA performance in the second half of 2025 or in 2026.

## 2. Short-horizon futures strategies (4h-1d) with costs: intraday momentum, ORB, volatility breakout, seasonality

### Takeaway
The best-documented recent short-horizon strategy is Concretum's equity-index intraday momentum "noise area" breakout ("Beat the Market", 2024-25). Independent replications show a strong early post-publication period followed by a weak recent regime. It works on NQ but not ES after costs. For crypto, Concretum documents an intraday BTC trend ensemble with a gross Sharpe of about 1.6 (2018-2025) and a "Monday Asia open" seasonality. Rules and costs are paywalled. No rigorous out-of-sample opening-range or Larry-Williams-style volatility-breakout study on BTC, ETH or metals was found for 2024-26.

### Cited Findings
- **Zarattini, Aziz and Barbon, "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)"** (SSRN 4824172 / SFI 24-97). First posted 10 May 2024, revised 29 Apr 2025. Results for 2007 to early 2024, net of costs: total return 1,985%, 19.6% annualised, Sharpe 1.33. — [RePEc](https://ideas.repec.org/p/chf/rpseri/rp2497.html); [paper PDF](https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content)
  - The rule, from the paper's well-known design (confirm against the PDF): the "noise area" is the open × (1 ± average absolute move from the open at the same time of day over the prior 14 days). Go long or short when price breaks the band at checks every 30 minutes. Exit at the opposite band, a VWAP trailing stop, or the close. Size to a daily volatility target.
- **Independent audit (Delgado, SSRN 7323419, 2025-26).** It reproduces the authors' Sept 2025 FAQ numbers. It finds "a strong initial post-publication period followed by a materially weak recent regime" rather than immediate decay. **Only the abstract snippet was seen; the page returned 403.** — [SSRN 7323419](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7323419)
- **Futures replication (personal GitHub, not peer-reviewed).** NQ is profitable after costs; ES is roughly flat overall and negative after publication. — [GitHub VigorTas](https://github.com/VigorTas/beat-the-market-replication)
- **Concretum, "Seasonality in Bitcoin Intraday Trend Trading"** (2025). A long/short ensemble of high-frequency trend models at a 20% vol target had a gross Sharpe of about 1.6 over 2018-2025, versus just under 0.8 for vol-targeted long-only BTC.
  - Returns are concentrated from **Sunday about 19:00 New York time through the next roughly 24 hours (the Tokyo open)**, a pattern the authors call the "Monday Asia Open Effect".
  - The effect is much stronger from H2 2020 to 2025 than in 2018 to mid-2020. US Sunday morning is mean-reverting.
  - **Gross of fees; entry and exit rules, costs and out-of-sample tests are not disclosed in the free article. The causal story is offered as "plausible".** — [Concretum Group](https://concretumgroup.com/seasonality-in-bitcoin-intraday-trend-trading/)
- Earlier peer-reviewed BTC intraday time-series momentum: Shen, Urquhart and Wang, *Financial Review* 2022, attribute it to liquidity provision. Before the 2024 window but a relevant base. — [Birmingham repository](https://research.birmingham.ac.uk/en/publications/bitcoin-intraday-time-series-momentum/)
- "Turn-of-the-candle" effect in BTC (Heliyon, 2023): an intraday timing anomaly that is robust out of sample across exchanges. — [PMC10015199](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10015199/)
- **ORB and volatility-breakout evidence for crypto is practitioner-grade only:**
  - A blog's BTC 15-minute ORB test has 54 trades, with profit factor 1.54 in-sample and 1.72 out-of-sample. Anecdotal. — [Arxum](https://arxum.com/opening-range-breakout/)
  - A practitioner guide suggests k≈0.2-0.3 for a Williams-style "prior range × k" breakout in crypto. This is method only, with no evidence. — [Discipline AI](https://www.disciplineaiapp.com/post/volatility-breakout-strategy)
  - A vendor study of 816k ORB trades in equities and futures is marketing-grade. — [OrbSetups](https://orbsetups.com/research/long-vs-short-orb-direction-study/)
  - Unger Academy has a CME BTC intraday breakout blog post. Vendor content. — [Unger Academy](https://ungeracademy.com/blog/bitcoin-trading-systems-intraday-breakout-strategies-on-the-cme-regulated-futures-market)

### Inferences
- **Weekly seasonality.** The most directly portable and cheap test for the 4h book is a day-of-week / Asia-open conditioning variable, e.g. entries allowed or up-weighted only in Sun 19:00 to Mon 19:00 NY. It could also be a meta-label feature (hour-of-week bucket), which fits the existing ML sizing layer at no extra trading cost.
- **Noise-area breakout.** It requires intraday monitoring and roughly daily round-trips. At 5 bps taker per side, about 10 bps per round trip, plus funding, it is a poor fit for a manual workflow. Published decay evidence after 2024 adds to the case against it.
- **Metals.** No 2024-26 rigorous short-horizon evidence on gold or silver futures was found.

### Gaps
- No rigorous (peer-reviewed or out-of-sample-audited) 2024-26 test was found for opening-range breakouts or Williams volatility breakouts on BTC, ETH, gold or silver.
- No 2024-26 source was found on futures overnight / end-of-day drift, or on post-volatility-spike reversal for crypto or metals.
- The Concretum BTC intraday rules are behind a paywall.

## 3. Exits and stops

### Takeaway
The most relevant recent evidence comes from crypto papers. Concretum ratchets a stop to the Donchian midline, and Sharpe exceeds 1.5 with this exit. In one 2026 paper, removing an ATR trailing stop cut Sharpe from 2.41 to 1.68 and widened max drawdown from 12.7% to 22.4%. That paper's best ATR multiple was about 2-3.5x on 6h bars, much tighter than the 6x used here, but the paper has serious quality problems. No 2024-26 rigorous study comparing trailing stops, time exits and profit targets in trend systems was found.

### Cited Findings
- **Concretum exit rule.** Enter when the close equals the n-day highest close. Exit on the first close below a trailing stop, where TS(t+1) = max(TS(t), DonchianMid(t)). The initial stop is the midline at entry, and the stop never moves down. Shorts use the mirror rule with min(). — [Catching Crypto Trends PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Same paper: trade-level stats for BTC long-only, ex-costs, 2015-Mar 2025:**

  | Lookback | Trades | Hit rate | Gain/loss ratio |
  |---|---|---|---|
  | 5d | 292 | 41% | 3.7 |
  | 20d | 78 | 47% | 5.2 |
  | 60d | 28 | 46% | 9.2 |
  | 360d | 5 | 80% | 12.8 |

  These figures show that the midline-trail exit produces the classic low-hit-rate, high-payoff profile. — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Bui and Nguyen (Talyxion), "Systematic Trend-Following with Adaptive Portfolio Construction" (arXiv 2602.11708, Feb 2026).**
  - Setup: 150+ Binance perps on 6h bars, 2021-2024. Costs are 4 bps taker plus slippage plus funding, with sensitivity runs at 0/4/8/12 bps.
  - Rule: the ATR trailing stop is S_t = max(S_{t-1}, P_t − α·ATR). Sensitivity plateau at α≈2.0-3.5, optimum about 2.5.
  - Out-of-sample 2022-2024: Sharpe 2.41, max DD -12.7%. Without the stop: Sharpe 1.68, max DD -22.4%.
  - **Quality warnings:**
    - The reported Sharpe does not match the reported CAGR and volatility (it computes to about 2.14).
    - The sample window is stated inconsistently.
    - Monthly grid-search optimisation is run on the same window used for headline results.
    - Survivorship bias is possible.
    - Key parameters (lookback L, ATR period k, threshold θ) are undisclosed.
  - **Treat as weak.** — [arXiv 2602.11708](https://arxiv.org/html/2602.11708v1)
- An Advisor Perspectives commentary (Oct 2025) argues that stop-losses can reduce skewness and drawdowns for trend and alternative-risk-premia strategies. The foundational Kaminski and Lo result is that under a random walk a stop always lowers expected return; stops add value only when returns are serially correlated. **The full text was not retrieved (403).** — [Advisor Perspectives](https://www.advisorperspectives.com/commentaries/2025/10/23/stop-losses)
- A 2026 Preprints.org paper formalises the ATR trailing stop and its ratcheting property. Seen only as a search result. — [Preprints.org](https://www.preprints.org/frontend/manuscript/b8db286b07452ae7019c308413c28e10/download_pub)

### Inferences
- **Two exit tests:**
  - (a) A Donchian-midline ratchet in place of 6x ATR, run per sleeve: 20-bar sleeve with the 20-bar midline, and so on.
  - (b) An ATR multiple sweep of 2.5 / 4 / 6x on 4h data.

  A 6x ATR stop on 4h bars may give back large open profits. The midline rule automatically scales the stop to the sleeve's horizon.
- Neither source isolates time exits or profit targets, so those remain untested by recent literature.

### Gaps
- No 2024-26 rigorous study of trailing stops vs time stops vs profit targets in futures trend systems was found. No Kaminski-Lo follow-up with new data was retrieved.

## 4. Portfolio level: risk parity, correlation-aware sizing, drawdown control, rebalancing cost control

### Takeaway
The most actionable recent portfolio-level idea is cost control: **threshold rebalancing for vol-target changes only**. Concretum rebalances only when the gap between target and current weight exceeds 20%, but always acts on signal changes. This recovered about 100 bps per year at 50 bps cost. For a 4-asset book, diversification across sleeves (horizons) matters as much as across assets. A crypto-only portfolio's Sharpe plateaus around 5-20 assets, and crypto trend has a near-zero to negative correlation with the SG Trend Index in some periods.

### Cited Findings
- **Concretum sizing.** w = min(25% / σ_90d, 200%). The ensemble is an equal-weight average of 9 Donchian sleeves (5, 10, 20, 30, 60, 90, 150, 250, 360d), rebalanced daily. Volatility-driven rebalances happen only when |target − current| > 20%; entries and stops execute immediately.
  - Effect: at 50 bps cost the 5d model's CAGR fell from 34% to 18%, and the threshold rule recovered about 100 bps per year.
  - All later results are net of 10 bps plus the 20% threshold. — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Same paper, diversified long-only portfolio, net of 10 bps, 2015-Mar 2025:**

  | Assets | Sharpe | Max DD | Alpha vs BTC |
  |---|---|---|---|
  | 5 | 1.44 | 14% | 9.7% |
  | 20 | 1.57 | 11% | 10.8% |
  | 50 | 1.54 | — | — |

  The Sharpe "peaks with as few as two assets" but is noisier. — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Same paper, long-short diversified, net:** Sharpe 1.09 with 5 assets, 1.24 with 20, beta about 0.
- **Crypto trend vs SG Trend.** The 6-month rolling correlation was negative or near zero in 2015-16 and 2022-23, so crypto trend diversifies a traditional trend book. — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Talyxion's allocation choice.** It allocates 70% long / 30% short (Sharpe 2.41) versus 50/50 (Sharpe 2.12). The asymmetric long bias reflects crypto drift. Weak evidence, as noted in Section 3. — [arXiv 2602.11708](https://arxiv.org/html/2602.11708v1)
- **Man on drawdown control.** Rules that cut allocation after a drawdown cost about 2.2% per year in simulation. Diversification across asset classes is the preferred defence. — [Man Group](https://www.man.com/insights/is-this-time-different)

### Inferences
- **Threshold rebalancing.** Apply the same split here: execute signal changes immediately, and execute vol-target and meta-label sizing changes only when the drift exceeds about 20% of target. This is a direct cost and effort saving for manual execution, and is consistent with the earlier finding that vol targeting adds little Sharpe.
- **Long/short asymmetry.** For BTC and ETH, long-short combos underperform long-only on Sharpe in Concretum's tests:
  - BTC long-short combo: Sharpe 1.31 vs 1.58 long-only (ex-cost).
  - 20-asset portfolio: 1.24 vs 1.57 (net).

  Consider a reduced short weight, e.g. 0.5x shorts. Perpetual funding typically favours shorts in bull phases; this is unverified here.
- **Correlation-aware sizing.** BTC and ETH are highly correlated, and so are gold and silver. Effectively the book holds about 2 clusters, so cluster-level risk budgeting (e.g. 50/50 crypto/metals risk) is the natural risk-parity test. No 2024-26 paper specific to this was found.

### Gaps
- No 2024-26 primary research was found on risk parity or correlation-aware sizing for small trend books, or on CTA drawdown-control overlays beyond Man's simulation.

## 5. Crypto-specific systematic practice and live performance (2024-2026)

### Takeaway
Zarattini, Pagani and Barbon's "Catching Crypto Trends" (SSRN 5209907 / SFI 25-80, v1 April 2025, revised Oct 2025) is the key published methodology, and it is almost the same architecture as the target system, on daily bars. It is a backtest, not peer reviewed, and the authors' headline numbers differ between abstract and tables. Independent replications reportedly show large out-of-sample shrinkage. No live track records were retrieved for crypto trend indices or funds.

### Cited Findings
- **Paper metadata.** SSRN 5209907, Swiss Finance Institute RP 25-80. v1 dated 4 Apr 2025 (the PDF reads "This version: April 9, 2025"); SSRN shows a revision on 2 Oct 2025. — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5209907); [PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **BTC long-only, ex-costs, 25% vol target, 2015-19 Mar 2025:**

  | Model | Sharpe | Max DD |
  |---|---|---|
  | 5d | 1.66 | 25% |
  | 10d | 1.55 | — |
  | 20d | 1.60 | — |
  | 30d | 1.61 | — |
  | 60d | 1.30 | — |
  | 90d | 1.20 | — |
  | 150d | 0.99 | — |
  | 250d | 1.13 | — |
  | 360d | 1.28 | — |
  | Combo (ensemble) | 1.58 | 19% |

  The Combo also had Sortino 2.03, alpha 14% and beta 0.17. BTC passive max DD exceeded 80%. — [PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Per-asset Combo, net of 10 bps:**

  | Asset | Sharpe | Max DD |
  |---|---|---|
  | BTC | 1.56 | 19% |
  | ETH | 1.51 | 15% |
  | XRP | 1.00 | — |
  | DOGE | 1.20 | — |
  | LTC | 0.72 | — |
  | XMR | 0.67 | — |

  — [PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **BTC long-short Combo, ex-costs:** Sharpe 1.31, max DD 19%, alpha 20%, beta 0.07. Individual long-short sleeves had Sharpe 0.67-1.15. — [PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- **Headline mismatch.** The abstract cites Sharpe >1.5 and alpha 10.8% for the top-20 portfolio (net). The BTC table gives Sharpe 1.58 and alpha 14% (ex-cost). These are different portfolios, not a contradiction, but secondary sources mix them up. — [GitHub issue summarising the paper](https://github.com/zebadee2kk/DeFi-TraderStack-Agent/issues/137); [CXO Advisory](https://www.cxoadvisory.com/technical-trading/crypto-asset-trend-following-strategies/)
- **Out-of-sample shrinkage (anecdotal).** A personal trading-bot project reports Sharpe 1.69 in development vs 0.69 on holdout. Another project's BTC-only Donchian benchmark reports Sharpe 1.10. **Not verified; sourced from search summaries of GitHub and Substack replications.** — [Delphic Alpha "The Replicator"](https://delphicalpha.substack.com/p/the-replicator-catching-crypto-trends); [GitHub crypto-ai-trading-bot](https://github.com/ErnestoCafre/crypto-ai-trading-bot)
- **Talyxion / AdaptiveTrend** (arXiv 2602.11708, Feb 2026): the 6h-bar Binance-perp trend strategy with an ATR trail described in Section 3. A commercial research shop. Weak evidence. — [arXiv 2602.11708](https://arxiv.org/html/2602.11708v1)
- **CF Benchmarks.** Only standard index performance was found: the CF Ultra Cap 5 fell 26.99% from 3 Sep to 1 Dec 2025. **No trend-index live data was found.** — [CF Benchmarks QAR Dec 2025](https://www.cfbenchmarks.com/blog/cf-benchmarks-quarterly-attribution-reports-december-2025)

### Inferences
- The Concretum design overlaps heavily with the user's system: Donchian highest-close entry, ratcheting stop, vol target capped at 2x, equal-weight multi-lookback ensemble. Its main differences are daily bars, a midline trailing stop instead of 6x ATR, **no 200-EMA filter**, nine lookbacks spanning 5-360d, and threshold rebalancing.
  - The paper's own 5-30d daily sleeves (about 30-180 4h bars) were the strongest. This suggests the user's 20/55/100 4h bars (3-17 days) are close to the fast end of what worked in crypto.
- The observed halving of live Sharpe is consistent with both (a) generic post-publication and out-of-sample decay (holdout Sharpe 0.69 vs 1.69 in one replication) and (b) the 2024-25 choppy regime.

### Gaps
- No live returns were found for the Bitwise Trendwise ETFs, the CF Benchmarks or Galaxy trend indices, or systematic crypto CTAs (e.g. via BarclayHedge or the Eurekahedge crypto index) for 2024-26.
- No published methodology from crypto market-neutral funds was retrieved.
- The October 2025 revision of "Catching Crypto Trends" was not read; it may contain updated out-of-sample data. The version analysed is the April 2025 PDF.
- There is no rigorous 2024-26 crypto/metals evidence on 4h-bar trend specifically. All of Concretum's results are daily; Talyxion's are 6h.
