# Findings: does rebalancing a large/mid/small-cap portfolio pay in India?

All figures: ₹1,00,000 lump sum, **1 Apr 2005 → 27 Nov 2026** (21.6 years), Total Return Indices (dividends
reinvested), flat **12.5% tax** on gains realized when rebalancing. "After tax if sold" also taxes remaining gains on
the last day, which is the fair comparison with buy & hold (it postpones tax rather than avoiding it).
Rolling figures use every monthly start date with a fresh ₹1 lakh held 3, 5 or 7 years (224, 200 and 176 windows).

**Interactive reports** (open in a browser; download the file or use GitHub Pages / any static host):

| Report | What's in it |
|---|---|
| [`reports/index.html`](reports/index.html) | Hub page linking everything below |
| [`reports/india/report.html`](reports/india/report.html) | Nifty 100 / Midcap 150 / Smallcap 250 at 33/33/33, ±10 pts, Nifty 500 benchmark |
| [`reports/global/report.html`](reports/global/report.html) | Same plus gold and the S&P 500 (in ₹) at 25/20/15/20/20, ±10 pts |
| [`reports/scenarios/report.html`](reports/scenarios/report.html) | Five allocation scenarios for different investors, by horizon, with risk, stress tests and research |
| [`reports/mixlab/report.html`](reports/mixlab/report.html) | **Mix Lab:** the four parts, how they move together, and a live four-goal scorecard for any mix and period |
| [`reports/mixlab-stress/report.html`](reports/mixlab-stress/report.html) | Mix Lab with stress scenarios: no gold rally after 2024, rupee falling half as fast, both |
| [`reports/rupee/report.html`](reports/rupee/report.html) | Rupee stress test: the mixes if the rupee falls slower, stays flat or strengthens |
| [`reports/microcap/report.html`](reports/microcap/report.html) | Nifty Microcap 250 alone and as a 5–10% slice of the chosen mix, with the real fund's tracking |
| [`reports/largemid/report.html`](reports/largemid/report.html) | India part as one fund (Nifty LargeMidcap 250) vs two (Nifty 100 + Midcap 150), with the real index funds' tracking |
| [`reports/walkforward/report.html`](reports/walkforward/report.html) | Allocation methods (equal weight, inverse volatility, risk parity, max diversification, min variance, max Sharpe) tested walk-forward for the 4-asset mix |
| [`reports/lumpsum/report.html`](reports/lumpsum/report.html) | Lump sum: chance of each yearly return (≥0, 6, 8, 10, 12, 15, 20%) over 3–15 years, per mix, simulated and actual |
| [`reports/goal/report.html`](reports/goal/report.html) | Goal probability: chance of ₹1.5 crore from a ₹25,000 SIP over 15 years, per mix, from resampled history |
| [`reports/tax/report.html`](reports/tax/report.html) | Real Indian tax rules vs the flat 12.5% assumption, and harvesting the ₹1.25 lakh exemption |
| [`reports/sip/report.html`](reports/sip/report.html) | Monthly SIPs: rebalancing by selling vs sending new money to the underweight asset, with real Indian tax rules |
| [`reports/refined/report.html`](reports/refined/report.html) | A refined 5-asset mix (Low Volatility 30 + Midcap150 Momentum 50, no small caps) tested as published, with pessimistic history and on live data |
| [`reports/factors/report.html`](reports/factors/report.html) | NSE factor indices (momentum, quality, low volatility, value, alpha, multi-factor) alone and inside the 5-asset mix |
| [`reports/funds/report.html`](reports/funds/report.html) | The strategies against 431 actively managed mutual funds, 2013–2026 |
| [`reports/bonds/report.html`](reports/bonds/report.html) | Same plus 20% in 10-year government bonds (20/16/12/16/16/20), bonds taxed at 30%. Tested and dropped (see section 4); not linked from the hub |
| [`reports/demo/report.html`](reports/demo/report.html) | Synthetic data, for trying the tool only |

Each report lets you change weights, band, tax rate and start year, and shows growth, drift, drawdowns, rolling
returns, a heatmap of mixes, the rebalance log, and the Indian ETFs/index funds you could buy.

---

## Decision: the chosen mix (B)

**Nifty LargeMidcap 250 45% · Gold 25% · S&P 500 30%**, rebalanced back to target each December only if any holding
is more than 5 points off; SIPs invested at 45 / 25 / 30.

- **What to buy:** a Nifty LargeMidcap 250 index fund (Direct, Growth: Zerodha CASE, Edelweiss, ICICI Prudential,
  HDFC or Mirae Asset), a low-cost gold ETF (e.g. Zerodha GOLDCASE, Mirae Asset), and S&P 500 exposure (Motilal Oswal
  S&P 500 fund when it accepts money, or the Irish iShares CSPX via LRS). See `data/instruments.json`.
- **What it did, Apr 2005 – Nov 2026** (real Indian tax, index-fund costs, sold at the end): 16.1% a year on a lump
  sum, 14.8% XIRR on a ₹25,000 monthly SIP; worst fall about −37% in 2008 (Nifty 500: −64%).
- **Why:** almost the return of the growth mix A (Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20: 16.4%) with a
  worst fall about 8 points smaller; weights close to what risk-based methods chose out of sample (section 11);
  one India fund does the large/mid balancing with no tax to you.
- **Against it:** A did better in most 5-year windows; 30% in the S&P 500 can be hard to buy from India; part of gold's
  and the S&P 500's rupee returns came from the rupee weakening (with a flat rupee B would have made 13.9% a year,
  still with a −33% worst fall; section 12).

Earlier sections keep the mixes they tested (the original 25/20/15/20/20 five-asset mix; the growth mix A in sections
6–9 and 11, where it was called "main" before B was chosen). Sections 10 and 12 and the hub's headline table include
B. In code every named mix is defined once, in `portfolio_sim/study.py`: `b` chosen, `a` growth, `c` steady.

**Two engines.** Sections 1–7 and the interactive India/global reports use the original engine (daily prices, flat
12.5% tax, no fund costs, ₹1 lakh). Sections 8–12 and the hub's headline table use the realistic engine (month-end
prices, current Indian tax rules, index-fund costs, ₹10 lakh). Figures differ slightly between the two for that
reason (e.g. B: 15.8% and a −37% daily worst fall on the original engine; 16.1% and −31% month-end on the realistic
one).

---

## 1. India only: rebalancing barely matters

| Strategy (33/33/33 unless noted) | Final value | After tax if sold | After-tax CAGR | Max drawdown | Rebalances |
|---|---|---|---|---|---|
| Buy & hold | ₹22.9 L | ₹20.2 L | 14.89% | −70.3% | 0 |
| ±5 pts band | ₹22.9 L | ₹20.5 L | 14.97% | −70.1% | 10 |
| **±10 pts band** | ₹22.8 L | ₹20.3 L | 14.92% | −70.3% | **1** |
| ±15 pts or wider | same as buy & hold | | | | 0 |
| Every year | ₹22.7 L | ₹20.4 L | 14.94% | −69.9% | 21 |
| 100% Nifty 100 | ₹17.0 L | ₹15.0 L | 13.33% | −61.1% | — |
| 100% Midcap 150 | ₹29.0 L | ₹25.5 L | 16.13% | −72.9% | — |
| 100% Smallcap 250 | ₹22.8 L | ₹20.1 L | 14.86% | −75.6% | — |
| **Nifty 500 buy & hold** | ₹17.1 L | ₹15.1 L | 13.36% | −63.7% | — |

- **Why it barely matters:** the three indices move almost in lockstep (monthly correlation: large–mid 0.92,
  large–small 0.86, mid–small **0.97**). The theoretical maximum rebalancing bonus at 33/33/33 is ≈0.22%/yr, and we
  measured 0.03–0.08%/yr.
- **How far the mix drifts:** buying 33/33/33 and never trading drifted only to 25/42/33 by 2026. No index ever
  went above 44% or below 23%, which is why ±10 triggered once (May 2026).
- **Mix beats rule:** the 33/33/33 split beat the Nifty 500 by ≈1.5%/yr because it holds more mid and small
  caps. The Nifty 500 is ~73% large caps and behaved almost exactly like the Nifty 100.

### 7-year rolling windows (after-tax CAGR)

| Strategy | Median | Worst | Best | 10th pct | Windows < 8% | Beats Nifty 500 |
|---|---|---|---|---|---|---|
| 100% Midcap 150 | **15.10%** | 4.78% | 25.00% | 8.22% | 10% | 86% |
| 33/33/33 ±5 | 13.11% | 4.38% | 22.02% | 8.02% | 10% | 89% |
| 33/33/33 every year | 13.11% | 4.30% | 21.91% | 8.07% | 10% | 89% |
| 33/33/33 ±10 | 13.01% | 4.37% | 21.98% | 7.82% | 11% | 86% |
| 33/33/33 buy & hold | 12.96% | 4.07% | 21.98% | 7.82% | 11% | 86% |
| 50/30/20 ±10 | 12.85% | 4.87% | 21.23% | 8.16% | 9% | **94%** |
| 100% Smallcap 250 | 12.18% | **1.97%** | 22.25% | 6.02% | 17% | 56% |
| Nifty 500 buy & hold | 11.71% | 4.06% | 18.23% | 7.51% | 11% | — |
| 100% Nifty 100 | 11.57% | **5.27%** | 18.10% | 8.21% | 7% | 41% |

