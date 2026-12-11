# Gold & Silver: does "buy on gold momentum, sell when silver runs hot" work?

*An impartial test of the hypothesis, Aug 2000 – Dec 2026. Daily COMEX front-month futures, USD.*

---

## 1. The hypothesis, stated precisely

| # | Claim | How it was turned into a testable rule |
|---|-------|----------------------------------------|
| H1 | Gold and silver prices are correlated | Return correlation, silver's beta to gold, cointegration of log prices |
| H2 | When gold picks up momentum, buy a gold + silver basket | **BUY** when gold is above its 200-day average **and** gold's 3-month return is > 0 (and the ratio isn't already stretched: ratio z-score > −1). Basket = 60 % gold / 40 % silver |
| H3 | When silver "picks up a lot of steam", sell | **SELL** when the gold/silver ratio (GSR) falls more than 2 standard deviations below its trailing 1-year average (ratio z-score < −2), i.e. silver has sharply outrun gold |
| — | Base variant also has a safety exit | Also **SELL** if gold closes below its 200-day average ("trend break"). A *pure* variant without this exit is reported too |

All parameter values above are conventional defaults fixed **before** looking at results. To avoid cherry-picking, **216 variants** of the rule are also reported (section 5).

### How look-ahead bias is prevented
* Every input to a signal on day *t* uses closes **on or before day t**: rolling averages, rolling z-scores, trailing returns. No full-sample means, percentiles or "known" historical ratio levels such as "sell at 50".
* A signal at the close of day *t* earns returns **from day t+1** (the position is lagged one bar).
* 10 bp cost per trade side. Cash earns the 3-month T-bill rate **known the previous day**.
* Future returns are used **only to grade** signals, never to build them.
* A **walk-forward** split: rules are ranked on 2000–2012 data and judged only on 2013–2026.

Code: [`gold_silver_analysis.py`](gold_silver_analysis.py). Raw outputs: [`results/summary.json`](results/summary.json), [`results/trade_log.csv`](results/trade_log.csv), [`results/grid_results.csv`](results/grid_results.csv).

---

## 2. Bottom line (TL;DR)

| Question | Answer | Strength of evidence |
|---|---|---|
| Are gold and silver correlated? | **Yes, strongly.** ρ ≈ 0.78 (daily, weekly and monthly). Silver moves about **1.45×** gold, with nearly twice the volatility (33 % vs 18 %). | Strong |
| Do they share a stable long-run "fair" ratio? | **Not reliably.** The ratio ranged from 32 to 126. Cointegration is not significant at 5 % over 2000–2026 or in any sub-period. | Mixed, consistent with the literature |
| Does gold momentum predict future basket returns? | **Weakly yes.** +3.5 % average 3-month return with momentum on vs +1.1 % with it off (t = 2.0, R² = 1.5 %). | Weak, statistically marginal |
| Does "silver ran hot" predict a fall? | **No, and if anything the opposite.** After the 26 sell signals the basket rose **+4.9 %** over the next 3 months, vs +2.5 % on an average day, and silver *kept* outperforming gold. | Weak, against the hypothesis |
| Does the full strategy beat buy-and-hold? | **No on return or Sharpe; yes on drawdown.** 8.0 %/yr vs 11.1 % for buy-and-hold of the same basket and 10.8 % for gold alone. Sharpe 0.44 vs 0.50 and 0.56. Max drawdown −44 % vs −55 % (basket) and −44 % (gold). | Fairly robust across 216 variants |
| Is the timing better than luck? | **Not significantly.** It ranks at the 73rd percentile of 2,000 random-timing strategies with the same holding periods. | Not significant (≈ p 0.27) |
| Does the "sell when silver runs hot" leg add value? | **Partly.** It beats a plain gold-trend rule in 87 % of variants, mostly by cutting whipsaw trades. But that does not get it past buy-and-hold. | Moderate |

**Verdict:** the *premise* (correlation) is real. The *trading rule* built on it does not beat simply holding gold, or holding the same gold/silver mix, after costs over 26 years. Its genuine benefit is risk control: it sits in cash during long bear markets such as 2013–2019 and avoided most of the 2026 silver crash. That benefit comes at the price of a large amount of missed upside.

