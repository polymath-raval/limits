# Findings: does rebalancing a large/mid/small-cap portfolio pay in India?

All figures: ₹1,00,000 lump sum, **1 Apr 2005 → 27 Nov 2026** (21.6 years), Total Return Indices (dividends
reinvested), flat **12.5% tax** on gains realized when rebalancing. "After tax if sold" also taxes remaining gains on
the last day, which is the fair comparison with buy & hold (it postpones tax rather than avoiding it).
Rolling figures use every monthly start date with a fresh ₹1 lakh held 7 years (176 windows).

**Interactive reports** (open in a browser; download the file or use GitHub Pages / any static host):

| Report | What's in it |
|---|---|
| [`reports/index.html`](reports/index.html) | Hub page linking everything below |
| [`reports/india/report.html`](reports/india/report.html) | Nifty 100 / Midcap 150 / Smallcap 250 at 33/33/33, ±10 pts, Nifty 500 benchmark |
| [`reports/global/report.html`](reports/global/report.html) | Same plus gold and the S&P 500 (in ₹) at 25/20/15/20/20, ±10 pts |
| [`reports/demo/report.html`](reports/demo/report.html) | Synthetic data, for trying the tool only |

Each report lets you change weights, band, tax rate and start year, and shows growth, drift, drawdowns, rolling
returns, a heatmap of mixes, the rebalance log, and the Indian ETFs/index funds you could buy.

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

## 3. What the published research says (and it matches)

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

## 4. Conclusions

1. **India-only:** the ±10 band is cheap insurance against drift, but it doesn't add return. The mix (how much
   mid/small) matters ~10× more than the rule.
2. **Diversify first:** add assets that move differently (gold, international equity). Only then does
   rebalancing add meaningful return and sharply cut crashes.
3. **Rebalance with new money:** with SIPs, direct new money to the underweight asset. That rebalances
   without selling or tax (not yet modelled).

## 5. Caveats

- Index returns, not fund returns: subtract the fund's expense ratio (~0.1–0.8%) and tracking error. See the
  fund lists in the reports.
- Gold is COMEX futures × USD/INR, which excludes Indian import duty (2–15% over the years). Indian gold ETFs track
  the domestic price.
- S&P 500 access from India is restricted (the Motilal Oswal fund caps lump sums and has paused SIPs; LRS routes
  have their own rules).
- Flat tax only: no separate STCG/LTCG rates, ₹1.25 L exemption, or holding-period rules.
- One historical period (2005–2026). Midcaps did unusually well. Gold's 2025–26 figures (+72%, −14%) come
  from Yahoo Finance and weren't cross-checked against a second source.

## Reproduce

```bash
cd portfolio-sim
pip install pandas numpy requests
./make_reports.sh            # regenerate all reports and analysis tables from data/
./make_reports.sh --fetch    # refresh data from niftyindices.com and Yahoo Finance first
python -m pytest             # 12 tests
```

Data files: `data/*.csv`. Analysis scripts: `analysis/`. Tables: `reports/*/comparison.csv`,
`reports/*/rolling_7y.csv`, `reports/analysis/*.csv`.
