# ML/AI Methods for Systematic Trading (2024-2026): What Actually Works, Especially for BTC/ETH and Gold/Silver at 4h-1d Horizons

Context: the trader uses Binance USDT-M perps (BTC, ETH, XAU, XAG), executes manually, pays about 0.05% taker per side (about 10 bps round trip), and already runs a 4h Donchian trend ensemble with a GBM meta-labeling sizing layer (OOS AUC about 0.56-0.58, Sharpe about +0.1).

Research note: this pass used about 16 search and fetch calls. Most 2025-2026 evidence is arXiv preprints that are not peer reviewed. Each item is dated by arXiv submission month (arXiv IDs YYMM.xxxxx encode the month). Items marked "(snippet only)" were seen only in search excerpts and not read in full.

## 1. LLMs for trading: sentiment signals and LLM agents

### Takeaway
LLM sentiment shows modest, real, but decaying predictability in equities, measured on post-training-cutoff samples. The one crypto-specific ChatGPT news-sentiment study found no significant out-of-sample gain for BTC returns. End-to-end LLM trading agents (FinMem, FinAgent, TradingAgents, FinCon, QuantAgent) have **no credible after-cost out-of-sample evidence**. Their reported alpha shrinks sharply after the model's knowledge cutoff, and they trail buy-and-hold in longer retests. Look-ahead bias through memorization is a documented, measurable problem.