---

## 3. Charts

### 3.1 Prices, ratio and every signal (full history)
![signals](charts/01_signals_full.png)
Green ▲ = buy (gold momentum). Red ▼ = sell (silver ran hot, ratio z < −2). Violet ✕ = sell (gold fell below its 200-day average). The bottom panel shades the periods when the strategy held the basket.

### 3.2 Zoom: the 2024–2026 run, spike and crash
![2024-2026](charts/04_signals_2024_2026.png)

### 3.3 Zoom: the 2009–2012 silver bubble
![2009-2012](charts/05_signals_2009_2012.png)

### 3.4 Correlation and silver's beta over time
![corr](charts/02_correlation_beta.png)

### 3.5 Growth of $1
![equity](charts/03_equity_curves.png)

### 3.6 Robustness across 216 rule variants
![grid](charts/06_parameter_robustness.png)

### 3.7 Random-timing null
![null](charts/07_random_timing_null.png)

---

## 4. Detailed results

### 4.1 H1: correlation (supports the premise)

| Frequency | Correlation of returns | Beta of silver to gold |
|---|---|---|
| Daily | 0.78 | 1.45 |
| Weekly | 0.78 | 1.44 |
| Monthly | 0.77 | 1.45 |

The rolling 52-week correlation (chart 3.4) has stayed between 0.6 and 0.9 in 94 % of weeks (low 0.44, high 0.91). Silver behaves like **leveraged gold with extra noise**: about 1.45× the move, about 1.85× the volatility.

**But correlation is not a stable ratio.** Over 2000–2026 the GSR traded between **32 (Apr 2011)** and **126 (Mar 2020)**.

| Period | Engle-Granger cointegration p | ADF on log(GSR) p | GSR range |
|---|---|---|---|
| 2000–2026 | 0.14 | 0.055 | 32 – 126 |
| 2000–2007 | 0.19 | 0.33 | 44 – 82 |
| 2008–2015 | 0.45 | 0.51 | 32 – 84 |
| 2016–2026 | 0.12 | **0.017** | 44 – 126 |

A p-value below 0.05 would indicate a mean-reverting "fair ratio". The evidence for one is borderline at best and appears only in some periods.

**Lead-lag:** Granger tests at 1–5 daily lags show **no** significant lead in either direction (all p > 0.38). Gold does not "go first" and silver "follow" in any way you could trade at daily frequency.

### 4.2 H2 and H3: do the signals predict anything? (forward 3-month returns, Newey-West t-stats)

| Test | Slope | t | p | R² |
|---|---|---|---|---|
| Basket return ~ gold momentum on/off | +2.4 % | 2.03 | 0.04 | 1.5 % |
| Basket return ~ ratio z-score | +0.9 % per σ | 1.73 | 0.08 | 1.5 % |
| Silver-minus-gold return ~ ratio z-score | +0.9 % per σ | 1.46 | 0.15 | 1.3 % |

**Event study of the "silver ran hot" sell signal** (26 first crossings of z < −2):

| Horizon | Basket after signal | Basket on a typical day | % of signals followed by a fall | Silver − gold after signal | Silver − gold typical |
|---|---|---|---|---|---|
| 1 month | +0.9 % | +0.8 % | 46 % | +1.5 % | −0.1 % |
| 3 months | **+4.9 %** | +2.5 % | 35 % | +1.6 % | −0.3 % |
| 6 months | +6.7 % | +5.2 % | 35 % | +4.0 % | −0.5 % |

How to read this honestly:
* Across all days there is a **slight** tendency for a low ratio (hot silver) to be followed by weaker returns: a positive slope, p = 0.08. That leans toward your theory, but is not significant.
* At the **extreme** your rule actually triggers on (z < −2), the opposite happens on average: **momentum continues**. Silver keeps running and the basket keeps rising. The sell signal is typically **early**.
* Both effects are small, and the 26 events are clustered in a handful of episodes, so neither result is conclusive.

### 4.3 Backtest, Sep 2001 – Dec 2026 (after costs; cash earns T-bills)

