# Findings: a rebalanced mix for an Indian investor: better return per risk, smaller falls?

Sections 1–2 (the original studies): ₹1,00,000 lump sum, **1 Apr 2005 → 27 Nov 2026** (21.6 years), Total Return Indices
(dividends reinvested), flat **12.5% tax** on gains realized when rebalancing. "After tax if sold" also taxes remaining gains on
the last day, which is the fair comparison with buy & hold (it postpones tax rather than avoiding it).
Rolling figures use every monthly start date with a fresh ₹1 lakh held 3, 5 or 7 years (224, 200 and 176 windows).

**Interactive reports** (open in a browser; download the file or use GitHub Pages / any static host):

| Report | What's in it |
|---|---|
| [`reports/index.html`](reports/index.html) | Hub page linking everything below |
| [`reports/experiments/index.html`](reports/experiments/index.html) | Experiments under test and the archive of finished studies (write-up: [EXPERIMENTS.md](EXPERIMENTS.md)) |
| [`reports/global/report.html`](reports/global/report.html) | **Portfolio builder:** any mix of 23 holdings (Indian index and factor funds, gold, S&P 500, MSCI World, cash, arbitrage, G-Sec), lump sum and/or SIP until a date, full Indian tax rules (slab rate, cess, loss carry-forward), compared with the lead mix over the same dates, plus lump sum vs staggering |
| [`reports/mixlab/report.html`](reports/mixlab/report.html) | **Mix Lab:** the four parts, how they move together, and a live four-goal scorecard for any mix and period |
| [`reports/mixlab-stress/report.html`](reports/mixlab-stress/report.html) | Mix Lab with stress scenarios: no gold rally after 2024, rupee falling half as fast, both |

Each report lets you change weights, band, tax rate and start year, and shows growth, drift, drawdowns, rolling
returns, a heatmap of mixes, the rebalance log, and the Indian ETFs/index funds you could buy.

---

## The goal

For an Indian investor (returns in rupees, after Indian tax), a rebalanced mix of Nifty 100, Midcap 150, gold and the
S&P 500 should:

1. **maximise return per unit of risk**, better than any of its parts;
2. **be better than its parts** (and than the same mix left untouched);
3. **cushion falls** better than holding any one of the equity parts;
4. **not give up much return** for a smoother curve with significantly smaller dips.

Each is a pass/fail test (`portfolio_sim/goals.py`, the same rules as Mix Lab): (1) return ÷ volatility and return ÷
worst fall beat every part; (2) beats the mix left untouched and has better return per risk than each part in ≥60% of
rolling 5- and 7-year windows; (3) smaller worst fall, milder worst 12 months and quicker recovery than every equity
part, and ≤60% of Nifty 100's falling months; (4) within 1.5 points a year of Midcap 150, at least Nifty 100 and Nifty
500, and an Ulcer index ≤55% of Nifty 100's. Every main report and experiment is judged against these four; an
experiment is promoted to main if it meets more goals than the lead mix, or as many with better return per risk while
giving up no more than 1.5 points a year.

## Where we stand: the lead mix

**Equal weight: Nifty 100 / Midcap 150 / Gold / S&P 500 at 25% each**, back to target each December only if any is
more than 5 points off. ₹10 lakh, Apr 2005 – Nov 2026, after all tax and fund costs: **all four goals met**.

| Goal | Equal weight | Best or typical part |
|---|---|---|
| 1 · Return ÷ volatility / ÷ worst fall | **1.19 / 0.49** | best part 0.98 (S&P 500) / 0.44 (gold) |
| 2 · Better return per risk than each part, rolling 5-yr | **68–100% of windows**; beat the untouched mix 15.8% vs 14.3% | — |
| 3 · Worst fall / worst 12 months / months below a peak | **−32% / −28% / 20** | Nifty 100 −57% / −54% / 33; Midcap 150 −70% |
| 4 · Return a year / Ulcer index | **15.8% / 6.1** | Midcap 150 16.1%, Nifty 100 13.6% / 12.9 |

- **Where it falls short:** it wins on risk, not raw return, against the S&P 500 and Midcap 150 (behind them on return in
  61% and 48% of rolling 5-year windows); part of its edge is the falling rupee (13.9% a year with a flat rupee, level
  with Nifty 100); and judged on 2005–2012, 2013–2019 and 2020–2026 separately it met 2, 2 and 1 goals, because in each
  era one part had an exceptional run.
- **Also meets all four:** B (Nifty 100 25 / Midcap 150 20 / Gold 25 / S&P 500 30, or Nifty LargeMidcap 250 45 / Gold
  25 / S&P 500 30 as three funds): 15.7% a year, return ÷ volatility 1.25, worst fall −30%, but more dependent on the
  rupee. The growth mix A (25/35/20/20) meets none.
- **To buy:** a Nifty 100 and a Midcap 150 index fund, a low-cost gold ETF, and S&P 500 exposure (Motilal Oswal S&P 500
  fund when it accepts money, or the Irish iShares CSPX via LRS); see `data/instruments.json`.
- **Experiments so far** (EXPERIMENTS.md): the trend filter and volatility targeting meet 2/4 (big cushion, too much
  return given up after tax); a 10% arbitrage, liquid or bond sleeve and 10–20% extra gold meet 4/4 with slightly better
  return per risk, so they qualify for promotion.

Main sections 1–2 test the original mixes on the original engine (daily prices, flat 12.5% tax, no fund costs,
₹1 lakh), as does the interactive 5-asset report. The goal scores, section 3, the hub's headline table and the experiments
use the realistic engine (month-end prices, current Indian tax rules, index-fund costs, ₹10 lakh), so figures differ
slightly (e.g. B: 15.8% and a −37% daily worst fall on the original engine; 16.1% and −31% month-end on the realistic
one). In code every named mix is defined once, in `portfolio_sim/study.py` (`b`, `a` growth, `c` steady); the lead equal-weight mix is the Mix Lab default.