- **Midcap 150 alone** was the top strategy in 146 of 176 windows (hindsight: it also fell 73%).
- **The rule barely matters here either:** ±10 vs buy & hold had a median difference of +0.00%/yr (range −0.16 to
  +0.83).
- **Start date matters most:** every strategy's worst window started in January 2008.

## 2. Adding gold and the S&P 500: rebalancing pays

Gold is uncorrelated with Indian equities (−0.07 to −0.09), and the S&P 500 is only loosely correlated (0.26–0.33).
Both are in rupees.

| Strategy | Full-period after-tax CAGR | Max drawdown | Worst year | Rebalances | 7y median | 7y worst | 7y 10th pct | Beats Nifty 500 (7y) |
|---|---|---|---|---|---|---|---|---|
| Nifty 500 buy & hold | 13.36% | −63.7% | −56.5% | 0 | 11.71% | 4.06% | 7.51% | — |
| India 33/33/33 ±10 | 14.92% | −70.3% | −62.9% | 1 | 13.01% | 4.37% | 7.82% | 86% |
| 25/20/15/20/20 buy & hold | 14.45% | −53.6% | −45.8% | 0 | 12.74% | 7.97% | 9.73% | 90% |
| **25/20/15/20/20 ±10** | **15.34%** | **−48.8%** | −40.5% | **4** | 13.13% | 8.04% | 10.47% | 91% |
| 25/20/15/20/20 ±5 | 15.47% | −50.2% | −42.0% | 23 | 13.35% | 8.86% | 11.07% | 94% |
| **25/20/15/20/20 every year** | **15.93%** | **−44.5%** | −35.6% | 21 | **13.41%** | **8.80%** | **11.92%** | **95%** |
| 20% each ±10 | 15.43% | −49.6% | −41.6% | 4 | 13.25% | 7.81% | 10.34% | 93% |
| India 33/33/33 → 85% + 15% gold ±10 | 15.84% | −62.6% | −55.3% | 5 | 12.71% | 6.38% | 9.05% | 89% |
| 40/20/10/15/15 ±10 | 14.94% | −56.1% | −48.4% | 3 | 12.97% | 7.82% | 9.98% | 93% |

(25/20/15/20/20 = Nifty 100 / Midcap 150 / Smallcap 250 / Gold / S&P 500.)

- **±10 band:** +0.9%/yr over buy & hold for the full period, with only 4 trades and ₹10k tax. In 7-year
  windows it was ahead 65% of the time, by a median of 0.6%.
- **Annual rebalancing:** ahead of buy & hold in 94% of 7-year windows (median +0.5%). It does trade 21 times,
  and real Indian tax rules (short- vs long-term gains, gold and international fund rules) would cost more than the
  flat model shows.
- **The biggest benefit is in the bad periods.** The worst 7-year window roughly doubled (4.4% → 8–8.8%),
  and the worst drawdown fell from −70% to about −45–49%.

## 3. Short term: 3- and 5-year windows

After-tax CAGR across every monthly start. "Lost money" = share of windows that ended below the ₹1 lakh invested.

| Strategy | 3y median | 3y worst | 3y bottom 10% | 3y lost money | 5y median | 5y worst | 5y bottom 10% | 5y lost money | 7y median | 7y worst |
|---|---|---|---|---|---|---|---|---|---|---|
| Nifty 500 buy & hold | 12.04% | −6.51% | 2.34% | 5.4% | 12.11% | −1.17% | 4.60% | 1.0% | 11.71% | 4.06% |
| 100% Nifty 100 | 11.32% | −4.00% | 3.58% | 3.1% | 12.12% | 0.61% | 5.58% | 0% | 11.57% | 5.27% |
| 100% Midcap 150 | **16.14%** | −14.12% | 0.78% | 9.8% | 15.39% | −1.98% | 4.79% | 1.0% | 15.10% | 4.78% |
| 100% Smallcap 250 | 14.81% | **−17.04%** | −4.91% | **17.4%** | 12.52% | −6.16% | 1.15% | 8.0% | 12.18% | 1.97% |
| 100% Gold | 13.03% | −8.85% | 0.46% | 9.8% | 11.18% | −2.44% | 0.82% | 9.0% | 8.79% | −0.72% |
| 100% S&P 500 | 14.55% | −11.49% | −2.35% | 11.2% | **16.08%** | −0.33% | 2.57% | 0.5% | **16.00%** | 5.79% |
| India 33/33/33 buy & hold | 13.95% | −10.06% | 0.26% | 9.4% | 13.34% | −2.32% | 3.80% | 2.0% | 12.96% | 4.07% |
| India 33/33/33 ±10 | 13.95% | −10.06% | 0.26% | 9.4% | 13.34% | −1.98% | 3.80% | 2.0% | 13.01% | 4.37% |
| India 33/33/33 every year | 14.14% | −9.85% | 0.37% | 9.4% | 13.49% | −2.10% | 3.95% | 1.5% | 13.11% | 4.30% |
| India 50/30/20 ±10 | 13.30% | −8.53% | 1.40% | 8.0% | 12.99% | −0.94% | 4.40% | 1.0% | 12.85% | 4.87% |
| 5-asset 25/20/15/20/20 buy & hold | 13.13% | −2.04% | 6.91% | 1.8% | 13.44% | 3.64% | 8.60% | **0%** | 12.74% | 7.97% |
| **5-asset 25/20/15/20/20 ±10** | 14.08% | −2.69% | 7.54% | 1.8% | 14.09% | 3.64% | 8.32% | **0%** | 13.13% | 8.04% |
| **5-asset 25/20/15/20/20 every year** | 14.66% | **+0.85%** | **7.57%** | **0%** | 14.09% | **3.89%** | **9.61%** | **0%** | 13.41% | **8.80%** |
| 5-asset 20 each ±10 | 14.17% | −3.11% | 6.94% | 1.8% | 14.12% | 3.42% | 8.13% | **0%** | 13.25% | 7.81% |
| 5-asset 40/20/10/15/15 ±10 | 13.65% | −3.22% | 6.96% | 2.2% | 13.74% | 3.01% | 7.83% | **0%** | 12.97% | 7.82% |

- **Typical returns are similar; the bad outcomes are not.** At 3 years, the India-only 33/33/33 and the 5-asset ±10
  mix have almost the same median (≈14%). But India-only lost money in 9.4% of 3-year windows (worst −10% a year),
  while the 5-asset mix lost money in 1.8% (worst −2.7%). With yearly rebalancing it never lost money over any
  3-year window.
- **At 5 years, every 5-asset mix was positive in every window** (worst +3.0% to +3.9% a year). India-only
  portfolios and the Nifty 500 had a few losing windows, all starting around January 2008.
- **The bottom 10% of outcomes tells the story:** 3-year bottom-10% was 0.3% a year for India 33/33/33 vs 7.5% for
  the 5-asset mix; 5-year was 3.8% vs 8.3–9.6%.
- **India-only rebalancing changes nothing over 3 years.** The ±10 band almost never triggers within a 3-year
  window, so the ±10 and buy & hold rows are identical.
- **Short-term risk of small caps and gold alone:** 100% Smallcap 250 lost money in 17% of 3-year windows (worst
  −17% a year). Gold alone lost money in about 1 in 10 three- and five-year windows; it helps as a diversifier, not
  on its own.
- **The S&P 500 alone did very well at 5–7 years** (median 16%), helped by a long US bull market and a ≈2× fall in the
  rupee since 2005. That may not repeat, and access from India is restricted (see caveats).

Tables: `reports/analysis/summary_windows.csv`; window-by-window values: `reports/analysis/rolling_{3,5,7}y_all.csv`.

## 4. Adding government bonds (tested, dropped)

The 5-asset mix scaled down to make room for 10–30% in 10-year Indian government bonds (NIFTY 10 yr Benchmark
G-Sec, total return). Equity, gold and S&P gains taxed at 12.5%; **bond gains at 30%**, because debt funds bought
since April 2023 are taxed at your income-tax slab rate whatever the holding period.

**Bond data:** the real index starts in January 2011. For April 2005 – December 2010 the series is rebuilt from
monthly 10-year yields (IMF data via FRED). Over 2011–2017, where both exist, the raw rebuild ran 2.1% a year above
the real index (the index rolls into each new benchmark bond and trades richer than generic yields), so a constant
1.9%/yr correction was applied. Bond results before 2011 are therefore approximate, so every result below is also
shown for 2011–2026 using only the real index. Bonds alone: 5.8% a year before tax, 4.6% after.

**Full period, Apr 2005 – Nov 2026** (crash = peak-to-trough fall inside that crisis):

| Bonds | Rule | After-tax CAGR | Max drawdown | Worst year | 2008 crash | 2020 crash | Rebalances | Times bonds were sold to buy |
|---|---|---|---|---|---|---|---|---|
| 0% | ±10 | **15.34%** | −48.8% | −40.5% | −48.8% | −28.8% | 4 | 0 |
| 0% | every year | **15.93%** | −44.5% | −35.6% | −44.5% | −28.5% | 21 | 0 |
| 10% | ±10 | 14.14% | −51.4% | −43.5% | −51.4% | −25.1% | 2 | 0 |
| 10% | every year | 15.02% | −39.5% | −29.9% | −39.5% | −25.7% | 21 | 5 |
| 20% | ±10 | 14.04% | −37.6% | −28.8% | −37.6% | −21.4% | 4 | 1 |
| 20% | every year | 14.05% | −34.3% | −24.2% | −34.3% | −22.8% | 21 | 5 |
| 30% | ±10 | 13.12% | −37.4% | −28.3% | −37.4% | −18.2% | 7 | 1 |
| 30% | every year | 13.04% | **−28.9%** | **−18.6%** | −28.9% | −19.9% | 21 | 5 |
| Nifty 500 buy & hold | | 13.36% | −63.7% | −56.5% | −63.7% | −38.1% | — | — |