| Strategy | CAGR | Volatility | Sharpe | Max drawdown | $1 → | Time invested | Trades |
|---|---|---|---|---|---|---|---|
| **Your rule** (sell on silver-hot OR trend break) | 8.0 % | 16.5 % | 0.44 | −44 % | 6.9 | 60 % | 66 |
| Your rule, pure (sell **only** when silver runs hot) | 9.1 % | 21.0 % | 0.44 | −55 % | 9.0 | 91 % | 12 |
| Gold trend only (no ratio rule) | 6.6 % | 17.9 % | 0.35 | −41 % | 5.0 | 58 % | 154 |
| Buy & hold gold | **10.8 %** | 18.2 % | **0.56** | −44 % | 13.4 | 100 % | – |
| Buy & hold silver | 9.7 % | 33.8 % | 0.39 | −76 % | 10.3 | 100 % | – |
| Buy & hold 60/40 gold/silver | **11.1 %** | 23.1 % | 0.50 | −55 % | 14.1 | 100 % | – |

**By sub-period** (CAGR / Sharpe / max drawdown):

| Period | Your rule | Gold-trend only | B&H 60/40 | B&H gold |
|---|---|---|---|---|
| 2001–07 (bull) | 11.1 % / 0.55 / −21 % | 6.3 % / 0.29 / −41 % | **21.2 % / 0.92** / −27 % | 19.4 % / 0.97 / −22 % |
| 2008–12 (crisis, silver bubble) | 9.9 % / 0.54 / −24 % | 9.6 % / 0.52 / −25 % | 16.1 % / 0.66 / −42 % | 15.0 % / 0.73 / −30 % |
| 2013–19 (bear / sideways) | **−0.8 % / −0.11 / −28 %** | −1.3 % / −0.17 / −27 % | −3.5 % / −0.16 / −46 % | −1.4 % / −0.07 / −38 % |
| 2020–26 (bull, spike, crash) | 13.3 % / **0.63** / −31 % | 13.2 % / 0.55 / −37 % | 14.7 % / 0.55 / −48 % | 13.6 % / 0.61 / −34 % |

The pattern: the rule **gives up a lot in strong bull markets**, because it sells early and whipsaws around the 200-day average. It **protects capital in bear markets**. Over this 26-year window, much of it a secular gold bull market, the giving-up outweighed the protecting.

**Trade-level view** (66 trades): 24 % of trades were winners, and the median trade was −1.7 %. The 10 trades that ended on a "silver ran hot" sell averaged **+39 %**. The 56 that ended on a trend break averaged −2.3 %. Do **not** read the +39 % as proof the sell signal works: that exit fires only *after* a big rally, so those trades are winners by construction. The honest test is what happens *after* the sale, which is the event study in 4.2.

### 4.4 Random-timing null
Holding periods of the same number and lengths were shuffled randomly 2,000 times. The strategy's Sharpe of 0.44 sits at the **73rd percentile** (null mean 0.37, 95th percentile 0.55). This is **not distinguishable from luck** at conventional significance.

---

## 5. Robustness: is this result cherry-picked?

216 variants were tested: gold trend average of 100/150/200/250 days × ratio window of 6 m/1 y/2 y × sell threshold of 1.5/2.0/2.5 σ × gold weight of 50/60/80 % × with or without the trend-break exit. All are scored over the same window (Sep 2002 onward).

| Metric | Result |
|---|---|
| Median Sharpe across variants | 0.44 (range 0.14 – 0.62) |
| Variants beating buy & hold **of the same basket** on Sharpe | **31 %** |
| Variants beating buy & hold **gold** on Sharpe (0.55) | **10 %** |
| Variants with a higher CAGR than buy & hold 60/40 | **3 %** |
| Variants with a smaller max drawdown than buy & hold 60/40 | 84 % |
| Variants beating the plain gold-trend rule | 87 % |
| Median Sharpe with / without trend-break exit | 0.42 / 0.46 |

