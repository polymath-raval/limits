# Experiments and archive

Studies kept apart from the main findings ([FINDINGS.md](FINDINGS.md)), all judged against the same four goals. Every report is listed once in
`catalog.json` with a tier: **main** (the hub), **test** (under test) or **archive** (finished or parked, kept for
reference). Moving a report means changing its tier and running `python tools/build_indexes.py`; the reports
themselves and their web addresses stay put. Page: [`reports/experiments/index.html`](reports/experiments/index.html).

## Under test

Ideas under test, each judged on the same four goals as the main reports (see FINDINGS.md, The
goal) against the lead mix (equal weight, always invested). ₹10 lakh, July 2006 – November 2026 (the arbitrage-fund
history starts in July 2006), real Indian tax; return = XIRR on every rupee, so the tax paid along the way counts.
Liquid and arbitrage funds are real NAVs of HDFC Liquid Fund and UTI Arbitrage Fund (regular plans).

| Strategy | Goals met | Return a year | Return ÷ volatility | Worst fall | Promote? |
|---|---|---|---|---|---|
| **Lead: equal weight, always invested** | **4/4** | **15.0%** | 1.15 | −32% | lead mix |
| Trend filter, all four → liquid fund | 2/4 (fails 2, 4) | 10.8% | 1.16 | −15% | No |
| Trend filter, equity only (gold always held) | 2/4 (fails 2, 4) | 11.7% | 1.20 | −13% | No |
| Volatility target 10% → arbitrage fund | 2/4 (fails 2, 4) | 12.1% | 1.25 | −17% | No |
| Volatility target 8% → arbitrage fund | 2/4 (fails 2, 4) | 11.0% | 1.31 | −15% | No |
| 10% arbitrage-fund sleeve | 4/4 | 14.3% | 1.22 | −28% | Qualifies |
| 10% liquid-fund sleeve | 4/4 | 14.3% | 1.22 | −28% | Qualifies |
| 10% 10-year G-Sec sleeve | 4/4 | 14.2% | 1.21 | −28% | Qualifies |
| 10% extra gold | 4/4 | 14.8% | 1.21 | −28% | Qualifies |
| 20% arbitrage / liquid / G-Sec sleeve | 3/4 (fails 4) | 13.4–13.5% | 1.28–1.31 | −24% | No |
| 20% extra gold | 4/4 | 14.6% | 1.24 | −24% | Qualifies |
| Momentum 50 / Value 50 / Gold / S&P 500, 25 each | 2/4 (fails 2, 3) | 17.1% | 1.17 | −34% | No |
| Half plain, half factor India | 3/4 (fails 3) | 16.2% | 1.18 | −33% | No |
| Value only: Value 50 50 / Gold 25 / S&P 500 25 | 1/4 (fails 2, 3, 4) | 16.2% | 0.97 | −33% | No |
| Nifty 100 / Value 50 / Gold / S&P 500, 25 each | 3/4 (fails 2) | 15.2% | 1.07 | −31% | No |
| Nifty 100 / Midcap 150 / Gold / MSCI World, 25 each | 4/4 (own parts) | 14.4% | 1.09 | −34% | No: lower return per risk |
| S&P 500 and MSCI World 12.5 each, rest as the lead | 3/4 (fails 3) | 14.7% | 1.12 | −33% | No |

