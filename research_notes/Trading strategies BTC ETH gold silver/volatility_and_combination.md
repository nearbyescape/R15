# Volatility-Based Strategies, Multi-Strategy Combination, and Backtest Overfitting (for a 4h Donchian trend ensemble on BTC, ETH, Gold and Silver perps)

Context: the trader runs a 4h Donchian breakout ensemble (20/55/100 bars), a 200-EMA filter, a 6x ATR trailing stop and a 10% portfolio vol target (60-day realised vol, multiplier clipped to 0.5x-2x), with a backtested Sharpe of about 1.0-1.2. Evidence quality is flagged as: **[PR]** peer-reviewed, **[PRAC]** well-documented practitioner (AQR, Man AHL and similar), **[WP]** working paper or preprint, **[WEAK]** blog, secondary summary or unvetted. Where I could only read an abstract or a secondary summary, I say so.

## Q1. Volatility-managed portfolios and volatility targeting: does it raise Sharpe, for which assets, and with which estimator, lookback and leverage cap?

### Takeaway
Volatility targeting reliably cuts tail risk and vol-of-vol in every asset class. It raises Sharpe only for "risk assets" with a leverage effect (equities, credit); for commodities, FX and bonds the Sharpe effect is about zero (Harvey et al. 2018). The large Moreira-Muir (2017) gains mostly do not survive real-time implementation (Cederburg et al. 2020; Liu, Tang & Zhou 2019) or transaction costs (Barroso & Detzel 2021). For a trend book the case for vol targeting is risk control, not alpha. The crypto evidence is thin and mostly non-peer-reviewed.