**Walk-forward check (the most important test against over-fitting).**
* The best variant on 2000–2012 data used a 250-day average, 6-month ratio window, 2.5 σ sell threshold, 80 % gold and no trend-break exit. It had an in-sample Sharpe of **0.79**.
* On unseen 2013–2026 data it fell to **0.34**, and 45 % of all variants did better.
* The rank correlation between in-sample and out-of-sample performance across variants was **−0.15**. Picking the "best-looking" parameters from history had **no** predictive value. This is the classic over-fitting pattern described by Bailey et al. (2014).
* In fairness: out-of-sample, the *median* variant (0.33) did beat buy & hold 60/40 (0.26), because 2013–2019 was a bear market where staying in cash helped. It did not beat buy & hold gold out-of-sample by a meaningful margin.

---

## 6. Case studies

**2009–2012 silver bubble (chart 3.3).**
* The rule sold on "silver ran hot" in **Sep 2010**, at silver ≈ $22 and GSR ≈ 60.
* Silver then ran another ~120 % to ~$48 (GSR 32) by April 2011.
* The rule re-bought in **May 2011** at silver $35.5, just after the top, and was stopped out in December for −4 %.
* The ratio signal **fired 7 months and ~120 % too early**, then the momentum signal bought near the top.

**2025–2026 (chart 3.2).**
* The rule bought in Jul 2024 (gold $2,460, silver $30) and sold on "silver ran hot" on **12 Nov 2025** (gold $4,214, silver $53, GSR 79). That trade returned **+75 %**.
* Silver then roughly **doubled** to ~$115 by late Jan 2026 before crashing about 31 % in a single day (30 Jan 2026).
* The rule re-entered in Mar 2026 (silver $69), was stopped out in Jun 2026 (−3 %), and has been in cash since Sep 2026. That avoided the slide to gold $3,677 / silver $43 by Dec 2026.
* Again: **right direction eventually, badly timed**. It missed the blow-off, but also missed most of the crash.

---

## 7. What the research literature says