**Real bond data only, Jan 2011 – Nov 2026:**

| Bonds | Rule | After-tax CAGR | Max drawdown | Worst year |
|---|---|---|---|---|
| 0% | ±10 | **14.57%** | −27.4% | −8.1% |
| 10% | ±10 | 13.28% | −29.5% | −7.0% |
| 20% | ±10 | 12.61% | −27.4% | −6.4% |
| 30% | ±10 | 12.03% | **−18.1%** | **−4.7%** |
| 20% | every year | 12.22% | −22.8% | −5.8% |
| Nifty 500 buy & hold | | 10.86% | −38.1% | −26.8% |

**Rolling windows, after tax if sold (2005–2026):**

| Bonds | Rule | 3y median | 3y worst | 3y lost money | 5y median | 5y worst | 7y median | 7y worst |
|---|---|---|---|---|---|---|---|---|
| 0% | ±10 | 14.08% | −2.69% | 1.8% | 14.09% | 3.64% | 13.13% | 8.04% |
| 0% | every year | 14.66% | 0.85% | 0% | 14.09% | 3.89% | 13.41% | 8.80% |
| 20% | ±10 | 12.24% | −0.14% | 0.4% | 12.36% | 4.08% | 12.02% | 7.58% |
| 20% | every year | 13.42% | 1.76% | 0% | 12.46% | 4.48% | 11.97% | 8.35% |
| 30% | ±10 | 11.46% | 0.98% | 0% | 11.48% | 4.30% | 11.39% | 8.10% |
| 30% | every year | 12.29% | **2.16%** | 0% | 11.58% | **4.73%** | 11.29% | 8.10% |

- **Bonds do what you hoped in a crash.** 20–30% in bonds cut the 2008 fall from about −45–49% to −29–38% and the
  2020 fall from −29% to −18–23%. The worst year improves from −36–41% to −19–29%.
- **The cost is about 0.5–0.6% a year of return per 10% in bonds**, partly because bond gains are taxed at 30%.
  On the real-data period, 30% bonds gave 12.0% vs 14.6% with none.
- **For the "dry powder" effect, rebalance on a schedule or use a tighter rule.** With a ±10-point band, bonds were
  almost never sold to buy stocks (0–1 times): a 10–20% bond slice can't fall 10 points, and equities rarely
  drift that far. Yearly rebalancing sold bonds to buy equities 5 times, in the falling years. A band relative to
  each target (e.g. ±25% of the target weight) is another way to make the rule responsive for small slices.
- **10% bonds at ±10 shows no benefit** (it barely trades). Below about 20%, bonds mostly dilute returns without
  changing behaviour.
- **Over the full period every bond mix beat the Nifty 500 on both return and drawdown, but not in every 7-year
  window.** In 7-year windows, 20% bonds beat the Nifty 500 about 60% of the time (59% with yearly rebalancing)
  and 30% bonds 47% of the time, compared with 91–95% for the mix without bonds. The bond mixes win on
  smaller falls, not on return.

Tables: `reports/analysis/bonds_mix.csv`, `reports/analysis/bonds_rolling.csv`. Bond data and validation:
`data/gsec10y_tr.csv`, `data/gsec10y_validation.json`, method in `portfolio_sim/bonds.py`.

### Verdict: bonds dropped, because gold does the same job better

The fair test is to put the same 20% somewhere else. Same 5-asset base, after tax (bonds at 30%, rest at 12.5%):

