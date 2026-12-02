# Findings: does rebalancing a large/mid/small-cap portfolio pay in India?

All figures: ₹1,00,000 lump sum, **1 Apr 2005 → 27 Nov 2026** (21.6 years), Total Return Indices (dividends
reinvested), flat **12.5% tax** on gains realized when rebalancing. "After tax if sold" also taxes remaining gains on
the last day, which is the fair comparison with buy & hold (it postpones tax rather than avoiding it).
Rolling figures use every monthly start date with a fresh ₹1 lakh held 3, 5 or 7 years (224, 200 and 176 windows).

**Interactive reports** (open in a browser; download the file or use GitHub Pages / any static host):

| Report | What's in it |
|---|---|
| [`reports/index.html`](reports/index.html) | Hub page linking everything below |
| [`reports/experiments/index.html`](reports/experiments/index.html) | Experiments under test and the archive of finished studies (write-up: [EXPERIMENTS.md](EXPERIMENTS.md)) |
| [`reports/india/report.html`](reports/india/report.html) | Nifty 100 / Midcap 150 / Smallcap 250 at 33/33/33, ±10 pts, Nifty 500 benchmark |
| [`reports/global/report.html`](reports/global/report.html) | Same plus gold and the S&P 500 (in ₹) at 25/20/15/20/20, ±10 pts |
| [`reports/mixlab/report.html`](reports/mixlab/report.html) | **Mix Lab:** the four parts, how they move together, and a live four-goal scorecard for any mix and period |
| [`reports/mixlab-stress/report.html`](reports/mixlab-stress/report.html) | Mix Lab with stress scenarios: no gold rally after 2024, rupee falling half as fast, both |
| [`reports/rupee/report.html`](reports/rupee/report.html) | Rupee stress test: the mixes if the rupee falls slower, stays flat or strengthens |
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
  worst fall about 8 points smaller; weights close to what risk-based methods chose out of sample (EXPERIMENTS.md, Choosing the weights);
  one India fund does the large/mid balancing with no tax to you.
- **Against it:** A did better in most 5-year windows; 30% in the S&P 500 can be hard to buy from India; part of gold's
  and the S&P 500's rupee returns came from the rupee weakening (with a flat rupee B would have made 13.9% a year,
  still with a −33% worst fall; section 4).

Main sections 1–3 test the original mixes on the original engine (daily prices, flat 12.5% tax, no fund costs,
₹1 lakh), as do the interactive India and global reports. Sections 4–5, the hub's headline table and the experiments
use the realistic engine (month-end prices, current Indian tax rules, index-fund costs, ₹10 lakh), so figures differ
slightly (e.g. B: 15.8% and a −37% daily worst fall on the original engine; 16.1% and −31% month-end on the realistic
one). In code every named mix is defined once, in `portfolio_sim/study.py`: `b` chosen, `a` growth, `c` steady.

Studies that are finished or still under test (bonds, active funds, allocation scenarios, factors, SIPs, real tax,
goal and return odds, choosing the weights, one India fund or two, microcaps, trend filter, volatility targeting,
safe sleeve) are in **[EXPERIMENTS.md](EXPERIMENTS.md)**.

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

## 4. Stress test: what if the rupee stops falling?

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

Tables: `reports/analysis/rupee*.csv` (`analysis/rupee.py`); report: `reports/rupee/report.html`.

## 5. Mix Lab: does the mix beat its parts? (four goals)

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

## 6. What the published research says (and it matches)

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

## 7. Conclusions

1. **India-only:** the ±10 band is cheap insurance against drift, but it doesn't add return. The mix (how much
   mid/small) matters ~10× more than the rule.
2. **Diversify first:** add assets that move differently (gold, international equity). Only then does
   rebalancing add meaningful return and sharply cut crashes. Over 3–5 years this is the difference between
   occasionally losing money (India-only) and almost never losing it (5-asset, rebalanced).
3. **Chosen mix: B, Nifty LargeMidcap 250 45 / Gold 25 / S&P 500 30, ±5 checked each December** (see Decision at the
   top). Mix Lab opens on equal weight (25 each), which over 2005–2026 matched B's return with fewer weaknesses.
4. **A rebalanced mix of the four parts beats each part on return per risk and cushions falls** (Mix Lab, section 5),
   but it wins on risk rather than return against the S&P 500 and Midcap 150, and part of its return came from the
   falling rupee (section 4).
5. More conclusions from finished and running studies (bonds dropped, active funds, SIPs, real tax, odds, weights,
   trend filter, volatility targeting, safe sleeve) are in [EXPERIMENTS.md](EXPERIMENTS.md).

## 8. Caveats

- Index returns, not fund returns: subtract the fund's expense ratio (~0.1–0.8%) and tracking error. See the
  fund lists in the reports.
- Gold is COMEX futures × USD/INR, which excludes Indian import duty (2–15% over the years). Indian gold ETFs track
  the domestic price.
- S&P 500 access from India is restricted (the Motilal Oswal fund caps lump sums and has paused SIPs; LRS routes
  have their own rules).
- Sections 1–3 use a flat tax per asset; sections 4–5 use real Indian rules (FIFO lots, short/long-term rates,
  ₹1.25 L exemption). The real-tax study in EXPERIMENTS.md shows the flat assumption was within 0.2% a year.
- One historical period (2005–2026). Midcaps did unusually well. Gold's 2025–26 figures (+72%, −14%) come
  from Yahoo Finance and weren't cross-checked against a second source.

## Reproduce

```bash
cd portfolio-sim
pip install pandas numpy requests
./make_reports.sh            # regenerate all reports and analysis tables from data/
./make_reports.sh --fetch    # refresh data from niftyindices.com and Yahoo Finance first
python -m pytest             # tests
```

Data files: `data/*.csv`. Analysis scripts: `analysis/`. Tables: `reports/*/comparison.csv`,
`reports/*/rolling_7y.csv`, `reports/analysis/*.csv`.