### Cited Findings
**Look-ahead bias and memorization**
- Lopez-Lira & Tang's "Can ChatGPT Forecast Stock Price Movements?" (latest version Oct 2025) tests on headlines after the model's training cutoff (training data ends Sept 2021) to avoid look-ahead bias. — [arXiv 2304.07619](https://arxiv.org/pdf/2304.07619)
- Lopez-Lira, Tang & Zhu (2025) show that LLMs recall macro variables, stock returns and headlines from their training period, so forecasting tests inside that window are not out-of-sample. They find no evidence of memorization after the cutoff. — [What Does ChatGPT Make of Historical Stock Returns? (U. Alberta PDF)](https://www.ualberta.ca/en/finance-department/media-library/llm-bias-green.pdf); [AFA listing](https://afajof.org/management/viewp.php?n=170324) (snippet only)
- Glasserman & Lin (Journal of Financial Data Science, 2024) separate look-ahead bias from a "distraction effect", where the model's general knowledge of named firms distorts sentiment scores. Anonymizing headlines can improve out-of-sample results. — [JFDS 6(1):25](https://www.pm-research.com/content/iijjfds/6/1/25); [arXiv 2309.17322](https://arxiv.org/pdf/2309.17322) (snippet only)
- A Dec 2025 paper proposes a formal statistical test that separates memorization from genuine reasoning in LLM forecasts. It notes that for large models the post-cutoff out-of-sample horizon is short, which limits statistical power. In its baseline, a 1-SD increase in the LLM prediction maps to +0.197% next-day return. — [arXiv 2512.23847](https://arxiv.org/pdf/2512.23847) (snippet only)
- A "Look-Ahead-Bench" benchmark for point-in-time LLMs in finance appeared in Jan 2026. — [arXiv 2601.13770](https://arxiv.org/pdf/2601.13770) (snippet only)
- A Sept 2025 paper finds that LLM return forecasts over-extrapolate trends, while individual stock returns tend to reverse. — referenced in search results for [arXiv 2502.10008 / related](https://arxiv.org/html/2502.10008) (snippet only; source attribution uncertain)

**Sentiment signals**
- ChatGPT/DeepSeek reading WSJ news (Feb 2025) predict market returns out-of-sample. The authors still flag look-ahead bias as a concern for early test periods. — [arXiv 2502.10008](https://arxiv.org/html/2502.10008) (snippet only)
- **Crypto-specific:** ChatGPT-derived Bitcoin news-sentiment indicators "fail to produce significantly more accurate out-of-sample forecasts of returns and variances" than models without them (Journal of Big Data, 2026). — [Springer s40537-026-01392-x](https://link.springer.com/article/10.1186/s40537-026-01392-x) (snippet only)
- A comprehensive Bitcoin predictability study (daily data 2014-2025, 141 predictors including sentiment) finds 67 predictors useful in-sample, 29 with significant OOS gains at some horizon, and only 4 that beat the benchmark. — [ResearchGate](https://www.researchgate.net/publication/396908181_A_Comprehensive_Look_at_Bitcoin_Return_Predictability) (snippet only; I did not confirm whether any sentiment variable survives)
- An LLM classification of over 118k social posts on monetary-policy expectations reports a significant effect on BTC returns (Apr 2026). This is explanatory or in-sample; no after-cost trading test was seen. — [arXiv 2604.08825](https://arxiv.org/pdf/2604.08825) (snippet only)
- Multi-dimensional LLM sentiment for WTI crude futures (Mar 2026) is the closest commodity analogue. I did not read its results. — [arXiv 2603.11408](https://arxiv.org/pdf/2603.11408) (snippet only)

**LLM agents**
- "The Alpha Illusion" (Ye et al., Fudan/SUFE/Imperial, 16 May 2026) is the main critique of agent results. — [arXiv 2605.16895](https://arxiv.org/html/2605.16895) (read in full)
  - Across FinMem, TradingAgents, FinAgent, FinCon and QuantAgent, 35 of 40 system-by-friction cells are unmodeled. Reported gross Sharpe is therefore only an upper bound on deployable Sharpe.
  - The authors' own one-year, five-ticker reproduction:
    - TradingAgents Sharpe falls from 0.43 gross to 0.22 net, ending at $102.3K net vs $104.8K buy-and-hold.
    - QuantAgent Sharpe falls from −0.96 gross to −1.15 net.
    - Net buy-and-hold beats the agents in 44 of 55 ticker-agent comparisons.
  - Citing Li et al. (2025): when the test window crosses the model's knowledge cutoff, FinMem's total return falls about 71.85% and QuantAgent's Sharpe about 51.48%. This is direct evidence of look-ahead contamination.
  - FinBen's GPT-4 FinTrade Sharpe is 1.51 ± 1.08, so the standard error exceeds the typical gap between systems.
  - FinCon's headline Sharpe of 3.27 rests on a short window.
  - Multi-agent debate wins under 20% of the time across 36 configurations.
  - Recommendations:
    - Six minimum protocols:
      1. Temporal integrity (post-cutoff or point-in-time data)
      2. Dynamic universes
      3. Counterfactual robustness
      4. Calibration of any confidence used for sizing
      5. Net-of-friction returns, including token and latency costs
      6. Single-agent baselines
    - Use LLMs as upstream "auditable information extractors", with separate risk and execution modules keeping final authority.
- FINSABER (Li et al., 2025) retests FinMem and FinAgent over longer and broader periods. Both trail passive benchmarks on a risk-adjusted basis, and FinMem shows "excessive turnover and poor risk management". — [arXiv 2505.07078](https://arxiv.org/html/2505.07078v6) (snippet only)
- An Aug 2026 paper on LLM-driven strategy discovery says such systems never apply multiple-testing correction tied to the search's own trial count. — [arXiv 2608.27734](https://arxiv.org/pdf/2608.27734) (snippet only)
- A search result titled "Evaluating LLM Trading Agents: A Critical Review of Backtesting Validity" (arXiv 2611.24133) returned **HTTP 404 when fetched**. Its claims could not be verified, so the report should cite 2605.16895 for those numbers instead.

### Inferences
- For a trader on 4h-1d BTC/ETH/gold/silver perps, there is no evidence that an LLM agent adds value. Published agent results are on equities, over short windows, mostly gross of costs, and partly contaminated by look-ahead bias.
- The most defensible LLM use is as a feature extractor: for example, a daily news or event-risk score fed into the existing meta-labeling GBM. It should be tested only on data after the LLM's training cutoff, and its gain judged by the change in meta-model AUC and in Sharpe, not by standalone returns.
- Because 2024-2026 post-cutoff windows are short, any test the trader runs will have low statistical power. A +0.01 AUC improvement would be hard to tell apart from noise.

### Gaps
- No rigorous 2024-2026 study of LLM sentiment for ETH, gold or silver perps with after-cost results was found.
- No result was found for Lopez-Lira & Tang's post-2023 decay or after-cost long-short numbers in this pass.
- The crypto-specific CryptoTrade/LLM-agent benchmarks were not examined.

## 2. Deep learning and time-series foundation models for price prediction

### Takeaway
Rigorous 2026 evaluations find that zero-shot time-series foundation models (Chronos, Chronos-2, TimesFM 2.5, Moirai 2.0, TiRex) **do not reliably beat a random walk / no-change forecast** for returns. A preregistered index-futures study found zero of 160 cells beating no-change. On hourly BTC, LSTM, iTransformer and XGBoost all lose their edge as naive sign strategies once 10 bps costs apply. XGBoost did at least as well as the deep models, and only cost-aware trade filtering restored profitability.

### Cited Findings
- **Preregistered TSFM evaluation** (Upadhyay, submitted 9 Nov 2026). — [arXiv 2611.12141](https://arxiv.org/abs/2611.12141) (abstract read)
  - Setup: E-mini Nasdaq-100 and S&P 500 futures at 5-120 minute horizons. Models: Chronos-Bolt, Chronos-2, TimesFM 2.5, Moirai 2.0 and TiRex, plus Kronos tested separately. Inputs: several representations.
  - **None of 160 model × representation × horizon × market cells beat the no-change forecast** on the blind test set. Hansen SPA p = 1.000.
  - Standard metrics mislead. Price-level correlation is above 0.9996 even though no-change wins. RankIC rewards a trivial mean-reversion rule, and a sign-randomized null reproduces about 95% of the observed value.
  - For volatility, one model beats HAR at 5 minutes but does not beat the EWMA already contained in its inputs.
- **Noguer i Alonso & Franklin** (AIFI, 25 Jun 2026). — [arXiv 2606.27100](https://arxiv.org/html/2606.27100) (read)
  - Setup: zero-shot TimesFM-2.5, Moirai-2.0, Chronos, Chronos-2 and TimeGPT on 5 US stocks, 20-day horizon, OOS Aug 2024-Feb 2026.
  - Gains over the random walk are "small and sparse", with skill scores around 10⁻³. The Diebold-Mariano test rejects only for Chronos/AMZN and Moirai/GOOG.
  - The paper has no trading or after-cost analysis.
  - The authors conclude TSFMs are "useful practical priors" and "not universal engines for statistically reliable alpha generation."
- Chronos in multivariate financial settings: adding other asset classes as inputs did not improve forecasts (May 2026). — [arXiv 2605.21504](https://arxiv.org/pdf/2605.21504) (snippet only)
- **Bysik & Ślepaczuk** (19 May 2026). — [arXiv 2606.00060](https://arxiv.org/abs/2606.00060) (abstract read)
  - Setup: hourly BTC-USDT, about 70k observations from 2018-2026, 27-fold walk-forward, comparing XGBoost, LSTM and iTransformer.
  - All three show positive gross returns in some configurations, but **naive sign-based strategies fail at 10 bps costs**.
  - A cost-aware filter that trades only when the forecast exceeds a cost threshold restores profitability in some configurations. The best was a long-only XGBoost strategy with annualized return above 65% and Sharpe above 1. This is in a BTC bull sample, and the paper does not show it beating buy-and-hold on a risk-adjusted basis.
  - XGBoost was descriptively better than the neural nets, but bootstrap tests do not confirm dominance.
  - EGARCH features gave no robust gain.
  - Conclusion: "the main obstacle is how forecasts are turned into trades."
- Other 2025 BTC deep-learning papers report beating buy-and-hold after fees. One reports Bi-LSTM Sharpe 1.58 vs 0.72 for buy-and-hold at 0.5% commission; another reports an LSTM beating buy-and-hold at 0.1% fees with 120 trades. Both rest on single backtest paths and single fee assumptions and should be treated as weak evidence. — [Automated Bitcoin Trading dApp (Risks 2025)](https://eprints.gla.ac.uk/345131/1/345131.pdf) (snippet only); [Technical Analysis Meets ML: Bitcoin Evidence, arXiv 2511.00665](https://arxiv.org/pdf/2511.00665) (snippet only; attribution of the LSTM claim uncertain)
- **"Virtue of complexity" debate.** Kelly, Malamud & Zhou (JF 2024) argued that very large ML models improve return timing. — [JF paper PDF](https://economics.yale.edu/sites/default/files/2024-01/The%20Journal%20of%20Finance%20-%202023%20-%20KELLY%20-%20The%20Virtue%20of%20Complexity%20in%20Return%20Prediction%20%281%29.pdf)
  - Nagel (NBER w34104, 2025) shows the effect reduces to a recency-weighted average of past returns, i.e. volatility-timed momentum. — [NBER w34104](https://www.nber.org/papers/w34104)
  - Buncic (2025) attributes the results to implementation choices such as dropping the intercept. — as summarized in [Fed FEDS 2025-089](https://www.federalreserve.gov/econres/feds/files/2025089r1pap.pdf)
  - Kılıç (Fed FEDS 2025-089) finds the gains in FX prediction fragile and rarely significant. — [Fed FEDS 2025-089](https://www.federalreserve.gov/econres/feds/files/2025089r1pap.pdf)
  - AQR's July 2025 reply proposes "ensemble complexity". — [AQR working paper](https://www.aqr.com/insights/research/working-paper/understanding-the-virtue-of-complexity?aqrPDF=1)

### Inferences
- Nagel's result implies that much "complex ML" return-timing alpha is disguised momentum or trend exposure. For someone already running a Donchian trend ensemble, such models are likely **redundant** rather than additive.
- At a 10 bps round trip on 4h bars, standalone deep-learning direction forecasts are very unlikely to survive. The Bysik & Ślepaczuk result supports converting forecasts into trades only above a cost threshold, which is essentially what a meta-label filter already does.
- TSFMs are not worth adopting for directional signals. A possible narrow use is as a zero-shot volatility prior, but even there they did not beat EWMA in the preregistered study.

### Gaps
- No rigorous 2024-2026 TSFM evaluation specifically on BTC/ETH or gold/silver at 4h-1d horizons with after-cost trading was found.
- No TCN-specific recent results were found.

## 3. Deep reinforcement learning for crypto trading

### Takeaway
The FinRL Contest crypto tasks (2024-2025) are the most systematic public DRL crypto benchmark, and winning entries posted **near-zero or negative** out-of-sample returns. The organizers' main methodological contribution is rejecting agents with a high probability of backtest overfitting and using ensembles. They report no strong alpha.

### Cited Findings
- The FinRL Contests 2023-2025 overview (Wiley, Artificial Intelligence for Engineering, 2025) covers stock, order-execution and crypto tasks. — [Wiley aie2.12004](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/aie2.12004) (snippet only)
  - The 2025 crypto entry "Cryptoalphaseek" scored −4.67% cumulative return, −0.03 Sharpe and −5.54% max drawdown.
  - Agents with a high probability of overfitting were rejected, and the paper concludes that cross-validation plus overfitting control helps robustness.
- Another contest paper lists a 2025 entry "Mt.Everest" at −0.05% cumulative return, −0.0008 Sharpe and −1.23% max drawdown. — [arXiv 2504.02281](https://arxiv.org/pdf/2504.02281v3) (snippet only)
- A review of the 2023/2024 contest ensembles finds that ensembles cut max drawdown by up to 4.17% and raise Sharpe by up to 0.21 across stock and crypto tasks combined. — [arXiv 2501.10709](https://arxiv.org/html/2501.10709) (snippet only)
- The 2025 FinAI contest Task 1 combined FinRL with DeepSeek LLM signals for crypto. — [FinAI Contest docs](https://finrl-contest.readthedocs.io/en/latest/finai2025/task1.html) (snippet only)

### Inferences
- DRL is a poor fit for a manually executed 4h-1d book. It produces opaque, often high-turnover policies, and its public crypto benchmark results are roughly zero Sharpe.
- The one transferable idea is the overfitting-rejection gate: estimating the probability of backtest overfitting (PBO) via combinatorial cross-validation.

### Gaps
- No full 2025 crypto leaderboard was retrieved.
- No independent replication of DRL crypto results with Binance perp funding and fees was found.

## 4. Improving meta-labeling, trade filtering and sizing

### Takeaway
No rigorous 2024-2026 paper was found that specifically validates conformal prediction, triple-barrier refinements or HMM regime filters **on top of trend-following in crypto or metals**. The best-supported direction is volatility forecasting for sizing. Linear HAR models with good features remain hard to beat, and ML gains for BTC realized volatility are inconsistent. Cost-threshold trade filtering has direct 2026 BTC evidence.

### Cited Findings
- A cost-aware execution filter (trade only when the forecast exceeds the cost) is what made hourly BTC ML forecasts profitable after 10 bps costs in some configurations. — [arXiv 2606.00060](https://arxiv.org/abs/2606.00060)
- Meta-labeling on a trend-following primary model (20/50 SMA crossover) was studied by Singh & Joubert (Hudson & Thames, 2022). This is older and practitioner-published. — [Hudson & Thames PDF](https://hudsonthames.org/wp-content/uploads/2022/04/Does-Meta-Labeling-Add-to-Signal-Efficacy.pdf) (snippet only)
- No 2025 arXiv paper combining conformal prediction with meta-labeling and trend sizing turned up. The conformal-for-sizing ideas found were blog-level. — search result set (e.g. [Meta-Labeling, Wikipedia](https://en.wikipedia.org/wiki/Meta-Labeling))
- **Volatility forecasting, HAR vs ML**
  - A 2024 horserace across eight cryptocurrencies found ML generally beats HAR, **"with the notable exception of Bitcoin."** — [Springer s10690-024-09510-6](https://link.springer.com/article/10.1007/s10690-024-09510-6) (snippet only)
  - Earlier studies show model-averaged HARQ-type models with superior OOS BTC realized-volatility forecasts. — [ScienceDirect S0927539821000220](https://www.sciencedirect.com/science/article/abs/pii/S0927539821000220) (snippet only)
  - Non-peer-reviewed replication: LightGBM beat plain HAR by 22%, but a linear HAR-X with the same features matched it (p = 0.90), so the gain came from features rather than the learner. — [GitHub ayoubguenbib/btc-volatility-forecasting](https://github.com/ayoubguenbib/btc-volatility-forecasting) (snippet only; weak source)
  - A Jul 2026 paper compares TSFMs with econometric benchmarks for realized volatility. Results were not read. — [arXiv 2607.05291](https://arxiv.org/pdf/2607.05291) (snippet only)
  - In the preregistered TSFM study, a TSFM beat HAR but not EWMA for 5-minute volatility. — [arXiv 2611.12141](https://arxiv.org/abs/2611.12141)
- **Regime models**
  - Shu, Yu & Mulvey (2024) apply regime-switching signals to cut downside risk in equity indices. They find HMMs sensitive to mis-estimation and mis-specification, and statistical jump models more robust. They suggest the method could extend to trend-following return series. — [arXiv 2402.05272](https://arxiv.org/html/2402.05272v2) (snippet only)
  - "AdaptiveTrend" (Feb 2026) reports OOS Sharpe 2.41 and max drawdown −12.7% for 6h trend signals on 150+ crypto pairs over 2022-2024. Treat this with skepticism: a broad altcoin universe raises survivorship and selection concerns, the Sharpe is implausibly high, and the paper has not been replicated. — [arXiv 2602.11708](https://arxiv.org/html/2602.11708v1) (snippet only)
- In "The Alpha Illusion" (P4), calibration of any confidence score used for sizing is listed as a minimum requirement. — [arXiv 2605.16895](https://arxiv.org/html/2605.16895)

### Inferences
- The trader's meta-labeling result (AUC 0.56-0.58, +0.1 Sharpe) is in line with realistic ML gains in this domain. No 2024-2026 evidence suggests large further gains are available.
- The most robust near-term improvements are likely:
  - **Probability calibration** of the GBM (isotonic or Platt, checked with reliability plots), so that sizing maps to calibrated probabilities.
  - An explicit **cost hurdle**: skip trades whose expected edge is below 10 bps plus funding.
  - **Volatility targeting from HAR or EWMA** rather than an ML volatility model. A HAR-X with a few features is likely as good as gradient boosting for BTC volatility.
- Conformal prediction mainly offers coverage guarantees. It is a candidate for abstention rules ("don't trade when the prediction set is ambiguous"), but there is no 2024-2026 evidence that it improves after-cost trend-following Sharpe.
- HMM regime gating of trend signals is unproven and fragile (sensitive to mis-specification). Statistical jump models are a somewhat more robust alternative if regime filtering is tried.

### Gaps
- No rigorous 2024-2026 study of triple-barrier refinements, conformal meta-labeling, or HMM-gated trend following on crypto or metals perps was found.
- No ML studies specific to gold/silver futures volatility or sizing (2024-2026) were found in this pass.

## 5. Industry evidence (Man AHL, AQR, Two Sigma, Winton, Qube, Aspect)

### Takeaway
Man AHL's 2025-2026 publications position AI, especially LLM agents, as a **research-acceleration tool** for trend-following signal design, not as a source of standalone alpha. Their own experiments show that most open-ended AI proposals underperform a trend benchmark. AQR is defending ML return-prediction methodology in an active academic debate. No documented live performance attributable specifically to ML in CTA programs was found.

### Cited Findings
- **Man AHL, "A Trend Following Deep Dive: AlphaTrend and Agentic Research Workflows"** (Part 2; Part 1 dated Oct 2025). Authors: Luk, Abou Zeid, van Hemert. — [man.com](https://www.man.com/insights/alphatrend-agentic-research-workflows) (read)
  - AlphaTrend is a fixed-stage LLM pipeline for trend-signal research.
  - "Good idea" test (a known reactivity improvement): proposals cluster around Sharpe 1.05 vs a benchmark of about 0.95.
  - "Bad idea" test (pivot-point signals): around 0.80, almost all below benchmark.
  - Broad, open-ended prompt: 0.70-1.00, centered about 0.85, i.e. mostly below benchmark and regime-dependent.
  - Man warns that open-ended prompts raise overfitting risk and that multiple testing "demands rigorous statistical standards."
- Man AHL Part 1, "AI, Agents and Trend" (2025): Man's internal "Alpha Assistant" coding agent. The article argues that off-the-shelf LLM output is not directly usable for research. — [man.com](https://www.man.com/insights/ai-agents-trend) (snippet only)
- Man (Korgaonkar, 2025), "Trend Following and Drawdowns: Is This Time Different?" defends trend following after its 2025 drawdown and finds a correlation of about −0.1 between flows and trend performance. — [man.com](https://www.man.com/insights/is-this-time-different) (snippet only)
- Man's year-end piece describes autonomous agents for trend-signal generation that are "not meant to replace human researchers". — [man.com](https://www.man.com/insights/the-big-innovation-imperative) (snippet only)
- AQR's July 2025 working paper "Understanding the Virtue of Complexity" responds to the Nagel and Buncic critiques. — [AQR](https://www.aqr.com/insights/research/working-paper/understanding-the-virtue-of-complexity?aqrPDF=1)

### Inferences
- The leading CTA (Man AHL) uses AI to search the trend-signal design space faster. Its evidence still shows that unconstrained AI-generated variants usually fail to beat a well-built trend benchmark, which supports keeping the Donchian core and applying ML only at the margin.

### Gaps
- No 2024-2026 publications on ML in trend following from Two Sigma, Winton, Qube or Aspect were retrieved in this pass.
- No audited live track record isolating an ML contribution in a CTA was found.

## 6. Common pitfalls and minimum standards (2024-2026 literature)

### Takeaway
Recurring failure modes include:
- look-ahead through LLM pretraining
- configuration or hyperparameter selection on the test window
- missing transaction costs
- short windows with huge Sharpe standard errors
- misleading accuracy metrics
- no multiple-testing correction for the size of the search

Minimum standards that recur: post-cutoff or point-in-time data, walk-forward or blind holdout (ideally preregistered), net-of-cost results vs buy-and-hold, SPA/Diebold-Mariano or PBO-type multiple-testing controls, and calibration checks.

### Cited Findings
- FinMem picks its risk-inclination setting by the highest cumulative return in the test window, a selection bias. — reported in search snippet for [arXiv 2611.24133](https://arxiv.org/html/2611.24133) (**unverified: URL returned 404**)
- Sharpe standard errors (for example 1.51 ± 1.08) exceed typical gaps between systems. Most agent papers leave frictions unmodeled. Six minimum protocols are P1-P6 (see Section 1). — [arXiv 2605.16895](https://arxiv.org/html/2605.16895)
- Price-level correlation and RankIC can show "skill" that a random walk or a sign-randomized null reproduces. The fixes used were a preregistered blind test plus Hansen SPA. — [arXiv 2611.12141](https://arxiv.org/abs/2611.12141)
- LLM strategy-discovery pipelines lack multiple-testing correction indexed to their own trial counts. — [arXiv 2608.27734](https://arxiv.org/pdf/2608.27734) (snippet only)
- FinRL contests reject agents with high probability of backtest overfitting. — [Wiley aie2.12004](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/aie2.12004)
- Gross profitability does not survive 10 bps costs for naive ML sign strategies on BTC. Buy-and-hold is barely affected by costs. — [arXiv 2606.00060](https://arxiv.org/abs/2606.00060)
- Apparent ML complexity gains can be artifacts, e.g. intercept omission or recency-weighted momentum. — [NBER w34104](https://www.nber.org/papers/w34104); [Fed FEDS 2025-089](https://www.federalreserve.gov/econres/feds/files/2025089r1pap.pdf)
- Man AHL: open-ended AI search increases overfitting risk and requires rigorous multiple-testing standards. — [man.com](https://www.man.com/insights/alphatrend-agentic-research-workflows)

### Inferences
Minimum checklist for this trader before adopting any ML/AI addition:
1. Walk-forward with purging and embargo.
2. Count every variant tried, and deflate Sharpe or compute PBO.
3. Include costs of about 10 bps round trip plus funding, and slippage from manual execution delay.
4. Compare against both the existing ensemble and buy-and-hold.
5. Use an untouched final holdout, ideally post-2025.
6. For any LLM feature, test only after its knowledge cutoff.
7. Check probability calibration before sizing on model output.

A realistic success criterion is a Sharpe improvement of about +0.05 to +0.15 that is stable across BTC, ETH, XAU and XAG and across sub-periods. Claims of +1 Sharpe from ML should be treated as red flags.

### Gaps
- Bailey/López de Prado-style deflated Sharpe and PBO updates specific to 2024-2026 were not separately sourced in this pass.
- Gold/silver-specific pitfall literature was not found. Binance XAU/XAG perps are new instruments with short histories, which further limits backtest length; this is an inference, not sourced.