### Cited Findings
**Moreira & Muir (2017), Journal of Finance 72(4):1611-1644 [PR]**
- Method: scale monthly factor returns by the inverse of the *previous month's realised variance* (from daily returns). — [NBER w22208](https://www.nber.org/papers/w22208)
- Working-paper numbers for the market portfolio: alpha 4.9%/yr, appraisal ratio 0.33, about a 25% increase in buy-and-hold Sharpe. Mean-variance utility gains are about 65% of lifetime utility; a later version gives a 50-90% range and "Sharpe ratios increase by 50% to 100%" for some factors. The figures differ by version. — [Yale draft](https://law.yale.edu/sites/default/files/area/workshop/leo/leo17_moreira.pdf); [NBER conference version](https://conference.nber.org/conf_papers/f88104/f88104.pdf)
- Their explanation: changes in factor volatility are not offset by proportional changes in expected returns. — [NBER](https://www.nber.org/papers/22208)

**Cederburg, O'Doherty, Wang & Yan (2020), JFE 138(1):95-117 [PR]**
- Across 103 equity strategies, direct comparison gives 53 wins for the volatility-managed version and 50 for the original. That is no systematic improvement. — [Lehigh working-paper PDF](https://www.lehigh.edu/~xuy219/research/COWY.pdf); [RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:138:y:2020:i:1:p:95-117)
- The positive spanning-regression alphas need ex-post optimal weights. Real-time versions "typically underperform" the unscaled portfolios, mainly because of structural instability in the spanning regressions. — [Lehigh PDF](https://www.lehigh.edu/~xuy219/research/COWY.pdf) (from abstract and secondary summaries)

**Liu, Tang & Zhou, "Volatility-managed portfolio: Does it really work?" (Journal of Portfolio Management, 2019) [PR; read via abstract]**
- Moreira-Muir calibrate the scaling constant with full-sample volatility, which is look-ahead bias. Without that correction the max drawdown is about 56% (market about 50%). After correction, with fixed or rolling windows, the max drawdown is 68%-93% "in almost all cases", which makes the strategy very hard to implement. — [WUSTL profile](https://profiles.wustl.edu/en/publications/volatility-managed-portfolio-does-it-really-work/); [ProQuest](https://www.proquest.com/docview/2310945816)

**Other follow-ups**
- Barroso & Detzel (2021): after transaction costs, none of the volatility-managed portfolios they study earn positive alphas. — reported in search-result summaries of the literature around [DeMiguel et al. 2024](https://lbsresearch.london.edu/id/eprint/3716/1/The%20Journal%20of%20Finance%20-%202024%20-%20DeMIGUEL%20-%20A%20Multifactor%20Perspective%20on%20Volatility%E2%80%90Managed%20Portfolios.pdf) [PR, but primary Barroso-Detzel paper not read; verify]
- DeMiguel, Martín-Utrera & Uppal (JF 2024) argue that conditional multifactor volatility management does beat its unconditional counterpart out-of-sample and net of costs. This partly rehabilitates the idea for multi-factor books. — [LBS PDF](https://lbsresearch.london.edu/id/eprint/3716/1/The%20Journal%20of%20Finance%20-%202024%20-%20DeMIGUEL%20-%20A%20Multifactor%20Perspective%20on%20Volatility%E2%80%90Managed%20Portfolios.pdf) [PR]

**Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert (2018), "The Impact of Volatility Targeting", JPM 45(1):14-33 [PR; Man AHL authors; full text read]**
- Coverage: 60+ assets, daily data from 1926. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- US equities (1927-2017): Sharpe rises from 0.40 unscaled to 0.48-0.51 scaled, and is "not very sensitive to the choice of volatility estimate". Vol-of-vol falls from 4.6% to 1.8%. The intercept of scaled on unscaled daily returns is 0.64bp/day (t = 3.05). — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- Conclusion verbatim: "for other assets, such as fixed income, currencies, and commodities, the effect of a simple volatility scaling on the Sharpe ratio is negligible". The Sharpe boost "is specific to so-called risk assets (e.g., equity and credit)". — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- The one unambiguous effect is that it "reduces the likelihood of extreme returns (and the volatility of volatility)". It cuts both the left tail and the right tail, and lowers max drawdown for 60/40 and risk-parity portfolios. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- Estimator: the standard deviation of daily returns with *exponentially decaying weights* and zero mean (squared returns). They test half-lives of about 10 to 90 days, with a **20-day half-life** as the default in most exhibits. Equal-weight rolling windows give "similar results". Five-minute intraday realised vol for S&P and UST futures gives "some benefits" over daily data. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- Responsiveness trade-off: the tail and vol-of-vol improvement "is greatest for the most responsive volatility estimates". Turnover runs from about 5x a year for the most responsive estimators to less than 1x a year for the slowest. Costs are tiny for liquid futures, for example 0.066%/yr for a 10-day half-life at a 10% vol target. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- Mechanism: the leverage effect (negative return-vol correlation) means vol scaling adds a short-term *momentum* tilt. One-month "momentumness" explains 45% of the cross-asset variation in Sharpe improvement with a 20-day half-life, and 60% with a 90-day half-life. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)
- No explicit leverage cap is reported in the paper's main method. I found none in the text.

**Crypto and commodity-specific evidence**
- Zarattini, Pagani & Barbon, "Catching Crypto Trends" (Concretum/Parma/St Gallen, April 2025) [WP; full text read]:
  - Long-only Donchian ensemble on BTC with 9 lookbacks (5, 10, 20, 30, 60, 90, 150, 250, 360 days), equal-weighted "Combo". Position = min(25%/σ90d, 200%), i.e. a **25% vol target per position, 90-day (3-month) realised vol, 200% leverage cap**. Trailing stop = ratcheting Donchian midline.
  - BTC 2015 to March 2025, gross of costs: Combo Sharpe 1.58, Sortino 2.03, MDD 19% (versus >80% buy-and-hold), alpha 14%/yr. Short lookbacks (5-30d) had the best risk-adjusted returns.
  - Top-20 rotational portfolio: Sharpe above 1.5 net, alpha 10.8%/yr.
  - Costs tested at 10/25/50 bps. A 20% rebalance threshold is proposed to cut turnover.
  - Correlation with the SG Trend Index averages about 7.4% on a 6-month rolling basis.
  - — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- The same paper warns that vol scaling "reduces exposure just when the opportunity for outsized returns is highest" in crypto uptrends with rising vol, for example late 2020. That is a "structural trade-off between risk management and trend participation". — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf)
- Bloomberg Crypto Insights, "The Impact of Volatility Targeting": a 10% vol target on BTC and ETH realised 12.1% and 14.4% vol, i.e. an overshoot, with only a "minor improvement in risk adjusted returns". — [Bloomberg PDF](https://assets.bbhub.io/professional/sites/10/Crypto-Insights-The-Impact-of-Volatility-Targeting.pdf) [PRAC; snippet only]
- Habeli, Barakchian & Motavasseli (SSRN): vol scaling raises Sharpe mainly for crypto momentum strategies and the crypto market portfolio. — [SSRN 5090097](https://papers.ssrn.com/sol3/Delivery.cfm/5090097.pdf?abstractid=5090097&mirid=1) [WP; abstract only]
- A liquidity-shock-based risk-managed Bitcoin strategy reports Sharpe 1.21 versus 0.72 for buy-and-hold and "virtually eliminates large crashes". — [J. Multinational Financial Management via ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1042444X22000019) [PR; abstract only; uses a liquidity, not vol, predictor]
- Commodities: per Harvey et al. 2018 (above), the Sharpe impact of vol scaling is negligible across their commodity futures. Gold and silver are not separately reported in the text I read. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf)

### Inferences
- For a trend ensemble on BTC, ETH, gold and silver, expect portfolio-level vol targeting to change the backtested Sharpe by roughly ±0.1. Its value is smoother risk (lower vol-of-vol, shallower tails, more stable sizing). Do not credit it with alpha in the live haircut.
- Crypto is less likely than equities to show a stable leverage effect: crypto vol often rises in rallies, as Concretum notes. So the "momentum tilt" channel Harvey et al. identify may be weak or reversed in crypto. Up-scaling to 2x in calm periods mainly levers chop.
- **Testable rules** (with literature values):
  1. Estimator A/B: EWMA of squared 4h returns, zero mean, half-life 20 trading days (Harvey default), versus the current 60-day simple window, versus a 90-day window (Concretum). Judge by realised-vol tracking error to the 10% target, vol-of-vol, worst 1% month and turnover, not by Sharpe.
  2. Use 4h or intraday returns for the estimate rather than daily closes. Harvey et al. found intraday realised vol helps.
  3. Cap: keep a 2x maximum (Concretum's 200% cap). Test an asymmetric clip, for example 0.25x-1.5x, because the Bloomberg study shows realised vol overshooting targets in crypto.
  4. Turnover control: only rebalance when target size differs from current size by more than 20% (Concretum's threshold). Harvey et al. report about 5x a year turnover for responsive estimators.
  5. Avoid any full-sample-calibrated scaling constant (the Liu-Tang-Zhou look-ahead trap). Compute the vol target constant only from data before the trade date.

### Gaps
- I found no peer-reviewed study of vol targeting specifically on gold or silver futures, or on crypto perps at 4h frequency.
- Harvey et al.'s per-asset Exhibit 15 numbers for gold and silver were not extractable from the PDF text.
- I did not find the exact Sharpe numbers for each half-life (10/20/40/90 days) across commodities. The text only says results are insensitive to the estimator.
- The Bloomberg crypto study's full methodology (lookback, cap) was not read.

## Q2. Trend-following design: multiple speeds, continuous versus binary signals, breakout versus MA versus TSMOM, and adding carry

### Takeaway
Diversifying across speeds is the best-supported design improvement: speed sleeves have low cross-correlation and the equal-weight blend is the industry standard (Hurst-Ooi-Pedersen; Baltas-Kosowski). Breakout, MA-crossover and TSMOM signals are close cousins; Levine & Pedersen show TSMOM and MA crossovers are mathematically equivalent in general form. Continuous (risk-scaled) signals mainly cut turnover and costs rather than raise gross Sharpe. Carry is a distinct premium that TSMOM does not explain, so it is a diversifier.

### Cited Findings
**Hurst, Ooi & Pedersen, "A Century of Evidence on Trend-Following Investing" (AQR, Fall 2014) [PRAC; full text read]**
- Equal-weight combination of 1-, 3- and 12-month TSMOM, each position vol-scaled, with the portfolio scaled to a **10% ex-ante vol target**. — [AQR/trendfollowing.com PDF](https://www.trendfollowing.com/whitepaper/Century_Evidence_Trend_Following.pdf)
- 1880-2013 results: gross 14.9%/yr, net of 2/20 fees 11.2%/yr, vol 9.7%, **net Sharpe 0.77**, correlation 0.00 to US equities and -0.04 to US 10-year bonds. — [PDF](https://www.trendfollowing.com/whitepaper/Century_Evidence_Trend_Following.pdf)

**Baltas & Kosowski (2012 working paper, Imperial) [WP; full text read]**
- 71 futures contracts. TSMOM at monthly, weekly and daily rebalancing frequencies, with positions scaled by 60-day vol, gives Sharpe ratios of about 1.25. The three frequency sleeves "exhibit low cross-correlation" and capture "distinct return continuation phenomena". — [EFMA 2012 PDF](https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/BK_MOMF_Full.pdf)
- Weekly and daily strategies have small negative equity betas (-0.09 to -0.26). The fastest daily (1,1) strategy decayed to Sharpe 0.37 (t = 1.07) in the later subsample, which the authors attribute to markets becoming more computerised and efficient. — [EFMA PDF](https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/BK_MOMF_Full.pdf)

**Baltas & Kosowski, "Demystifying Time-Series Momentum Strategies: Volatility Estimators, Trading Rules and Pairwise Correlations" [WP/SSRN 2140091]**
- The standard TSMOM rule is binary (±1). Replacing it with a graded or continuous signal (they use a TREND t-stat-type signal), and using efficient range-based vol estimators (Yang-Zhang, built from OHLC prices), "significantly reduce portfolio turnover and therefore rebalancing costs" without hurting performance. Results are robust to transaction costs. — [SSRN](https://papers.ssrn.com/abstract=2140091); [CME summary](https://cmegroup.com/education/alternative-investment-resource-center/research/demystifying-time-series-momentum-strategies.html)

**Levine & Pedersen, "Which Trend Is Your Friend?" (FAJ 72(3):51-66, 2016) [PR]**
- In their general forms, TSMOM and moving-average crossovers are equivalent. Both are linear filters of past returns, as are HP and Kalman filters. "Trend signature plots" show the horizon weighting of each. — [CFA Institute](https://rpc.cfainstitute.org/research/financial-analysts-journal/2016/which-trend-is-your-friend); [CBS PDF](https://research-api.cbs.dk/ws/files/60084063/lasse_heje_pedersen_et_al_which_trend_is_your_friend_publishersversion.pdf)
- Some popular rules carry "inverted information decay" or hidden mean-reversion. The authors advise designing trend rules in terms of returns rather than prices. — [Alpha Architect summary](https://alphaarchitect.com/2015/05/daily-academic-alpha-which-trend-if-your-friend/) [WEAK, secondary]

**Clare, Seaton, Smith & Thomas, "Breaking into the Blackbox", J. Asset Management 14(3):182-194 (2013) [PR]**
- S&P 500 study of MA, crossover and breakout rules (x-day highs, x = 10 to 450). There is "no advantage to complexity as long as the average length of the signal ... is greater than 300 days". — [City OA PDF](https://openaccess.city.ac.uk/17842/8/BLACKBOX%20%20%20SSRN-id2126476.pdf)
- A 250-day channel breakout gave net Sharpe 0.59 versus 0.31 for buy-and-hold. Short-term signals did poorly because overtrading eats returns. — [CXO/Alpha Architect summary](https://alphaarchitect.com/trend-following-the-sp-500-some-practical-advice/) [secondary; figures vary across versions]

**Koijen, Moskowitz, Pedersen & Vrugt, "Carry", JFE 127(2):197-225 (2018) [PR]**
- Carry (the return if prices stay unchanged) predicts returns both cross-sectionally and in time series across equities, bonds, commodities, FX, Treasuries, credit and options. — [CBS accepted manuscript](https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf); [RePEc](https://econpapers.repec.org/RePEc:eee:jfinec:v:127:y:2018:i:2:p:197-225)
- A diversified carry portfolio across all asset classes has Sharpe 1.1 (working paper; a 2012 presentation shows 1.41; the final JFE figure is unverified). Value, momentum and TSMOM do not explain carry returns, so carry is a unique predictor. Carry is related to momentum in fixed income and commodities. — [NBER w19325](https://www.nber.org/papers/w19325); [Koijen slides](https://www.fmg.ac.uk/sites/default/files/2020-08/Ralph-Koijen-slides.pdf)

**Crypto carry (perp funding / basis)**
- He, Manela, Ross & von Wachter, "Fundamentals of Perpetual Futures": perp-spot arbitrage on BTC earns Sharpe 1.8 under retail costs and up to 3.5 for zero-fee market makers. Price convergence dominates returns, and the funding-payment share is "more minor" and diminishing over time. — [arXiv 2212.06888](https://arxiv.org/pdf/2212.06888) [WP]
- The Schmeling-Schrimpf-Todorov crypto carry (short perp, long spot) had Sharpe 6.45 over 2020-2025, fell to 4.06 from 2024, and was negative in 2025. — [arXiv 2510.14435 survey](https://arxiv.org/pdf/2510.14435) [WP]
- Christin, Routledge & Soska, "The Crypto Carry Trade": in-sample Sharpe 7-10 (early draft). — [CMU PDF](https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf) [WP; in-sample, treat as an upper bound]

**Practitioner views on combining signals**
- Man AHL: long-lived systematic programmes, including trend, are built from many components with Sharpe ratios "as low as 0.2" that, through very low correlations, reach an overall Sharpe "approaching one". — [Man Q3 2022 presentation](https://latamconsultus.com/alts/layout-2022/presentaciones/Man.pdf) [PRAC]
- AQR (Brooks 2017): macro momentum (fundamental trend) and price trend-following have a realised correlation of 0.4, "low enough to indicate they provide significant diversification". — [AQR PDF](https://www.aqr.com/-/media/AQR/Documents/Insights/White-Papers/A-Half-Century-of-Macro-Momentum.pdf) [PRAC]

### Inferences
- The trader's 20/55/100-bar 4h breakouts span only about 3.3 to 17 days. All three are "fast" by literature standards: Hurst et al. use 1/3/12 months, Concretum uses 5 to 360 days, and Clare et al. find >300-day signals more robust. The main untested diversification lever is adding slower sleeves, for example breakouts of 240/480/1000+ 4h bars (about 40, 80 and 170 days). Baltas-Kosowski's decay of the fastest daily TSMOM is a warning on very fast sleeves.
- The 200-EMA filter (200 4h bars, about 33 days) plus long-and-short breakouts is effectively a blended linear-filter trend. By Levine-Pedersen, swapping breakout for MA or TSMOM should change little in gross Sharpe. Gains, if any, come from turnover and cost reduction and smoother sizing.
- **Testable rules:**
  1. Replace binary breakout entries with a continuous score, e.g. position ∝ clip((close − Donchian_mid)/(0.5 × channel width), −1, +1), or an EWMA-crossover/vol score clipped at ±2. Compare *net* Sharpe and turnover.
  2. Equal-risk-weight speed sleeves (not equal capital).
  3. Add a funding-rate carry tilt for BTC and ETH perps (for example, scale longs down or shorts up when 7-day average funding is in the top quintile). Recent evidence shows carry compression in 2024-25, so expect a small contribution.
  4. For gold and silver perps, carry comes from the funding rate and any perp-vs-CME basis.

### Gaps
- I could not extract Baltas-Kosowski's exact Sharpe and turnover numbers for SIGN versus TREND. The PDF host returned 404/503.
- I found no direct study comparing 4h Donchian with EMA-crossover on crypto plus metals.
- Hutchinson & O'Brien and the specific Man AHL papers on speed blending were not reached within the tool budget, so their numbers are not included.
- The final JFE carry Sharpe is unverified.

## Q3. Strategies that pair well with trend-following: carry, short-term mean reversion, short-vol, seasonality

### Takeaway
Trend is structurally "long convexity": its returns resemble lookback straddles (Fung-Hsieh 2001), and it delivers "crisis alpha". The best-documented complements are carry (a distinct premium), cross-asset or fundamental momentum (correlation about 0.4), and quality and defensive factors (uncorrelated with TSMOM). Short-vol is negatively correlated with trend in crashes but has severe left tails. Short-term mean reversion is horizon-separated from trend but often fails net of costs. I found no solid evidence for seasonality as a trend complement in these assets.

### Cited Findings
- **Trend as long volatility:** Fung & Hsieh (RFS 14(2), 2001) model trend-follower returns as lookback straddles, which explain CTA returns better than standard asset indices. — [RePEc](https://econpapers.repec.org/RePEc:oup:rfinst:v:14:y:2001:i:2:p:313-41); [paper PDF](https://www.TrendFollowing.com/whitepaper/hsieh_fung_final_paper.pdf) [PR]
- Baltas & Kosowski: adding TSMOM factors to the Fung-Hsieh 7-factor model "dramatically increases its explanatory power" and drives out some straddle factors. — [EFMA PDF](https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/BK_MOMF_Full.pdf)
- **Crisis behaviour:** Harvey, Hoyle, Rattray, Sargaison, Taylor & Van Hemert, "The Best of Strategies for the Worst of Times" (JPM 2019). TSMOM (3-month lookback, no long equity) plus a quality hedge outperformed over the 8 worst S&P drawdowns since 1985, and TSMOM and quality returns are uncorrelated. Rolling S&P puts earned +42.4% on average in crashes but lost 14.2% on average in normal times, so they are "too expensive". The authors flag data-snooping bias in their own selection. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P140_The_best_of.pdf); [Man Institute](https://www.man.com/insights/best-strategies-for-the-worst-crises); [CXO summary](https://www.cxoadvisory.com/momentum-investing/best-u-s-equity-market-hedge-strategy/) [PR; via summaries]
- **Adding trend to a long book:** Hurst et al. 2014 found a 20% TSMOM allocation in a 60/40 portfolio lowered vol from 11% to 9% and raised Sharpe, even after assuming future trend Sharpe is only 0.4, half of history. The secondary summary gives Sharpe 0.38 → 0.46 and MDD 62% → 51%. — [AQR PDF](https://www.trendfollowing.com/whitepaper/Century_Evidence_Trend_Following.pdf)
- **Carry as a complement:** unexplained by TSMOM (Koijen et al. 2018, above) — [NBER](https://www.nber.org/papers/w19325). Crypto basis/funding arbitrage is market-neutral, with Sharpe 1.8-3.5 depending on costs — [arXiv 2212.06888](https://arxiv.org/pdf/2212.06888) — but it decayed sharply in 2024-25 — [arXiv 2510.14435](https://arxiv.org/pdf/2510.14435) [WP].
- **Crypto trend vs traditional trend:** the crypto trend strategy averages about 7.4% correlation with the SG Trend Index (6-month rolling, ranging from slightly negative to >30%). — [Concretum PDF](https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf) [WP]
- **Short-term mean reversion:** equities mean-revert over short horizons (5-10 days) and trend over 3-18 months, so the two can be separated by horizon. — [arXiv 2607.19497 "Science and Practice of Trend-Following Systems"](https://arxiv.org/pdf/2607.19497) [WP]. Another 2026 preprint finds short-memory autocorrelation predictability has break-even costs "below realistic trading costs", so it is not exploitable net of frictions — cited in the same search results via [arXiv 2607.19497](https://arxiv.org/html/2607.19497v1) [WP; attribution approximate, flag].
- **Low-Sharpe components:** Man AHL says many components with Sharpe of about 0.2 and very low correlations can combine to a Sharpe near 1. — [Man PDF](https://latamconsultus.com/alts/layout-2022/presentaciones/Man.pdf) [PRAC]

### Inferences
- Diversification arithmetic (my calculation, not from a source): for two strategies with equal risk and Sharpe S1, S2 and correlation ρ, the combined Sharpe is (S1+S2)/√(2+2ρ). Trend at 0.6 live (after haircut) plus carry at 0.5 with ρ = 0 gives about 0.78. With ρ = 0.4 (the AQR macro-momentum figure) it gives about 0.66. Combination usually adds more than tuning trend parameters.
- For this four-asset book, the most practical complements are:
  - (a) Funding/basis carry on BTC and ETH, which is market-neutral and low-correlated with directional trend, but compressing.
  - (b) A slow trend sleeve as a lower-correlation speed.
  - (c) A short-horizon mean-reversion sleeve, for example 2-5-day RSI or z-score fades of 4h returns, *only if* it survives realistic perp fees and slippage.
- Short-vol (selling BTC/ETH options or harvesting variance premium) would hedge trend's chop bleed. But the two lose together only rarely: short-vol blows up exactly when trend profits, so the pairing reduces whole-cycle vol at the cost of fat left tails in the short-vol sleeve. It needs a hard notional cap.
- **Testable rule:** allocate across sleeves by inverse ex-ante vol (risk parity) with a 1-year rolling correlation check. Demand OOS correlation below 0.3 to trend before adding a sleeve.

### Gaps
- I found no peer-reviewed estimate of the correlation between trend and short-vol (variance risk premium) in crypto or metals.
- I found no rigorous evidence on seasonality strategies, for example crypto weekend or turn-of-month effects or gold seasonality, as trend complements.
- Documented combined-portfolio Sharpe numbers for trend + carry + mean reversion in one study were not found. AQR and Man publish components separately.

## Q4. Overfitting and live decay: how much of a backtested Sharpe of about 1.0 to expect live

### Takeaway
Published anomalies lose about 26% out-of-sample and 58% post-publication (McLean & Pontiff 2016). In a cohort of 888 retail quant algos, backtest Sharpe had essentially zero power to predict OOS Sharpe (R² < 0.025; Wiecki et al. 2016). Harvey & Liu (2015) call the 50% rule-of-thumb haircut wrong because the correct haircut is non-linear: marginal Sharpes get haircut far more than 50%. For a 1.0-1.2 Sharpe found after many trials on a few years of data, a realistic live expectation is about 0.4-0.7, and possibly lower.

### Cited Findings
- **McLean & Pontiff (JF 71(1):5-32, 2016) [PR; full text read]:** 97 cross-sectional predictors. "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication. The out-of-sample decline is an upper bound estimate of data mining effects." The implied publication effect is about 32% (58% − 26%). Predictability does not disappear entirely. — [Gwern-hosted PDF](https://Www.Gwern.net/doc/economics/2016-mclean.pdf); [RePEc](https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:1:p:5-32)
- **Wiecki, Campbell, Lent & Stauth (Quantopian, 2016) [WP; summaries]:**
  - 888 algorithms; in-sample 2010-2015, OOS June 2015 to February 2016 (a short OOS).
  - IS Sharpe explains OOS Sharpe with R² < 0.025 (0.01-0.02 for individual IS metrics).
  - IS volatility predicts OOS volatility well (R² 0.67), and IS max drawdown is moderately predictive (R² 0.34).
  - Non-linear ML on backtest features reaches R² 0.17. A top-10 portfolio chosen by ML had net Sharpe 1.8, versus 0.7 for the top-10 by backtest Sharpe.
  - — [Quantpedia summary](https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/); [CXO summary](https://www.cxoadvisory.com/big-ideas/in-sample-vs-out-of-sample-performance-of-888-trading-strategies); [PDF mirror](https://c.mql5.com/forextsd/forum/208/All%20that%20Glitters%20Is%20Not%20Gold%20-%20Comparing%20Backtest%20and%20Out-of-Sample%20Performance%20on%20a%20Large%20Cohort%20o.pdf)
- **Harvey & Liu, "Backtesting" (JPM 2015) [PR]:** practitioners halve backtest Sharpes as a rule of thumb, and the paper calls this a "serious error". The method: convert the Sharpe to a t-stat, adjust the p-value for the number of tests (Bonferroni, Holm or BHY), and convert back to a haircut Sharpe. High Sharpes are haircut modestly and marginal ones heavily. It cites Harvey-Liu-Zhu's count of at least 315 tested factors. — [Duke PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF); [Man Institute summary](https://www.man.com/insights/backtesting); [CFA Digest](https://rpc.cfainstitute.org/research/cfa-digest/2016/03/backtesting-digest-summary)
- **Bailey & López de Prado, "The Deflated Sharpe Ratio" (JPM 2014) [PR]:** corrects for selection bias under multiple testing and for non-normal returns (skew, kurtosis). Under N trials, the expected *maximum* Sharpe exceeds the expected Sharpe of a random trial, so the benchmark is E[max SR] rather than zero. — [SSRN 2460551](https://papers.ssrn.com/abstract=2460551)
- **Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting" (J. Computational Finance 2017) [PR]:** introduces CSCV/PBO and Minimum Backtest Length. The approximation is MinBTL ≈ 2·ln(N)/E[max_N]², and per a secondary summary, with 2 years of daily data no more than about 7 strategy variants should be tried. — [SSRN 2326253](https://papers.ssrn.com/abstract=2326253); [eScholarship PDF](https://escholarship.org/content/qt4w1110bb/qt4w1110bb.pdf) [formula from garbled secondary text; verify]
- **Practitioner self-haircut:** Hurst, Ooi & Pedersen (AQR) stress-test trend at Sharpe 0.4 net, "half as large as what we have observed historically" (0.77). — [AQR PDF](https://www.trendfollowing.com/whitepaper/Century_Evidence_Trend_Following.pdf)
- Harvey et al. (2019) flag data-snooping bias from testing multiple TSMOM lookbacks on the same sample. — [CXO summary](https://www.cxoadvisory.com/momentum-investing/best-u-s-equity-market-hedge-strategy/)
- Decay of fast trend: Baltas-Kosowski's daily (1,1) TSMOM fell to Sharpe 0.37 in the later subsample. — [EFMA PDF](https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2012-Barcelona/papers/BK_MOMF_Full.pdf)

### Inferences
- **My own illustrative calculation** (normal returns, independent trials, true Sharpe = 0 null, SE of annual SR ≈ 1/√years; Python). Expected max SR from pure noise, and the Bonferroni-haircut value of a 1.1 backtest Sharpe:

  | Backtest length | Trials (N) | E[max SR] from noise | PSR of 1.1 vs that benchmark | Bonferroni-haircut SR | Haircut |
  |---|---|---|---|---|---|
  | 5 years | 10 | 0.70 | 0.81 | 0.66 | 40% |
  | 5 years | 50 | 1.02 | 0.57 | 0.18 | 84% |
  | 5 years | 200 | 1.24 | 0.38 | 0 | 100% |
  | 8 years | 10 | 0.56 | 0.94 | 0.83 | 24% |
  | 8 years | 50 | 0.80 | 0.80 | 0.59 | 46% |
  | 8 years | 200 | 0.98 | 0.64 | 0.32 | 71% |

  Correlated parameter variants mean the *effective* N is smaller than the raw count, so these are conservative upper bounds on the haircut. The point stands: a Sharpe of about 1.1 on about 5-8 years of crypto data is only modestly above what noise produces after a few dozen trials.
- Gold and silver *perps* have short histories (most venues listed them only recently; this is my inference, not verified here). Their contribution to the backtest probably comes from spot or CME proxies, which adds a proxy-mismatch haircut.
- **Recommended planning haircut:** budget live Sharpe at about 0.5-0.6, i.e. a 40-50% haircut, for a lightly tuned trend system with long, multi-asset history. Use about 0.3-0.5 if many variants were tried on crypto-only history. Trend-following is a well-known, long-documented effect, so the "is it real" haircut is smaller than for novel anomalies. The "is my parameterisation special" haircut can still be large.
- **Testable rules:**
  1. Log every variant tried (N) and report the DSR. Require PSR/DSR ≥ 0.95.
  2. Run CSCV with 16 blocks and require PBO < 0.2.
  3. Walk-forward with parameters frozen; no re-tuning on OOS.
  4. Judge robustness by Sharpe *plateau* across neighbouring lookbacks (e.g. 15-30 / 40-70 / 80-130 bars), not the peak.
  5. Because IS vol and drawdown predict OOS far better than IS Sharpe (Wiecki), size from risk metrics and treat return expectations sceptically.

### Gaps
- I could not verify from the Wiecki full text whether more backtesting correlated with a larger IS-OOS gap, a commonly cited claim.
- Harvey-Liu-Zhu's t > 3.0 hurdle recommendation was not directly retrieved here. It is widely cited but should be verified against [Harvey & Liu's Backtesting PDF](https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF).
- I found no published study of live versus backtest Sharpe specifically for CTA or trend funds.

## Q5. Kelly / fractional Kelly sizing and drawdown-based de-risking: help or hurt?

### Takeaway
Theory strongly favours fractional Kelly (≤ half) over full Kelly. Estimation error in the edge makes full Kelly over-bet, and half Kelly cuts the probability of a 50% drawdown from 50% to 12.5% for only about a 25% lower growth rate. Optimal drawdown-constrained policies (Grossman-Zhou) are a CPPI-like fractional Kelly scaled by the cushion above a trailing floor. Empirical evidence that ad-hoc drawdown de-risking improves *trend* Sharpe is weak or absent: it tends to cut exposure just before trend recoveries, and transaction costs worsen it.

### Cited Findings
- Under GBM (Thorp), full Kelly has a 50% probability of a 50% drawdown. Half Kelly drops that to 12.5% while long-run growth falls only 25%. — [Secondary summary of Thorp, arXiv 2004.09368 / Ziemba chapter](https://www.maths.ed.ac.uk/mckinnon/blackouts/StochOptFinanceAndEnergySpringer/Chap1_KellyZiemba.pdf) [PR chapter; figures via secondary snippet]
- MacLean, Thorp & Ziemba ("Good and bad properties of the Kelly criterion", Quantitative Finance 2010): estimation errors can lead to over-betting and ruin, and fractional Kelly moderates the impact. — [Berkeley PDF](https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf) [PR]
- Busseti, Ryu & Boyd, "Risk-Constrained Kelly Gambling": fractional Kelly is "the best known" ad-hoc way to limit drawdown risk. Their drawdown-probability-bounded Kelly beats fractional Kelly at equal drawdown risk in simulations. — [Stanford PDF](https://web.stanford.edu/~boyd/papers/pdf/kelly.pdf) [PR]
- Grossman & Zhou (Mathematical Finance 3(3), 1993): under a maximum-drawdown constraint, optimal risky exposure is proportional to wealth above a floor tied to the running maximum, i.e. CPPI-like. Equivalently, a dynamic fractional Kelly scaled by the cushion above a moving stop. — [IDEAS](https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html); [arXiv 1206.2305](https://arxiv.org/pdf/1206.2305) [PR]
- Caveats: Klass & Nowicki (2005) show the Grossman-Zhou solution is suboptimal in discrete time. With proportional transaction costs the policy's expected return can turn negative as drawdown deepens, pushing the portfolio toward its limit. — [arXiv 2609.23272](https://arxiv.org/pdf/2609.23272); [skybluerw blog](https://skybluerw.github.io/posts/drawdown-control/) [WP / WEAK]
- Indirect evidence: Wiecki et al. found IS max drawdown predicts OOS drawdown with R² 0.34, and IS vol predicts OOS vol with R² 0.67. Risk is more forecastable than return. — [Quantpedia](https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/)

### Inferences
- **Kelly arithmetic for this book** (my calculation): the full-Kelly vol of a strategy with Sharpe S is about S. A true live Sharpe of 0.5 gives full-Kelly vol of about 50% and half-Kelly of about 25%. The trader's 10% target is roughly 0.2x Kelly at live Sharpe 0.5 and roughly 0.1x at backtest Sharpe 1.0. That is conservative and appropriate given estimation error. Raising the target above about 20-25% would approach half Kelly on haircut estimates.
- Drawdown de-risking conflicts with trend's payoff profile, which is long-convexity and recovers in bursts. If tested, prefer a smooth Grossman-Zhou-style rule over hard on/off stops. Example: exposure multiplier = max(0.25, 1 − DD/DD_max) with DD_max = 25-30%, re-risking as equity recovers. Compare net Sharpe, CAGR and MDD against no rule, out-of-sample. Expect lower MDD, lower CAGR and similar or lower Sharpe.
- The portfolio vol target already does much of what drawdown control intends: it reduces exposure when realised risk is high. Stacking a drawdown rule on top risks double de-risking.

### Gaps
- I found no peer-reviewed empirical study of drawdown-triggered de-risking applied to trend/CTA portfolios. Kaminski & Lo ("When do stop-loss rules stop losses?") and Clare et al.'s stop-loss results were not retrieved within the tool budget.
- I found no evidence specific to crypto or metals on Kelly-fraction choice.