| Period | Rule | Option | After-tax CAGR | Worst fall | Worst year |
|---|---|---|---|---|---|
| 2005–2026 | every year | 5-asset, unchanged | 15.93% | −44.5% | −35.6% |
| | | +20% bonds | 14.05% | −34.3% | −24.2% |
| | | **+20% gold instead** | **15.93%** | **−33.0%** | **−22.7%** |
| | | +20% S&P 500 instead | 15.77% | −42.9% | −33.3% |
| 2005–2026 | ±5 year-end | +20% bonds | 14.30% | −34.1% | −24.9% |
| | | **+20% gold instead** | **16.28%** | **−33.2%** | **−23.4%** |
| 2005–2024 (before gold's 2025 rally) | ±5 year-end | +20% bonds | 14.71% | −34.1% | −24.9% |
| | | **+20% gold instead** | **16.50%** | **−33.2%** | **−23.4%** |
| 2011–2026 (real bond data only) | ±5 year-end | +20% bonds | 12.40% | −20.9% | −6.1% |
| | | **+20% gold instead** | **13.56%** | **−19.8%** | **−1.9%** |

Gold cut crashes as much as bonds or more, for 0.4–2% a year more return, in every period tested, including
before gold's 2025 rally and on real bond data only. Bonds only win on day-to-day volatility (≈11% vs 13%). They
earned 4.6% a year after slab-rate tax, and Indian bonds also fell in some bad equity years (2013, 2022).
Bonds remain sensible outside this portfolio for money needed soon (an emergency fund).

Caution on the alternative: "+20% gold" means 36% in one commodity with no earnings; gold alone lost money in
about 1 in 10 three- and five-year windows. Full grid: `reports/analysis/bonds_vs_gold.csv`
(`analysis/bonds_vs_gold.py`).

## 5. Compared with actively managed mutual funds

**Funds:** every live Direct-plan Growth scheme in diversified equity categories (large, mid, small, flexi, multi,
large & mid, ELSS, focused, value, contra, dividend yield) and multi-asset-type hybrids (aggressive hybrid, balanced
advantage, multi-asset): 431 funds, NAVs from mfapi.in (AMFI). Direct plans began in January 2013, so everything
starts there. **Strategies** are re-run over the same dates with each index reduced by a typical index-fund/ETF
expense ratio (0.15–0.5% a year). Both sides are after tax if sold (12.5%). Funds rebalance internally without tax;
the strategies pay tax when they rebalance. Three Quant funds had one-day NAV spikes removed, and two funds with
unexplained NAV jumps (Kotak and JM Aggressive Hybrid) were excluded.

**Share of funds each strategy beat** (trailing periods to 27 Nov 2026; number of funds that existed at the start):

| Strategy | 1y (394) | 3y (339) | 5y (264) | 7y (226) | 10y (188) | Since Jan 2013 (149) | Rolling 7y median percentile |
|---|---|---|---|---|---|---|---|
| Nifty 500 index fund | 20% | 28% | 27% | 36% | 38% | 21% | 39% |
| Midcap 150 index fund | 27% | 58% | **85%** | **87%** | **87%** | **83%** | **85%** |
| India 33/33/33 ±10 | 37% | 36% | 61% | 77% | 61% | 56% | 60% |
| 5-asset 25/20/15/20/20 ±10 | 30% | **95%** | 84% | 83% | 66% | 64% | 61% |
| 5-asset every year | 30% | 93% | 83% | 76% | 73% | 52% | 55% |
| 6-asset with 20% bonds, every year | 28% | 74% | 56% | 48% | 35% | 21% | 33% |

**Funds, since Jan 2013 (149 funds):** best 22.3% a year (Nippon India Small Cap), top-quarter cut-off 15.4%, median
13.95%, median worst fall −36.7%. The 5-asset mix made 14.2–14.8% with a worst fall of about −28%.

**7-year rolling windows (83 windows from Jan 2013):**

| Strategy | Median | Worst | Beat the median fund | Beat a top-quarter fund |
|---|---|---|---|---|
| Nifty 500 index fund | 12.6% | 6.4% | 4% | 0% |
| Midcap 150 index fund | 16.3% | 9.2% | 100% | 92% |
| India 33/33/33 ±10 | 13.9% | 7.0% | 86% | 6% |
| 5-asset ±10 | 13.5% | 8.9% | 65% | 31% |
| 5-asset every year | 13.4% | 8.5% | 76% | 17% |
| 6-asset with 20% bonds | 12.0% | 8.1% | 18% | 0% |

**Do the best funds stay the best?** Of the ten best funds of 2013–2019, the later ranks (2020–2026, out of 149) were
58, 2, 59, 137, 7, 5, 30, 18, 15 and 54. Funds in the top quarter for 2013–2019 had a median 16.0% a year
afterwards, against 14.6% for the bottom quarter: a small edge, not a reliable one.

- **A Midcap 150 index fund beat most active funds** in every period of 5 years or more (83–87% of funds), and in
  all 7-year windows it beat the median fund. Most of the "best funds" are mid and small-cap funds, so this is
  largely the mid/small-cap effect again.
- **The 5-asset mix is a solid above-median result with smaller falls:** it beat 52–95% of funds depending on the
  period, and 61% in a typical 7-year window, with a worst fall of about −28% against −37% for the median fund.
- **The Nifty 500 index fund trails most active funds** here (beat 21–38%), because the fund universe leans to mid
  and small caps and the period favoured them.
- **The best funds are only identifiable in hindsight.** Last period's winners stayed above average but rarely on top.
  Survivorship bias (closed or merged funds are missing) also flatters the fund side.

Tables: `reports/analysis/funds_trailing.csv`, `funds_rolling_strategies.csv`, `funds_rolling_funds.csv`. Fund data:
`data/mf/navs.csv.gz` and `data/mf/universe.csv` (refresh with `python -m portfolio_sim.mf --out data/mf`).

### How often to check drift

The band can be checked daily or only on the last trading day of each month, quarter or year (the report's
"Check drift" option). Apr 2005 – Nov 2026, after tax if sold:

| Mix | Rule | After-tax CAGR | Worst fall | Trades | Tax paid | 3y worst |
|---|---|---|---|---|---|---|
| 5-asset | ±10, checked daily | 15.34% | −48.8% | 4 | ₹10k | −2.69% |
| 5-asset | ±10, checked year-end | 15.73% | −44.4% | 3 | ₹13k | −2.50% |
| 5-asset | ±5, checked year-end | 15.90% | −44.4% | 9 | ₹54k | +1.24% |
| 5-asset | every year | 15.93% | −44.5% | 21 | ₹82k | +0.85% |
| 6-asset, 20% bonds | ±10, checked daily | 14.04% | −37.6% | 4 | ₹54k | −0.14% |
| 6-asset, 20% bonds | ±10, checked quarter-end | 14.60% | −34.1% | 5 | ₹71k | +0.51% |
| 6-asset, 20% bonds | every year | 14.05% | −34.3% | 21 | ₹70k | +1.76% |

Checking less often helped slightly every time: trends get to run before the portfolio is reset. ±5 checked at
year-end matched yearly rebalancing with fewer than half the trades. The differences (0.1–0.6%/yr) come from a
handful of trades in one history, so treat them as a tie-breaker. Full grid: `reports/analysis/check_frequency.csv`.

## 6. Allocation scenarios: which mix for whom

Five splits across Large (Nifty 100) / Mid (Midcap 150) / Small (Smallcap 250) / Gold / S&P 500, each rebalanced
with the ±5 band checked at year-end, after tax if sold. **Point in time** = one investment over a fixed
period (all time = Apr 2005 → Nov 2026). **Rolling** = a fresh ₹1 lakh invested every month since Apr 2005 and held
3, 5 or 10 years (224, 200 and 128 windows), summarised by median and worst. Volatility, worst fall, worst year
and recovery are measured on the single 2005–2026 path.

| Scenario | Mix L/M/S/G/S&P | All time (point in time) | Rolling 3y median | Rolling 3y worst | Rolling 5y worst | Rolling 10y median | Volatility | Worst fall | Worst year | Recovery |
|---|---|---|---|---|---|---|---|---|---|---|
| Capital preserver | 35/10/0/35/20 | 15.27% | 13.4% | +5.6% | +6.0% | 12.7% | 12.8% | −30.8% | −20.4% | 1.4 y |
| Balanced | 25/20/15/20/20 | 15.90% | 14.6% | +1.2% | +3.6% | 14.0% | 13.8% | −44.4% | −35.9% | 1.7 y |
| Growth | 25/30/15/10/20 | 16.13% | 14.6% | −3.0% | +2.7% | 14.7% | 15.2% | −54.0% | −45.0% | 2.2 y |
| Aggressive | 15/35/25/10/15 | 16.48% | 15.2% | −4.1% | +1.8% | 14.8% | 15.9% | −57.6% | −48.6% | 2.5 y |
| Global / rupee hedge | 20/15/5/15/45 | 15.66% | 14.3% | −1.5% | +5.7% | 14.4% | 13.5% | −40.0% | −30.1% | 1.7 y |
| Nifty 500 (benchmark) | — | 13.36% | 12.0% | −6.5% | −1.2% | 12.2% | 19.9% | −63.7% | −56.5% | 6.2 y |

**Stress tests** (point in time over each period: return a year / worst fall within the period):

| Scenario | 2005–2024 (before gold's 2025 rally) | 2013–2018 (gold −0.4%/yr) | 2019–2026 |
|---|---|---|---|
| Capital preserver | 15.26% / −30.8% | 8.91% / −9.8% | 15.82% / −21.0% |
| Balanced | 16.36% / −44.4% | 11.13% / −11.5% | 16.36% / −27.5% |
| Growth | 16.81% / −54.0% | 12.79% / −13.2% | 16.15% / −31.8% |
| Aggressive | 17.31% / −57.6% | 12.83% / −17.2% | 16.36% / −32.6% |
| Global / rupee hedge | 15.81% / −40.0% | 12.56% / −13.3% | 17.36% / −28.2% |
| Nifty 500 | 14.24% / −63.7% | 11.51% / −20.1% | 12.84% / −38.1% |

- **Long-run returns are close; risk is not.** All-time returns span only 15.3–16.5% a year (15.3–17.3% before
  gold's 2025 rally), while the worst fall ranges from −31% to −58%. More equity buys roughly 0.3–0.5% a year
  per step, at the cost of about 10 points more worst fall and a longer recovery.
- **Short term is where the mixes differ most:** over 3 years the Capital preserver never returned less than
  +5.6% a year, while Aggressive's worst 3-year stretch was −4.1% a year and its worst 12 months −50%.
- **Gold-heavy mixes depend on gold.** In 2013–2018, when gold went nowhere, the Capital preserver made 8.9% a
  year, below the Nifty 500's 11.5%.
- **Global / rupee hedge** matched Balanced on return with a smaller worst fall and the best 10-year worst case
  (11.0%), helped by rupee depreciation; it can reverse if the rupee strengthens.
- **Every scenario beat the Nifty 500** over 3, 5 and 10-year windows on both median and worst case.

What the research says: equity share should fall as the goal approaches (Vanguard's glide path: ~90% equity at
25, ~50% at 65); young investors can carry more equity because most of their wealth is future earnings (Ayres &
Nalebuff); gold at about 7.5–15% improved Indian portfolios in World Gold Council studies; international equity
is commonly suggested at 15–25% of equity without an agreed optimum; and "100 minus age" style rules are rules of
thumb, not SEBI regulation (SEBI requires advisers to profile risk instead). Sources are linked in the report.
Tables: `reports/analysis/scenarios.csv` (`analysis/scenarios.py`).

## 7. Factor indices for the India part

Eleven NSE factor indices (total return, all back-calculated to 1 Apr 2005), after a typical factor-fund cost of
0.45% a year and after tax if sold. **Most launched years later**, so their earlier history is a backtest built with
hindsight; the honest test is how they did after launch.

**Each index alone, and its lead over Nifty 100 before vs after launch:**

| Index | Launched | Lead vs Nifty 100 before launch | Lead after launch (years live) | 2005–2026 | Worst fall | 2024–25 fall | Rolling 3y worst | Correlation with Nifty 500 |
|---|---|---|---|---|---|---|---|---|
| Nifty 100 (benchmark) | — | — | — | 13.1% | −61% | −17% | −4.2% | 0.99 |
| Nifty200 Momentum 30 | Aug 2020 | +5.1% | +1.1% (6.3y) | 17.1% | −68% | −32% | −7.3% | 0.89 |
| Midcap150 Momentum 50 | Aug 2022 | +8.3% | **+5.6%** (4.3y) | 21.0% | −73% | −26% | −13.4% | 0.91 |
| Nifty200 Quality 30 | Apr 2018 | +5.0% | −1.0% (8.6y) | 15.7% | −56% | −23% | −5.7% | 0.92 |
| Midcap150 Quality 50 | Oct 2019 | +4.5% | 0.0% (7.1y) | 16.1% | −59% | −22% | −10.7% | 0.93 |
| Nifty100 Low Volatility 30 | Jul 2016 | +4.8% | +0.1% (10.4y) | 15.6% | **−49%** | −18% | **−2.2%** | 0.93 |
| Nifty200 Value 30 | Jun 2024 | +2.1% | +1.1% (2.5y) | 15.1% | −63% | −23% | −20.4% | 0.89 |
| Nifty Alpha 50 | Nov 2012 | −0.1% | **+6.7%** (14.0y) | 17.4% | −79% | −31% | −16.9% | 0.90 |
| Nifty Alpha Low-Volatility 30 | Jul 2017 | +6.0% | +0.5% (9.4y) | 16.7% | −58% | −25% | −3.3% | 0.91 |
| Nifty Quality Low-Volatility 30 | Jul 2017 | +3.6% | −1.0% (9.4y) | 14.7% | **−48%** | −21% | −4.7% | 0.90 |
| Nifty500 Multifactor MQVLv 50 | Feb 2025 | +5.6% | −2.6% (1.8y, too short) | 17.9% | −54% | −23% | −3.9% | 0.94 |
| Nifty100 Equal Weight | not confirmed | — | — | 13.5% | −63% | −22% | −9.4% | 0.98 |

**Factor variants of the Balanced mix** (Gold 20 + S&P 20 kept; ±5 checked at year-end; after costs and tax):

| Variant (India part) | 2005–2026 | Since Aug 2020 (live) | Worst fall | 2024–25 fall | Rolling 3y worst | Rolling 10y median / worst |
|---|---|---|---|---|---|---|
| Balanced base (N100 25, Mid150 20, Small250 15) | 15.5% | 17.4% | −44.7% | −11.6% | +0.9% | 13.6% / 8.5% |
| No small caps (N100 25, Mid150 35) | 15.7% | 17.3% | −44.3% | −10.9% | +0.5% | 14.1% / 9.4% |
| Low Volatility 30 instead of Nifty 100 | 16.4% | 17.4% | −41.3% | −10.9% | +1.2% | 14.4% / 9.6% |
| Quality 30 instead of Nifty 100 | 16.2% | 16.9% | −43.3% | −12.8% | +0.6% | 14.6% / 9.6% |
| **Midcap150 Momentum 50 instead of Midcap 150** | 16.8% | **17.9%** | −44.7% | −13.3% | +1.7% | 15.2% / 10.5% |
| Momentum 30 + Low Volatility 30 (30/30) | 16.3% | 15.2% | −38.5% | −15.6% | **+4.2%** | 14.7% / 11.7% |
| Alpha Low-Volatility 30 (60) | 16.3% | 14.6% | −38.0% | −14.9% | +2.5% | 15.0% / 12.9% |
| Quality 30 + Midcap150 Momentum 50 (30/30) | **17.9%** | 17.1% | −42.1% | −14.3% | +0.4% | 16.4% / 13.1% |
| Multifactor MQVLv 50 (60) | 17.2% | 17.3% | **−36.2%** | −11.4% | +1.9% | 15.5% / 11.8% |

- **The backfill effect is large.** For 8 of the 9 indices with at least two years of live history, the lead over
  Nifty 100 shrank after launch (typically from +4–6% a year to about 0%). Quality, low volatility and the
  quality/low-vol blends have roughly matched Nifty 100 since launch. Their long backtested records overstate them.
- **Momentum is the exception, consistent with the research.** Nifty Alpha 50 (live for 14 years) beat Nifty 100 by
  6.7% a year after launch and Midcap150 Momentum 50 by 5.6% (4.3 years), but with the deepest falls (−73% to −79%
  over the full history, −26% to −31% in 2024–25).
- **Defensive factors cut falls more reliably than they add return.** Low Volatility 30 and Quality Low-Volatility 30
  had the smallest worst falls (−48% to −49% vs −61% for Nifty 100) and the mildest rolling 3-year worst cases.
- **Factors still move with the Indian market** (correlation 0.89–0.98), so they reshape the India part rather than
  diversify it. Their excess returns do differ: value and low volatility moved opposite to momentum and quality
  (excess-return correlations about −0.1 to −0.4), which is why the Momentum + Low Volatility pair had the best
  3-year worst case (+4.2%) inside the mix.
- **Inside the 5-asset mix, the live record (since Aug 2020) is flat to slightly worse than the base for most
  variants.** Only Midcap150 Momentum 50 for the mid-cap slice beat the base on live data (17.9% vs 17.4%). The
  defensive combinations (Alpha Low-Vol, Momentum + Low Vol) cut the worst fall by 6–7 points but trailed by 2–3%
  a year since 2020, a period that favoured mid caps.
- **Costs and history matter.** Factor funds charge about 0.3–0.8% a year, against about 0.2% for plain index
  funds, and the strongest-looking records are mostly backtests.

Tables: `reports/analysis/factors_single.csv`, `factors_variants.csv`, `factors_correlation.csv`,
`factors_excess_correlation.csv` (`analysis/factors.py`). Data: `data/factors/` (refresh with
`python -m portfolio_sim.fetch --out data/factors "<index name>" ...`). Sources: IIM Ahmedabad factor data library
(https://faculty.iima.ac.in/iffm/Indian-Fama-French-Momentum/drawdown.php), NSE multi-factor white paper
(https://archives.nseindia.com/content/indices/NIFTY_Multi-Factor_Indices_whitepaper.pdf), launch dates from NSE
factsheets.

### A refined mix built from the factor results

Gold 20% and S&P 500 20% kept; the India part uses what held up after launch. ±5 checked at year-end, after fund
costs and tax. **Pessimistic** = before each factor index's launch, its return is cut by how much its lead over
Nifty 100 shrank after launch (Low Volatility 30: −4.7%/yr; Midcap150 Momentum 50: −2.7%/yr). **Live** = since Aug
2022, when both indices existed.

| Candidate (India part) | As published | Pessimistic | Live (since Aug 2022) | Worst fall (published / pessimistic) | Rolling 3y worst | Rolling 10y median |
|---|---|---|---|---|---|---|
| Balanced (N100 25, Mid150 20, Small250 15) | 15.54% | 15.54% | 15.40% | −44.7% / −44.7% | +0.9% | 13.6% |
| Plain, no small caps (N100 25, Mid150 35) | 15.72% | 15.72% | 15.31% | −44.3% / −44.3% | +0.5% | 14.1% |
| **Refined (Low Vol 30 25, Mid150 Momentum 50 35)** | **18.09%** | **16.45%** | **15.73%** | −41.2% / −42.0% | +0.9% | **16.6%** |
| Refined, hedged (Low Vol 25, Mid150 15, Mid Momentum 20) | 17.28% | 16.12% | 15.46% | −41.2% / −41.9% | +0.6% | 15.6% |
| Refined, defensive (Low Vol 35, Mid Momentum 25) | 17.48% | 15.83% | 15.22% | **−38.9% / −39.8%** | **+1.4%** | 15.8% |
| Nifty 500 (benchmark) | 13.14% | 13.14% | 10.59% | −63.8% | −6.7% | 12.0% |

- **The Refined mix keeps an edge under every view:** about +0.9% a year over Balanced with pessimistic history and
  +0.3% on live data, with a worst fall about 3 points smaller.
- **The gain comes from the factor indices, not from dropping small caps:** the plain no-small-caps mix is almost
  identical to Balanced.
- **Defensive** gives the smallest falls and best 3-year worst case, but its edge under pessimistic history is small
  (+0.3%) and it was slightly behind Balanced on live data.
- **Caveats:** only 4.3 years of fully live data; with pessimistic history the Refined mix's worst 3-year window
  turns slightly negative (−1.2% a year); factor funds cost ≈0.4–0.5% a year (deducted). A modest, plausible
  improvement rather than a proven one. Table: `reports/analysis/refined.csv` (`analysis/refined.py`).

## 8. Monthly SIPs: rebalance with new money or by selling?

₹25,000 every month-end, Apr 2005 – Nov 2026 (₹64.8 L invested), sold at the end. **Real Indian tax rules** from
here on (`portfolio_sim/flows.py`): units sold first-in-first-out; equity 20% if held ≤ 12 months, 12.5% after with
the ₹1.25 lakh yearly exemption; gold ETF and S&P 500 fund-of-fund at slab (30%) short-term, 12.5% long-term
(after 12 and 24 months); tax settled each financial year and paid from your pocket; returns are XIRR on every
cash flow. Growth mix A = Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 500 20.

| Growth mix A, method | XIRR after tax | Corpus after tax | Tax paid | Worst fall | 10y SIP windows: median / worst | Beat by ±5 band (10y / 15y windows) |
|---|---|---|---|---|---|---|
| SIP at target, never sell | 14.06% | ₹3.69 Cr | ₹43.3 L | −45.4% | 13.57% / 7.26% | 100% / 86% |
| **SIP at target + ±5 band (December)** | **14.89%** | **₹4.30 Cr** | ₹50.1 L | **−39.6%** | **14.13% / 8.00%** | — |
| SIP to underweight, never sell | 14.38% | ₹3.85 Cr | ₹45.7 L | −42.5% | 13.75% / 7.65% | 84% / 98% |
| SIP to underweight + ±5 band | 14.69% | ₹4.14 Cr | ₹48.1 L | −42.7% | 13.76% / 7.65% | 84% / 83% |
| SIP at target + rebalance every December | 14.83% | ₹4.30 Cr | ₹48.9 L | −39.6% | 14.12% / 7.87% | 73% / 99%* |
| Nifty 500 SIP | 11.95% | ₹2.78 Cr | ₹30.4 L | −60.5% | 12.28% / 3.93% | — |

\*every-December rebalancing beat the band in 27% of 10-year windows but in only 1% of 15-year windows.

- **My earlier suggestion was wrong:** sending each SIP to the underweight asset does *not* replace selling. The ±5
  band beat it by about 0.5% a year and in 84–98% of SIP windows.
- **Why:** after a few years one month's SIP is small next to the corpus, so new money can't pull the mix back after
  a big move. It lowers average drift (4.0% vs 6.8%) but not the big swings, and misses the rebalancing gain.
- **Selling costs little tax:** about ₹4–7 L more over 21 years on a ₹4.3 Cr corpus, because most sales are
  long-term (12.5%) and partly inside the yearly exemption. Most of the ₹43–50 L tax is the final sale.
- **Same for the Balanced mix** (band 14.64% vs direct 14.11%). The main mix beat Balanced under every method.
- **Rule:** invest the SIP at target weights; once a year in December, rebalance if any asset is more than 5 points
  off. Directing new money is fine early on, when the SIP is large relative to the corpus.

Tables: `reports/analysis/sip_full.csv`, `sip_rolling.csv`, `sip_rolling_windows.csv` (`analysis/sip.py`).

## 9. Real tax rules and harvesting the ₹1.25 lakh exemption

Main mix, ₹10 lakh lump sum and ₹25,000 SIP, Apr 2005 – Nov 2026, current rules (see section 8), compared with the
flat 12.5% assumption used in sections 1–7 and with yearly harvesting (each March, sell and rebuy Indian-equity units
held over a year until the year's long-term gain reaches ₹1.25 lakh).

| ₹25k SIP | Real rules | + harvesting | Flat 12.5% | Short-term gains realised | Tax while holding / at final sale |
|---|---|---|---|---|---|
| Never sell | 14.06% | 14.11% | 14.06% | ₹0.15 L | ₹0 / ₹43.3 L |
| **±5, checked in December** | **14.89%** | **14.93%** | 14.80% | ₹1.17 L | ₹7.7 L / ₹42.4 L |
| ±10, checked in December | 14.40% | 14.46% | 14.39% | ₹0.15 L | ₹1.5 L / ₹44.7 L |
| Every December | 14.83% | 14.86% | 14.71% | ₹0.71 L | ₹9.6 L / ₹39.3 L |

(₹10 lakh lump sum, ±5 December: 16.02% real, 16.03% with harvesting, 15.85% flat.)

- **The flat 12.5% assumption was close enough** (within 0.2% a year), and real rules come out slightly better: the
  ₹1.25 lakh exemption outweighs the 20% short-term rate. Earlier conclusions stand.
- **Short-term tax hardly arises** with a once-a-year December check: ₹1.2 lakh of short-term gains in 21 years vs
  ₹4.1 Cr long-term.
- **The rule ranking holds:** ±5 checked in December beat never selling in 86% (SIP) / 93% (lump sum) of 15-year
  windows and was at least as good as every-December rebalancing in most.
- **Harvesting always helps, modestly:** +0.1–0.2% a year, a median ₹0.9–1.7 L more after 15 years, positive in
  100% of windows. It's capped at ₹15,625 of tax saved a year per person (12.5% × ₹1.25 lakh). Each family member
  investing in their own name has their own exemption. It applies only to Indian equity funds.
- **Most tax is the final sale** (₹42 L of ₹50 L on the SIP). Selling down over several financial years, each with
  its own exemption, would reduce it. That belongs with the spending-phase analysis (backlog).

Tables: `reports/analysis/tax_full.csv`, `tax_harvest_windows.csv`, `tax_rules_windows.csv` (`analysis/tax.py`).

## 10. Odds: how likely is ₹1.5 crore, or a given return?

₹25,000 a month for 15 years (₹45 L invested), target ₹1.5 crore after tax. 3,000 simulated futures per mix, each
stitched from random 12-month stretches of Apr 2005 – Nov 2026 monthly returns (all assets from the same months, so
correlations and crashes stay realistic). Every future runs through the SIP engine: ±5 band checked each December,
real Indian tax, index-fund costs, sold at the end. "Conservative" cuts every asset's return by 3% a year.

| Mix | Chance of ₹1.5 Cr | Median | Bottom 10% | Ending below invested | SIP for an 80% chance |
|---|---|---|---|---|---|
| **Chosen B: LargeMidcap 250 45 / Gold 25 / S&P 30** | **58%** (24% conservative) | ₹1.60 Cr | **₹1.03 Cr** | 0.0% | **₹31,500** (₹41,000 conservative) |
| Growth A: Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20 | 60% (33% conservative) | ₹1.65 Cr | ₹0.97 Cr | 0.1% | ₹32,000 (₹42,000 conservative) |
| Balanced: 25 / 20 / small 15 / 20 / 20 | 58% | ₹1.64 Cr | ₹0.95 Cr | 0.1% | ₹32,500 |
| Capital preserver: 35 / 10 / gold 35 / 20 | 54% | ₹1.56 Cr | ₹1.05 Cr | 0.0% | ₹31,000 |
| Aggressive: 15 / 35 / small 25 / 10 / 15 | 58% | ₹1.69 Cr | ₹0.82 Cr | 0.9% | ₹35,500 |
| Nifty 500 index fund only | 45% (28% conservative) | ₹1.39 Cr | ₹0.65 Cr | 2.7% | ₹43,500 (₹56,000 conservative) |

| Chosen mix B | 10 years | 15 years | 20 years |
|---|---|---|---|
| Chance of ₹1.5 Cr, history | 0% | 58% | 98% |
| Chance of ₹1.5 Cr, conservative | 0% | 24% | 86% |

- **₹25,000 a month for 15 years is a coin flip-plus for ₹1.5 crore** (58% for B, or 24% if returns are 3% a year
  lower). For an 80% chance, invest about ₹31,500–41,000 a month, or give it 20 years (98% / 86%).
- **Amount and time matter far more than the mix.** The diversified mixes are within 6 points of each other;
  Nifty 500 alone is 13–15 points behind and needs ~₹12,000 a month more for the same confidence.
- **B vs A:** A has a slightly higher median (₹1.65 vs ₹1.60 Cr) and more chance of the target, especially with lower
  returns (33% vs 24%: B's median sits just below ₹1.5 Cr there, so small differences swing the odds); B has the
  better bad case (bottom 10% ₹1.03 vs ₹0.97 Cr) and needs a slightly smaller SIP for an 80% chance.
- **Losing money over 15 years was rare** (0.0% of futures for B), but the bootstrap cannot invent a crisis worse
  than the worst 12 months of 2005–2026, and values are not inflation-adjusted (₹1.5 Cr in 15 years ≈ ₹62–72 L today).

Tables: `reports/analysis/goal_mixes.csv`, `goal_horizons.csv` (`analysis/goal.py`).

### Lump sum: the chance of each yearly return

₹10 lakh invested once, same simulation (3,000 futures per mix and holding period), yearly return after tax if sold.
Chosen mix B vs growth mix A vs Nifty 500 alone, returns as in 2005–2026 (B conservative, −3%/yr, in brackets):

| Held | Not losing money: B / A / N500 | ≥ 12%: B / A / N500 | ≥ 15%: B / A / N500 | Bottom 10%: B / A / N500 | Median: B / A / N500 |
|---|---|---|---|---|---|
| 3 years | 96% (94%) / 94% / 86% | 67% (50%) / 65% / 56% | 51% / 52% / 45% | 5.3% / 3.7% / −3.6% | 15.1% / 15.4% / 13.8% |
| 5 years | 99% (97%) / 97% / 90% | 70% (48%) / 69% / 56% | 50% / 52% / 44% | 7.7% / 6.2% / 0.1% | 15.0% / 15.4% / 13.6% |
| 10 years | 100% (100%) / 100% / 96% | 78% (50%) / 76% / 59% | 52% / 55% / 42% | 9.7% / 9.0% / 4.3% | 15.3% / 15.8% / 13.6% |
| 15 years | 100% (100%) / 100% / 98% | 83% (53%) / 81% / 60% | 56% / 58% / 43% | 10.7% / 10.1% / 5.5% | 15.6% / 16.0% / 13.8% |

- **Expect about 15% a year after tax from B (about 12% if returns are 3% a year lower)**; over 10 years 12%+ is
  likely (78%), 15%+ a coin flip (52%).
- **B vs A:** B has a slightly lower median and top end, a better bottom 10%, and a slightly higher chance of 12%+;
  A has more chance of 15–20%+. Both are far ahead of Nifty 500 alone, whose bottom 10% is 4–7 points a year lower.
- **Actual 2005–2026 windows were kinder** (every 7-year window of B earned at least 9.7% a year, while 1 in 10 simulated futures earned less than 8.8%) but they overlap and
  come from one period; the simulation shows the wider range that was possible.

Table: `reports/analysis/lumpsum_odds.csv` (`analysis/lumpsum_odds.py`), report: `reports/lumpsum/report.html`.

## 11. Choosing the weights: allocation methods tested walk-forward

Nifty 100 / Midcap 150 / Gold / S&P 500 (no small caps). Each December from 2010 every method set its weights from
the previous 60 months only, then the portfolio was held with ±5 December rebalancing and real tax; results
Dec 2010 – Nov 2026 count only what happened after each decision. ₹10 lakh lump sum; long only, 0–50% per asset.

| Method | Average weights (L/M/G/U) | CAGR after tax | To Dec 2024 | Worst fall | Worst 12 months | 5-year median / worst | Beat main in 5-yr windows |
|---|---|---|---|---|---|---|---|
| **Our main mix (fixed)** | 25/35/20/20 | 14.2% | 14.5% | −20% | −11% | **14.4%** / 5.3% | — |
| Equal weight | 25/25/25/25 | 14.1% | 14.2% | −17% | −6% | 13.5% / 6.0% | 25% |
| Inverse volatility | 23/18/27/31 | 15.0% | 14.8% | −17% | −5% | 13.5% / 6.2% | 40% |
| Risk parity | 19/15/35/31 | 14.8% | 14.3% | −15% | −2% | 12.9% / 7.1% | 34% |
| Max diversification | 6/22/40/32 | **15.4%** | **15.1%** | −13% | −2% | 13.2% / 7.6% | 41% |
| Minimum variance | 19/5/38/38 | 14.8% | 14.3% | **−12%** | −2% | 12.7% / **7.9%** | 33% |
| Max Sharpe (shrunk returns) | 14/15/34/37 | 14.8% | 14.2% | −14% | −3% | 12.5% / 7.2% | 26% |
| Nifty 500 alone | — | 10.7% | 11.6% | −29% | −27% | 13.1% / 1.1% | 7% |

Fixed mixes over the whole Apr 2005 – Nov 2026 period, including 2008 (month-end values; weights chosen with
hindsight, so for scale only):

| Mix (L/M/G/U) | CAGR after tax | Worst fall | Worst 12 months |
|---|---|---|---|
| Main 25/35/20/20 | 16.4% | −39% | −35% |
| Robust 25/20/25/30 | 16.1% | −30% | −26% |
| Equal 25/25/25/25 | 16.2% | −32% | −28% |
| Risk parity 20/15/35/30 | 15.8% | −23% | −18% |
| Nifty 500 alone | 13.5% | −61% | −57% |

- **The risk-based methods matched or beat the main mix out of sample, with much smaller falls.** Their return edge
  mostly disappears if the test stops before the 2025–26 gold rally; the smaller falls don't.
- **The main mix earns more in a typical 5-year window** (methods beat it in only 26–41% of windows) because it
  leans on mid caps. That bet pays most of the time and costs the most in crashes.
- **Forecasting returns didn't help** (max Sharpe no better than volatility-only methods), and results barely change
  with a 3-, 5-, 10-year or full look-back. Both match the research (DeMiguel et al. 2009; risk estimates persist,
  return estimates don't).
- **The choice is a dial, not a right answer:** moving from 25/35/20/20 toward 25/20/25/30 or 20/15/35/30 gave up
  about 0.3–0.6% a year (2005–2026) for a worst fall 9–16 points smaller. Gold above 30% is a big bet on one
  commodity and the rupee; S&P 500 funds in India have had inflow caps.

Tables: `reports/analysis/walkforward*.csv` (`analysis/walkforward.py`), report: `reports/walkforward/report.html`.

### One fund for the India part: Nifty LargeMidcap 250

Nifty 100 and Midcap 150 are 0.92 correlated, so together they are one Indian-equity holding; the split only sets the
mid-cap share. Nifty LargeMidcap 250 holds them at 50/50 by design. Choice B, Apr 2005 – Nov 2026, same rules:

| Mix | CAGR after tax | SIP XIRR | Worst fall | 5-yr worst | 10-yr worst |
|---|---|---|---|---|---|
| B two funds: Nifty 100 25 / Midcap 150 20 / Gold 25 / S&P 30 | 16.09% | 14.79% | −30% | 6.3% | 10.7% |
| **B one fund: LargeMidcap 250 45 / Gold 25 / S&P 30** | **16.08%** | **14.78%** | −31% | 5.9% | 10.7% |
| A two funds: 25 / 35 / 20 / 20 | 16.42% | 14.89% | −39% | 5.3% | 10.0% |

- **One fund gives the same result as two** (5-year windows never more than 0.9% a year apart). The index tracks a
  50/50 blend of its parents with 0.9996 correlation.
- It's simpler and resets large vs mid inside the fund with no tax to you, but fixes mid caps at 50% of India, so it
  suits choice B, not choice A. Real Direct-plan funds (Edelweiss, Zerodha CASE, ICICI, HDFC, Mirae) trailed the
  index by 0–0.4% a year.

Tables: `reports/analysis/largemid*.csv` (`analysis/largemid.py`), report: `reports/largemid/report.html`.

## 12. Stress tests: microcaps and the rupee

### Microcaps (Nifty Microcap 250)

Microcap 250 = companies ranked 501–750 by size. History back to 2005 is calculated by NSE; the only index fund
(Motilal Oswal, Direct) has data from Aug 2023 and trailed its index by **1.5% a year** (tracking error 0.5%), so the
backtest charges microcaps 1.5% a year. ₹10 lakh, after tax, Apr 2005 – Nov 2026:

| Mix | CAGR | Since Aug 2023 | Worst fall | 5-yr median / worst | Beat B in 5-yr windows |
|---|---|---|---|---|---|
| **Chosen B: LargeMidcap 45 / Gold 25 / S&P 30** | 16.1% | 17.6% | −31% | 13.8% / 5.9% | — |
| B + micro 5 (LargeMidcap 40 / Micro 5) | 16.2% | 17.7% | −32% | 14.2% / 6.1% | 77% |
| B + micro 10 (LargeMidcap 35 / Micro 10) | 16.5% | 17.8% | −33% | 14.6% / 6.0% | 80% |
| Microcap 250 alone | 14.9% | 12.6% | −80% | 12.7% / −13.0% | 44% |
| Midcap 150 alone | 16.1% | 13.5% | −70% | 14.9% / −2.0% | 47% |
| Smallcap 250 alone | 14.7% | 12.5% | −73% | 12.4% / −6.3% | 33% |

- **Alone, microcaps were the riskiest Indian index and not the best** (−80% in 2008, −13% a year worst 5 years).
- **A 5–10% slice added 0.1–0.4% a year in the backtest** and beat plain B in most 5-year windows, for a worst fall
  1–2 points deeper. On live data since Aug 2023 it added only about 0.1 point a year.
- **Recommendation: skip, or keep it to 5% if you want the tilt.** The gain rests on back-calculated history, the
  fund is expensive to hold (1.5% a year behind its index), and microcaps (0.91 correlated with LargeMidcap 250)
  add no crash protection.

### The rupee: what if it stops falling?

The rupee fell from ₹43.7 to ₹92.5 per dollar (≈3.5% a year), which lifted gold and the S&P 500 in rupees. Same
history, same month-to-month rupee moves, different long-run trend:

| Rupee scenario | Gold / S&P 500 in ₹ | **B** CAGR | B worst fall | A CAGR | LargeMidcap 250 alone | Nifty 500 alone |
|---|---|---|---|---|---|---|
| Actual (falls ≈3.5%/yr) | 13.8% / 14.4% | **16.1%** | −31% | 16.4% | 14.7%, −64% | 13.5%, −61% |
| Falls 2%/yr | 12.1% / 12.7% | **15.0%** | −32% | 15.8% | same | same |
| Flat on average | 9.9% / 10.5% | **13.9%** | −33% | 14.9% | same | same |
| Strengthens 2%/yr | 7.7% / 8.3% | **12.7%** | −34% | 14.1% | same | same |
| No currency effect at all | 9.9% / 10.4% | **13.4%** | −42% | 14.5% | same | same |

- **About 0.6% a year of B's return comes from each point of rupee decline.** B beats Indian equity alone on return
  only if the rupee keeps falling by more than ~1.5% a year, and beats Nifty 500 unless the rupee is flat or stronger.
- **The crash protection doesn't depend on the rupee:** B's worst fall stays −31% to −34% in every re-trended case
  (−42% even with no currency effect) vs −64% for Indian equity alone.
- **A is less exposed to the rupee** (more India): 14.9% vs 13.9% with a flat rupee. If you expect a much steadier
  rupee, shift some of B's gold/S&P toward India, accepting bigger falls.

Tables: `reports/analysis/microcap*.csv`, `rupee*.csv` (`analysis/microcap.py`, `analysis/rupee.py`); reports:
`reports/microcap/report.html`, `reports/rupee/report.html`.

## 13. Mix Lab: does the mix beat its parts? (four goals)

Interactive report: `reports/mixlab/report.html` (code in `mixlab/`). Nifty 100 / Midcap 150 / Gold / S&P 500, ₹10 lakh,
real tax and fund costs, return = XIRR after all tax. Four pass/fail goals: (1) best return ÷ volatility and return ÷
worst fall of everything; (2) rebalancing beats the same weights left alone, and better return per risk than each part
in ≥60% of rolling 5- and 7-year windows; (3) smaller worst fall, milder worst year and quicker recovery than every
equity part, ≤60% of Nifty 100's falling months; (4) within 1.5 pts a year of Midcap 150, at least Nifty 100 and
Nifty 500, Ulcer index ≤55% of Nifty 100's.

| Mix (Nifty 100 / Mid 150 / Gold / S&P), ±5 each December | Full 2005–2026 | To Dec 2024 | 2005–2012 | 2013–2019 | 2020–2026 |
|---|---|---|---|---|---|
| **B two-fund 25/20/25/30** | **Approved (4/4), 15.7%** | Approved, 15.8% | 2/4 (gold's decade) | 2/4 | 2/4 |
| A 25/35/20/20 | Rejected (0/4), 16.0% | 0/4 | 0/4 | 2/4 | 1/4 |
| C 20/15/35/30 | Approved, 15.4% | 3/4 | 2/4 | 0/4 | 3/4 |
| Equal 25 each | Approved, 15.8% | Approved | 2/4 | 2/4 | 1/4 |

Full period, B vs its parts: return per volatility 1.25 (best part: S&P 500 0.98), worst fall −30% (Nifty 100 −57%,
Midcap 150 −70%, S&P 500 −39%; gold −30%), longest below a peak 20 months (33–81 for the parts), Ulcer index 5.6 vs 12.9
for Nifty 100, 15.7% a year vs 16.1% for Midcap 150. Rebalancing beat the same weights left alone by 1.6 pts a year
(15.7% vs 14.1%, after all tax).

- **Over the whole history the chosen mix meets all four goals; the growth mix A meets none** (its falls are as deep
  as the S&P 500's, its Ulcer index is 59% of Nifty 100's, and gold alone had better return per risk).
- **In 7-year sub-periods no fixed mix beats every part**, because one part always had an exceptional run: gold in
  2005–2012, the S&P 500 in rupees in 2013–2019 (no losing year), mid caps in 2020–2026 (18.8% a year). The mix's
  cushion and smoothness hold in every period; "beat every part" is a hindsight test no fixed mix can pass every time.

**Rolling returns and shortcomings (B two-fund, full history; the report computes these for any mix and period):**

| Held for | Windows | Mix median | Mix worst | Ahead of Nifty 100 | Ahead of Midcap 150 | Ahead of Gold | Ahead of S&P 500 | Ahead of Nifty 500 |
|---|---|---|---|---|---|---|---|---|
| 3 years | 224 | 13.6% | 2.6% | 72% | 48% | 57% | 49% | 64% |
| 5 years | 200 | 13.6% | 6.3% | 81% | 52% | 70% | 38% | 76% |
| 7 years | 176 | 13.4% | 9.7% | 95% | 26% | 75% | 27% | 91% |
| 10 years | 140 | 13.7% | 10.6% | 97% | 41% | 97% | 29% | 85% |
| 12 years | 116 | 14.0% | 10.7% | 100% | 31% | 100% | 31% | 92% |

- **It wins on risk, not on return, against the S&P 500 and Midcap 150:** behind the S&P 500 in 49–73% of windows
  and Midcap 150 in 48–74%, although it beats both on return ÷ volatility in 76–100% of windows. The full-period
  return (15.7% vs 13.7% for the S&P 500) flatters it, because 2005–2012 was a lost decade for the S&P 500 in rupees.
- **It depends on a falling rupee:** with the same rupee moves but no long-run fall, B would have made 13.5% a year,
  just below Nifty 100 (13.6%). Equal weight (25 each) is a little less exposed (13.9%) for the same return (15.8%).
- **Rebalancing pays off slowly:** over 3-year holds it beat the same weights left alone in only 51% of windows (76–86%
  over 5–12 years), and it roughly doubles the tax bill over 21 years (₹32 L vs ₹23 L on ₹10 lakh), still +1.6 points a
  year ahead after tax.
- **Not robust across sub-periods** (2/4 in each of 2005–2012, 2013–2019, 2020–2026), as above.

**Stress scenarios** (`reports/mixlab-stress/report.html`): no gold rally after 2024 (gold at its 2006–2024 median,
12.3% a year, from Jan 2025, keeping its real monthly moves), the rupee falling half as fast (1.8% instead of 3.6% a
year, whole period), and both. Full period, ±5 each December, return a year after all tax:

| Mix | Actual | No gold rally | Rupee halved | Both |
|---|---|---|---|---|
| Equal 25 each | 15.8%, 4/4 | 15.5%, 4/4 | 14.8%, 4/4 | 14.6%, 3/4 (gives up 1.5 pts to Midcap 150) |
| B two-fund 25/20/25/30 | 15.7%, 4/4 | 15.4%, 4/4 | 14.5%, 3/4 | 14.2%, 3/4 |
| C 20/15/35/30 | 15.4%, 4/4 | 15.0%, 4/4 | 14.1%, 3/4 | 13.8%, 3/4 |
| A 25/35/20/20 | 16.0%, 0/4 | 15.8%, 1/4 | 15.3%, 2/4 | 15.1%, 2/4 |
| Nifty 100 / Midcap 150 alone | 13.6% / 16.1% | same | same | same |

- **The gold rally added only about 0.3 points a year** to these mixes over 21 years; the rupee mattered three times
  as much (about 1 point a year when its fall is halved).
- **Worst falls barely change** (−30% to −33% for B and equal weight in every scenario), so the cushion doesn't depend
  on either.
- **Under both, B, C and equal weight still beat Nifty 100 by 0.2–1.0 points a year**, but the return goal fails: they give up
  1.5–2.3 points a year to Midcap 150. The more gold and S&P 500 a mix holds, the more it loses in these scenarios
  (C most, A least).

### Rebalancing with new money instead of selling

Option in every interactive mix report (**Rebalance by → adding new money**) and in Mix Lab (rebalancing rule):
when the band triggers, new cash goes into the assets below target until every asset is back at target, so nothing
is sold and no tax is due; a capped version adds at most 10% or 25% of the portfolio and sells the rest back. Returns
are then XIRR on every rupee (after tax if sold at the end), and drawdowns use the value per unit. For a fair test,
the interactive report gives other strategies **the same rupees on the same dates**.

Original 5-asset mix 25/20/15/20/20, ±10 checked daily, flat 12.5% tax, ₹1 lakh start, Apr 2005 – Nov 2026:

| Same money in, used differently | New money | Return a year (XIRR) | Worst fall |
|---|---|---|---|
| Top up the laggards, never sell | ₹8.6 L in 4 top-ups | 14.80% | −48.5% |
| Same money at target weights, sell to rebalance | same | **15.52%** | −52.2% |
| Same money at target weights, never rebalanced | same | 14.43% | −51.5% |
| Same money into Nifty 500 | same | 12.71% | −63.7% |
| (Selling as usual, no new money) | none | 15.34% | −48.8% |

With a cap: up to 25% of the portfolio, 14.78% vs 15.39% for the same money invested normally; up to 10%, 15.02% vs
15.15%.

- **Topping up instead of selling did not pay here:** 0.1–0.7 points a year behind investing the same money at
  target weights. The tax it saves is small next to where the money goes: all of it into whatever had lagged, at that
  moment (here a third into gold, much of it in Sept 2014, before gold's flat years).
- **The cash needed snowballs.** Each full top-up lifts everything to the level of the most overweight asset, so the
  amounts grow with the portfolio: ₹8.6 L of new money on a ₹1 L start above; in Mix Lab (equal weight, ±5 each
  December, real tax, ₹10 L start) ₹27.6 Cr, including ₹17.3 Cr in Dec 2025 alone, for 14.3% a year vs 15.8% selling.
  A cap (10% of the portfolio) keeps it to ₹1.7 Cr, for 15.1%.
- **Practical rule:** use new money you are adding anyway (SIPs, bonuses) to top up the laggard (section 8 found the
  ±5 band with selling still matters), but don't hold cash back for top-ups: selling the overweight asset is cheaper
  than it looks.

## 14. What the published research says (and it matches)

- **Volatility, correlation, similar returns:** rebalancing earns a "bonus" when assets are volatile, have
  low correlation, and have similar long-run returns ([EDHEC, Maeso & Martellini 2020](https://climateimpact.edhec.edu/publications/measuring-portfolio-rebalancing-benefits);
  [justETF](https://www.justetf.com/en/academy/rebalancing-bonus.html)). Indian cap segments fail the
  correlation test; gold and US equities pass.
- **Different returns:** between assets with different long-run returns, rebalancing usually lowers return
  but controls risk ([Kitces](https://www.kitces.com/blog/how-rebalancing-usually-reduces-long-term-returns-but-is-good-risk-management-anyway/)).
- **Frequency and threshold:** no single best frequency or threshold
  ([Vanguard, 1926–2009](https://www.aaii.com/files/journal/pdf/best-practices-for-portfolio-rebalancing.pdf)).
  Threshold bands mostly save trading costs ([Vanguard 2024](https://corporate.vanguard.com/content/dam/corp/research/pdf/the_rebalancing_edge_optimizing_target_date_fund_rebalancing_through_threshold_based_strategies.pdf)).
  A relative ±20% band checked often worked best in [Daryanani (2008)](https://www.financialplanningassociation.org/sites/default/files/2020-05/9%20Opportunistic%20Rebalancing%20A%20New%20Paradigm%20for%20Wealth%20Managers.pdf).
- **Survivorship bias:** Indian small-cap index history can look better than investors' real experience
  ([arXiv 2026](https://arxiv.org/pdf/2603.19380)).

## 15. Conclusions

1. **India-only:** the ±10 band is cheap insurance against drift, but it doesn't add return. The mix (how much
   mid/small) matters ~10× more than the rule.
2. **Diversify first:** add assets that move differently (gold, international equity). Only then does
   rebalancing add meaningful return and sharply cut crashes. Over 3–5 years this is the difference between
   occasionally losing money (India-only) and almost never losing it (5-asset, rebalanced).
3. **Government bonds were dropped.** They cut crashes, but the same 20% in gold cut them as much or more for
   0.4–2% a year more return, in every period tested (section 4).
4. **Against active funds**, a simple Midcap 150 index fund beat most of them, and the 5-asset mix lands above the
   median fund with much smaller falls. The best active funds did better, but they're only known after the fact.
5. **With SIPs, keep the ±5 December check and sell when it's breached.** Sending new money to the underweight asset
   instead did worse after tax (section 8).
6. **Saving more and staying longer beat fine-tuning the mix:** ₹25,000 a month for 15 years reaches ₹1.5 crore in
   about 60% of simulated futures; ₹32,000 or 20 years makes it about 80–96% (section 10).
7. **Weights are a risk dial:** methods that use only volatility and correlation (inverse volatility, risk parity)
   matched the main mix's return out of sample with much smaller falls; the main mix earns more in typical windows
   and falls harder (section 11).
8. **Chosen mix: B, Nifty LargeMidcap 250 45 / Gold 25 / S&P 500 30, ±5 checked each December** (see Decision at the
   top).

## 16. Caveats

- Index returns, not fund returns: subtract the fund's expense ratio (~0.1–0.8%) and tracking error. See the
  fund lists in the reports.
- Gold is COMEX futures × USD/INR, which excludes Indian import duty (2–15% over the years). Indian gold ETFs track
  the domestic price.
- S&P 500 access from India is restricted (the Motilal Oswal fund caps lump sums and has paused SIPs; LRS routes
  have their own rules).
- Sections 1–7 use a flat tax per asset; sections 8–9 use real Indian rules (FIFO lots, short/long-term rates,
  ₹1.25 L exemption) and show the flat assumption was within 0.2% a year.
- Bond data before 2011 is rebuilt from yields and corrected to the real index (see section 4).
- One historical period (2005–2026). Midcaps did unusually well. Gold's 2025–26 figures (+72%, −14%) come
  from Yahoo Finance and weren't cross-checked against a second source.

## Reproduce

```bash
cd portfolio-sim
pip install pandas numpy requests
./make_reports.sh            # regenerate all reports and analysis tables from data/
./make_reports.sh --fetch    # refresh data from niftyindices.com and Yahoo Finance first
python -m pytest             # 13 tests
```

Data files: `data/*.csv`. Analysis scripts: `analysis/`. Tables: `reports/*/comparison.csv`,
`reports/*/rolling_7y.csv`, `reports/analysis/*.csv`.