### Supports parts of the theory
* **Baur & Tran (2014)**, *"The long-run relationship of gold and silver and the influence of bubbles and financial crises"*, Empirical Economics 47(4), 1525–1541. Using 1970–2011 data, they find a cointegrating relationship with **gold driving** it. Caveat: their working-paper version found the link is **driven by bubbles and crises** and absent in "normal" periods. [EconPapers](https://econpapers.repec.org/RePEc:spr:empeco:v:47:y:2014:i:4:p:1525-1541), [WP](https://econpapers.repec.org/RePEc:uts:wpaper:172)
* **Lucey & Tully (2006)**, *"The evolving relationship between gold and silver 1978–2002: evidence from a dynamic cointegration analysis"*, Applied Financial Economics. Rolling cointegration finds the relationship is stable overall, with periods of weakness. [IIIS DP 55](https://www.tcd.ie/triss/assets/PDFs/iiis/iiisdp55.pdf)
* **Schweikert (2018)**, *"Are gold and silver cointegrated? New evidence from quantile cointegrating regressions"*, Journal of Banking & Finance 88, 44–51. A **nonlinear, state-dependent** long-run relationship exists even where linear tests fail. [EconPapers](https://econpapers.repec.org/RePEc:eee:jbfina:v:88:y:2018:i:c:p:44-51)
* **Moskowitz, Ooi & Pedersen (2012)**, *"Time series momentum"*, Journal of Financial Economics 104(2). Past 12-month returns predict future returns across 58 futures, metals included. This supports the "buy on momentum" leg in general.
* **Miffre & Rallis (2007)**, *"Momentum strategies in commodity futures markets"*, Journal of Banking & Finance 31(6). Momentum is profitable in commodity futures.
* **Hurst, Ooi & Pedersen (2017)**, *"A Century of Evidence on Trend-Following Investing"*, Journal of Portfolio Management 44(1). Trend following's main value is **crisis and bear-market protection**, consistent with what this backtest shows in 2013–2019.

### Disputes or cautions
* **Escribano & Granger (1998)**, *"Investigating the relationship between gold and silver prices"*, Journal of Forecasting 17(2), 81–107. The relationship **weakens out of sample**; the markets may be "becoming separated". [PDF](https://e-archivo.uc3m.es/bitstream/10016/2558/2/investigating_escribano_JF_1998_ps.pdf)
* **Ciner (2001)**, Global Finance Journal. The stable gold–silver relationship **disappeared in the 1990s** (TOCOM futures, 1992–1998).
* **Pierdzioch, Risse & Rohloff (2015)**, *"Cointegration of the prices of gold and silver: RALS-based evidence"*, Finance Research Letters 15, 133–137. Some evidence of cointegration, but **no cointegration link during extended periods**. [IDEAS](https://ideas.repec.org/a/eee/finlet/v15y2015icp133-137.html)
* **Wahab, Cohn & Lashgari (1994)**, *"The gold-silver spread: Integration, cointegration, predictability, and ex-ante arbitrage"*, Journal of Futures Markets 14(6), 709–756. They found a long-run relationship in 1982–1992 daily data but **no profitable ex-ante trading strategy** on the spread. This is the closest academic analogue to your rule, and it matches our result. [IDEAS](https://ideas.repec.org/a/wly/jfutmk/v14y1994i6p709-756.html)
* **Erb & Harvey (2013)**, *"The Golden Dilemma"*, Financial Analysts Journal 69(4). Gold's real price is extremely hard to anchor, and valuation signals have poor short-horizon predictive power.
* **Bailey, Borwein, López de Prado & Zhu (2014)**, *"Pseudo-mathematics and financial charlatanism: the effects of backtest overfitting"*, Notices of the AMS 61(5). The best of many backtested variants is expected to disappoint out of sample, which is exactly what section 5 shows.
* **Harvey, Liu & Zhu (2016)**, *"…and the Cross-Section of Expected Returns"*, Review of Financial Studies 29(1). After many tests, t-stats around 2, like our momentum result, are not convincing.

### Context
* **Gatev, Goetzmann & Rouwenhorst (2006)**, *"Pairs Trading"*, Review of Financial Studies 19(3). This is the foundation for relative-value trading on co-moving prices. Note that your rule is *directional* (in or out of both metals), not a pair trade. Long silver / short gold when the ratio is high, and the reverse, would be a different hypothesis.
* Practitioner and industry pieces, such as Silver Institute (2026) [*"Is the Gold Silver Ratio Relevant Today"*](https://silverinstitute.org/wp-content/uploads/2026/07/Is-the-Gold-Silver-Ratio-Relevant-Today.pdf), claim the GSR is mean-reverting over 1970–2026. These are not peer-reviewed. The industry source has an interest in silver, and "mean-reverting over 50 years" can coexist with "useless for timing within a few years".

**Overall reading of the literature:** gold and silver share a long-run link, but it is **time-varying, nonlinear and strongest around bubbles and crises**. Trend following in commodities has genuine support. Exploiting the ratio for profit after costs has historically **not** held up.

---

## 8. Limitations and caveats
1. **Data:** Yahoo Finance continuous front-month COMEX futures (GC=F, SI=F). Roll splices introduce small artificial jumps. Spot/LBMA or ETF data would differ slightly. The very large Jan 2026 moves come from this feed and were not cross-checked against a second source.
2. **Currency:** results are in **USD**. For an INR investor, rupee depreciation adds return to both buy-and-hold and the strategy. Indian import duty and GST changes also affect domestic prices. The *relative* conclusion (rule vs buy & hold) is unlikely to flip, but absolute numbers would differ.
3. **Sample:** 26 years contain only about 4 major silver run-ups (2006, 2008, 2010–11, 2020, 2025–26). Every statistic involving the "silver ran hot" signal rests on a small, clustered sample.
4. **Execution:** trades at the daily close after the signal, with 10 bp costs. There are no taxes. Indian capital-gains tax on frequent trading would hurt the 66-trade strategy far more than buy & hold.
5. **Interpretation:** "momentum" and "steam" can be defined in many ways. The 216-variant grid covers a reasonable family, but not every possible definition. A different definition, such as an absolute ratio level or a percentile, could behave differently. Testing more definitions, though, increases the over-fitting risk discussed in section 5.

---

## 9. Reproduce
```bash
pip install pandas numpy matplotlib scipy statsmodels
python3 analysis/gold_silver/gold_silver_analysis.py
```
Data in `data/`: Yahoo Finance GC=F / SI=F daily closes, and FRED `DTB3` (3-month T-bill).