Studies that are finished or still under test (India only, bonds, active funds, allocation scenarios, factors, SIPs, real tax,
goal and return odds, choosing the weights, one India fund or two, microcaps, trend filter, volatility targeting,
safe sleeve) are in **[EXPERIMENTS.md](EXPERIMENTS.md)**.

---

**Month by month** (`reports/replay/report.html`, with an 82-second video): played back from April 2005, the lead mix
ended with ₹2.55 Cr after all tax against ₹1.78 Cr for the same four parts never rebalanced and ₹1.55 Cr for Nifty 500.
Over nine chapters of market history it was ahead of Nifty 500 in five (the 2008 crash, 2011–13, 2018–19, COVID, gold's
2024–26 run) and behind in four, all Indian rallies (2005–07, 2009–10, 2014–17, 2021–23): it wins by losing less, and
holding it means sitting through long stretches of trailing an Indian fund. The single most useful rebalance was
December 2008, which sold gold (grown to 45% of the mix) to buy Indian shares near the bottom.

**Every calendar year** (hub table, `reports/analysis/calendar_years.csv`): the lead mix lost money in 3 of the 20 full
years 2006–2025 (2008 −28%, 2011 −2%, 2018 −0.1%); Nifty 100 also lost in 3 (worst −53%), Midcap 150 in 4 (worst −65%).
Its best year was 2009 (+60%). It did better than Nifty 100 in 10 of 20 years and than the S&P 500 in 11: it rarely tops
the year, but it rarely has a bad one. Mix Lab and the interactive report show the same table for any mix and period.

## 1. Adding gold and the S&P 500: rebalancing pays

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

## 2. Short term: 3- and 5-year windows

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

## 3. Mix Lab: does the mix beat its parts? (four goals)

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

**Stress scenarios** (`reports/mixlab-stress/report.html`), two choices combined: the rupee (actual, falling half as
fast, flat on average, strengthening 2% a year, or no currency effect at all) and gold (actual, or no rally after 2024:
gold at its 2006–2024 median from Jan 2025, keeping its real monthly moves). Main cases: Full period, ±5 each December, return a year after all tax:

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

**The rupee cases** (same page; the rupee keeps its real month-to-month moves, only its long-run trend changes; actual
gold; full period, ±5 each December, return a year after all tax):

| Rupee (₹ per $) | Equal 25 each | B two-fund 25/20/25/30 | Worst fall (equal / B) | vs Nifty 100 13.6% (equal / B) |
|---|---|---|---|---|
| Actual: falls 3.6% a year | 15.8% | 15.7% | −32% / −30% | +2.2 / +2.1 pts |
| Falls half as fast (1.8%) | 14.8% | 14.5% | −33% / −31% | +1.2 / +0.9 pts |
| Flat on average | 13.9% | 13.5% | −34% / −32% | +0.3 / −0.1 pts |
| Strengthens 2% a year | 12.9% | 12.3% | −35% / −33% | −0.7 / −1.3 pts |
| No currency effect (dollar returns, no crisis cushion) | 13.6% | 13.2% | −42% / −41% | 0.0 / −0.4 pts |

- **About 0.6 points a year of the mixes' return comes from each point of rupee decline.** They beat Nifty 100 on return
  only while the rupee keeps falling; with a flat rupee equal weight is level with it and B slightly behind.
- **The cushion doesn't depend on the rupee:** the worst fall stays −30% to −35% vs −57% for Nifty 100; only with no
  currency effect at all (the rupee's falls in 2008 and 2020 also cushioned losses) does it reach about −41%.
- Without the gold rally as well, everything is a further ~0.3 points lower. The earlier stand-alone rupee stress test
  (B in its one-fund form, SIP returns) is archived in EXPERIMENTS.md.

## 4. What the published research says (and it matches)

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

## 5. Conclusions

1. **India-only:** the ±10 band is cheap insurance against drift, but it doesn't add return. The mix (how much
   mid/small) matters ~10× more than the rule (EXPERIMENTS.md, India only).
2. **Diversify first:** add assets that move differently (gold, international equity). Only then does
   rebalancing add meaningful return and sharply cut crashes. Over 3–5 years this is the difference between
   occasionally losing money (India-only) and almost never losing it (5-asset, rebalanced).
3. **Lead mix: equal weight, 25% each of Nifty 100, Midcap 150, gold and the S&P 500, ±5 checked each December** (see
   Where we stand); it meets all four goals over 2005–2026. B meets them too, with one India fund but more rupee risk.
4. **A rebalanced mix of the four parts beats each part on return per risk and cushions falls** (Mix Lab, section 3),
   but it wins on risk rather than return against the S&P 500 and Midcap 150, and part of its return came from the
   falling rupee (section 3, stress scenarios).
5. More conclusions from finished and running studies (bonds dropped, active funds, SIPs, real tax, odds, weights,
   trend filter, volatility targeting, safe sleeve) are in [EXPERIMENTS.md](EXPERIMENTS.md).

## 6. Caveats

- Index returns, not fund returns: subtract the fund's expense ratio (~0.1–0.8%) and tracking error. See the
  fund lists in the reports.
- Gold is COMEX futures × USD/INR, which excludes Indian import duty (2–15% over the years). Indian gold ETFs track
  the domestic price.
- S&P 500 access from India is restricted (the Motilal Oswal fund caps lump sums and has paused SIPs; LRS routes
  have their own rules).
- Sections 1–2 use a flat tax per asset; section 3 uses real Indian rules (FIFO lots, short/long-term rates,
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