- **Trend filter** (`reports/experiments/trend/`): halved the worst fall and cut the 2008 loss to −3% (vs −26%), but
  after all tax it returned 10.8% a year vs 15.0%: 115 trades, 53 whipsaws, ₹13.5 L of short-term gains. It fails goal
  2 (it doesn't beat the mix left untouched) and goal 4 (gives up too much return).
- **Volatility targeting** (`reports/experiments/voltarget/`): a 10% target gave 9.7% volatility (vs 13.0%) and a −17%
  worst fall for about 3 points a year after tax; same two goals failed.
- **Safe sleeve** (`reports/experiments/sleeve/`): arbitrage and liquid funds ended up about the same after tax; a 10%
  sleeve of either costs ~0.7 points a year and meets all four goals with better return per risk (1.22 vs 1.15); 10–20%
  more gold does it for 0.2–0.4 points (helped by gold's 2006–2026 run). These meet the promotion rule; whether to
  promote is your call (any cash-like slice lowers volatility mechanically, and extra gold leans on gold's past).

- **Factor India** (`reports/experiments/factormix/`): Nifty500 Momentum 50 and Value 50 in place of Nifty 100 and
  Midcap 150. On NSE's back-calculated history it made 17.1% a year after tax vs 15.0%, with return per risk 1.17 vs
  1.15 and a similar worst fall, so it is a return play, not a smoother ride. It narrowly misses two goals: it beats the
  S&P 500 on return per risk in only 51–57% of rolling windows (needs 60%), and its worst 12 months (−28.8%) is a hair
  worse than the S&P 500's (−28.4%). Most of the history is hindsight: Momentum 50 was launched in June 2024 (edge over
  Nifty 500 +7.7 points a year before, −7.7 since, in 2.5 years) and Value 50 in October 2018 (+2.2 before, +5.4 since).
  Real index funds trail their index by 0.4–0.9 points a year. Half plain, half factor meets 3/4 at 16.2%.
  **Value only:** with Value 50 as the whole India half (50%) the mix made 16.2% a year but swung more (volatility
  16.8% vs 13.0%; return per risk 0.97 vs 1.15) and stayed below a previous peak longer than Nifty 100: 1/4. Keeping
  Nifty 100 and putting Value 50 in place of Midcap 150 made 15.2% with a −31% worst fall and met 3/4, missing only
  'better than its parts' (it beat the S&P 500 on return per risk in only 41–43% of rolling windows). On live value data
  alone (Oct 2018 – Nov 2026): Nifty 100 + Value 50 3/4 at 16.8%, value only 0/4 at 18.1%, lead mix 3/4 at 16.0%.

- **MSCI World instead of the S&P 500** (`reports/experiments/world/`): 14.4% a year after tax vs 15.0%, return per
  risk 1.09 vs 1.15, worst fall −34% vs −32%; it beat the lead mix in only 1% of rolling 5-year windows. It meets all four
  goals against its own parts, but not the promotion rule (lower return per risk). MSCI World is about 70% US, so it
  cushions no better, and the non-US part lagged since 2006. Its case is protection against a long US slump (as in
  2000–2009), which this history doesn't include. Data: MSCI's site isn't reachable, so the series is the iShares MSCI
  World ETF (URTH, fee added back) from 2012 and the MSCI World price index plus a 2.4% yearly dividend before that.

- **Just for fun: withdrawing every year** (`reports/experiments/withdraw/`): the lead mix with 1% of its value taken
  out each April (sold in proportion, tax on the gains at the next March). From ₹10 lakh in July 2006: ₹11.0 L taken out
  over 20 years (₹11,633 the first year, ₹1.7 L the last) and ₹147.7 L left after tax, vs ₹180.6 L taking nothing.
  4% a year: ₹29.2 L out, ₹79.7 L left. A fixed ₹10,000 rising 6% a year: ₹3.7 L out, ₹164.9 L left. The return rate
  (XIRR) is unchanged at about 15.0%, a touch higher because withdrawals use the yearly ₹1.25 lakh tax-free allowance;
  the goals are the same because the value per rupee invested is. After 2008 the 1% fell 14% with the mix vs 37% with
  Nifty 500 alone. Engine: `withdraw`, `withdraw_fixed`, `withdraw_growth`, `withdraw_month` in `FlowConfig`.

- **Lump sum vs spreading over 3 years** (`reports/experiments/stagger/`): ₹36 lakh at once, or evenly over 12, 24 or
  36 months, or half now and half over 36 months, with the waiting money in a liquid fund (STP, interest taxed at the
  30% slab), sold 5, 7 or 10 years after the start. Three sets of observations so no single era decides it:
  every start month since July 2006 with the real lead mix, Nifty 500 and Midcap 150; every start month since January
  1995 (`python -m portfolio_sim.fetch --long`: Nifty 500 TRI from 1995, gold and S&P 500 TR in rupees, call-money rate
  + 0.45% as the liquid fund) for Nifty 500 and a lead-like mix (Nifty 500 50 / gold 25 / S&P 500 25), split by 5-year
  start period and with non-overlapping windows; and 1,000 simulated 7-year histories per scenario from random 24-month
  blocks (all years, only 1995–2005, only 2006–2026, equity and gold 3% a year lower). Sold after 7 years, the 36-month
  spread beat a lump sum: since 1995 33% (Nifty 500, median −8%) and 15% (mix, −10%); since 2006 5% for the real lead
  mix; by start period 19–48% (Nifty 500) and 0–40% (mix), best in 1995–99; non-overlapping windows 34% / 16%;
  simulated 32% / 14%, flat decade only 48% / 38%, 3% lower returns 41% / 28%. Spreading 12 months wins more often
  (40% / 29% since 1995). What spreading buys is protection in bad cases: in the flat-decade simulations Nifty 500
  ended below the money put in 12% of the time spread vs 16% at once (worst 10%: ₹34.4 L vs ₹27.3 L); deepest loss
  on money put in since 2006: −41% vs −61% (Nifty 500), −25% vs −32% (lead mix). Engine: `sip_months` in `FlowConfig`.

- **Target 12% or 14% with the smallest falls** (`reports/experiments/target/`): Nifty 100, Midcap 150, gold, S&P 500,
  arbitrage, liquid and 10-year G-Sec funds; ₹10 lakh, ±5 band each December, full tax, Jul 2006 – Nov 2026. A target is
  reached when the after-tax XIRR meets it in at least 3 of 4 seven-year windows; the pick has the smallest worst fall
  (tie-break volatility). All 8,008 mixes in 10-point steps, then a 5-point local search. Calmest 12%: S&P 500 50 /
  Gold 35 / Midcap 150 10 / G-Sec 5 (worst fall −15%, median 13.0%); calmest 14%: S&P 500 60 / Midcap 150 25 / Gold 15
  (−33%, 77% of windows at 14% vs 34% for the lead mix). Both rely on the rupee's ~3.4% yearly fall: half as fast, the
  12% pick's median is 10.9% (28% of windows at 12%). Sturdier picks that also pass with the rupee falling half as fast:
  12% Midcap 150 40 / S&P 500 30 / Gold 20 / Arbitrage 10 (−31%, 15.2% a year, ahead of the lead mix on return, fall and
  consistency); 14% Midcap 150 50 / S&P 500 50 (−51%, only 4 grid mixes pass). Debt funds take 10%+ only for targets
  ≤11.5% (slab tax leaves them ~4–5%). Hold-out (pick on 2006–2016, hold 2017–2026): 13.7% / −11% and 15.9% / −12%.
  Grid in `experiment_target_grid.csv`; `python analysis/target.py --render` redraws from `experiment_target.json`.

- **Momentum + Value: checking a YouTube portfolio** (`reports/experiments/momvalue/`): the claims of a video (transcript
  supplied by the user) that Nifty500 Momentum 50 + Nifty500 Value 50, half each by SIP, is a lifetime portfolio. On NSE's
  indices before costs and tax the video's numbers reproduce: ₹10k SIP Apr 2015 – Mar 2025 20.0% / 21.4% / 20.7%
  (video 19.9% / 21.1% / 20.6%); Oct 2024 – Apr 2025 −23% / −13%. Not borne out: "weakly correlated" (monthly 0.76; only
  their returns relative to Nifty 500 are unrelated, −0.10) and "smoother" (50/50 volatility 26.1% vs 24.8% momentum
  alone, worst fall −64% vs −67%). Every 10-year SIP since Apr 2006 after costs and tax: 50/50 median 17.2%, lead mix
  13.7%, Nifty 500 12.5%; momentum alone beat 50/50 in 82% of windows; value alone −4.2% to 23.4%. Live: Value 50 since
  Oct 2018 +5.4 pts a year over Nifty 500, Momentum 50 since Jun 2024 −7.7 pts. P/E rule (Nifty 50 P/E ≥ 24, `data/pe_pb.csv`):
  one stretch (2017–2021) and NSE's 2021 switch to consolidated earnings, so not a usable signal.

Tables: `reports/analysis/experiment_*.csv` (`analysis/trend.py`, `voltarget.py`, `sleeve.py`, `factormix.py`, `world.py`, `withdraw.py`, `stagger.py`, `target.py`, `momvalue.py`; simulated paths in `experiment_stagger_simulated.csv`).

## Archive

Finished or parked studies, as written when they were done (some refer to the growth mix A as "main", the name it
had before B was chosen).

| Report | What's in it |
|---|---|
| [`reports/rupee/report.html`](reports/rupee/report.html) | Rupee stress test (now part of Mix Lab · stress scenarios): the mixes if the rupee falls slower, stays flat or strengthens |
| [`reports/india/report.html`](reports/india/report.html) | Nifty 100 / Midcap 150 / Smallcap 250 at 33/33/33, ±10 pts, Nifty 500 benchmark |
| [`reports/scenarios/report.html`](reports/scenarios/report.html) | Five allocation scenarios for different investors, by horizon, with risk, stress tests and research |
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
| [`reports/bonds/report.html`](reports/bonds/report.html) | Same plus 20% in 10-year government bonds (20/16/12/16/16/20), bonds taxed at 30%. Tested and dropped (see Government bonds) |

### India only: rebalancing barely matters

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

#### 7-year rolling windows (after-tax CAGR)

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

### Government bonds (tested, dropped)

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

### Compared with actively managed mutual funds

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

### Allocation scenarios: which mix for whom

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

### Factor indices for the India part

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

### Monthly SIPs: rebalance with new money or by selling?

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

### Real tax rules and harvesting the ₹1.25 lakh exemption

Main mix, ₹10 lakh lump sum and ₹25,000 SIP, Apr 2005 – Nov 2026, current rules (see Monthly SIPs), compared with the
flat 12.5% assumption used in the original-engine studies and with yearly harvesting (each March, sell and rebuy Indian-equity units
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

### Odds: how likely is ₹1.5 crore, or a given return?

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

### Choosing the weights: allocation methods tested walk-forward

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

### Rupee stress test (merged into Mix Lab · stress scenarios)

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

Tables: `reports/analysis/microcap*.csv` (`analysis/microcap.py`); report: `reports/microcap/report.html`.

